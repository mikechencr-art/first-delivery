"""Regenerate every figure in assets/ from recorded data.

    python analysis/make_figures.py --sample path/to/first-delivery-sample-v0.1.0

Inputs: the public sample's archives (courier session 071453 and the seed-603/605 sessions), and three small files in
analysis/data/ (the Midtown cohort aggregates and the December 7 counterfactual samples) and the December 17 counterfactual
runs in data/counterfactual/. Every number drawn comes from those files; nothing is simulated or typed in.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from first_delivery import Session, VEHICLE_TYPES, vehicles_in  # noqa: E402

INK, INK2, GRID, SURF = "#191919", "#666666", "#e6e6e6", "#ffffff"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]   # categorical slots 1-5, fixed order
POLICIES = ["cautious", "steady", "hurried", "reckless", "wanderer"]
plt.rcParams.update({
    "font.family": ["Inter", "DejaVu Sans"], "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "figure.facecolor": SURF, "axes.facecolor": SURF,
    "savefig.dpi": 160, "savefig.bbox": "tight", "legend.frameon": False,
})


def session(sample: Path, needle: str) -> Session:
    return Session(next((sample / "sessions").glob(f"*{needle}*.zip")))


def title(fig, main: str, sub: str) -> None:
    h = fig.get_size_inches()[1]
    lines = sub.count("\n") + 1
    fig.text(0.0, 1 + 0.08 / h, sub, fontsize=8.5, color=INK2, transform=fig.transFigure, ha="left", va="bottom", linespacing=1.4)
    fig.text(0.0, 1 + (0.14 + 0.17 * lines) / h, main, fontsize=12, fontweight="semibold", color=INK,
             transform=fig.transFigure, ha="left", va="bottom")


def box(ax, x, z, heading_xz, length, width, **kw):
    dx, dz = heading_xz
    n = math.hypot(dx, dz) or 1
    dx, dz = dx / n, dz / n
    px, pz = -dz, dx
    pts = [(x + s * dx * length / 2 + t * px * width / 2, z + s * dz * length / 2 + t * pz * width / 2)
           for s, t in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    ax.add_patch(Polygon([(a, -b) for a, b in pts], closed=True, **kw))


def fig_frame(sample: Path, out: Path, k: int = 1691) -> None:
    """RGB frame, the reconstructed bird's-eye view at the same frame, and the recorded controls and state."""
    with session(sample, "071453") as s:
        img = s.image(k)
        rec = s.schema_frame(k)
        f = s.frames
        row = f.iloc[k]
        inp = s.inputs[k]
        rx, rz = row["x"], row["z"]
        fig = plt.figure(figsize=(12.5, 4.4))
        gs = fig.add_gridspec(1, 3, width_ratios=[1.62, 1, 0.82], wspace=0.22)
        a0 = fig.add_subplot(gs[0])
        a0.imshow(img)
        a0.axis("off")
        a0.set_title(f"RGB image, frame {k} (t = {k / 30:.2f} s)", loc="left", fontsize=9, color=INK)
        a1 = fig.add_subplot(gs[1])
        lo, hi = max(0, k - 150), min(len(f), k + 150)
        a1.plot(f["x"][lo:k + 1] - rx, -(f["z"][lo:k + 1] - rz), color=INK, lw=2, solid_capstyle="round")
        a1.plot(f["x"][k:hi] - rx, -(f["z"][k:hi] - rz), color=INK2, lw=1.2, ls=(0, (2, 2)))
        trail = {}
        for j in range(max(0, k - 60), k + 1, 6):
            for v in vehicles_in(s.schema_frame(j)):
                trail.setdefault(v["id"], []).append((v["position"][0] - rx, -(v["position"][2] - rz)))
        vs = vehicles_in(rec, within_m=60)
        for v in vs:
            t = trail.get(v["id"], [])
            if len(t) > 1:
                a1.plot([p[0] for p in t], [p[1] for p in t], color=SERIES[0], lw=0.8, alpha=0.45)
            qw, _, qy, _ = v["orientation"]
            yaw = 2 * math.atan2(qy, qw)
            box(a1, v["position"][0] - rx, v["position"][2] - rz, (-math.sin(yaw), -math.cos(yaw)), v["size"][0], v["size"][2],
                facecolor=SERIES[0], edgecolor=SURF, lw=0.6)
        h = row["heading"]
        a1.plot([0], [0], marker=(3, 0, math.degrees(h)), ms=11, color=SERIES[1], mec=INK, mew=0.8, zorder=6)
        a1.set_xlim(-45, 45)
        a1.set_ylim(-45, 45)
        a1.set_aspect("equal")
        a1.set_xlabel("metres east of rider")
        a1.set_ylabel("metres north of rider", labelpad=2)
        a1.set_title(f"Bird's-eye view: {len(vs)} vehicles within 60 m", loc="left", fontsize=9, color=INK)
        a1.text(0.02, 0.02, "orange: rider · blue: vehicles, last 2 s of track\nblack: rider's past 5 s · dashed: next 5 s",
                transform=a1.transAxes, fontsize=7.5, color=INK2, va="bottom")
        a2 = fig.add_subplot(gs[2])
        a2.axis("off")
        lines = [("Controls (inputs.jsonl)", None),
                 ("stickX (steer)", f"{inp['stickX']:+.3f}"), ("stickY (−throttle / +brake)", f"{inp['stickY']:+.3f}"),
                 ("keys held", ", ".join(inp["held"]) or "none"),
                 ("State (frames.csv)", None),
                 ("speed", f"{row['speed']:.2f} m/s"), ("lean", f"{math.degrees(row['lean']):.1f}°"),
                 ("steer", f"{row['steer']:+.3f}"), ("task", f"{row['phase']} · {row['leg']}"),
                 ("route left", f"{row['left']:.0f} m"), ("rain weight", f"{row['rain']:.2f}"),
                 ("road friction μ", f"{row['road_mu']:.2f}"),
                 ("interventions in force", str(row["injections"]) if isinstance(row["injections"], str) else "none"),
                 ("state hash", row["hash"])]
        y = 0.98
        for key, val in lines:
            if val is None:
                a2.text(0, y, key, fontsize=9, fontweight="semibold", color=INK, transform=a2.transAxes, va="top")
                y -= 0.075
            else:
                a2.text(0, y, key, fontsize=8, color=INK2, transform=a2.transAxes, va="top")
                a2.text(1.05, y, val, fontsize=8, color=INK, transform=a2.transAxes, va="top", ha="right", family="DejaVu Sans Mono")
                y -= 0.062
        title(fig, "One recorded frame: image, reconstructed scene and the values stored with it",
              "Scripted courier session 071453, Jing'an, build 0ed450b. All three panels are read from the same archive at the same frame index.")
        fig.savefig(out)
        plt.close(fig)


