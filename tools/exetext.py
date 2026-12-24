"""Text in SLPS_018.52 (docs/re/exe-text.md): find it, decode it, put it back.

    python -X utf8 tools/exetext.py          list every string: address, box, text

Strings end in E (the text engine's end code) and a NUL; save titles only in the NUL. Three pieces have a fixed layout:
"cells" (records of 24 cells), "grid" (16-cell rows, one picture's worth of labels) and "credits" (pages of 16 x 16 cells).
The text format is the one of tools/story.py: [n] = new row. In grids and credits a row ends by itself, so [n] stands
for the row's edge and the rows' trailing blanks are kept.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import story  # noqa: E402

NAME = "SLPS_018.52"
BASE = 0x8000F800  # RAM address of file offset 0
BLANK = "\u3000"

# File ranges that hold text (docs/re/exe-text.md), end exclusive; the kind says how they are cut into strings.
REGIONS = [
    (0x001308, 0x002956, "strings"),
    (0x002A74, 0x002B0C, "grid"),
    (0x002B1C, 0x002B34, "strings"),
    (0x00680C, 0x007220, "credits"),
    (0x0072C0, 0x009ED0, "strings"),
    (0x09F924, 0x09F964, "strings"),
    (0x0A03EC, 0x0A075E, "cells"),
    (0x0A0760, 0x0A07C2, "cells"),
    (0x0AFCC0, 0x0AFCF8, "strings"),
    (0x0B7048, 0x0B7050, "strings"),
    (0x0B707C, 0x0B7080, "strings"),
    (0x0B7090, 0x0B721C, "strings"),
    (0x0B7234, 0x0B72E4, "strings"),
]
# Bytes between those ranges in the same stretch of the file: variables and debug formats, never drawn.
NOT_TEXT = {
    (0x002B0C, 0x002B1C): "seven halfwords (0 1 2 3 4 6 5) copied by 0x80030608",
    (0x0B7050, 0x0B707C): "variables of the schedule",
    (0x0B7080, 0x0B7090): "a variable, then the format %d/%d of the leftover stat editor (0x8004062C)",
    (0x0B721C, 0x0B7234): "a variable, then the format %d of the leftover stat printout (0x800452C0)",
}
# Pointer tables, RAM addresses: a string belongs to the box of the first table that points to it.
TABLES = [
    (0x800A9654, 0x800A9698, "save_title"),
    (0x800A9A90, 0x800A9AF4, "schedule_message"),
    (0x800A9AF4, 0x800A9BB8, "memory_card"),
    (0x800A9BB8, 0x800A9C3C, "training"),
    (0x800AAE2C, 0x800AAEB4, "schedule_help"),
    (0x800AD9F4, 0x800ADABC, "points"),
    (0x800AEE38, 0x800AEE4C, "credits"),
    (0x800AF164, 0x800AF18C, "battle_unit_title"),
    (0x800AF18C, 0x800AF328, "battle_attack_name"),
    (0x800AF328, 0x800AF548, "battle_move_line"),
    (0x800AF548, 0x800AF564, "battle_bonus"),
    (0x800BF268, 0x800BF2E4, "battle_unit_name"),
    (0x800BF2E4, 0x800BF350, "battle_help"),
    (0x800BF350, 0x800BF3A8, "battle_unit_name"),
    (0x800BF3A8, 0x800BF4C0, "battle_help"),
    (0x800BF708, 0x800BF714, "battle_attack_name"),
]
# Strings the code addresses itself: string address -> (box, the instructions that build the address). save_menu (150 bytes)
# and system_title (23) are copied to a fixed size by inline code, so they can't grow.
CODE_REFS = {
    0x80012274: ("save_menu", [0x8002FA48]),
    0x8001231C: ("system_title", [0x80031B60, 0x80031B70]),
    0x800AF124: ("formation", [0x80048DA8]),
    0x800AFBEC: ("battle_move_cells", [0x80072FFC]),
    0x800AFF60: ("battle_move_cells", [0x80072FB8]),
    0x800BF4C0: ("cursor_option", [0x80049BF4]),
    0x800C687C: ("blank", [0x80038518, 0x800402CC]),
}
CELLS = 24     # a battle_move_cells record: 24 characters and an E
ROW = 16       # a row of a grid or of the credits
NO_END = {"save_title", "system_title"}  # the console reads these: no E
FIXED = {"battle_move_cells": CELLS, "save_menu": ROW, "credits": ROW}  # box -> cells in one row


class String:
    def __init__(self, at, size, box, kind, text, refs):
        self.at, self.size, self.box, self.kind, self.text, self.refs = at, size, box, kind, text, refs

    @property
    def id(self):
        return f"0x{self.at + BASE:08X}"


def pointers(data):
    """{string address: [(address of the word that points to it, box)]}"""
    out = {}
    for start, end, box in TABLES:
        for a in range(start, end, 4):
            v = int.from_bytes(data[a - BASE:a - BASE + 4], "little")
            out.setdefault(v, []).append((a, box))
    return out


def decode(raw):
    """Two-byte characters and R; anything else is not a string of ours."""
    out, i = "", 0
    while i < len(raw):
        if story.wide(raw[i]):
            out += raw[i:i + 2].decode("cp932")
            i += 2
        elif raw[i] == 0x52:
            out += "[n]"
            i += 1
        else:
            raise ValueError(f"byte {raw[i]:#04x} in {raw!r}")
    return out


def strings(data):
    """Every string, in file order."""
    ptrs, out = pointers(data), []

    def add(at, size, kind, text, first=None):
        """first: the string whose references also reach this record."""
        addr = (at if first is None else first) + BASE
        if addr in ptrs:
            box, refs = ptrs[addr][0][1], [a for a, _ in ptrs[addr]]
        elif addr in CODE_REFS:
            box, refs = CODE_REFS[addr]
        else:
            raise ValueError(f"{addr:#x}: no reference to {text!r}")
        out.append(String(at, size, box, kind, text, refs))

    for start, end, kind in REGIONS:
        if kind == "strings":
            i = start
            while i < end:
                if data[i] == 0:
                    i += 1
                    continue
                stop = data.index(b"\0", i)
                raw = data[i:stop]
                bare = raw[-1:] != b"E"
                add(i, stop - i, kind, decode(raw if bare else raw[:-1]))
                if bare != (out[-1].box in NO_END):
                    raise ValueError(f"{out[-1].id}: end code")
                i = stop
        elif kind == "cells":
            for i in range(start, end - CELLS * 2, CELLS * 2 + 1):
                add(i, CELLS * 2 + 1, kind, decode(data[i:i + CELLS * 2]), start)
        elif kind == "grid":
            stop = data.index(b"E\0", start)
            add(start, stop + 1 - start, kind, rows(data[start:stop]))
        else:
            for i in range(start, end, ROW * ROW * 2 + 4):
                add(i, ROW * ROW * 2, kind, rows(data[i:i + ROW * ROW * 2]))
    return out


def rows(raw):
    return "[n]".join(decode(raw[i:i + ROW * 2]) for i in range(0, len(raw), ROW * 2))


def encode(s, text):
    """The bytes of string s with this text, end code included."""
    if s.kind in ("grid", "credits", "cells"):
        width = CELLS if s.kind == "cells" else ROW
        old, lines = s.text.split("[n]"), story.widen(text).split("[n]")
        if len(lines) > len(old) or max(map(len, lines)) > width:
            raise ValueError(f"{s.id}: more than {len(old)} rows of {width} cells")
        lines += [""] * (len(old) - len(lines))
        # a grid's last row is cut short by its E: keep its length
        text = "".join(line.ljust(len(o), BLANK) for line, o in zip(lines, old))
        return story.encode(text) + (b"" if s.kind == "credits" else b"E")
    return story.encode(text) + (b"" if s.box in NO_END else b"E")


def rebuild(data, texts):
    """The EXE with strings replaced in place: texts = {id: text}. A string longer than its slot is an error."""
    new, left, found = bytearray(data), dict(texts), strings(data)
    for s in found:
        if s.id not in left:
            continue
        code = encode(s, left.pop(s.id))
        room = s.size
        if s.kind == "strings":  # the NULs after it, but one
            while data[s.at + room] == 0 and (s.at + room + 1) % 4:
                room += 1
        if len(code) > room:
            raise ValueError(f"{s.id}: {len(code)} bytes in a slot of {room}: needs relocation")
        new[s.at:s.at + room] = code.ljust(room, b"\0")
    if left:
        raise ValueError(f"no such string: {sorted(left)}")
    return bytes(new)


def uncovered(data):
    """File ranges inside the text stretches that no string, padding or NOT_TEXT entry explains."""
    known = bytearray(len(data))
    for s in strings(data):
        known[s.at:s.at + s.size] = b"\1" * s.size
    for (a, b) in NOT_TEXT:
        known[a:b] = b"\1" * (b - a)
    return [hex(i) for a, b, _ in REGIONS for i in range(a, b) if not known[i] and data[i]]


if __name__ == "__main__":
    for item in strings((story.TREE / NAME).read_bytes()):
        print(item.id, item.box, re.sub(BLANK, "_", item.text), sep="\t")
