"""Verify a folder of First Delivery session archives: every archive, every frame, and the manifest against the data.

    python verify_sample.py path/to/sample            # the folder holding manifest.json and sessions/
    python verify_sample.py path/to/sample --json report.json --decode-images

Checks, per archive:
  - zip integrity (CRC of every member), one top-level folder named after the run, no __MACOSX/.DS_Store/resource forks
  - the seven required files are present and parse
  - frames.csv, inputs.jsonl and schema/frames.jsonl have one record per frame, frame indices 0..N-1 in order,
    and t = frame / 30 (to 1e-5 s)
  - every frames.csv state hash is 16 hex digits and equals schema/frames.jsonl state_hash for the same frame;
    run.json hashes.every_30 and hashes.final agree with frames.csv
  - events are in frame order and within the round; intervention lists agree between files
  - image indices: which frames have an image, which do not, and (with --decode-images) that each JPEG decodes
  - the manifest row: kind, policy, district, seed, build, frames, simulated seconds, images, interventions,
    pickups, deliveries, crash starts, end reason, byte size and SHA-256 all recomputed from the archive
Then the totals across the sample.

Exit status: 0 when everything agrees, 1 when any check fails. Known, documented gaps (a frame without an image) are
reported as notes, not failures.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path

from first_delivery import HZ, Session, SessionFormatError

MANIFEST_FIELDS = ("run_id", "kind", "policy", "district", "seed", "build", "frames", "sim_s", "images",
                   "interventions", "pickups", "delivered", "crashes", "end", "bytes", "sha256")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def recompute(path: Path, decode_images: bool) -> tuple[dict, list[str], list[str]]:
    """The manifest values recomputed from one archive, plus its failures and notes."""
    fails: list[str] = []
    notes: list[str] = []
    with zipfile.ZipFile(path) as z:
        bad = z.testzip()
        if bad:
            fails.append(f"CRC error in {bad}")
        junk = [n for n in z.namelist() if n.startswith("__MACOSX/") or n.endswith(".DS_Store") or "/._" in n]
        if junk:
            fails.append(f"{len(junk)} macOS metadata entries (e.g. {junk[0]})")
    with Session(path) as s:
        report = s.validate(strict=False)
        fails += report["problems"]
        if s.root != s.run["id"] or path.name != f"first-delivery-{s.run['id']}.zip":
            fails.append(f"archive name, folder {s.root!r} and run id {s.run['id']!r} do not agree")
        if report["frames_without_image"]:
            notes.append(f"{len(report['frames_without_image'])} of {report['frames']} frames have no image: "
                         f"{report['frames_without_image'][:10]}")
        if decode_images and report["images"]:
            from PIL import Image
            import io
            broken = 0
            for k in s.image_indices:
                try:
                    with Image.open(io.BytesIO(s.read(f"frames/{k:06d}.jpg"))) as im:
                        im.verify()
                except Exception:
                    broken += 1
            if broken:
                fails.append(f"{broken} images do not decode")
        end = s.run["end"]
        player = s.run["player"]
        values = {
            "run_id": s.run["id"], "kind": s.kind,
            "policy": player.get("plan", {}).get("kind", "human") if s.kind == "scripted" else "human",
            "district": s.run["scenario"]["district"]["id"], "seed": s.run["seed"], "build": s.run["build"]["commit"][:7],
            "frames": report["frames"], "sim_s": round(report["frames"] / HZ, 2), "images": report["images"],
            "interventions": report["interventions"], "pickups": report["pickups"], "delivered": report["delivered"],
            "crashes": report["crash_starts"], "end": end["reason"], "bytes": path.stat().st_size, "sha256": sha256(path),
        }
        if end.get("delivered") != report["delivered"] or end.get("frame") != report["frames"]:
            fails.append("run.json end block disagrees with the event log or frame count")
        if s.kind == "human" and not s.video_name:
            notes.append("human session without a screen video")
    return values, fails, notes


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("sample", nargs="?", default=".", help="folder with manifest.json and sessions/")
    ap.add_argument("--json", help="write the full report here")
    ap.add_argument("--decode-images", action="store_true", help="decode every JPEG (slower)")
    args = ap.parse_args(argv)
    root = Path(args.sample)
    man_path = root / "manifest.json"
    if not man_path.exists():
        print(f"error: no manifest.json in {root.resolve()}")
        return 1
    manifest = json.loads(man_path.read_text())
    rows = manifest["sessions"] if isinstance(manifest, dict) else manifest
    listed = {r["archive"] for r in rows}
    on_disk = {f"sessions/{p.name}" for p in (root / "sessions").glob("*.zip")}
    failures = 0
    results = []
    for extra in sorted(on_disk - listed):
        print(f"FAIL {extra}: on disk but not in the manifest")
        failures += 1
    for r in rows:
        path = root / r["archive"]
        if not path.exists():
            print(f"FAIL {r['archive']}: listed in the manifest but missing")
            failures += 1
            continue
        try:
            values, fails, notes = recompute(path, args.decode_images)
        except (SessionFormatError, zipfile.BadZipFile, KeyError, ValueError) as e:
            print(f"FAIL {path.name}: {e}")
            failures += 1
            continue
        for f in MANIFEST_FIELDS:
            if f in r and str(r[f]) != str(values[f]):
                fails.append(f"manifest {f} = {r[f]!r}, archive gives {values[f]!r}")
        status = "FAIL" if fails else "ok  "
        print(f"{status} {values['run_id']:38s} {values['frames']:6d} frames  {values['images']:5d} images  "
              f"{values['interventions']:2d} interventions  hash checked on every frame")
        for f in fails:
            print("     -", f)
        for n in notes:
            print("     note:", n)
        failures += bool(fails)
        results.append({**values, "failures": fails, "notes": notes})
    tot = {k: sum(v[k] for v in results) for k in ("frames", "images", "interventions", "pickups", "delivered", "crashes")}
    tot["sessions"] = len(results)
    tot["scripted"] = sum(v["kind"] == "scripted" for v in results)
    tot["human"] = sum(v["kind"] == "human" for v in results)
    tot["simulated_minutes"] = round(tot["frames"] / HZ / 60, 2)
    print("\nTotals:", ", ".join(f"{k} {v}" for k, v in tot.items()))
    if isinstance(manifest, dict) and "totals" in manifest:
        for k, v in manifest["totals"].items():
            if k in tot and tot[k] != v:
                print(f"FAIL manifest totals {k} = {v}, archives give {tot[k]}")
                failures += 1
    if args.json:
        Path(args.json).write_text(json.dumps({"sessions": results, "totals": tot, "failures": failures}, indent=1))
    print("\nRESULT:", "all checks passed" if not failures else f"{failures} problem(s) found")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
