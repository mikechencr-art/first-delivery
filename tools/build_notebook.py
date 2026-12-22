"""Write and execute examples/quickstart.ipynb (python tools/build_notebook.py)."""
from pathlib import Path
import nbformat as nbf
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
    md("# First Delivery quickstart\n\nThis notebook uses the one session that ships with the repository "
       "(`examples/data/`, 3.9 MB): a scripted rider with the *steady* style on Midtown seed 603. "
       "It loads the session, checks it, looks at actions and state, plots the trajectory, measures how close road "
       "vehicles came, and follows one programmed intervention.\n\nRequirements: `pip install -e .[notebook]` "
       "(pandas, matplotlib)."),
    code("import sys, math\nsys.path.insert(0, '..')\nimport matplotlib.pyplot as plt\n"
         "from first_delivery import Session, vehicles_in\n\n"
         "s = Session('data/first-delivery-20261206-214822-s603-bot-steady.zip')\n"
         "report = s.validate()   # raises SessionFormatError if any frame disagrees across files\n"
         "{k: report[k] for k in ('frames', 'hash_mismatches', 'interventions', 'pickups', 'delivered', 'crash_starts')}"),
    md("## 1. Actions and state\n\n`inputs.jsonl` holds the control the simulation used at each frame. Scripted riders "
       "act through an analog stick: `stickX` steers (−1 left, +1 right) and `stickY` is throttle (negative) or brake "
       "(positive). Human sessions use held keys instead (`held`). `frames.csv` holds the state."),
    code("f = s.frames\nacts = [(i['stickX'], i['stickY']) for i in s.inputs]\n"
         "f[['frame', 't', 'x', 'z', 'speed', 'lean', 'phase', 'leg', 'rain', 'injections', 'hash']].iloc[[0, 300, 3000]]"),
    code("fig, ax = plt.subplots(2, 1, figsize=(9, 4), sharex=True)\n"
         "ax[0].plot(f['t'], f['speed']); ax[0].set_ylabel('speed (m/s)')\n"
         "ax[1].plot(f['t'], [a[0] for a in acts], lw=0.6, label='stickX (steer)')\n"
         "ax[1].plot(f['t'], [a[1] for a in acts], lw=0.6, label='stickY (throttle < 0 < brake)')\n"
         "ax[1].set_xlabel('simulated time (s)'); ax[1].legend(loc='upper right', fontsize=8); plt.show()"),
    md("## 2. Trajectory\n\nWorld axes: x east, z south (so north is −z). The order's shop (P) and door (D) come from "
       "`run.json` → `scenario.orders`."),
    code("o = s.run['scenario']['orders'][0]\nplt.figure(figsize=(5, 5))\n"
         "plt.plot(f['x'], -f['z'], lw=1.5)\n"
         "for key, lab in (('shop', 'P'), ('to', 'D')):\n"
         "    plt.plot(o[key]['x'], -o[key]['z'], 'kD'); plt.annotate(lab, (o[key]['x'], -o[key]['z']), xytext=(5, 5), textcoords='offset points')\n"
         "plt.gca().set_aspect('equal'); plt.xlabel('x (m)'); plt.ylabel('−z (m)'); plt.show()"),
    md("## 3. Vehicle proximity\n\nEach `schema/frames.jsonl` record lists the entities near the rider. Entry 0 is the "
       "rider. Filter to road vehicles (car, taxi, bus, truck, two-wheeler): the list also holds pedestrians and, during a "
       "crash, the scooter and the rider's body segments, which are not traffic."),
    code("nearest, count = [], []\nfor rec in s.iter_schema_frames():\n"
         "    vs = vehicles_in(rec)\n    count.append(len(vs))\n    nearest.append(vs[0]['distance_m'] if vs else math.nan)\n"
         "close = sum(d < 10 for d in nearest if not math.isnan(d))\n"
         "print(f'frames with a road vehicle within 10 m: {close} of {len(s)}')\n"
         "plt.figure(figsize=(9, 2.5)); plt.plot(f['t'], nearest, lw=0.8); plt.ylabel('nearest vehicle (m)'); plt.xlabel('simulated time (s)'); plt.show()"),
    md("## 4. One intervention\n\nInterventions are listed in `schema/injections.jsonl` with their frame, kind, before and "
       "after values. Fixed-position hazards carry where they are: a red light its signal (`params.x`, `params.z`), a crash "
       "scene or a car its objects (`after.entities`). Below: every intervention, then the hazard the rider came closest to."),
    code("import pandas as pd\npd.DataFrame([{k: j[k] for k in ('injection_id', 'kind', 'type', 't', 'end_step')} for j in s.injections])"),
    code("def points(j):\n"
         "    if j['kind'] == 'red_light': return [(j['params']['x'], j['params']['z'])]\n"
         "    return [(e['x'], e['z']) for e in j['after'].get('entities', []) if 'x' in e]\n"
         "def track(j):\n"
         "    k0 = j['step']; k1 = min(len(s), k0 + 25 * 30)\n"
         "    return k0, [min(math.hypot(f['x'][k] - px, f['z'][k] - pz) for px, pz in points(j)) for k in range(k0, k1)]\n"
         "hz = [j for j in s.injections if points(j)]\n"
         "j = min(hz, key=lambda j: min(track(j)[1]))\nk0, d = track(j)\n"
         "fig, ax = plt.subplots(figsize=(9, 2.5)); ax.plot([(k0 + i) / 30 for i in range(len(d))], d)\n"
         "ax.set_ylabel('distance to hazard (m)'); ax.set_xlabel('simulated time (s)'); ax.set_title(f\"{j['injection_id']}: {j['kind']} at {j['t']:.1f} s\", loc='left'); plt.show()\n"
         "print('closest approach: %.1f m' % min(d))\n"
         "print('events in the 25 s after it:', sorted({e['type'] for e in s.events if k0 <= e['frame'] < k0 + 750}))"),
    code("s.close()"),
]
nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
NotebookClient(nb, timeout=300, kernel_name="python3", resources={"metadata": {"path": str(ROOT / "examples")}}).execute()
nbf.write(nb, ROOT / "examples/quickstart.ipynb")
print("ok")
