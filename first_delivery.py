"""Loader for First Delivery session archives (format ``firstinput.datarun`` v1, Context Engine schema 0.1.0).

Quick start::

    from first_delivery import Session

    with Session("sessions/first-delivery-20261206-214822-s603-bot-steady.zip") as s:
        s.run["seed"], len(s.frames)        # run metadata; frames as a pandas DataFrame, one row per state frame
        s.inputs[100]["stickX"]             # the control the simulation used at frame 100
        s.events_of("crash_start")          # events at their frames
        rec = s.schema_frame(100)           # the Context Engine record for frame 100 (entities, globals, rules ...)
        s.vehicles(100)                     # road vehicles near the rider at frame 100 (no pedestrians or crash bodies)
        report = s.validate()               # checks every frame; raises SessionFormatError on any inconsistency

Requires Python 3.9+ and pandas (for ``Session.frames``); Pillow only for ``Session.image``. Archives are read in place;
nothing is extracted to disk.
"""
from __future__ import annotations

import io
import json
import math
import re
import zipfile
from functools import cached_property
from pathlib import Path
from typing import Any, Iterator

__version__ = "0.2.0"

HZ = 30
REQUIRED_FILES = ("run.json", "inputs.jsonl", "frames.csv", "events.jsonl",
                  "schema/rollout.json", "schema/frames.jsonl", "schema/injections.jsonl")
# Entity types that are road vehicles. Other entity types in schema/frames.jsonl: the rider ("rider_on_scooter", always
# entry 0), "pedestrian", and the rigid bodies of a crash ("scooter", "rider_segment").
VEHICLE_TYPES = frozenset({"car", "taxi", "bus", "truck", "two-wheeler"})
_HASH = re.compile(r"^[0-9a-f]{16}$")


class SessionFormatError(ValueError):
    """The archive is missing a file or its files disagree with each other."""


