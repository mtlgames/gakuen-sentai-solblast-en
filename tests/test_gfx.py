"""Every picture with Japanese in it (docs/re/graphics.md) is redrawn, and the redraw touches nothing but pixels.

Needs work/disc/tree (docs/re/disc.md); skipped in a clone without it.
"""
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import gfx
from tim import Tim

pytestmark = pytest.mark.skipif(not gfx.TREE.is_dir(), reason="no unpacked disc")


@pytest.fixture(scope="module")
def drawn():
    return gfx.edits()


def rows():
    doc = (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8")
    return re.findall(r"^\| `([^`]+\.TIM)` \|", doc.split("## Japanese to redraw")[1].split("\n## ")[0], re.M)


def test_every_surveyed_picture_is_redrawn():
    assert len(rows()) > 30
    assert set(rows()) == set(gfx.PICTURES)


def test_only_pixels_change(drawn):
    for path, data in drawn.items():
        old, new = Tim.parse((gfx.TREE / path).read_bytes()), Tim.parse(data)
        assert not np.array_equal(old.indices, new.indices), path
        new.indices = old.indices
        assert new.build() == (gfx.TREE / path).read_bytes(), path


def test_sprite_tables_point_at_the_new_plates():
    exe = (gfx.TREE / "SLPS_018.52").read_bytes()
    new = gfx.patch_exe(exe)
    changed = {i + 0x8000F800 for i, (a, b) in enumerate(zip(exe, new)) if a != b}
    assert len(new) == len(exe) and changed
    tables = [(0x800AA3D6, 4), (gfx.HERO_TABLE, 6 * len(gfx.HEROES)), (gfx.ENEMY_TABLE, 28 * gfx.ENEMY_ROWS)]
    assert all(any(at <= a < at + size for at, size in tables) for a in changed)
    with pytest.raises(ValueError):
        gfx.patch_exe(new)  # a table that is not the original's is refused


def test_cells_beside_the_plates_stay(drawn):
    """The game also draws the % of the hit rates, a blank cell, digits and the robots' letters from this picture."""
    path = "FIGHT1/BA_E_C4P.TIM"
    old, new = Tim.parse((gfx.TREE / path).read_bytes()).indices, Tim.parse(drawn[path]).indices
    (x, y), (bx, by) = gfx.PERCENT, gfx.NO_CELL
    assert old[y:y + 8, x:x + 8].any()
    for box in ((x, y, 8, 8), (bx, by, 8, 8), (0, 192, 168, 16), (80, 216, 80, 8), (224, 192, 32, 24)):
        cell = np.s_[box[1]:box[1] + box[3], box[0]:box[0] + box[2]]
        assert np.array_equal(old[cell], new[cell]), box


def test_curry_bag_changes_only_around_its_letters(drawn):
    """The old letters touch the bottom edge: a shadow mask that wraps round painted bars on the see-through top edge."""
    path = "CHR7/EG_199.TIM"
    old, new = Tim.parse((gfx.TREE / path).read_bytes()).indices, Tim.parse(drawn[path]).indices
    y, x = np.nonzero(old != new)
    assert y.min() >= 120 and x.min() >= 40 and x.max() < 130


def test_labels_fit_their_cells(drawn):
    battle = Tim.parse(drawn["FIGHT1/BA_E_C4P.TIM"]).indices
    for name, (x, y) in gfx.plates().items():
        width = 24 if name == "KARIN" else gfx.plate_width(x)
        assert battle[y:y + 8, x:x + width].any() == bool(name), name
        assert name == "" or not battle[y:y + 8, x + width - 1].any(), name
