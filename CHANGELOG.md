# Changelog

## 0.2.0 (December 22, 2026)

First public-facing version of the repository.

### Data
- The pilot dataset is not public. The repository includes one example session and the counterfactual runs. The data sample planned as release v0.1.0 was withdrawn before any data file was attached.

### Loader (`first_delivery.py` 0.2.0)
- `Session` is a context manager with `close()`; clear errors for a missing file, a non-zip, a missing member or bad JSON (`SessionFormatError`).
- `Session.validate()` checks every frame (indices, timestamps, hash format, `frames.csv` against `schema/frames.jsonl` hashes, `run.json` hash summaries, counts, event order, intervention lists, image indices) and raises on any problem. It replaces the single example hash printed before.
- `VEHICLE_TYPES`, `vehicles_in()` and `Session.vehicles()` filter entities to road vehicles. The earlier README example counted crash bodies as traffic (2,533 frames within 10 m in session 071453; 2,463 with the fix).
- Command line returns a non-zero exit status on failure.

### New
- `verify_sample.py`: validates a folder of archives against its manifest and totals.
- `tests/`: 14 pytest tests, including corrupted-archive and manifest-drift cases. Passed in fresh virtual environments on Python 3.9 and 3.13.
- `analysis/`: riding metrics and hazard-approach rules (`behaviour_metrics.py`), exact model-pilot statistics (`model_pilot_stats.py`), counterfactual divergence export, figure generation.
- `examples/quickstart.ipynb` and one example session.
- Documentation split: `docs/DATA.md` (format and schema), `docs/METHODS.md`, `docs/VALIDATION.md`, `docs/COUNTERFACTUAL.md`, `docs/LICENSING.md`, `docs/CONTRIBUTIONS.md`.

### Counterfactual example
- The December 7 per-frame files of the seed-7001 counterfactual were never archived. On December 17 the four runs (A, A′, B, C) were recorded again on the same build with the same procedure and are published in full in `data/counterfactual/seed7001-2026-12-17/`, labelled with their date. Their 6-frame samples are identical to those kept from December 7.
- The exact page scripts used to remove the intervention and to replay A's inputs are in `tools/counterfactual/`.
- New `analysis/counterfactual_compare.py`: first-difference frames per column group, per-frame distances, a check against the December 7 samples, and per-frame comparison of nearby-vehicle records (shared vehicles had identical positions in every run).

### Working paper (revised December 22)
- Placeholder on participants removed; human recordings stated as not publicly released.
- Counterfactual conclusion corrected: rider state unchanged until contact; camera state (and so the hash) diverged 0.5 s earlier.
- Endpoint labelled 239.8 s (frame 7,194).
- Archived December 17 repeat and its scripts described and cited.
- New section: author contributions and AI assistance.
- 90th-percentile lean described as the zero-based order statistic at index ⌊0.9n⌋.

### Corrected documentation claims
- "Frame-indexed RGB for every frame" → 2,699 images for 2,700 frames.
- "A shop and a door 400 to 900 m apart along the roads" → a straight-line target range with a fallback; routes are longer.
- "Paced 10 to 15% faster than real time" → removed; not supported by the saved logs.
- "Checked against published figures" (physics) → removed; no record of such a check.
- Human videos "with the interface the player saw" → the videos show the game canvas only.
- Human replay "reproduced every frame's state exactly" → every state hash matched (hash-equivalent), which is not pixel identity.
- Gravity given as 9.81 m/s² from the recorded initial rules.
