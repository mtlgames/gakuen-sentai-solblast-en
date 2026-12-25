"""The width gate: every group of strings has a measured box with a shot, the engine's tests pass, all English fits.

    python -X utf8 tools/check_boxes.py

Runs the skill's boxes.py on the whole script and docs/boxes.tsv, tools/windows.py, and tests/test_vwf.py (which fits a full-width
marker line into every box). save_title and system_title are left out of boxes.py: only the console's memory card screen draws
them, so no shot of the game can show them; windows.py holds their limits.
Shots: python -X utf8 tools/build.py --marker && python -X utf8 tools/debug/box_shots.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import windows  # noqa: E402
from skill import SKILL  # noqa: E402


def main():
    text = ROOT / "work/boxes/text.tsv"
    windows.export(text, skip=windows.TITLE)
    steps = [[f"{SKILL}/scripts/boxes.py", str(text), "docs/boxes.tsv"], ["tools/windows.py"], ["-m", "pytest", "-q", "tests/test_vwf.py"]]
    failed = [s[0] for s in steps if subprocess.run([sys.executable, "-X", "utf8", *s], cwd=ROOT).returncode]
    print("check_boxes: " + (f"FAILED ({', '.join(failed)})" if failed else "ok"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
