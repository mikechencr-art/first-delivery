"""Divergence between the December 7 counterfactual runs (Midtown, seed 7001, build 40e45df, scripted "steady" style).

    python analysis/counterfactual_divergence.py > analysis/output/counterfactual_seed7001_divergence.csv

Input: analysis/data/counterfactual_seed7001_sampled.json, the only record kept of these runs: for runs A (all
interventions), B (first crash-ahead removed, same policy) and C (first crash-ahead removed, A's recorded inputs replayed),
the rider's [x, z, speed, crash flag] at every 6th frame, positions rounded to 0.1 m. The full per-frame files were not
archived, and the repeat run A' was checked in the browser (all 7,200 state hashes equal) but not saved.

Output: one row per sample: frame, t, horizontal distance A-B and A-C, and each run's speed.
"""
import csv
import json
import math
import sys
from pathlib import Path

d = json.loads((Path(__file__).resolve().parent / "data/counterfactual_seed7001_sampled.json").read_text())
w = csv.writer(sys.stdout)
w.writerow(["frame", "t_s", "dist_A_B_m", "dist_A_C_m", "speed_A", "speed_B", "speed_C", "crash_A", "crash_B", "crash_C"])
for i, (a, b, c) in enumerate(zip(d["a"], d["b"], d["c"])):
    k = i * d["step"]
    w.writerow([k, round(k / 30, 3), round(math.hypot(a[0] - b[0], a[1] - b[1]), 2), round(math.hypot(a[0] - c[0], a[1] - c[1]), 2),
                a[2], b[2], c[2], a[3], b[3], c[3]])
