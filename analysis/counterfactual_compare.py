"""Compare the seed-7001 counterfactual runs recorded on December 17, 2026 (data/counterfactual/seed7001-2026-12-17/).

    python analysis/counterfactual_compare.py            # prints the summary, writes the CSV and JSON below

Runs (build 40e45df, Midtown, seed 7001, 240 s, scripted "steady" style):
  A        all eight planned interventions
  A_prime  A repeated
  B        intervention inj-1 (crash ahead at 8.0 s) removed; the same policy reacting freely   (same-policy)
  C        inj-1 removed; A's recorded inputs replayed frame by frame                          (same-input)

Writes analysis/output/counterfactual_2026-12-17_per_frame.csv (one row per frame) and
analysis/output/counterfactual_2026-12-17_summary.json. Also checks the new runs against the trajectories kept from the
December 7 runs (analysis/data/counterfactual_seed7001_sampled.json).
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/counterfactual/seed7001-2026-12-17"
OUT = ROOT / "analysis/output"
HASHED = ["riding", "x", "y", "z", "vx", "vy", "vz", "heading", "speed", "lean", "steer", "on_ground"]  # rider columns


def load(run: str) -> dict:
    rd = lambda n: gzip.decompress((DATA / run / f"{n}.gz").read_bytes()).decode()
    rows = list(csv.reader(io.StringIO(rd("frames.csv"))))
    return {"run": json.loads(rd("run.json")), "header": rows[0], "rows": rows[1:],
            "inputs": rd("inputs.jsonl").splitlines(), "events": [json.loads(l) for l in rd("events.jsonl").splitlines() if l]}


def first_diff(a: dict, b: dict) -> dict:
    H = a["header"]
    out = {}
    for k, (ra, rb) in enumerate(zip(a["rows"], b["rows"])):
        for c, (u, v) in enumerate(zip(ra, rb)):
            if u != v and H[c] not in out:
                out[H[c]] = k
    return out


def first_event_diff(a: dict, b: dict) -> int | None:
    """First frame where the event logs differ, ignoring round_start (it records the run mode: "fast" or "replay")."""
    ea_, eb_ = ([e for e in x["events"] if e["type"] != "round_start"] for x in (a, b))
    for ea, eb in zip(ea_, eb_):
        if ea != eb:
            return min(ea["frame"], eb["frame"])
    return None if len(ea_) == len(eb_) else None


def main() -> dict:
    R = {r: load(r) for r in ("A", "A_prime", "B", "C")}
    H = R["A"]["header"]
    xi, zi, hi, ii = H.index("x"), H.index("z"), H.index("hash"), H.index("injections")
    summary = {"build": R["A"]["run"]["build"]["commit"], "seed": R["A"]["run"]["seed"], "frames": len(R["A"]["rows"]),
               "run_ids": {r: R[r]["run"]["id"] for r in R},
               "removed_from_B_and_C": sorted({c["id"] for c in R["A"]["run"]["scenario"]["challenges"]} -
                                               {c["id"] for c in R["B"]["run"]["scenario"]["challenges"]})}
    for r in ("A_prime", "B", "C"):
        fd = first_diff(R["A"], R[r])
        rider = [fd[c] for c in HASHED if c in fd]
        cam = [fd[c] for c in fd if c.startswith("cam_")]
        last = len(R["A"]["rows"]) - 1
        pa, pb = R["A"]["rows"][last], R[r]["rows"][last]
        summary[r] = {
            "frames_csv_identical": not fd,
            "inputs_identical": R["A"]["inputs"] == R[r]["inputs"],
            "first_input_difference_frame": next((k for k, (u, v) in enumerate(zip(R["A"]["inputs"], R[r]["inputs"])) if u != v), None),
            "first_event_difference_frame": first_event_diff(R["A"], R[r]),
            "first_injections_column_difference": fd.get("injections"),
            "first_camera_difference": min(cam) if cam else None,
            "first_hash_difference": fd.get("hash"),
            "first_rider_state_difference": min(rider) if rider else None,
            "frames_identical_before_first_difference": min(fd.values()) if fd else len(R["A"]["rows"]),
            "distance_at_last_frame_m": round(math.hypot(float(pa[xi]) - float(pb[xi]), float(pa[zi]) - float(pb[zi])), 2),
            "last_frame": last,
        }
    # per-frame comparison
    OUT.mkdir(exist_ok=True)
    with open(OUT / "counterfactual_2026-12-17_per_frame.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["frame", "t_s", "dist_A_B_m", "dist_A_C_m", "hash_equal_A_B", "hash_equal_A_C", "row_equal_A_Aprime",
                    "injections_A", "injections_B"])
        for k in range(len(R["A"]["rows"])):
            a, b, c, ap = (R[r]["rows"][k] for r in ("A", "B", "C", "A_prime"))
            d = lambda u, v: round(math.hypot(float(u[xi]) - float(v[xi]), float(u[zi]) - float(v[zi])), 4)
            w.writerow([k, round(k / 30, 4), d(a, b), d(a, c), int(a[hi] == b[hi]), int(a[hi] == c[hi]), int(a == ap), a[ii], b[ii]])
    # check against the December 7 trajectories (6-frame samples, 0.1 m)
    old = json.loads((ROOT / "analysis/data/counterfactual_seed7001_sampled.json").read_text())
    def sample(rows):
        r1 = lambda v: f"{round(float(v) * 10) / 10:.1f}"
        return [[r1(r[xi]), r1(r[zi]), r1(r[H.index('speed')]), int(float(r[H.index('crash')] or 0))] for r in rows[::old["step"]]]
    ref = lambda pts: [[f"{p[0]:.1f}", f"{p[1]:.1f}", f"{p[2]:.1f}", int(p[3])] for p in pts]
    summary["matches_december_7_samples"] = {r: sample(R[r]["rows"]) == ref(old[k]) for r, k in (("A", "a"), ("B", "b"), ("C", "c"))}
    (OUT / "counterfactual_2026-12-17_summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    return summary


if __name__ == "__main__":
    print(json.dumps(main(), indent=1))
