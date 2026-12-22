"""Assemble the data release asset and its checksums.

    python tools/make_release.py --sessions path/to/session/zips --out dist --version 0.1.0 [--include-human]

Copies the selected archives unchanged, builds the manifest from them, adds the loader, the validator and the data
README/NOTICE, runs the validator, and writes:

    dist/first-delivery-sample-v<version>.zip      one stored (uncompressed) zip; fixed timestamps, so it is reproducible
    dist/SHA256SUMS                                checksums of the zip and of every session archive

Human sessions are left out unless --include-human is given (only after each player's written permission is on file).
"""
import argparse, hashlib, shutil, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXED = (2026, 12, 6, 0, 0, 0)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


ap = argparse.ArgumentParser()
ap.add_argument("--sessions", required=True)
ap.add_argument("--out", default="dist")
ap.add_argument("--version", default="0.1.0")
ap.add_argument("--include-human", action="store_true")
a = ap.parse_args()
name = f"first-delivery-sample-v{a.version}"
out = Path(a.out).resolve()
stage = out / name
if stage.exists():
    shutil.rmtree(stage)
(stage / "sessions").mkdir(parents=True)
picked = [p for p in sorted(Path(a.sessions).glob("first-delivery-*.zip")) if a.include_human or not p.stem.endswith("-human")]
for p in picked:
    shutil.copy2(p, stage / "sessions" / p.name)
for f in ("first_delivery.py", "verify_sample.py", "NOTICE.md"):
    shutil.copy2(ROOT / f, stage / f)
shutil.copy2(ROOT / "docs/DATA_README.md", stage / "README.md")
subprocess.run([sys.executable, str(ROOT / "tools/build_manifest.py"), str(stage), "--version", a.version], check=True)
subprocess.run([sys.executable, "verify_sample.py", "."], check=True, cwd=stage)
zpath = out / f"{name}.zip"
files = sorted((p for p in stage.rglob("*") if p.is_file() and "__pycache__" not in p.parts), key=lambda p: p.relative_to(stage).as_posix())
with zipfile.ZipFile(zpath, "w", zipfile.ZIP_STORED) as z:
    for p in files:
        info = zipfile.ZipInfo(f"{name}/{p.relative_to(stage).as_posix()}", FIXED)
        info.external_attr = 0o644 << 16
        info.create_system = 3          # fixed, so the archive does not depend on the platform
        z.writestr(info, p.read_bytes())  # whole-file write: no data descriptor, identical bytes across Python versions
lines = [f"{sha(zpath)}  {zpath.name}"] + [f"{sha(p)}  {name}/sessions/{p.name}" for p in sorted((stage / 'sessions').glob('*.zip'))]
(out / "SHA256SUMS").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
print(zpath, zpath.stat().st_size, "bytes")