class Session:
    """One recorded round, read from its zip archive. Use as a context manager, or call ``close()``."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        if not self.path.exists():
            raise FileNotFoundError(f"no such archive: {self.path}")
        try:
            self._z = zipfile.ZipFile(self.path)
        except zipfile.BadZipFile as e:
            raise SessionFormatError(f"{self.path.name}: not a readable zip archive ({e})") from None
        names = [n for n in self._z.namelist() if not n.startswith("__MACOSX/") and not n.endswith(".DS_Store")]
        roots = {n.split("/", 1)[0] for n in names}
        if len(roots) != 1:
            self._z.close()
            raise SessionFormatError(f"{self.path.name}: expected one top-level folder, found {sorted(roots)}")
        self.root = roots.pop()
        self.names = frozenset(names)
        missing = [f for f in REQUIRED_FILES if f"{self.root}/{f}" not in self.names]
        if missing:
            self._z.close()
            raise SessionFormatError(f"{self.path.name}: missing {', '.join(missing)}")

    # ----- lifecycle -----
    def close(self) -> None:
        self._z.close()

    def __enter__(self) -> "Session":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    def __repr__(self) -> str:
        return f"Session({self.root!r})"

    # ----- raw access -----
    def read(self, name: str) -> bytes:
        """Bytes of one file inside the session folder, e.g. ``read("run.json")``."""
        try:
            return self._z.read(f"{self.root}/{name}")
        except KeyError:
            raise FileNotFoundError(f"{self.path.name}: no {name} in the archive") from None

    def _jsonl(self, name: str) -> list[dict]:
        out = []
        for i, line in enumerate(self.read(name).decode("utf-8").splitlines(), 1):
            if line.strip():
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError as e:
                    raise SessionFormatError(f"{self.path.name}: {name} line {i} is not JSON ({e.msg})") from None
        return out

    # ----- contents -----
    @cached_property
    def run(self) -> dict:
        return json.loads(self.read("run.json"))

    @cached_property
    def rollout(self) -> dict:
        return json.loads(self.read("schema/rollout.json"))

    @cached_property
    def frames(self):
        """frames.csv as a pandas DataFrame. Empty cells (crash columns outside a crash, ``injections`` when none is
        in force) load as NaN. Values are rounded to 6 decimals in the file; ``hash`` is over full-precision state."""
        import pandas as pd
        return pd.read_csv(io.BytesIO(self.read("frames.csv")),
                           dtype={"hash": str, "injections": str, "phase": str, "leg": str})

    @cached_property
    def inputs(self) -> list[dict]:
        return self._jsonl("inputs.jsonl")

    @cached_property
    def events(self) -> list[dict]:
        return self._jsonl("events.jsonl")

    @cached_property
    def injections(self) -> list[dict]:
        return self._jsonl("schema/injections.jsonl")

    @cached_property
    def _schema_lines(self) -> list[str]:
        return [l for l in self.read("schema/frames.jsonl").decode("utf-8").splitlines() if l.strip()]

    def __len__(self) -> int:
        return len(self._schema_lines)

    def schema_frame(self, k: int) -> dict:
        """The Context Engine record for frame k: action, entities, globals, rules, events, tag, state_hash."""
        if not 0 <= k < len(self._schema_lines):
            raise IndexError(f"frame {k} out of range 0..{len(self._schema_lines) - 1}")
        return json.loads(self._schema_lines[k])

    def iter_schema_frames(self) -> Iterator[dict]:
        for line in self._schema_lines:
            yield json.loads(line)

    def events_of(self, kind: str) -> list[dict]:
        return [e for e in self.events if e["type"] == kind]

    def vehicles(self, k: int, within_m: float | None = None) -> list[dict]:
        """Road vehicles recorded at frame k (car, taxi, bus, truck, two-wheeler), each with ``distance_m``: the horizontal
        distance from the rider. Vehicles are recorded within 60 m of the rider."""
        return vehicles_in(self.schema_frame(k), within_m)

    @property
    def kind(self) -> str:
        """"human" or "scripted" (the archive's ``player.kind`` is "human" or "bot")."""
        return "human" if self.run["player"]["kind"] == "human" else "scripted"

    @property
    def image_indices(self) -> list[int]:
        pre = f"{self.root}/frames/"
        return sorted(int(n[len(pre):-4]) for n in self.names if n.startswith(pre) and n.endswith(".jpg"))

    @property
    def has_images(self) -> bool:
        return bool(self.image_indices)

    def image(self, k: int):
        """PIL image for frame k, or None if this session has no image for that frame."""
        name = f"{self.root}/frames/{k:06d}.jpg"
        if name not in self.names:
            return None
        from PIL import Image
        img = Image.open(io.BytesIO(self._z.read(name)))
        img.load()
        return img

    @property
    def video_name(self) -> str | None:
        v = sorted(n for n in self.names if n.endswith((".webm", ".mp4")))
        return v[0] if v else None

    # ----- validation -----
    def validate(self, strict: bool = True) -> dict:
        """Check the session's files against each other, frame by frame. Returns a report dict; with ``strict`` (default)
        raises SessionFormatError listing every problem found."""
        problems: list[str] = []
        n = len(self._schema_lines)
        csv_rows = self.read("frames.csv").decode("utf-8").splitlines()
        header = csv_rows[0].split(",")
        rows = [r.split(",") for r in csv_rows[1:] if r.strip()]
        if len(rows) != n:
            problems.append(f"frames.csv has {len(rows)} rows, schema/frames.jsonl has {n} records")
        if len(self.inputs) != n:
            problems.append(f"inputs.jsonl has {len(self.inputs)} records, expected {n}")
        bad_width = sum(1 for r in rows if len(r) != len(header))
        if bad_width:
            problems.append(f"{bad_width} frames.csv rows do not have {len(header)} fields")
        fi, ti, hi = header.index("frame"), header.index("t"), header.index("hash")
        hash_mismatch = frame_gap = time_off = bad_hash = 0
        for k, (row, rec_line) in enumerate(zip(rows, self._schema_lines)):
            rec = json.loads(rec_line)
            inp = self.inputs[k] if k < len(self.inputs) else {}
            if int(row[fi]) != k or rec["step"] != k or inp.get("frame") != k:
                frame_gap += 1
            if abs(float(row[ti]) - k / HZ) > 1e-5 or abs(rec["t"] - k / HZ) > 1e-5 or abs(inp.get("t", -1) - k / HZ) > 1e-5:
                time_off += 1
            if not _HASH.match(row[hi]):
                bad_hash += 1
            if row[hi] != rec["state_hash"]:
                hash_mismatch += 1
        for label, count in (("frame index", frame_gap), ("timestamp", time_off), ("malformed hash", bad_hash),
                             ("frames.csv / schema hash mismatch", hash_mismatch)):
            if count:
                problems.append(f"{count} frames with a {label} problem")
        hashes = self.run.get("hashes", {})
        every = hashes.get("every_30", [])
        if any(h != rows[30 * i][hi] for i, h in enumerate(every) if 30 * i < len(rows)):
            problems.append("run.json hashes.every_30 disagree with frames.csv")
        if rows and hashes.get("final") not in (None, rows[-1][hi]):
            problems.append("run.json hashes.final disagrees with the last frames.csv hash")
        if self.rollout.get("frame_count") != n or self.run["clock"].get("frames") != n:
            problems.append("frame count in rollout.json or run.json clock differs from the records")
        last = max((e["frame"] for e in self.events), default=0)
        if last > n:
            problems.append(f"an event is at frame {last}, after the last frame {n - 1}")
        if [e["frame"] for e in self.events] != sorted(e["frame"] for e in self.events):
            problems.append("events.jsonl is not in frame order")
        ids = [j["injection_id"] for j in self.injections]
        if ids != list(self.rollout.get("injections", [])):
            problems.append("schema/injections.jsonl and rollout.json list different interventions")
        imgs = self.image_indices
        missing = sorted(set(range(n)) - set(imgs)) if imgs else []
        extra = sorted(set(imgs) - set(range(n)))
        if extra:
            problems.append(f"{len(extra)} images have no state frame")
        report = {
            "run_id": self.run["id"], "frames": n, "hash_mismatches": hash_mismatch, "events": len(self.events),
            "interventions": len(self.injections), "images": len(imgs), "frames_without_image": missing,
            "pickups": len(self.events_of("pickup")), "delivered": len(self.events_of("delivered")),
            "crash_starts": len(self.events_of("crash_start")), "problems": problems, "ok": not problems,
        }
        if strict and problems:
            raise SessionFormatError(f"{self.path.name}: " + "; ".join(problems))
        return report


def vehicles_in(record: dict, within_m: float | None = None) -> list[dict]:
    """Road vehicles in one schema/frames.jsonl record, nearest first, each with ``distance_m`` from the rider."""
    rider = record["entities"][0]
    rx, _, rz = rider["position"]
    out = []
    for e in record["entities"][1:]:
        if e.get("type") not in VEHICLE_TYPES:
            continue
        d = math.hypot(e["position"][0] - rx, e["position"][2] - rz)
        if within_m is None or d < within_m:
            out.append({**e, "distance_m": d})
    return sorted(out, key=lambda e: e["distance_m"])


def split_key(manifest_row: dict) -> str:
    """Group key for train/validation/test splits that avoids leakage: one group per seed and district for scripted runs
    (the seed-603 sessions share a scenario), one group per player for human sessions."""
    if manifest_row["kind"] == "human":
        return f"human:{manifest_row['player_id']}"
    return f"seed:{manifest_row['district']}:{manifest_row['seed']}"


def _main(argv: list[str]) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Summarise and validate one First Delivery session archive.")
    ap.add_argument("archive")
    args = ap.parse_args(argv)
    try:
        with Session(args.archive) as s:
            r = s.validate(strict=False)
            print(f"{s.run['id']}  {s.kind}  {s.run['scenario']['district']['id']}  seed {s.run['seed']}  "
                  f"build {s.run['build']['commit'][:7]}")
            print(f"frames {r['frames']}  events {r['events']}  interventions {r['interventions']}  "
                  f"pickups {r['pickups']}  delivered {r['delivered']}  crash starts {r['crash_starts']}")
            print(f"images {r['images']}" + (f" ({len(r['frames_without_image'])} frames without one: "
                                             f"{r['frames_without_image'][:5]})" if r['frames_without_image'] else ""))
            print(f"state hash: frames.csv and schema/frames.jsonl agree on {r['frames'] - r['hash_mismatches']} of {r['frames']} frames")
            for p in r["problems"]:
                print("PROBLEM:", p)
            return 0 if r["ok"] else 1
    except (FileNotFoundError, SessionFormatError) as e:
        print("error:", e)
        return 2


if __name__ == "__main__":
    import sys
    sys.exit(_main(sys.argv[1:]))