def fig_policies(sample: Path, out: Path) -> None:
    """Five scripted styles on the same seed and scenario."""
    fig, ax = plt.subplots(figsize=(8.2, 5.6))
    sc = None
    summary = []
    for i, p in enumerate(POLICIES):
        with session(sample, f"s603-bot-{p}") as s:
            f = s.frames
            sc = s.run["scenario"]
            ax.plot(f["x"], -f["z"], color=SERIES[i], lw=2, solid_capstyle="round", label=p, zorder=3)
            ax.plot(f["x"].iloc[-1], -f["z"].iloc[-1], "o", ms=8, color=SERIES[i], mec=SURF, mew=1.5, zorder=4)
            summary.append(f"{p}: {'collected' if s.events_of('pickup') else 'not collected'}, {len(s.events_of('crash_start'))} crash starts")
    st, o = sc["start"], sc["orders"][0]
    ax.plot(st["x"], -st["z"], marker="s", ms=8, color=INK, zorder=5)
    ax.annotate("start", (st["x"], -st["z"]), xytext=(-30, -14), textcoords="offset points", fontsize=8, color=INK)
    for key, lab in (("shop", "P  shop"), ("to", "D  customer's door")):
        ax.plot(o[key]["x"], -o[key]["z"], marker="D", ms=8, color=INK, mfc=SURF, mew=1.5, zorder=5)
        ax.annotate(lab, (o[key]["x"], -o[key]["z"]), xytext=(8, 4), textcoords="offset points", fontsize=8, color=INK)
    ax.set_aspect("equal")
    ax.set_xlabel("world x (m, east)")
    ax.set_ylabel("world −z (m, north)")
    ax.legend(loc="lower left", ncol=5, fontsize=8, handlelength=1.4, bbox_to_anchor=(0, -0.22))
    title(fig, "Five scripted riding styles, one scenario (Midtown, seed 603)",
          "Rider position every frame for 240 s; dot = position at the end of the round. None of the five delivered; " +
          "cautious, steady and hurried collected the order.")
    fig.savefig(out)
    plt.close(fig)
    return summary


