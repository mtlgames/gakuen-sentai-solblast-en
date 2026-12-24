"""The debug tool's offline parts: the save editor and the scene list."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools/debug"))
import gen_scenes  # noqa: E402
import save  # noqa: E402


def blank_card():
    """A card with one save file whose slot 1 is in use, all fields zero."""
    card = bytearray(0x20000)
    card[:2] = b"MC"
    card[save.FRAME] = 0x51
    card[save.FRAME + 10:save.FRAME + 10 + len(save.NAME)] = save.NAME
    save.seal(card, save.BLOCK + save.HEAD)
    return card


def test_save_edit_seals_the_slot():
    card = blank_card()
    save.edit(card, 1, date=(12, 28), weekday=3, week=2, karin=True, stats=999, skills=True, flags=[(5, 1)])
    s = save.slots(card)[0]
    assert save.used(card, s)
    assert struct.unpack_from("<H", card, s + 2)[0] == save.checksum(card, s)
    assert [save.get(card, s + o) for o in (4, 6, 8, 20)] == [12, 28, 23, 6]
    assert save.get(card, s + save.STATS + 62 * 9 + 14) == 999
    assert save.get(card, s + save.STATS + 62 * 9 + 16) == 9999
    assert save.get(card, s + save.FLAGS + 10) == 1


def test_editing_an_empty_slot_copies_slot_1():
    card = blank_card()
    save.edit(card, 1, date=(6, 7))
    save.edit(card, 3, weekday=1)
    a, b, c, _ = save.slots(card)
    assert not save.used(card, b)
    assert save.get(card, c + 4) == 6 and save.get(card, c + 8) == 1


def test_ops_skip_comments_and_text():
    src = "S0T戦闘「BP」E*P140\r\nB0100 0200 ----\r\nP140*戦闘\r\nZ".encode("cp932")
    assert [o for o, _ in gen_scenes.ops(src)] == ["T", "B", "P"]
    assert gen_scenes.ops(src)[-1] == ("P", "140")


@pytest.mark.skipif(not gen_scenes.TREE.is_dir(), reason="no unpacked disc")
def test_scene_list_is_current():
    listed = [line.split("\t")[0] for line in gen_scenes.OUT.read_text(encoding="utf-8").splitlines() if line[0] != "#"]
    assert listed == [name for name, _, _ in gen_scenes.scenes()]
