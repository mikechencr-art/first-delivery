# First Delivery data: format and schema

This document describes the session archives in the data sample (format `firstinput.datarun` v1, Context Engine schema 0.1.0). The repository README has the overview; [METHODS.md](METHODS.md) defines the derived metrics; [VALIDATION.md](VALIDATION.md) reports the checks run on the release.

## 1. The public sample (v0.1.0)

| | |
|---|---|
| Sessions | 7, all scripted riders |
| State frames | 45,785 at 30 Hz (25.4 simulated minutes) |
| Frame-indexed RGB images | 2,699, all in session `071453` (2,700 frames; the last frame has no image) |
| Programmed interventions | 52 |
| Districts | Jing'an, Shanghai (1 session) and Midtown, New York (6 sessions) |
| Builds | `0ed450b` (session `071453`), `7a0f04a` (the other six) |
| Recorded | December 6, 2026 |

| Archive (`sessions/first-delivery-…`) | Policy | District, seed | Length | Why it is included |
|---|---|---|---|---|
| `20261206-071453-s346-bot-courier` | courier (test policy) | Jing'an, 346 | 90 s | Frame-indexed RGB images; heavy traffic during a programmed surge (392 vehicle IDs, up to 55 vehicles within 60 m in one frame); one delivery |
| `20261206-214803-s603-bot-cautious` | cautious | Midtown, 603 | 240 s | Five driving styles on one seed and scenario |
| `20261206-214822-s603-bot-steady` | steady | Midtown, 603 | 240 s | ″ (also shipped in the repository as the runnable example) |
| `20261206-214842-s603-bot-hurried` | hurried | Midtown, 603 | 240 s | ″ |
| `20261206-214902-s603-bot-reckless` | reckless | Midtown, 603 | 240 s | ″ |
| `20261206-214921-s603-bot-wanderer` | wanderer | Midtown, 603 | 240 s | ″ |
| `20261206-215228-s605-bot-reckless` | reckless | Midtown, 605 | 236 s | The only delivery among the 40 scripted runs of the Midtown sweep |

The sample was drawn from a pilot collection of 86 sessions (58 scripted, 28 human from eight players). Human sessions are not in this release: see [LICENSING.md](LICENSING.md).

`manifest.csv` and `manifest.json` give, per archive: run ID, kind, policy, district, seed, build, frames, simulated seconds, images, interventions, pickups, deliveries, crash starts, end reason, byte size and SHA-256. Every value is recomputed from the archives by `tools/build_manifest.py`, and `verify_sample.py` checks them.

## 2. Archive layout

Each archive unpacks to one folder named after the run:

```
<run id>/
  run.json                 build, seed, full scenario, player (policy and its decisions), clock, end, hashes, conventions
  inputs.jsonl             one line per frame: the input record the simulation used
  frames.csv               one row per frame: 65 columns (frame, t, 62 state columns, hash)
  events.jsonl             one line per event, at its frame
  schema/rollout.json      rollout header: policy, task, action space, initial rules, list of interventions
  schema/frames.jsonl      one record per frame: action, entities, globals, rules, events, tag, state_hash
  schema/injections.jsonl  one record per programmed intervention
  frames/000000.jpg …      071453 only: 1280 × 720 JPEG per state frame, interface removed
```

## 3. Time

- One clock for every file: **frame k is at t = k / 30 s** of the round. `t` is rounded to 6 decimals; use `frame` as the key.
- Rounds begin after 20 unrecorded warm-up frames (`round_start.warm_frames`), so frame 0 has a settled camera.
- A round ends at its length (`end.reason = "time"`) or about 4 s after a delivery (`"shift_over"`).
- **Simulated time is not wall-clock time.** The Midtown scripted runs were stepped as fast as the browser allowed (`round_start.mode = "fast"`); the courier session was stepped while rendering each image (`"film"`). Builds before `40e45df` (all sessions here) paced live play from the display's refresh loop; the saved logs do not show how far each human session's simulated time drifted from real time, so no general pacing factor is claimed.

## 4. Coordinates and units

