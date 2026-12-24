"""The recon notes hold on the real disc: TIM codec, EXE text ranges, graphics survey, story scripts.

Needs work/disc/tree (docs/re/disc.md); skipped in a clone without it.
"""
import re
import sys
from fnmatch import fnmatch
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "work/disc/tree"
sys.path.append(str(ROOT / "tools"))
pytestmark = pytest.mark.skipif(not TREE.is_dir(), reason="no unpacked disc")


def tims():
    return sorted(p for p in TREE.rglob("*") if p.suffix.upper() == ".TIM")


def test_tim_roundtrip():
    from tim import Tim
    files = tims()
    assert len(files) == 393
    for f in files:
        data = f.read_bytes()
        t = Tim.parse(data)
        t.indices = t.indices
        assert t.build() == data, f


def test_every_tim_is_in_the_survey():
    names = re.findall(r"`([A-Z0-9]+/[^`]+\.TIM)`", (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8"))
    files = [f.relative_to(TREE).as_posix() for f in tims()]
    assert [f for f in files if not any(fnmatch(f, n) for n in names)] == []
    assert [n for n in names if not any(fnmatch(f, n) for f in files)] == []


def test_exe_strings_lie_in_the_documented_ranges():
    doc = (ROOT / "docs/re/exe-text.md").read_text(encoding="utf-8")
    ranges = [(int(a, 16), int(b, 16)) for a, b in re.findall(r"^\| 0x(\w+)-0x(\w+) \|", doc, re.M)]
    assert len(ranges) == 8
    data = (TREE / "SLPS_018.52").read_bytes()
    code = (0xA000, 0x99000)
    found = 0
    for m in re.finditer(rb"(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]|[RE])+\0", data):
        try:
            text = m.group()[:-1].decode("cp932")
        except UnicodeDecodeError:
            continue
        if not text.endswith("E") or len(text) < 2 or code[0] <= m.start() < code[1]:
            continue
        found += 1
        assert any(a <= m.start() and m.end() <= b for a, b in ranges), (hex(m.start()), text)
    assert found > 500


def test_story_files_are_cp932():
    files = sorted(TREE.glob("STORY*/*.DAT"))
    assert len(files) == 87
    for f in files:
        data = f.read_bytes()
        assert data.decode("cp932").encode("cp932") == data, f
