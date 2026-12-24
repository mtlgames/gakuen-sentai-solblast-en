"""The dump listing names the data track, and check_rom rejects a file whose hash differs."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom


def test_listing_names_the_data_track():
    lines = [l for l in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")]
    assert len(lines) == 1
    sha1, name = lines[0].split(None, 1)
    assert len(sha1) == 40 and name.endswith("(Track 1).bin")


def test_wrong_hash_is_rejected(tmp_path):
    listing = tmp_path / "rom.sha1"
    listing.write_text(f"{'0' * 40}  rom.sha1\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="expected"):
        check_rom.check(listing)
