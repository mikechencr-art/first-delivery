import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
EXAMPLE = ROOT / "examples/data/first-delivery-20261206-214822-s603-bot-steady.zip"


@pytest.fixture
def example():
    return EXAMPLE


@pytest.fixture
def sample_dir(tmp_path):
    """A one-session sample folder with a manifest built from the data."""
    (tmp_path / "sessions").mkdir()
    shutil.copy(EXAMPLE, tmp_path / "sessions" / EXAMPLE.name)
    import subprocess
    subprocess.run([sys.executable, str(ROOT / "tools/build_manifest.py"), str(tmp_path)], check=True, capture_output=True)
    return tmp_path
