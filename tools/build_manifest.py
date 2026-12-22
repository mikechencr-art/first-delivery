"""Build manifest.csv and manifest.json for a sample folder by recomputing every value from the archives.

    python tools/build_manifest.py path/to/sample [--version 0.1.0]

Nothing in the manifest is typed by hand: each row comes from verify_sample.recompute(), so the manifest cannot drift
from the data. Run verify_sample.py afterwards to confirm.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verify_sample import MANIFEST_FIELDS, recompute  # noqa: E402

COLUMNS = ("archive",) + MANIFEST_FIELDS


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("sample")
    ap.add_argument("--version", default="0.1.0")
    args = ap.parse_args()
    root = Path(args.sample)
    rows = []
    for p in sorted((root / "sessions").glob("*.zip")):
        values, fails, notes = recompute(p, decode_images=False)
        if fails:
            print(f"{p.name}: {fails}")
            return 1
        rows.append({"archive": f"sessions/{p.name}", **values})
    tot = {k: sum(r[k] for r in rows) for k in ("frames", "images", "interventions", "pickups", "delivered", "crashes", "bytes")}
    tot.update(sessions=len(rows), scripted=sum(r["kind"] == "scripted" for r in rows),
               human=sum(r["kind"] == "human" for r in rows), simulated_minutes=round(tot["frames"] / 30 / 60, 2))
    doc = {"dataset": "First Delivery data sample", "version": args.version, "recorded": "2026-12-06",
           "format": "firstinput.datarun v1 (Context Engine schema 0.1.0)", "totals": tot, "sessions": rows}
    (root / "manifest.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    with open(root / "manifest.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} sessions, totals {tot}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
