"""Write tools/debug/scenes.tsv: every scene warp.lua can reach, with its proof flag.

  python -X utf8 tools/debug/gen_scenes.py

Reads the unpacked story files (work/disc/tree/STORY*/*.DAT) for the choices (B) and battles (P 140, 170-173) of each
file; the fixed scenes are listed below. The flag is one byte of the game-state machine that only holds in that scene.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TREE = ROOT / "work/disc/tree"
OUT = ROOT / "tools/debug/scenes.tsv"

MODE, SCHED, STORY, BATTLE, CREDITS, CHOICE = 0x800C6BD0, 0x800C6840, 0x800C6856, 0x800C6AD0, 0x800C6A30, 0x800C686C
BATTLE_CODES = {140, 170, 171, 172, 173}


def strip_comments(data):
    return b"".join(line.split(b"*")[0] for line in re.split(rb"[\r\n]+", data))


def ops(data):
    """(op, argument) for each T, B and P of a story script, in the order the game compiles them."""
    data = strip_comments(data)
    i, out, text = 0, [], False
    while i < len(data):
        c = data[i]
        if 0x81 <= c <= 0x9F or c >= 0xE0:
            i += 2
            continue
        ch = chr(c).upper()
        i += 1
        if text:
            text = ch != "E"
        elif ch == "T":
            text = True
            out.append(("T", ""))
        elif ch in "BP":
            m = re.match(rb"[\d,\- ]*", data[i:])
            out.append((ch, m.group(0).decode()))
            i += m.end()
    return out


def story_files():
    """The 85 files the EXE names; S_08B (empty) and S_26D (a fragment) are on the disc but never loaded."""
    exe = (TREE / "SLPS_018.52").read_bytes()
    return [f for f in sorted(TREE.glob("STORY*/S_*.DAT")) if f.stem.encode() in exe]


def scenes():
    rows = [("title", MODE, 3), ("newgame", STORY, 3)]
    for s, v in [("main", 4), ("main_karin", 4), ("system", 0x55), ("item1", 0x7C), ("execute", 0x3C), ("execute_unset", 4),
                 ("train_who", 0x12), ("train_what", 0x18), ("train_day", 8), ("profile_karin", 0x18), ("skill_learn", 0x24),
                 ("develop", 0x34), ("develop_day", 8), ("week_day", 0x43), ("quit", 0x8B)]:
        rows.append(("sched_" + s, SCHED, v))
    rows += [("quicksave_done", SCHED, 0x7E), ("save_create", SCHED, 0x65), ("save_slots", SCHED, 0x6D),
             ("save_overwrite", SCHED, 0x70), ("save_writing", SCHED, 0x72), ("save_done", SCHED, 0x6D),
             ("load_slots", SCHED, 0x6D), ("load_confirm", SCHED, 0x77), ("title_load_empty", SCHED, 0x56)]
    rows += [(f"month_{m}", SCHED, 0xB5) for m in (5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3)]
    rows += [(f"loading_{n}", STORY, 1) for n in range(13)]
    for s, v in [("formation_ok", 0x82), ("units", 9), ("command", 0xC), ("move", 0x10), ("status", 0x7C),
                 ("cursor_type", 0x85), ("support", 0x18), ("attack", 0x21), ("attack_normal", 0x26),
                 ("attack_weapon", 0x33), ("special_who", 0x44), ("special_act", 0x53), ("combo_ready", 9),
                 ("combo_menu", 0x6E), ("combo_act", 0x53), ("enemy_turn", 0x5C), ("enemy_attack", 0x5F)]:
        rows.append(("bt_" + s, BATTLE, v))
    rows += [("bt_support_act", MODE, 2), ("bt_win", MODE, 1), ("bt_revive", MODE, 2), ("bt_gameover", MODE, 3)]
    rows += [(f"bt_special_{u}_{r}_{n}", BATTLE, 0x3E) for u in range(5) for r in "fb" for n in range(3)]
    for f in story_files():
        name = f.stem
        found = ops(f.read_bytes())
        if any(o == "T" for o, _ in found):     # S_26A is only a battle
            rows.append((f"story_{name}", STORY, 3))
        # a B straight after P200 (S_13B) is no menu: it branches on the battle's result
        before = [found[k - 1][0] for k, (o, _) in enumerate(found) if o == "B"]
        rows += [(f"choice_{name}_{i}", CHOICE, 1) for i, prev in enumerate(before, 1) if prev == "T"]
        fights = [a for o, a in found if o == "P" and int(a or 0) in BATTLE_CODES]  # S_16A has a stray "PP67"
        rows += [(f"battle_{name}_{i}", BATTLE, 6) for i, _ in enumerate(fights, 1)]
        if name.startswith("S_10"):
            rows.append((f"credits_{name}", CREDITS, 4))
    return rows


def main():
    rows = scenes()
    if len({r[0] for r in rows}) != len(rows):
        sys.exit("duplicate scene names")
    text = ["# Written by tools/debug/gen_scenes.py. Scene, proof flag; what each name means: tools/debug/warp.lua."]
    text += [f"{n}\t0x{a:08X}=0x{v:X}" for n, a, v in rows]
    OUT.write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(rows)} scenes -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
