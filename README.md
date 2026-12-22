# First Delivery

A controllable urban simulation environment and action-conditioned dataset for world models, physical AI and embodied agent evaluation.

A delivery rider on a scooter moves through traffic in game-rendered districts of Shanghai and New York. Every round is set by a seed, stepped on a fixed 30 Hz clock, and recorded as the controls applied, the simulator's state, nearby road users with persistent IDs, programmed interventions (a crash ahead, a red light, a downpour) and an event log, all indexed to the same frame.

**[Play the demo](https://first-delivery-indol.vercel.app)** (desktop browser) · **[Working paper (PDF)](docs/paper/first-delivery-working-paper-2026-12.pdf)** · **[Download the data sample (v0.1.0, 331 MB)](https://github.com/mikechencr-art/first-delivery/releases/tag/v0.1.0)**

![Recorded gameplay from session 071453: a scripted rider in Jing'an traffic, with the recorded controls and speed under each frame](assets/gameplay.gif)

*Eight seconds of a recorded round, shown at 10 frames per second. Each frame is the image saved at that frame index; the strip underneath is read from the same frame's input and state records.*

| Data sample v0.1.0 | |
|---|---|
| Sessions | 7, ridden by scripted policies |
| State frames | 45,785 at 30 Hz (25.4 simulated minutes) |
| Frame-indexed RGB images | 2,699 (1280 × 720) |
| Programmed interventions | 52, of 7 kinds |
| Districts | Jing'an, Shanghai and Midtown, New York |
| Per frame | controls, 62 state columns, road vehicles within 60 m and pedestrians within 30 m with persistent IDs, interventions in force, state hash |

This is a small, early sample from an independent, AI-assisted research project. It was drawn from an 86-session pilot (58 scripted, 28 human); the human sessions are not included (see [Limitations](#limitations)).

## Quickstart (under five minutes)

The repository includes one 3.9 MB session, so this runs without downloading the sample.

```sh
git clone https://github.com/mikechencr-art/first-delivery.git
cd first-delivery
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

python first_delivery.py examples/data/first-delivery-20261206-214822-s603-bot-steady.zip
pytest -q
```

The first command summarises the session and checks all 7,200 frames for agreement across its files. Then open [`examples/quickstart.ipynb`](examples/quickstart.ipynb): it loads the session, inspects actions and state, plots the trajectory, measures vehicle proximity and follows one intervention.

```python
from first_delivery import Session

with Session("examples/data/first-delivery-20261206-214822-s603-bot-steady.zip") as s:
    s.validate()                 # raises if any frame disagrees across files
    s.frames                     # pandas DataFrame: one row per frame, 65 columns
    s.inputs[100]                # the controls the simulation used at frame 100
    s.vehicles(100)              # road vehicles near the rider, nearest first
    s.events_of("crash_start")   # events at their frames
    s.injections                 # the programmed interventions
```

For the full sample, download the release, check it with `python verify_sample.py first-delivery-sample-v0.1.0`, and compare `SHA256SUMS`.

## What the data looks like

**One frame: image, scene and state.** The image, a bird's-eye reconstruction from the recorded entity positions, and the stored controls and state all come from the same frame index of one archive.

![Frame 1691 of session 071453: RGB image, bird's-eye view of 46 nearby vehicles with their recent tracks, and the recorded controls and state](assets/frame_1691.png)

**Five riding styles, one scenario.** The same seed fixes the start, the order, the weather, the obstacles and the interventions; only the scripted style changes.

![Trajectories of five scripted styles on Midtown seed 603](assets/seed603_policies.png)

**Nearby traffic with persistent IDs.** Vehicle counts rise during a programmed traffic surge. Only road vehicles are counted; pedestrians and the bodies of a crash are separate entity types.

![Vehicles within 60 m and distance to the nearest vehicle over the courier session](assets/vehicle_tracking.png)

**Removing one intervention.** A baseline run (A), a repeat (A′), the same policy with the first crash scene removed (B), and A's recorded inputs replayed with it removed (C). The repeat matched on all 7,200 frames; B and C kept identical rider state until the rider reached where the crash scene had been (20.4 s), then separated. All four runs are in `data/counterfactual/` with a comparison script ([details](docs/COUNTERFACTUAL.md)).

![Distance between the baseline rider and two counterfactuals over 240 s](assets/counterfactual_seed7001.png)

**Human and scripted riding (Midtown).** People rode further per minute and completed far more deliveries than the scripted policies. The groups differ in seeds, controls (keyboard versus analog stick) and number of people, so this is a description, not a controlled comparison.

![Median and range of distance per minute and share of time moving, for 13 human sessions and 40 scripted runs](assets/midtown_human_vs_scripted.png)

## What is in the repository

```
first_delivery.py        loader: Session, validation, vehicle filter, split keys
verify_sample.py         checks a downloaded sample: archives, every frame, manifest, totals
manifest.csv / .json     one row per session in v0.1.0, computed from the archives
examples/                quickstart notebook and one session archive
analysis/                metric, statistics, counterfactual and figure scripts; small derived inputs and outputs
data/counterfactual/     the seed-7001 counterfactual runs A, A′, B, C (December 17, 2026)
tools/                   manifest, release, GIF and notebook builders
tests/                   pytest suite (loader, validator, analysis)
docs/                    data format, methods, validation, counterfactual, licensing, contributions, paper
assets/                  figures and GIF, generated by analysis/make_figures.py and tools/make_gif.py
```

| Document | Contents |
|---|---|
| [docs/DATA.md](docs/DATA.md) | Archive layout, time, coordinates, action spaces, state columns, entities, interventions, events, replay, missing values |
| [docs/METHODS.md](docs/METHODS.md) | Metric definitions, hazard-approach rules, the model-pilot statistics |
| [docs/VALIDATION.md](docs/VALIDATION.md) | What was checked, the results, and which earlier claims were corrected |
| [docs/COUNTERFACTUAL.md](docs/COUNTERFACTUAL.md) | The seed-7001 intervention example: design, results, files, and how the December 17 runs relate to the original December 7 runs |
| [docs/LICENSING.md](docs/LICENSING.md) | Provenance and third-party terms; open questions |
| [docs/CONTRIBUTIONS.md](docs/CONTRIBUTIONS.md) | Who did what, and how AI was used |

## Research so far

The [working paper](docs/paper/first-delivery-working-paper-2026-12.pdf) reports three preliminary experiments: human and scripted riding compared, one intervention isolated, and a pilot in which two vision-language models (Claude Opus 5.5 and GPT‑6.2 Astra, ten real-time rounds each) rode from screenshots. Neither model completed a delivery. The pilot's statistics can be reproduced with `python analysis/model_pilot_stats.py`. The paper is a preliminary working paper and has not been peer reviewed.

## Limitations

- **Small and scripted.** Seven scripted sessions; one with images. The human sessions in the pilot are withheld until every player's permission for public release is confirmed.
- **Game-rendered.** Images are not photorealistic. Physics is simulated (single-track tyre model, gravity 9.81 m/s²) and has not been validated against real riding. Background traffic follows fixed paths and does not react to the rider.
- **Different action spaces.** Scripted riders use an analog stick; people use on/off keys; model-controlled rounds request timed key holds. Do not pool them without care.
- **Two builds.** The Jing'an session was recorded on an earlier build than the Midtown sessions.
- **Hashes are partial.** The state hash covers the rider, task, crash bodies and camera, not background traffic. Equal hashes do not mean an identical world.
- **No training results.** Nothing here shows that training on this data improves a model. That experiment is proposed in the paper, not done.

## Credits

First Delivery is a fork of **Shanghai Flight by Michel Guo**, used under a licence he granted. Map data © OpenStreetMap contributors (ODbL); building data from 3D-GloBFP and CMAB (CC BY 4.0); street-level features from Mapillary (CC BY-SA 4.0). See [NOTICE.md](NOTICE.md).

This project was built with substantial assistance from Anthropic's Claude, which wrote most of the data-recording code, the analysis and the documentation under the author's direction. See [docs/CONTRIBUTIONS.md](docs/CONTRIBUTIONS.md).

## Licence

The code in this repository is under the MIT licence ([LICENSE](LICENSE)). The data sample and the images are not covered by it. No licence is granted for the data yet: all rights are reserved, and terms will be published later. You may view and download it; for any other use, please ask. Details in [docs/LICENSING.md](docs/LICENSING.md).

Contact: Mike Chen, mike.chen@stern.nyu.edu
