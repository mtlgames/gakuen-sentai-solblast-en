"""Phase-2 check: every scene of scenes.tsv and every edited save from a cold boot, then the string viewer on every story file.

  python -X utf8 tools/debug/check_scenes.py [--rom build/solblast_en.cue] [--jobs 8] [--resume]

States and proof shots: work/states/. The base memory card is written by the game itself (scene save_done), the edited
saves come from save.py. Exit 1 on any miss. --resume skips scenes proven since the disc image was built.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

ROM = "rom/Gakuen Sentai Solblast (Japan).cue"
SCRIPTS = Path(SKILL) / "scripts"
# title > LOAD GAME > slot 1 > yes; proven by the schedule's main menu on the save's own date (warp.lua without SCENE)
LOAD_ROUTE = "3500 -;5 down;30 -;5 circle;800 -;5 circle;150 -;5 circle;700 -"
LOAD_FLAG = "0x800C6840=0x04"


def run(*args):
    return subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT).returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default=ROM)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--out", default="work/states", help="states and proof shots (use another folder for a build)")
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    if run("tools/debug/gen_scenes.py"):
        return 1
    card = ROOT / "work/qa/basecard/memcard1.mcd"
    if run(SCRIPTS / "emu.py", ROM, "--out", card.parent, "--script", "tools/debug/warp.lua", "--var", "SCENE='save_done'",
           "--frames", 12000):
        return 1
    if run("tools/debug/save.py", "cases", card, "work/saves"):
        return 1
    bad = run(SCRIPTS / "scene_states.py", "regen", "tools/debug/scenes.tsv", "--rom", a.rom, "--warp", "tools/debug/warp.lua",
              "--out", a.out, "--jobs", a.jobs, "--frames", 20000, *(["--resume"] if a.resume else []),
              "--sav-cases", "work/saves/*.mcd", "--sav-route", LOAD_ROUTE, "--sav-flag", LOAD_FLAG)
    return 1 if run("tools/debug/check_viewer.py", "--rom", a.rom, "--jobs", min(a.jobs, 6)) or bad else 0


if __name__ == "__main__":
    sys.exit(main())
