# Counterfactual scripts (seed 7001, recorded December 17, 2026)

These are the page scripts used to record runs A, A′, B and C in `data/counterfactual/seed7001-2026-12-17/`. They were run in the deployed game (build `40e45df`) in a desktop browser, pasted into the page right after it loaded and before the game published `window.__datarun`. The code is the code that ran, reformatted for reading.

| File | Used for | What it does |
|---|---|---|
| `guard.js` | all four runs | Blocks every non-GET request and every download link, so recordings stay in the page and nothing is uploaded or saved to disk |
| `remove_inj1.js` | B | `guard.js`, plus a setter on `window.__datarun` that deletes intervention `inj-1` from `scenario.challenges` when the game publishes the run, before frame 0 |
| `store_run.js` | after each run | Saves the finished run's files and entity tracks to IndexedDB (`cfrep` / `runs`), keyed by run ID |
| `replay_with_removal.js` | C | `guard.js`; serves A's `inputs.jsonl`, `frames.csv` and `run.json` from IndexedDB when the game fetches `/__datarun/runs/<A's id>/…` for replay; removes `inj-1` as above |

URLs (append `&dio=0&mp=0&live=0&brands=0`):

```
A, A′  https://first-delivery-indol.vercel.app/?datarun=7001&datarunBot=steady&datarunDrive=fast&datarunAb=400,900&datarunRound=240
B      same as A, with remove_inj1.js
C      https://first-delivery-indol.vercel.app/?datarun=7001&datarunReplay=<A's run id>&datarunDrive=fast&datarunAb=400,900&datarunRound=240
```

Check `run.json` → `build.commit` is `40e45df88fdc`: a later deployment may give different results. Compare the runs with `analysis/counterfactual_compare.py`.
