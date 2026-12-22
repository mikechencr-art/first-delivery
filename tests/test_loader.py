import json
import zipfile

import pytest

from first_delivery import VEHICLE_TYPES, Session, SessionFormatError, split_key, vehicles_in


def test_loads_and_validates(example):
    with Session(example) as s:
        assert s.kind == "scripted"
        assert len(s) == 7200 and len(s.frames) == 7200 and len(s.inputs) == 7200
        assert list(s.frames.columns[:2]) == ["frame", "t"] and len(s.frames.columns) == 65
        r = s.validate()
        assert r["ok"] and r["hash_mismatches"] == 0
        assert (r["pickups"], r["delivered"], r["crash_starts"], r["interventions"]) == (1, 0, 29, 8)
        assert s.image(0) is None and not s.has_images


def test_hash_agrees_on_every_frame(example):
    with Session(example) as s:
        csv_hash = s.frames["hash"].tolist()
        assert all(rec["state_hash"] == h for rec, h in zip(s.iter_schema_frames(), csv_hash))


def test_vehicle_filter_excludes_people_and_crash_bodies(example):
    with Session(example) as s:
        seen = set()
        for k in range(0, len(s), 50):
            rec = s.schema_frame(k)
            seen |= {e["type"] for e in rec["entities"][1:]}
            vs = vehicles_in(rec)
            assert all(v["type"] in VEHICLE_TYPES for v in vs)
            assert [v["distance_m"] for v in vs] == sorted(v["distance_m"] for v in vs)
        assert "pedestrian" in seen  # the filter has something to exclude


def test_closed_after_context(example):
    with Session(example) as s:
        pass
    with pytest.raises(ValueError):
        s.read("run.json")


def test_missing_and_bad_files(tmp_path, example):
    with pytest.raises(FileNotFoundError):
        Session(tmp_path / "nope.zip")
    bad = tmp_path / "bad.zip"
    bad.write_bytes(b"not a zip")
    with pytest.raises(SessionFormatError):
        Session(bad)
    partial = tmp_path / "partial.zip"
    with zipfile.ZipFile(example) as src, zipfile.ZipFile(partial, "w") as dst:
        for n in src.namelist():
            if not n.endswith("events.jsonl"):
                dst.writestr(n, src.read(n))
    with pytest.raises(SessionFormatError, match="events.jsonl"):
        Session(partial)


def test_detects_a_changed_hash(tmp_path, example):
    broken = tmp_path / "broken.zip"
    with zipfile.ZipFile(example) as src, zipfile.ZipFile(broken, "w", zipfile.ZIP_DEFLATED) as dst:
        for n in src.namelist():
            data = src.read(n)
            if n.endswith("schema/frames.jsonl"):
                lines = data.decode().splitlines()
                rec = json.loads(lines[500])
                rec["state_hash"] = "0" * 16
                lines[500] = json.dumps(rec)
                data = "\n".join(lines).encode()
            dst.writestr(n, data)
    with Session(broken) as s:
        r = s.validate(strict=False)
        assert r["hash_mismatches"] == 1 and not r["ok"]
        with pytest.raises(SessionFormatError):
            s.validate()


def test_split_key():
    assert split_key({"kind": "scripted", "district": "midtown", "seed": 603}) == "seed:midtown:603"
    assert split_key({"kind": "human", "player_id": "player-D"}) == "human:player-D"
