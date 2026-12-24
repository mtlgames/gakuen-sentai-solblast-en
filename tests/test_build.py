"""The disc packs back byte for byte, and a changed file (longer than the original too) lands in the image.

Needs the dump and tools/mkpsxiso; skipped in a clone without them. `tools/build.py --identity` never skips.
"""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build

pytestmark = pytest.mark.skipif(not build.CUE.is_file() or not build.MKPSXISO.is_dir(), reason="no dump or no mkpsxiso")


@pytest.fixture
def image():
    out = ROOT / "build/test_build.bin"
    yield out
    out.unlink(missing_ok=True)
    out.with_suffix(".cue").unlink(missing_ok=True)


def test_no_edits_gives_the_dump(image):
    build.pack({}, image)
    assert build.differences(image) == {}


def test_same_size_edit_changes_only_its_own_sectors(image):
    build.unpack()
    old = (build.DISC / "tree/STORY1/S_01A.DAT").read_bytes()
    build.pack({"STORY1/S_01A.DAT": b"MARKER_7f3a" + old[11:]}, image)
    assert b"MARKER_7f3a" in image.read_bytes()
    bad = build.differences(image)
    assert list(bad) == [build.tracks()[0].name] and len(bad[build.tracks()[0].name]) == 1
    assert (build.DISC / "tree/STORY1/S_01A.DAT").read_bytes() == old


def test_longer_files_unpack_again(image, tmp_path):
    build.unpack()
    new = {}
    for name in ("SLPS_018.52", "STORY1/S_01A.DAT"):
        new[name] = (build.DISC / "tree" / name).read_bytes() + b"MARKER_7f3a" * 1000
    build.pack(new, image)
    r = subprocess.run([str(build.MKPSXISO / "dumpsxiso.exe"), "-x", str(tmp_path / "tree"), "-s",
                        str(tmp_path / "layout.xml"), str(image.with_suffix(".cue"))], capture_output=True)
    assert r.returncode == 0
    originals = [p for p in (build.DISC / "tree").rglob("*") if p.is_file()]
    assert len(originals) > 620
    for p in originals:
        name = p.relative_to(build.DISC / "tree").as_posix()
        got = (tmp_path / "tree" / name).read_bytes()
        if name in new:
            assert got.rstrip(b"\0") == new[name].rstrip(b"\0"), name
        else:
            assert got == p.read_bytes(), name


def test_unknown_file_is_refused(image):
    with pytest.raises(SystemExit, match="NOPE.DAT"):
        build.pack({"STORY1/NOPE.DAT": b""}, image)
