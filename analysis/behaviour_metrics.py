"""Per-session riding metrics and hazard-approach measures, as defined in docs/METHODS.md.

    python analysis/behaviour_metrics.py sessions/*.zip --csv metrics.csv --hazards-csv hazards.csv

These are the definitions used in the working paper (December 2026). On the public sample they reproduce the values for
the public sessions; the paper's cohort medians need the full 86-session dataset, which is not public.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from first_delivery import HZ, Session  # noqa: E402

MOVING = 0.5          # m/s, forward speed above which a frame counts as moving forward
LEAN_MIN_SPEED = 2.0  # m/s, lean is summarised over frames faster than this
STICK_DEADZONE = 0.05 # |stick| below this is no input (steer is compared after rounding to 0.1)
NEAR_M, STOP_M, STOP_SPEED = 25.0, 15.0, 0.5
HAZARDS = ("crash_ahead", "car_pulls_out", "red_light", "oncoming_car")


def _f(v) -> float | None:
    return None if v is None or (isinstance(v, float) and math.isnan(v)) else float(v)


def order_statistic(values: list[float], q: float) -> float | None:
    """The sorted values' element at zero-based index floor(q * n) (capped at n - 1). This differs from the conventional
    nearest-rank quantile, index ceil(q * n) - 1, when q * n is a whole number; it is the definition the paper used."""
    v = sorted(values)
    return v[min(len(v) - 1, int(q * len(v)))] if v else None


def steer_value(inp: dict, human: bool) -> float:
    if human:
        h = set(inp["held"])
        return float(("KeyA" in h or "ArrowLeft" in h)) - float(("KeyD" in h or "ArrowRight" in h))
    return round(inp["stickX"], 1)


def braking(inp: dict) -> bool:
    h = set(inp["held"])
    return "KeyS" in h or "ArrowDown" in h or inp["stickY"] > STICK_DEADZONE


def session_metrics(s: Session) -> dict:
    f = s.frames
    n = len(f)
    minutes = n / HZ / 60
    human = s.kind == "human"
    x, z, speed, crash = f["x"].tolist(), f["z"].tolist(), f["speed"].tolist(), f["crash"].fillna(0).tolist()
    # Distance: horizontal displacement between consecutive frames, skipping any step that starts or ends in a crash
    # (the ragdoll moves the rider without riding). Reverse travel counts as distance.
    dist = sum(math.hypot(x[i + 1] - x[i], z[i + 1] - z[i]) for i in range(n - 1) if crash[i] == 0 and crash[i + 1] == 0)
    # Alternative estimators, for reconciliation: mean |speed| x time, and the integral of horizontal velocity.
    abs_speed = sum(abs(v) for v in speed if _f(v) is not None) / HZ
    vel = sum(math.hypot(a, b) for a, b in zip(f["vx"], f["vz"])) / HZ
    moving = [v for v in speed if _f(v) is not None and v > MOVING]
    lean = [abs(math.degrees(l)) for l, v, c in zip(f["lean"], speed, crash) if c == 0 and _f(v) is not None and v > LEAN_MIN_SPEED]
    steer = [steer_value(i, human) for i in s.inputs]
    ev = lambda t: len(s.events_of(t))
    return {
        "run_id": s.run["id"], "kind": s.kind, "policy": s.run["player"].get("plan", {}).get("kind", "human"),
        "district": s.run["scenario"]["district"]["id"], "frames": n, "sim_minutes": round(minutes, 3),
        "distance_m": round(dist, 1), "distance_per_sim_min": round(dist / minutes, 1),
        "abs_speed_integral_m": round(abs_speed, 1), "velocity_integral_m": round(vel, 1),
        "moving_forward_share": round(len(moving) / n, 3),
        "forward_speed_while_moving": round(st.mean(moving), 2) if moving else None,
        "steering_share": round(sum(v != 0 for v in steer) / n, 3),
        "steering_changes_per_min": round(sum(a != b for a, b in zip(steer, steer[1:])) / minutes, 1),
        "braking_share": round(sum(braking(i) for i in s.inputs) / n, 3),
        "lean_p90_deg": round(order_statistic(lean, 0.9), 1) if lean else None,
        "crash_starts_per_min": round(ev("crash_start") / minutes, 2), "wheel_locks_per_min": round(ev("wheel_lock") / minutes, 2),
        "collected": ev("pickup") > 0, "delivered": ev("delivered") > 0,
    }


def hazard_approaches(s: Session) -> list[dict]:
    """For each fixed-position hazard: did the rider come within 25 m, brake while within 25 m, drop below 0.5 m/s within
    15 m, or have a crash start / bump / red-light violation in the window?

    Reference points: a red light's signal position (params.x, params.z); for crash ahead, car pulls out and oncoming car,
    every object listed in the intervention's ``after.entities`` (distance = to the nearest of them). Window: from the
    intervention's frame for its logged ``params.duration_s`` (20 s when none is logged), capped at 25 s."""
    f = s.frames
    n = len(f)
    x, z, speed = f["x"].tolist(), f["z"].tolist(), f["speed"].fillna(0).tolist()
    out = []
    for j in s.injections:
        if j["kind"] not in HAZARDS or j["step"] >= n:
            continue
        pts = [(j["params"]["x"], j["params"]["z"])] if j["kind"] == "red_light" else \
              [(e["x"], e["z"]) for e in j["after"].get("entities", [])]
        if not pts:
            continue
        k0 = j["step"]
        k1 = min(n, k0 + int(min(j["params"].get("duration_s") or 20, 25) * HZ))
        d = [min(math.hypot(x[k] - px, z[k] - pz) for px, pz in pts) for k in range(k0, k1)]
        near = [k for k in range(k0, k1) if d[k - k0] < NEAR_M]
        hits = [e for e in s.events if e["type"] in ("crash_start", "bump", "ran_red_light") and k0 <= e["frame"] < k1]
        out.append({"run_id": s.run["id"], "kind": s.kind, "hazard": j["kind"], "t": j["t"], "min_distance_m": round(min(d), 1),
                    "came_within_25m": bool(near), "braked_within_25m": any(braking(s.inputs[k]) for k in near),
                    "stopped_within_15m": any(speed[k] < STOP_SPEED and d[k - k0] < STOP_M for k in near),
                    "collision_in_window": bool(hits)})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("archives", nargs="+")
    ap.add_argument("--csv")
    ap.add_argument("--hazards-csv")
    a = ap.parse_args()
    rows, haz = [], []
    for p in a.archives:
        with Session(p) as s:
            rows.append(session_metrics(s))
            haz += hazard_approaches(s)
    for path, data in ((a.csv, rows), (a.hazards_csv, haz)):
        if path and data:
            with open(path, "w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(data[0]))
                w.writeheader()
                w.writerows(data)
    print(json.dumps({"sessions": rows, "hazard_approaches": len(haz)}, indent=1))


if __name__ == "__main__":
    main()
