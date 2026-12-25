"""A shot of every kind of text box with a marker line in it: the proof behind docs/boxes.tsv and tools/windows.py.

    python -X utf8 tools/build.py --marker && python -X utf8 tools/debug/box_shots.py [BOX ..]     -> work/qa/shots/box_<BOX>.png

Each box is shown in a scene where the game uses it. Where that scene shows another string at first, warp.lua's SHOW opens the
box's string (named here) in it, the way the game does.
"""
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import windows  # noqa: E402
from skill import SKILL  # noqa: E402

SCENES = {  # box: (scene, id of the string to open or None)
    "story": ("story_S_01A", None), "choice": ("choice_S_08A_1", None),
    "schedule_message": ("sched_train_who", None), "schedule_help": ("sched_profile_karin", "0x80011F70"),
    "training": ("sched_train_day", None), "points": ("sched_train_day", "0x800C6890"),
    "memory_card": ("save_overwrite", None), "save_menu": ("save_done", None), "blank": ("sched_system", None),
    "formation": ("bt_formation_ok", None), "cursor_option": ("bt_cursor_type", None),
    "battle_move_cells": ("bt_special_who", None), "battle_move_line": ("bt_special_who", None),
    "battle_attack_name": ("bt_special_act", None), "battle_bonus": ("bt_status", None),
    "battle_unit_title": ("bt_units", "0x80016ACC"), "battle_unit_name": ("bt_units", "0x800188EC"),
    "battle_help": ("bt_special_who", "0x80018810"), "credits": ("credits_S_10A", None),
}


def shoot(box):
    scene, ident = SCENES[box]
    out = ROOT / "work/qa/box" / box
    show = ["--var", f"SHOW={windows.exe_string(ident).refs[0]:#x}"] if ident else []
    r = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", "build/marker.cue", "--out", str(out),
                        "--script", "tools/debug/warp.lua", "--var", f"SCENE='{scene}'", *show, "--frames", "25000"],
                       cwd=ROOT, capture_output=True, text=True, errors="replace")
    log = out / "log.txt"
    if r.returncode or "REACHED" not in log.read_text(encoding="utf-8", errors="replace"):
        return f"{box}: MISS {r.stdout[-300:]}{r.stderr[-300:]}"
    target = ROOT / f"work/qa/shots/box_{box}.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(out / "final.png", target)
    return None


def main():
    names = sys.argv[1:] or list(SCENES)
    windows.exe_string("0x80010D84")  # read the EXE once, before the threads
    with ThreadPoolExecutor(8) as pool:
        bad = [m for m in pool.map(shoot, names) if m]
    print("\n".join(bad + [f"box shots: {len(names) - len(bad)} of {len(names)}"]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
