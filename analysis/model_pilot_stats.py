"""Exact tests for the December 7, 2026 model pilot (Claude Opus 5.5 and GPT-6.2 Astra, ten seeds each).

    python analysis/model_pilot_stats.py [analysis/data/model_pilot_rounds.jsonl]

Input: one JSON object per round, as written by the benchmark harness (the round summaries; trajectories were not saved).
All tests are exploratory: ten paired seeds, no pre-registered hypothesis, and seeds not randomly assigned to districts.

Unit of analysis: the scenario seed. Both models played the same ten seeds, so the 20 scores are 10 pairs, not 20
independent observations.

  1. Paired comparison of best route progress: exact Wilcoxon signed-rank test. Zero differences dropped, tied
     |differences| get average ranks, all 2^n sign assignments enumerated; two-sided p = share of assignments whose
     |sum of signed ranks| is at least the observed one.
  2. Association of the two models' progress across seeds: Spearman's rho (average ranks for ties), exact two-sided
     permutation p over all 10! orderings of one model's ranks.
  3. District (Midtown vs Jing'an, five seeds each): each seed's two scores averaged into one value; all C(10,5) = 252
     assignments of seeds to districts enumerated; two-sided p for the difference in means and for the rank-sum
     contrast. Descriptive only: seeds were not randomised to districts and n = 5 per group.
  4. Sensitivity: the means without seed 9009 (Claude's notes on that seed describe the pause menu).
"""
from __future__ import annotations

import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np

DEFAULT = Path(__file__).resolve().parent / "data/model_pilot_rounds.jsonl"


def avg_ranks(xs: list[float]) -> list[float]:
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(xs):
        j = i
        while j + 1 < len(xs) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for t in range(i, j + 1):
            r[order[t]] = (i + j) / 2 + 1
        i = j + 1
    return r


def signed_rank_exact(a: list[float], b: list[float]) -> tuple[float, int, int]:
    d = [x - y for x, y in zip(a, b) if x != y]
    ranks = avg_ranks([abs(x) for x in d])
    obs = abs(sum(r if x > 0 else -r for r, x in zip(ranks, d)))
    hits = total = 0
    for signs in itertools.product((1, -1), repeat=len(d)):
        total += 1
        hits += abs(sum(s * r for s, r in zip(signs, ranks))) >= obs - 1e-12
    return hits / total, hits, total


def spearman_exact(a: list[float], b: list[float]) -> tuple[float, float, int]:
    ra, rb = np.array(avg_ranks(a)), np.array(avg_ranks(b))
    ra_c, rb_c = ra - ra.mean(), rb - rb.mean()
    denom = math.sqrt((ra_c ** 2).sum() * (rb_c ** 2).sum())
    rho = float((ra_c * rb_c).sum() / denom)
    perms = np.array(list(itertools.permutations(rb_c)), dtype=np.float32)   # 10! x 10
    stats = np.abs(perms @ ra_c.astype(np.float32)) / denom
    return rho, float((stats >= abs(rho) - 1e-6).mean()), len(perms)


def district_exact(per_seed: dict[int, float], midtown: set[int]) -> dict:
    seeds = sorted(per_seed)
    vals = [per_seed[s] for s in seeds]
    ranks = dict(zip(seeds, avg_ranks(vals)))
    def contrast(group):
        g = set(group)
        m = [per_seed[s] for s in seeds if s in g]
        o = [per_seed[s] for s in seeds if s not in g]
        return sum(m) / len(m) - sum(o) / len(o), sum(ranks[s] for s in g)
    obs_mean, obs_rank = contrast(midtown)
    mid_rank = len(midtown) * (len(seeds) + 1) / 2
    hm = hr = 0
    combos = list(itertools.combinations(seeds, len(midtown)))
    for c in combos:
        dm, rs = contrast(c)
        hm += abs(dm) >= abs(obs_mean) - 1e-12
        hr += abs(rs - mid_rank) >= abs(obs_rank - mid_rank) - 1e-12
    return {"mean_difference": obs_mean, "p_mean": hm / len(combos), "hits_mean": hm,
            "p_ranksum": hr / len(combos), "hits_ranksum": hr, "assignments": len(combos)}


def main(path: Path = DEFAULT) -> dict:
    rounds = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    by = {}
    for r in rounds:
        by.setdefault(r["model"], {})[r["seed"]] = r
    models = sorted(by)
    seeds = sorted(set.intersection(*(set(v) for v in by.values())))
    a = [by[models[0]][s]["progress"] for s in seeds]
    b = [by[models[1]][s]["progress"] for s in seeds]
    out = {"models": models, "seeds": seeds, "n_pairs": len(seeds)}
    out["mean_progress"] = {models[0]: sum(a) / len(a), models[1]: sum(b) / len(b)}
    out["seeds_higher"] = {models[0]: sum(x > y for x, y in zip(a, b)), models[1]: sum(y > x for x, y in zip(a, b)),
                           "tied": sum(x == y for x, y in zip(a, b))}
    p, hits, total = signed_rank_exact(a, b)
    out["signed_rank"] = {"p_two_sided": p, "hits": hits, "assignments": total}
    rho, p_rho, nperm = spearman_exact(a, b)
    out["spearman"] = {"rho": rho, "p_two_sided_exact": p_rho, "permutations": nperm}
    city = {s: by[models[0]][s]["city"] for s in seeds}
    per_seed = {s: (by[models[0]][s]["progress"] + by[models[1]][s]["progress"]) / 2 for s in seeds}
    mid = {s for s in seeds if city[s] == "nyc"}
    out["district"] = {"midtown_seeds": sorted(mid), **district_exact(per_seed, mid),
                       "mean_midtown": sum(per_seed[s] for s in mid) / len(mid),
                       "mean_jingan": sum(per_seed[s] for s in seeds if s not in mid) / (len(seeds) - len(mid))}
    keep = [i for i, s in enumerate(seeds) if s != 9009]
    out["without_9009"] = {models[0]: sum(a[i] for i in keep) / len(keep), models[1]: sum(b[i] for i in keep) / len(keep)}
    out["outcomes"] = {m: {"collected": sum(r["picked_up"] for r in by[m].values()),
                           "delivered": sum(r["delivered"] for r in by[m].values()),
                           "http_errors": sum(r["api_errors"] for r in by[m].values())} for m in models}
    return out


if __name__ == "__main__":
    res = main(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT)
    print(json.dumps(res, indent=1))