def fig_vehicles(sample: Path, out: Path) -> None:
    """Persistent vehicle tracks near the rider through the courier session."""
    with session(sample, "071453") as s:
        n = len(s)
        cnt, near = [], []
        for rec in s.iter_schema_frames():
            vs = vehicles_in(rec)
            cnt.append(len(vs))
            near.append(vs[0]["distance_m"] if vs else float("nan"))
        surge = next(j for j in s.injections if j["kind"] == "traffic_surge")
        crashes = [e["frame"] / 30 for e in s.events_of("crash_start")]
    t = [k / 30 for k in range(n)]
    fig, (a, b) = plt.subplots(2, 1, figsize=(8.2, 4.4), sharex=True, gridspec_kw={"hspace": 0.25})
    for ax in (a, b):
        ax.axvspan(surge["step"] / 30, surge["end_step"] / 30, color=SERIES[1], alpha=0.10, lw=0)
        for c in crashes:
            ax.axvline(c, color=INK2, lw=0.8, ls=(0, (2, 2)))
    a.plot(t, cnt, color=SERIES[0], lw=1.6)
    a.set_ylabel("vehicles within 60 m")
    a.text(surge["step"] / 30 + 0.8, 18, "traffic surge\n(intervention)", fontsize=8, color=INK2, va="bottom")
    b.plot(t, near, color=SERIES[0], lw=1.2)
    b.set_ylabel("nearest vehicle (m)")
    b.set_xlabel("simulated time (s)")
    b.text(64, 19, "dashed lines: crash starts", fontsize=8, color=INK2)
    title(fig, "Nearby road vehicles, tracked with persistent IDs",
          "Courier session 071453 (90 s). Counts cars, taxis, buses, trucks and two-wheelers only; "
          "pedestrians and crash bodies are excluded.")
    fig.savefig(out)
    plt.close(fig)


def fig_counterfactual(out: Path) -> None:
    """Rider separation in the December 17 runs (every frame), from data/counterfactual/seed7001-2026-12-17."""
    import csv as _csv
    sys.path.insert(0, str(ROOT / "analysis"))
    import counterfactual_compare as cc
    summ = cc.main()
    rows = list(_csv.DictReader(open(ROOT / "analysis/output/counterfactual_2026-12-17_per_frame.csv")))
    t = [float(r["t_s"]) for r in rows]
    ab = [float(r["dist_A_B_m"]) for r in rows]
    ac = [float(r["dist_A_C_m"]) for r in rows]
    e, h, rs = summ["B"]["first_event_difference_frame"], summ["B"]["first_hash_difference"], summ["B"]["first_rider_state_difference"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(9, 3.4), gridspec_kw={"width_ratios": [1.6, 1], "wspace": 0.25})
    for ax, xmax in ((a, 240), (b, 40)):
        ax.plot(t, ab, color=SERIES[0], lw=2, label="B: same policy, crash scene removed")
        ax.plot(t, ac, color=SERIES[1], lw=2, label="C: A's recorded inputs, crash scene removed")
        ax.axvline(e / 30, color=INK2, lw=0.8, ls=(0, (2, 2)))
        ax.axvline(rs / 30, color=INK2, lw=0.8)
        ax.set_xlim(0, xmax)
        ax.set_xlabel("simulated time (s)")
    a.set_ylabel("distance from run A's rider (m)")
    a.text(t[-1], ab[-1], f" {ab[-1]:.0f} m", color=INK, fontsize=8, va="center")
    a.text(t[-1], ac[-1], f" {ac[-1]:.0f} m", color=INK, fontsize=8, va="center")
    b.set_ylim(0, 40)
    b.text(e / 30 + 0.3, 37, f"crash scene\nappears in A\n({e / 30:.1f} s)", fontsize=7.5, color=INK2, va="top")
    b.text(rs / 30 + 0.3, 37, f"rider states\ndiverge\n({rs / 30:.1f} s)", fontsize=7.5, color=INK2, va="top")
    b.set_title("first 40 s", loc="left", fontsize=8.5, color=INK2)
    a.legend(loc="upper left", fontsize=8)
    title(fig, "Removing one intervention: two kinds of counterfactual (Midtown, seed 7001, build 40e45df)",
          f"Runs recorded December 17, 2026, every frame. A repeat of A matched it on all {summ['frames']:,} frames; "
          "all three runs reproduce the trajectories kept from December 7.")
    fig.savefig(out)
    plt.close(fig)


