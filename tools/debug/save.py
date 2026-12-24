"""Solblast save editor: show or change the four slots of a save file on a PS1 memory card image (.mcd).

  python -X utf8 tools/debug/save.py show CARD.mcd
  python -X utf8 tools/debug/save.py edit CARD.mcd OUT.mcd --slot 1 [--date 1/11] [--weekday 0] [--week 3] [--karin] [--stats max|N]
        [--flag N=V].. [--skills]
  python -X utf8 tools/debug/save.py cases BASE.mcd work/saves      the standard edited saves (stress and late game)

Field map (docs/re/debug-tool.md): save file BISLPS-01852SOLDATA<n>, one 8 KB block. 0x200 bytes of PS1 header, then slots of
0x500 bytes: +0 magic 0x534F, +2 sum of the halfwords from +4 to the end, +4 month, +6 day, +8 weekday + week*10,
+0xA party (6 halfwords, -1 = absent), +0x16 stats (10 characters x 31 halfwords), +0x320 flags (100 halfwords),
+0x4B0 cursor option. An empty slot has no magic.
"""
import argparse
import struct
import sys
from pathlib import Path

BLOCK, FRAME, HEAD, SLOT = 0x2000, 0x80, 0x200, 0x500
NAME = b"BISLPS-01852SOLDATA"
MAGIC = 0x534F
STATS, FLAGS, CURSOR = 0x16, 0x320, 0x4B0
STAT_NAMES = ["体力", "運動", "格闘", "学力", "センス", "愛", "ヒーロー", "根性"]
SKILLS = (14, 15, 16, 19, 20, 21)


def get(b, o):
    return struct.unpack_from("<h", b, o)[0]


def put(b, o, v):
    struct.pack_into("<H", b, o, v & 0xFFFF)


def find_block(card):
    """Offset of the first save file's block (the game keeps slots 1-4 in ...SOLDATA0)."""
    if len(card) != 0x20000 or card[:2] != b"MC":
        sys.exit("not a 128 KB memory card image")
    for n in range(1, 16):
        d = n * FRAME
        if card[d] == 0x51 and card[d + 10:d + 10 + len(NAME)] == NAME:
            return n * BLOCK
    sys.exit("no Solblast save on this card")


def checksum(card, s):
    return sum(struct.unpack_from("<638H", card, s + 4)) & 0xFFFF


def slots(card):
    b = find_block(card)
    return [b + HEAD + i * SLOT for i in range(4)]


def seal(card, s):
    put(card, s, MAGIC)
    put(card, s + 2, checksum(card, s))


def used(card, s):
    return struct.unpack_from("<H", card, s)[0] == MAGIC


def show(card):
    for i, s in enumerate(slots(card), 1):
        if not used(card, s):
            print(f"slot {i}: empty")
            continue
        good = struct.unpack_from("<H", card, s + 2)[0] == checksum(card, s)
        ww = get(card, s + 8)
        print(f"slot {i}: {get(card, s + 4)}/{get(card, s + 6)} weekday {ww % 10} week {ww // 10} checksum {'ok' if good else 'BAD'}")
        print("  party", [get(card, s + 10 + 2 * k) for k in range(6)], "cursor", get(card, s + CURSOR))
        for c in range(7):
            v = [get(card, s + STATS + 62 * c + 2 * k) for k in range(31)]
            print(f"  char {c}:", " ".join(f"{n} {x}" for n, x in zip(STAT_NAMES, v)), "|", v[8:])
        flags = {k: get(card, s + FLAGS + 2 * k) for k in range(100)}
        print("  flags", {k: v for k, v in flags.items() if v})


def edit(card, slot, date=None, weekday=None, week=None, karin=False, stats=None, skills=False, flags=(), src=1):
    ss = slots(card)
    s = ss[slot - 1]
    if not used(card, s):
        card[s:s + SLOT] = card[ss[src - 1]:ss[src - 1] + SLOT]
    if date:
        put(card, s + 4, date[0])
        put(card, s + 6, date[1])
    ww = get(card, s + 8)
    put(card, s + 8, (ww % 10 if weekday is None else weekday) + 10 * (ww // 10 if week is None else week))
    if karin:
        put(card, s + 10 + 10, 6)
    for c in range(10):
        p = s + STATS + 62 * c
        if stats is not None:
            for k in range(8):
                put(card, p + 2 * k, min(stats, 999))
            put(card, p + 16, min(stats * 10 + 9, 9999))
        if skills:
            for k in SKILLS:
                put(card, p + 2 * k, 1)
    for k, v in flags:
        put(card, s + FLAGS + 2 * k, v)
    seal(card, s)


# name -> edits of slot 1; every value the game can print at its widest, and the dates that change the screens
CASES = {
    "stress_max": dict(date=(12, 28), weekday=0, karin=True, stats=999, skills=True),
    "karin_january": dict(date=(1, 11), weekday=0, karin=True, stats=400, skills=True),
    "late_march": dict(date=(3, 8), weekday=0, karin=True, stats=700, skills=True),
    "low_stats": dict(date=(5, 10), weekday=0, stats=1),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("show")
    p.add_argument("card", type=Path)
    p = sub.add_parser("edit")
    p.add_argument("card", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--slot", type=int, default=1, choices=(1, 2, 3, 4))
    p.add_argument("--date", type=lambda s: tuple(map(int, s.split("/"))))
    p.add_argument("--weekday", type=int)
    p.add_argument("--week", type=int)
    p.add_argument("--karin", action="store_true")
    p.add_argument("--stats", type=lambda s: 999 if s == "max" else int(s))
    p.add_argument("--skills", action="store_true")
    p.add_argument("--flag", action="append", default=[], type=lambda s: tuple(int(x, 0) for x in s.split("=")))
    p = sub.add_parser("cases")
    p.add_argument("card", type=Path)
    p.add_argument("out", type=Path)
    a = ap.parse_args()
    card = bytearray(a.card.read_bytes())
    if a.cmd == "show":
        show(card)
    elif a.cmd == "edit":
        edit(card, a.slot, a.date, a.weekday, a.week, a.karin, a.stats, a.skills, a.flag)
        a.out.write_bytes(card)
        print(f"wrote {a.out}")
    else:
        a.out.mkdir(parents=True, exist_ok=True)
        for name, kw in CASES.items():
            c = bytearray(card)
            edit(c, 1, **kw)
            (a.out / f"{name}.mcd").write_bytes(c)
            print(f"wrote {a.out / (name + '.mcd')}")


if __name__ == "__main__":
    main()
