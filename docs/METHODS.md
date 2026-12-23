# Methods: metric definitions and statistics

Definitions used in the working paper and in `analysis/`. Code: `analysis/behaviour_metrics.py` (riding metrics and hazard approaches) and `analysis/model_pilot_stats.py` (model-pilot statistics). The first runs on any session archive, including the example; the second on the included round summaries. The paper's cohort medians also need the full pilot dataset, which is not public.

## Unit of analysis

Every riding metric is computed **per session**, then summarised across sessions by the median and range. Rates use simulated time: minutes = frames ÷ 1,800.

Human sessions are not independent observations of different people: in the pilot, 28 sessions came from eight players, five of whom played five rounds. Cohort summaries are therefore descriptive. Where a comparison matters, report it per player as well as per session.

## Riding metrics

| Metric | Definition |
|---|---|
| Distance | Sum of horizontal displacement √(Δx² + Δz²) between consecutive frames, skipping any step that starts or ends during a crash (`crash` ≠ 0, when the ragdoll moves the rider). Reverse travel counts. Time off the scooter outside a crash, and frames after an early round end, do not exist in the record. |
| Distance per simulated minute | Distance ÷ simulated minutes |
| Alternative distance estimators | Sum of |`speed`| ÷ 30, and sum of √(`vx`² + `vz`²) ÷ 30, both reported in `analysis/output/seven_sessions_metrics.csv` for reconciliation. They differ from the position-based distance where crashes move the rider and where speed is signed |
| Moving forward | Frames with signed forward `speed` > 0.5 m/s. Reversing does not count |
| Forward speed while moving | Mean `speed` over moving-forward frames |
| Steering | Humans: A, D, ← or → held (value +1, −1 or 0). Scripted: `stickX` rounded to one decimal; non-zero counts as steering (a dead zone of 0.05) |
| Steering changes | Frames where that steering value differs from the previous frame's, per simulated minute |
| Braking | S or ↓ held, or `stickY` > 0.05 |
| Lean, 90th percentile | |`lean`| in degrees over frames not in a crash with `speed` > 2 m/s; the zero-based order statistic at index ⌊0.9 n⌋ of the sorted values |
| Crash starts, wheel locks | Counts of `crash_start` and `wheel_lock` events, per simulated minute |
| Collected, delivered | At least one `pickup` / `delivered` event |

Cohorts in the paper: the primary comparison is Midtown humans (13 sessions, 5 players) against the Midtown scripted sweep (40 runs: 5 styles × 8 seeds, all 240 s, build `7a0f04a`). The Jing'an scripted tests (18 runs, 24–90 s rounds, 7 builds, 2 test policies) are reported separately and never pooled with the sweep.

## Hazard approaches

For each intervention of kind crash ahead, car pulls out, red light or oncoming car:

| | Definition |
|---|---|
| Reference points | Red light: the signal (`params.x`, `params.z`). Crash ahead, car pulls out, oncoming car: every object in `after.entities`; distance is to the nearest one |
| Window | From the intervention's frame for its logged `params.duration_s`, or 20 s when none is logged, capped at 25 s |
| Came within 25 m | Rider's horizontal distance to the reference < 25 m at any frame in the window |
| Braked | Any braking input (above) at a frame within 25 m |
| Stopped | `speed` < 0.5 m/s at a frame within 15 m |
| Collision | A `crash_start`, `bump` or `ran_red_light` event in the window (not necessarily with the hazard itself) |

Counts depend on these choices: a reconstruction that uses only the first object and the logged end of the intervention gives different denominators. The scripted policies brake for hazards on their route by design. These counts are not evidence of hazard perception.

## Model pilot statistics

Input: `analysis/data/model_pilot_rounds.jsonl`, the 20 round summaries the harness saved (ten seeds × two models). Trajectories were not saved. The `model` field is the identifier the harness requested; the model name returned by each API was not logged. The game's own run IDs inside these summaries end in `-human` because the harness played through the keyboard path; they are model rounds.

- **Best route progress**: for each leg, the largest proportional reduction in remaining route distance during the round, 0.5 per leg. A score of 0.5 is possible without a pickup (Claude seed 9004, GPT seed 9001).
- **Unit**: the seed. Both models played seeds 9001–9010, alternating Midtown and Jing'an, so the 20 scores are 10 pairs.
- **Paired difference**: exact Wilcoxon signed-rank test; one zero difference dropped; tied |differences| given average ranks; all 2⁹ = 512 sign assignments enumerated; two-sided p = 388/512 = 0.758.
- **Association across seeds**: Spearman ρ = 0.841 with average ranks; exact two-sided permutation p over all 10! orderings = 0.0036. The large-sample approximation gives p ≈ 0.002. This says the two models' rankings of seeds agreed; it does not say whether seeds or models matter more.
- **District**: average each seed's two scores; enumerate all 252 assignments of five seeds to Midtown; difference in means 0.354 − 0.170 = 0.184, p = 40/252 = 0.159; rank-sum contrast p = 78/252 = 0.310. Treating the 20 scores as independent (p ≈ 0.03) overstates the evidence. Seeds were not randomised to districts, so this is descriptive.
- **Sensitivity**: Claude's saved notes on seed 9009 describe the pause menu. Without that seed pair, mean progress is 0.273 (Claude) and 0.277 (GPT). GPT received nine HTTP 503 (overloaded) replies across seven rounds; the harness waited 5 s after each.
- **Latency**: per round, the harness logged p50 and p90 of reply time (network and service time included: response latency, not inference latency). The paper reports the median of the round p50s and the median of the round p90s.

All of these are exploratory. No test was pre-registered, the sample is ten seeds, and one configuration per model was tried.
