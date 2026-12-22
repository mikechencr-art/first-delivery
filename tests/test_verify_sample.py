import json
import shutil

import verify_sample


def test_clean_sample_passes(sample_dir):
    assert verify_sample.main([str(sample_dir)]) == 0


def test_manifest_drift_fails(sample_dir):
    m = json.loads((sample_dir / "manifest.json").read_text())
    m["sessions"][0]["crashes"] += 1
    (sample_dir / "manifest.json").write_text(json.dumps(m))
    assert verify_sample.main([str(sample_dir)]) == 1


def test_unlisted_archive_fails(sample_dir, example):
    shutil.copy(example, sample_dir / "sessions" / "first-delivery-extra.zip")
    assert verify_sample.main([str(sample_dir)]) == 1


def test_totals_checked(sample_dir):
    m = json.loads((sample_dir / "manifest.json").read_text())
    m["totals"]["frames"] = 1
    (sample_dir / "manifest.json").write_text(json.dumps(m))
    assert verify_sample.main([str(sample_dir)]) == 1