def fig_cohorts(out: Path) -> None:
    d = json.loads((ROOT / "analysis/data/midtown_cohort_aggregates.json").read_text())
    H, S = d["human_midtown"], d["scripted_midtown_sweep"]
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 2.6), gridspec_kw={"wspace": 0.45})
    for ax, key, lab, fmt in ((axes[0], "distance_per_sim_min_m", "distance per simulated minute (m)", "{:.0f}"),
                              (axes[1], "moving_forward_share", "share of time moving forward", "{:.0%}")):
        for y, (g, name, col) in enumerate(((S, f"Scripted, 40 runs\n(5 styles × 8 seeds)", SERIES[0]),
                                           (H, f"Human, 13 sessions\n(5 players)", SERIES[1]))):
            m = g[key]
            ax.plot([m["min"], m["max"]], [y, y], color=col, lw=1.2, alpha=0.6)
            ax.plot([m["q1"], m["q3"]], [y, y], color=col, lw=6, solid_capstyle="butt", alpha=0.85)
            ax.plot(m["median"], y, "o", ms=8, color=col, mec=SURF, mew=1.5)
            ax.annotate(fmt.format(m["median"]), (m["median"], y), xytext=(0, 9), textcoords="offset points",
                        ha="center", fontsize=8, color=INK)
        ax.set_yticks([0, 1])
        ax.set_yticklabels([f"Scripted, 40 runs\n(5 styles × 8 seeds)", "Human, 13 sessions\n(5 players)"] if ax is axes[0] else ["", ""])
        ax.set_ylim(-0.6, 1.6)
        ax.set_xlabel(lab)
        ax.grid(axis="y", visible=False)
    axes[1].xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    title(fig, f"Midtown: human and scripted riding (delivered: human {H['delivered']} of {H['n_sessions']}, scripted {S['delivered']} of {S['n_sessions']})",
          "Dot: median · thick bar: middle half · thin line: range. Descriptive only: different seeds, keyboard vs analog control,\n"
          "and repeated sessions per player. Computed from the full pilot dataset; human sessions are not in the public sample.")
    fig.savefig(out)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", required=True, help="folder with sessions/ (the public sample)")
    ap.add_argument("--out", default=str(ROOT / "assets"))
    args = ap.parse_args()
    sample, out = Path(args.sample), Path(args.out)
    out.mkdir(exist_ok=True)
    fig_frame(sample, out / "frame_1691.png")
    print("\n".join(fig_policies(sample, out / "seed603_policies.png")))
    fig_vehicles(sample, out / "vehicle_tracking.png")
    fig_counterfactual(out / "counterfactual_seed7001.png")
    fig_cohorts(out / "midtown_human_vs_scripted.png")


if __name__ == "__main__":
    main()