| | Convention |
|---|---|
| Units | metres, seconds, radians (columns ending in `deg` excepted); in-game pay in yuan |
| Axes | x east, y up, z south (right-handed, three.js) |
| Origin | Shanghai: on the Huangpu at lon 121.5, lat 31.24. New York: offset so Midtown lies near world (50,000, 50,000) |
| Heading | rider heading *h* (radians): forward is (−sin *h*, −cos *h*) in (x, z). `scenario.start.heading` is in degrees |
| Quaternions | `[w, x, y, z]`; the camera looks down its own −z with +y up |
| Camera | one third-person chase camera, never cut; vertical field of view 70°; near plane 0.08 m |
| Images | 1280 × 720 JPEG, interface removed, in-world delivery pins drawn |

## 5. Actions (`inputs.jsonl`)

| Field | Meaning |
|---|---|
| `stickX`, `stickY` | analog stick, −1 to 1. **Scripted riders act only here**: `stickX` steers (− left, + right); `stickY` < 0 is throttle, > 0 is brake |
| `held` | key codes held this frame (`KeyW`, `ArrowLeft`, …). Human players act here (W/A/S/D or arrow keys, on or off) |
| `pressed` | keys first pressed this frame |
| `pitch`, `roll`, `yaw`, `manual` | the keyboard mapped onto the ride's axes |
| `throttleAxis`, `throttleUp`, `throttleDown`, `boost` | further throttle inputs |
| `mouseDX`, `mouseDY`, `lookX`, `lookY`, `wheel` | mouse and look input, as received |

Three action spaces exist across First Delivery recordings and should not be mixed without care:

- **Scripted policies** (this sample): continuous stick values from a rule-based controller. Their parameters are in `run.json` → `player.plan` and their logged decisions (for example "stuck: backing out 1.2 s") in `player.decisions` and `bot` events.
- **Human players** (not in this release): binary key states from a keyboard.
- **Model-controlled rounds** (the December 7 pilot; not in this release): a model asks for keys to be held for a requested duration; the harness re-asserts held keys every 150 ms, and a newer reply can cut a hold short, so the requested duration is not the realised one.

`schema/frames.jsonl` repeats the action as `action.discrete` (keys held) and `action.continuous` (stick, throttle, mouse).

## 6. State (`frames.csv`)

| Group | Columns |
|---|---|
| Clock | `frame`, `t` |
| Rider | `riding`, `x`, `y`, `z`, `vx`, `vy`, `vz`, `heading`, `speed` (signed forward speed), `lean`, `steer`, `on_ground` |
| Task | `phase` (offer, go, done, over), `leg` (pickup, deliver), `order`, `order_t`, `promise`, `bumps`, `earned`, `along` and `left` (metres along and left on the route), `door_x`, `door_z`, `door_dist` |
| Weather and sky | `haze`, `rain`, `cloudsea`, `cover`, `wet` (0–1 weights), `hour` |
| Camera | `cam_x`, `cam_y`, `cam_z`, `cam_qw`, `cam_qx`, `cam_qy`, `cam_qz`, `cam_fov`, `cam_near` |
| Contact and physics | `down`, `impact_into`, `impact_dv`, `slip_x`, `slip_z`, `yaw_rate`, `lie`, `road_mu`, `tyre_f`, `tyre_r` (share of grip in use), `lock_f`, `lock_r` |
| Crash | `crash` (0 none, 1 bodies moving, 2 getting back on), `pelvis_x`, `pelvis_y`, `pelvis_z`, `head_y` (empty outside a crash) |
| World | `cones_moved`, `wind_x`, `wind_z`, `gust`, `traffic` (traffic clock), `injections` (IDs in force, `|`-separated) |
| Check | `hash` |

Values are rounded to 6 decimals. The simulator uses a single-track tyre model with gravity 9.81 m/s² (`schema/rollout.json` → `initial_rules.gravity_m_s2`), road friction 1.0 dry, 0.7 wet and 0.6 in standing water, rigid-body impacts and a ragdoll rider in crashes. These are simulator parameters. They have not been validated against measurements of real riding.

## 7. Full state, recorded state, events and the state hash

These are four different things:

| | What it is | Where |
|---|---|---|
| Full simulator state | Everything the game holds: rider, physics, task, camera, every background vehicle and pedestrian, weather, rendering state | in the running game only |
| Recorded state | The 62 state columns above, rounded to 6 decimals; plus, per frame, the vehicles within 60 m and pedestrians within 30 m with persistent IDs | `frames.csv`, `schema/frames.jsonl` |
| Event history | Discrete things that happened at a frame: interventions starting and ending, crashes, bumps, pickups, weather changes, policy decisions | `events.jsonl` |
| State hash | FNV-1a 64-bit hash over the rider, walker, craft, task, impact state, cones, crash bodies and camera at **full precision** | `hash` column; `schema/frames.jsonl` `state_hash`; `run.json` `hashes` |

