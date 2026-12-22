# First Delivery data sample

Seven recorded rounds from First Delivery, a browser game in which a delivery rider moves through traffic in game-rendered districts of Shanghai (Jing'an) and New York (Midtown). Each round records, at 30 Hz, the controls the simulation used, its state, nearby road users with persistent IDs, programmed interventions and an event log. All seven were ridden by scripted policies.

| | |
|---|---|
| Sessions | 7 scripted (5 riding styles on one Midtown seed, 1 Midtown delivery, 1 Jing'an session with images) |
| State frames | 45,785 at 30 Hz (25.4 simulated minutes) |
| RGB images | 2,699, frame-indexed, in session `071453` (its last frame has no image) |
| Interventions | 52 |

Check the download, then load a session:

```sh
pip install pandas pillow
python verify_sample.py .          # every archive, every frame, the manifest; prints "all checks passed"
python first_delivery.py sessions/first-delivery-20261206-214822-s603-bot-steady.zip
```

```python
from first_delivery import Session
with Session("sessions/first-delivery-20261206-071453-s346-bot-courier.zip") as s:
    s.frames            # pandas DataFrame, one row per frame
    s.inputs[1691]      # controls at frame 1691
    s.vehicles(1691)    # road vehicles near the rider, nearest first
    s.image(1691)       # PIL image (None where there is none)
```

Documentation, figures and analysis code: https://github.com/mikechencr-art/first-delivery (format and schema in `docs/DATA.md`, metric definitions in `docs/METHODS.md`). Credits and terms: `NOTICE.md`.

Contact: Mike Chen, mike.chen@stern.nyu.edu
