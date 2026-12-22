# The seed-7001 counterfactual example

One planned intervention is removed from a scenario, and the run is compared with the unchanged one. Two versions of this experiment exist, and they are kept apart:

| | December 7, 2026 (original) | December 17, 2026 (repeat, published here) |
|---|---|---|
| What survives | rider [x, z, speed, crash] every 6th frame, 0.1 m precision (`analysis/data/counterfactual_seed7001_sampled.json`) | the full `run.json`, `inputs.jsonl`, `frames.csv` and `events.jsonl` of all four runs (`data/counterfactual/seed7001-2026-12-17/`) |
| Per-frame files | not archived; browser storage since cleared | included |
| Entity tracks | not kept | compared in the browser; per-frame comparison included, raw tracks not (≈ 160 MB) |

The December 17 runs are new recordings, made with the same build, seed, policy and procedure. They are not reconstructions of the December 7 files. Their 6-frame samples are identical to the December 7 samples for A, B and C (`analysis/counterfactual_compare.py` checks this), so the original curves are reproduced exactly at the resolution that was kept.

## Design

Build `40e45df`, Midtown, seed 7001, 240 s (7,200 frames), scripted "steady" style, deployed game in the desktop app's built-in browser, state stepped as fast as possible (`datarunDrive=fast`):

| Run | Scenario | Actions | Run ID |
|---|---|---|---|
| A | all eight planned interventions | the policy | `20261217-052501-s7001-bot-steady` |
| A′ | as A | the policy (a repeat) | `20261217-052609-s7001-bot-steady` |
| B | `inj-1` removed: the crash ahead at 8.0 s (two cars and a barrier 56 m along the route) | the policy, reacting freely (**same-policy**) | `20261217-052646-s7001-bot-steady` |
| C | `inj-1` removed | A's `inputs.jsonl` replayed frame by frame (**same-input**) | `20261217-052501-s7001-bot-steady-replay` |

The intervention was removed by deleting it from the page's scenario object (`window.__datarun.scenario.challenges`) when the page published it, before the first frame. The game has no built-in switch for this. B's and C's `run.json` record the edited scenario (seven interventions). During the runs, the page's uploads and downloads were blocked so that nothing left the browser.

## Results (`analysis/counterfactual_compare.py`)

| Comparison with A | A′ | B | C |
|---|---|---|---|
| `inputs.jsonl` | identical | first differs at frame 616 | identical (by design) |
| Event log (ignoring `round_start`, which records the run mode) | identical | first differs at frame 240 (8.0 s): the crash scene appears in A only | same |
| `injections` column of `frames.csv` | identical | first differs at frame 240 | same |
| Camera columns and state hash | identical on all 7,200 frames | first differ at frame 597 (19.9 s), as the camera frames the crashed cars in A | same |
| Rider state (position, velocity, speed, lean…) | identical | first differs at frame 612 (20.4 s), when A's rider reaches the crash scene | same |
| Recorded nearby-vehicle records | identical on all frames | identical through frame 611 | identical through frame 611 |
| Vehicles present in both runs at the same frame, after 612 | – | identical positions (maximum difference 0.0 m) | identical positions |
| Rider separation at the last frame (7,199) | 0 m | 519.3 m | 113.6 m |

So the hashed state was unchanged until the rider reached the place where the intervention had been, and background traffic followed the same paths in every run: where both runs recorded the same vehicle, it was in the same place. Different vehicles are listed after frame 612 only because the riders are in different places and only vehicles within 60 m are recorded.

The working paper quotes the December 7 separations at frame 7,194 (520.7 m and 112.0 m); the same frame in the December 17 data gives the same values, since the samples are identical.

## Files

```
data/counterfactual/seed7001-2026-12-17/
  A/, A_prime/, B/, C/          run.json, inputs.jsonl, frames.csv, events.jsonl (gzip)
  entity_compare_A_vs_*.csv.gz  per frame: vehicles in A, in the other run, shared IDs, largest position difference
                                between shared IDs, whether the whole entity record is identical
  browser_digests.json          SHA-256 of every file (including the entity tracks) computed in the browser
analysis/counterfactual_compare.py   recomputes every number above from these files
analysis/output/counterfactual_2026-12-17_per_frame.csv  per-frame distances and hash equality
```

`A_prime/frames.csv.gz`, `inputs.jsonl.gz` and `events.jsonl.gz` are copies of A's: the browser computed identical SHA-256 digests for A′'s and A's files (`browser_digests.json`), so they were transferred once. A′'s `run.json` differs from A's only in its run ID and was transferred separately.

## Same-policy versus same-input

- **Same-input (C)** asks what the same actions would have done in a changed world. It suits action-conditioned world models, which predict the next state from a state and an action. Replayed inputs stop fitting the world once it differs: steered by inputs recorded for a world with the crash scene in it, C's rider is hit by a car at 22.8 s, two seconds after the runs diverge.
- **Same-policy (B)** asks what this agent would have done in the changed world. It suits policy evaluation and planning.

In this example the same-policy pair ended further apart. That need not hold for other seeds or interventions; one example is not a result about counterfactuals in general.

## Reproducing it

The build and seed alone are not enough: removing the intervention requires editing the scenario in the page. The exact page scripts used on December 17 are in [`tools/counterfactual/`](../tools/counterfactual/README.md), with the URLs for each run. Check that `run.json` → `build.commit` is `40e45df88fdc`, record A, A′, B and C, export them with `store_run.js`, and compare with `analysis/counterfactual_compare.py`.