The hash does **not** cover background traffic, pedestrians or weather weights. Two runs with equal hashes at a frame agree on the hashed fields; they may still differ in traffic. The hash cannot be recomputed from `frames.csv`, which is rounded.

## 8. Entities, interventions and events

**Entities** (`schema/frames.jsonl` → `entities`). Entry 0 is the rider (`rider_on_scooter`): position, velocity, orientation, lean, steer, speed, contacts and tyre use. Then:

- road vehicles within 60 m: types `car`, `taxi`, `bus`, `truck`, `two-wheeler`, each with a persistent `id` (`vehicle-<n>`), position, velocity, orientation and `size` [length, height, width]. Cars placed by an intervention appear here too;
- pedestrians within 30 m (`pedestrian`), in builds from `a41ad96` on (all sessions here except `071453`);
- during a crash, the rigid bodies: `scooter` and `rider_segment` (several per crash).

Filter by type before measuring traffic: `first_delivery.VEHICLE_TYPES` and `Session.vehicles(k)` do this. IDs are stable within a session, not across sessions. Background traffic follows precomputed paths and does not react to the rider.

**Interventions** (`schema/injections.jsonl`, and as events). Fields: `injection_id`, `step`, `t`, `type` (rule, sprite, action), `kind`, `target`, `before`, `after`, `params`, `end_step` (null if it lasts). Seven kinds: wind gust, downpour, traffic surge, crash ahead, car pulls out, red light, oncoming car. A seed schedules about eight per 240 s round; where a sprite is placed depends on the rider's position when it fires. Frames within 30 frames after an intervention are tagged `injection`, the rest `quiet`.

**Events** (`events.jsonl`): `round_start`, `order`, `phase`, `pickup`, `delivered`, `round_end`; `weather`; `rule`, `sprite`, `action`, `injection_end`; `impact`, `bump`, `crash_start`, `grip_lost`, `crash_rest`, `crash_end`, `fall`, `get_up`, `cone_hit`, `wheel_lock`, `wheel_free`, `ran_red_light`; `reroute`; `bot`; `pause`, `resume`, `recording_on`. Not every type occurs in every session.

**Task.** One order per round in the Midtown sessions: a shop (P) and a customer's door (D). The scenario places the shop 25 to 90 m from the start and the door 400 to 900 m from the shop, both **in a straight line**, falling back to any kerb point when none is in range. `scenario.orders[].dist` is that straight-line shop-to-door distance, rounded (356 m for seed 603: below 400 m, so it came from the fallback). The route along the roads is longer; `frames.csv` → `left` at the first frame of each leg gives its routed length. Collection and hand-over happen when the rider stops within 3 m of the pin below 1 m/s for 0.6 s. The Jing'an courier session uses the earlier test settings (90 s, orders closer together). Shop names, items, customer addresses and doorstep notes are generated from the seed: a real street name (from map data) with a random house number and a stock note. They are not real orders or real people's addresses.

## 9. Replay

The game can replay a session from `inputs.jsonl` on the build that recorded it, check every frame's state hash, and render clean RGB, RGB with the interface and 16-bit depth for each frame. Hash-equivalent replay has been checked for scripted runs on their own build. It is distinct from pixel-identical replay (not checked) and from newly rendered frame-aligned images (a re-rendering, not the original pixels). No re-rendered images are included here.

## 10. Missing and null values

- Crash columns in `frames.csv` are empty outside a crash; `injections` is empty when none is in force; `door_*` is empty without an order.
- `071453` has 2,699 images for 2,700 frames: frame 2699 has no image, and `Session.image(2699)` returns `None`.
- `delta`, `twin_of` and the `disruption` tag in the schema records are always null: these archives contain no paired counterfactual runs.

## 11. Splits

Split by session, never by frame. The five seed-603 sessions share a scenario and belong on the same side of any split. `first_delivery.split_key(row)` returns a group key (seed and district for scripted runs, player for human sessions).
