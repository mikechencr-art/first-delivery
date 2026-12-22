# Validation of the data sample (v0.1.0, checked December 17, 2026)

Every check below is run by `verify_sample.py` (and, per session, `Session.validate()` in `first_delivery.py`). Reproduce with:

```sh
python verify_sample.py path/to/first-delivery-sample-v0.1.0 --decode-images --json report.json
```

## Result

All checks passed on all seven archives. The full machine-readable report is `analysis/output/validation_v0.1.0.json`.

| Session | Frames | Images | Interventions | Pickups | Deliveries | Crash starts | End |
|---|---:|---:|---:|---:|---:|---:|---|
| 071453 courier, Jing'an 346 | 2,700 | 2,699 | 4 | 1 | 1 | 4 | time (90 s) |
| 214803 cautious, Midtown 603 | 7,200 | 0 | 8 | 1 | 0 | 27 | time |
| 214822 steady, Midtown 603 | 7,200 | 0 | 8 | 1 | 0 | 29 | time |
| 214842 hurried, Midtown 603 | 7,200 | 0 | 8 | 1 | 0 | 31 | time |
| 214902 reckless, Midtown 603 | 7,200 | 0 | 8 | 0 | 0 | 31 | time |
| 214921 wanderer, Midtown 603 | 7,200 | 0 | 8 | 0 | 0 | 26 | time |
| 215228 reckless, Midtown 605 | 7,085 | 0 | 8 | 1 | 1 | 9 | shift_over |
| **Total** | **45,785** | **2,699** | **52** | **5** | **2** | **157** | 25.4 simulated min |

## What is checked

| Check | Scope |
|---|---|
| Zip integrity | CRC of every member; one top-level folder equal to the run ID and the file name; no `__MACOSX/`, `.DS_Store` or `._` resource forks |
| Required files | `run.json`, `inputs.jsonl`, `frames.csv`, `events.jsonl`, `schema/rollout.json`, `schema/frames.jsonl`, `schema/injections.jsonl` present and parseable |
| Record counts | `frames.csv` rows = `inputs.jsonl` records = `schema/frames.jsonl` records = `rollout.frame_count` = `run.clock.frames`; every CSV row has 65 fields |
| Frame index and time | frame k is index k in all three per-frame files; `t` = k / 30 within 10⁻⁵ s in all three |
| State hash | every `frames.csv` hash is 16 hex digits and equals `schema/frames.jsonl` `state_hash` for the same frame (all 45,785 frames); `run.json` `hashes.every_30` and `hashes.final` agree |
| Events | in frame order; none after the round's end; pickups, deliveries and crash starts counted from the event log and compared with `run.json` `end` |
| Interventions | the IDs in `schema/injections.jsonl` equal `rollout.json` `injections`, in order |
| Images | indices compared with the frame range; every JPEG verified (`--decode-images`). All 2,699 also fully decoded separately at 1280 × 720 |
| Manifest | every field (kind, policy, district, seed, build, frames, simulated seconds, images, interventions, pickups, deliveries, crash starts, end reason, bytes, SHA-256) recomputed and compared; totals compared; archives on disk but not in the manifest, or listed but missing, fail |

What the checks cannot show: the state hash is over full-precision state, so it cannot be recomputed from the rounded CSV, and it does not cover background traffic. A replay on the recording build is the only full check of hash consistency against the simulator; that has been done for scripted runs but is not part of this script.

## Documented gaps

- Session `071453` has 2,699 images for 2,700 frames. Frame 2699, the last, has none.
- Pedestrians are recorded only from build `a41ad96`, so `071453` (build `0ed450b`) has none.

## Values checked against earlier documentation

| Claim | Status |
|---|---|
| 9 sessions, 53,015 frames, 2,699 images, 65 interventions, 29.5 simulated minutes (draft sample with two human sessions) | Confirmed exactly (29.45 min). The two human sessions also pass every check above; they are withheld from v0.1.0 until permission is confirmed |
| Courier: 392 vehicle IDs, up to 55 vehicles in one frame | Confirmed, counting road vehicles only |
| Frames with an entity within 10 m (draft README example) | 2,533 with the draft filter (anything but pedestrians, which also counts crash bodies); **2,463** counting road vehicles only. The example now filters by type |
| "Frame-indexed RGB for every frame" | Incorrect: 2,699 of 2,700. Corrected |
| Human screen videos "with the interface the player saw" | Incorrect: the videos show the game canvas without the interface overlay. Corrected (videos withheld from v0.1.0) |
| "400 to 900 m apart along the roads" | Incorrect: 400–900 m is the straight-line target range, with a fallback; seed 603's door is 356 m from the shop. Corrected |
| Builds paced "10 to 15% faster than real time" | Not supported by the saved logs. Removed |
| Physics "checked against published figures" | No record of such a check. Removed |
| Replay of human session 224633 "reproduced every frame's state exactly" | Narrowed: every state hash matched (hash-equivalent replay); pixels and traffic were not compared |

## Clean-environment test

On December 17 the repository was installed into new virtual environments with `pip install -e ".[dev]"` on Python 3.13 and Python 3.9. On both, the test suite passed, the loader's command line validated the example session, and `first-delivery-verify` passed on the assembled v0.1.0 sample. The quickstart notebook was executed end to end with nbclient.
