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
import vwf  # noqa: E402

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
    (0x0B7234, 0x0B72D0, "strings"),
    (0x0B72DC, 0x0B72E4, "strings"),
]
# Bytes between those ranges in the same stretch of the file: variables and debug formats, never drawn.
NOT_TEXT = {
    (0x002B0C, 0x002B1C): "seven halfwords (0 1 2 3 4 6 5) copied by 0x80030608",
    (0x0B7050, 0x0B707C): "variables of the schedule",
    (0x0B7080, 0x0B7090): "a variable, then the format %d/%d of the leftover stat editor (0x8004062C)",
    (0x0B721C, 0x0B7234): "a variable, then the format %d of the leftover stat printout (0x800452C0)",
    (0x0B72D0, 0x0B72DC): "a live halfword variable at 0x800C6AD0 (cleared by 0x800393BC)",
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
# Where the game cuts the pictures these are drawn into: x of each field, by row. English separates fields with "|".
FIELDS = {
    "battle_move_cells": [[0, 128], [0]],
    # save, load, quick load; back, previous page, next page, quit; add page, new, colon; digits; title, page, month, day
    "save_menu": [[0, 48, 96], [0, 48, 112, 176], [0, 128, 176], list(range(0, 256, 16)), [0, 112, 144, 184]],
}


# "Yes[x144]No": the cursor covers x 0-127 or 144-271 of a row fixed in the code (the Japanese questions wrapped to fill
# the rows above it), so blank rows are added before the answers where our question is shorter.
ANSWERS = "[x144]"
ANSWER_PX = 128
ANSWER_ROW = {"memory_card": 3, "formation": 2, "cursor_option": 2}


def has_answers(box, jp):
    return box in ANSWER_ROW and jp.rsplit("[n]", 1)[-1].startswith(("はい", "タイプＡ"))


def save_sprites():
    """{address of a sprite's x, y, u, v, w, h: (x, u, v, w), None = keep} for the English save menu: the original puts single
    kanji (page, month, day) after their numbers; here words stand before them. Digits are 6 px wide, right-aligned in pairs."""
    out = {}

    def date(at, x):  # NEW is drawn in place of the first month digit
        for i, new in enumerate([(x + 36, None, None, None), (x + 42, None, None, None), (x, 144, 64, 40),
                                 (x + 82, None, None, None), (x + 88, None, None, None), (x + 58, 184, 64, 24)]):
            out[at + 12 * i] = new

    date(0x800AAADE, 100)
    for row in range(4):
        at = 0x800AAB5A + 0x6C * row
        out[at], out[at + 12], out[at + 24] = (8, None, None, None), (14, None, None, None), (20, None, None, 8)
        date(at + 36, 40)
    for at in (0x800AAD3A, 0x800AADAA):  # tens, ones, page, colon, title, its number (one digit, or two in the first list)
        for i, new in enumerate([(36, None, None, None), (42, None, None, None), (8, 112, 64, 32), (48, None, None, 8),
                                 (58, None, None, 112), (138, None, None, None)]):
            out[at + 12 * i] = new
    out[0x800AAD82] = (144, None, None, None)
    return out


def save_sprites_orig():
    """Expected original (x, u, v, w) halfwords at each save_sprites() slot (None = field not written)."""
    out = {}

    def date(at, x, w):
        for i, old in enumerate([(x, None, None, None), (x + 16, None, None, None), (x + 32, 96, 32, w),
                                 (x + 64, None, None, None), (x + 80, None, None, None), (x + 96, 112, 32, w)]):
            out[at + 12 * i] = old

    date(0x800AAADE, 136, 0)
    for row in range(4):
        at = 0x800AAB5A + 0x6C * row
        out[at], out[at + 12], out[at + 24] = (8, None, None, None), (24, None, None, None), (40, None, None, 16)
        date(at + 36, 72, 16)
    for at, page_u, title_w, num_x in ((0x800AAD3A, 64, 160, 264), (0x800AADAA, 48, 112, 216)):
        for i, old in enumerate([(8, None, None, None), (24, None, None, None), (40, page_u, 16, 48),
                                 (88, None, None, 16), (104, None, None, title_w), (num_x, None, None, None)]):
            out[at + 12 * i] = old
    out[0x800AAD82] = (280, None, None, None)
    return out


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


_CREDITS_SHIFT = None


def credits_shifts():
    """{(credits_string_id, row_index): x_shift_px} from the EXE's credits order table (0x800AEE4C).
    FUN_800479ac shifts sprites with table entry > 9999 right by 8 px (used for odd-width Japanese lines)."""
    global _CREDITS_SHIFT
    if _CREDITS_SHIFT is not None:
        return _CREDITS_SHIFT
    data = (story.TREE / NAME).read_bytes()
    ptrs = [f"0x{int.from_bytes(data[0x800AEE38 - BASE + 4 * p:0x800AEE38 - BASE + 4 * p + 4], 'little'):08X}" for p in range(5)]
    out, off = {}, 0x800AEE4C - BASE
    while True:
        v = int.from_bytes(data[off:off + 2], "little", signed=True)
        off += 2
        if v == 9999:
            break
        sh = 8 if v > 9999 else 0
        raw = v - 10000 if v > 9999 else v
        if raw != 0xFF and (raw >> 4) < len(ptrs):
            out[(ptrs[raw >> 4], raw & 15)] = sh
    _CREDITS_SHIFT = out
    return out


def place(s, text):
    """Our text of a fixed layout for the proportional font: "|" goes to the next field, credits are centred."""
    out = []
    lines = text.split("[n]")
    if s.box == "battle_move_cells":
        names = text.split("|")
        if len(names) != 3 or "[n]" in text:
            raise ValueError(f"{s.id}: a record is three names: a|b|c")
        lines = ["|".join(names[:2]), names[2]]
    if len(lines) > (ROW if s.box == "credits" else len(FIELDS[s.box])):
        raise ValueError(f"{s.id}: too many rows")
    shifts = credits_shifts() if s.box == "credits" else {}
    for i, line in enumerate(lines):
        if s.box == "credits":
            w = vwf.rows(line)[0]
            if w > ROW * 16:
                raise ValueError(f"{s.id}: {w} px: {line}")
            sh = shifts.get((s.id, i), 0)
            x = max(0, (ROW * 16 - w - 2 * sh) // 4 * 2)
            out.append(f"[x{x}]{line}" if w else "")
            continue
        starts, row = FIELDS[s.box][i], ""
        fields = line.split("|")
        if len(fields) > len(starts):
            raise ValueError(f"{s.id}: more than {len(starts)} fields: {line}")
        for field, x, end in zip(fields, starts, starts[1:] + [ROW * 16]):
            if vwf.rows(field)[0] > end - x:
                raise ValueError(f"{s.id}: over {end - x} px: {field}")
            row += f"[x{x}]{field}" if x else field
        out.append(row)
    return "[n]".join(out)


def layout(s, text):
    """Our text of string s as it is drawn: rows broken, fields and answers in their places."""
    if s.box in FIXED:
        return place(s, text)
    if ANSWERS not in text:
        return vwf.wrap(text)
    question, _, answers = text.rpartition("[n]")
    row, question = ANSWER_ROW[s.box], vwf.wrap(question)
    rows = question.count("[n]") + 1
    if rows > row - 1:
        raise ValueError(f"the question takes {rows} rows, the answers are on row {row}")
    first, second = answers.split(ANSWERS)
    if max(vwf.rows(first) + vwf.rows(second)) > ANSWER_PX:
        raise ValueError(f"an answer is wider than the cursor, {ANSWER_PX} px")
    return question + "[n]" * (row - rows) + answers


def encode_english(s, text, codec):
    """The bytes of string s for the proportional engine (tools/vwf.py), end code included."""
    if s.box in NO_END:  # the console's own screens draw these
        return story.encode(text)
    return codec.encode(layout(s, text)) + b"E"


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


def rebuild_english(data, texts, codec, pool_at, writes=None):
    """(EXE, move records, save menu, string pool at address pool_at) with texts = {id: English}; the rest stays Japanese.

    A string goes back into its slot if it fits, else into the pool, and everything that points to it follows.
    When writes is a list, every EXE write is logged as (offset, orig_bytes, new_bytes, writer)."""
    new, left, pool, moves, save = bytearray(data), dict(texts), bytearray(), [], b""
    orig_sprites = save_sprites_orig()

    def put(off, val, by):
        if writes is not None:
            writes.append((off, bytes(data[off:off + len(val)]), bytes(val), by))
        new[off:off + len(val)] = val

    for s in strings(data):
        text = left.pop(s.id, None)
        if s.box in ("battle_move_cells", "save_menu"):  # the engine reads these from its own tables
            code = encode_english(s, text, codec) if text else data[s.at:s.at + s.size]
            if s.box == "save_menu":
                save = code
                for at, vals in save_sprites().items() if text else ():
                    for i, value, want in zip((0, 2, 3, 4), vals, orig_sprites[at]):
                        if value is not None:
                            off = at + 2 * i - BASE
                            got = int.from_bytes(data[off:off + 2], "little")
                            if got != want:
                                raise ValueError(f"save_sprite {at + 2 * i:#x}: expected {want}, got {got}")
                            put(off, value.to_bytes(2, "little"), f"save_sprite:{at + 2 * i:#x}")
            else:
                moves.append(code)
            continue
        if text is None:
            continue
        code = encode_english(s, text, codec)
        if len(code) < s.size or len(code) == s.size and data[s.at + s.size] == 0:
            put(s.at, code.ljust(s.size, b"\0"), f"str:{s.id}")
            continue
        if s.box == "system_title":
            raise ValueError(f"{s.id}: {len(code)} bytes; the game copies {s.size}")
        at = pool_at + len(pool)
        pool += code + b"\0" * (4 - len(code) % 4)
        for ref in s.refs:
            i = ref - BASE
            if s.id in {f"0x{a:08X}" for a in CODE_REFS}:  # lui, addiu
                lui_w = int.from_bytes(data[i - 4:i], "little")
                addiu_w = int.from_bytes(data[i:i + 4], "little")
                low = addiu_w & 0xFFFF
                got_old = ((lui_w & 0xFFFF) << 16) + (low - 0x10000 if low & 0x8000 else low)
                if data[i - 1] != 0x3C or data[i + 3] >> 2 != 9 or got_old != s.at + BASE:
                    raise ValueError(f"{s.id}: no lui/addiu to {s.at + BASE:#x} at {ref:#x}")
                put(i - 4, (at + 0x8000 >> 16).to_bytes(2, "little"), f"code_ref_hi:{s.id}@{ref - 4:#x}")
                put(i, (at & 0xFFFF).to_bytes(2, "little"), f"code_ref_lo:{s.id}@{ref:#x}")
            else:
                got_old = int.from_bytes(data[i:i + 4], "little")
                if got_old != s.at + BASE:
                    raise ValueError(f"{s.id}: pointer at {ref:#x} is {got_old:#x}, not {s.at + BASE:#x}")
                put(i, at.to_bytes(4, "little"), f"ptr:{s.id}@{ref:#x}")
    if left:
        raise ValueError(f"no such string: {sorted(left)}")
    return bytes(new), moves, save, bytes(pool)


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
