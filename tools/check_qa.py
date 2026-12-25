"""Phase-8 check: smoke test, visual-QA gate (all 113 EN|JP sheets + polish), text coverage (100% of
game-rendered strings), credits/Yes-No/choice alignment (inkbox.py), and English memory card title.

    python -X utf8 tools/check_qa.py
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

SCRIPTS = Path(SKILL) / "scripts"
PY = [sys.executable, "-X", "utf8"]


def run(label, cmd):
    print(f"== {label}", flush=True)
    r = subprocess.run(cmd, cwd=ROOT)
    return r.returncode == 0


def check_inkbox():
    print("== inkbox & choice/Yes-No layout", flush=True)
    ink = str(SCRIPTS / "inkbox.py")
    checks = [
        ("work/qa/cover/credits/credits_roll/cred_01.png", ["0,144,256,16"], 3),
        ("work/qa/cover/credits/credits_roll/cred_02.png", ["0,160,256,16"], 4),
        ("work/qa/cover/credits/credits_roll/cred_11.png",
         ["0,80,256,16", "0,96,256,16", "0,112,256,16", "0,128,256,16", "0,144,256,16", "0,160,256,16"], 3),
    ]
    for png, rects, tol in checks:
        cmd = PY + [ink, png, *rects, "--ink", "248,248,248", "--diff", "40", "--tol", str(tol)]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            print(f"FAIL inkbox {png}:\n{r.stdout}{r.stderr}")
            return False

    for name, png, row_y in [
        ("save_overwrite", "work/qa/cover/menus/save_overwrite/final.png", 204),
        ("bt_formation_ok", "work/qa/cover/battle/bt_formation_ok/final.png", 204),
        ("bt_cursor_type", "work/qa/cover/battle/bt_cursor_type/final.png", 204),
    ]:
        arr = np.asarray(Image.open(ROOT / png))
        white = (arr[row_y:row_y + 16, :, 0] > 230) & (arr[row_y:row_y + 16, :, 1] > 230) & (arr[row_y:row_y + 16, :, 2] > 230)
        left_xs = np.where(white[:, 16:144].any(axis=0))[0]
        gap_xs = np.where(white[:, 144:160].any(axis=0))[0]
        right_xs = np.where(white[:, 160:288].any(axis=0))[0]
        if not (len(left_xs) > 0 and len(gap_xs) == 0 and len(right_xs) > 0):
            print(f"FAIL Yes/No {name}: left={len(left_xs)} gap={len(gap_xs)} right={len(right_xs)}")
            return False

    choice_pngs = sorted((ROOT / "work/qa/cover").glob("choices_*/choice_*/final.png"))
    if len(choice_pngs) < 142:
        print(f"FAIL choices: only {len(choice_pngs)} shots found, expected 142")
        return False
    for p in choice_pngs:
        arr = np.asarray(Image.open(p))
        white = (arr[170:222, :, 0] > 230) & (arr[170:222, :, 1] > 230) & (arr[170:222, :, 2] > 230)
        if not white[:, 16:304].any() or white[:, 304:310].any():
            print(f"FAIL choice box {p.parent.name}")
            return False
    print(f"inkbox ok: credits centred, 3 Yes/No boxes clean, {len(choice_pngs)} choices clean")
    return True


def check_card_and_groups():
    print("== memory card title & required sheet groups", flush=True)
    mcd = (ROOT / "work/qa/cover/menus/save_done/memcard1.mcd").read_bytes()
    hdr = 0x2000
    title = mcd[hdr + 4:hdr + 68].split(b"\0")[0].decode("cp932", "replace")
    if title != "Ｓｏｌｂｌａｓｔ　Ｄａｔａ　０":
        print(f"FAIL memcard title: {title!r}")
        return False
    man = [l.split("\t")[0] for l in (ROOT / "work/qa/manifest.tsv").read_text(encoding="utf-8").splitlines() if l.strip()]
    req_prefixes = ("graphics/title_curry", "graphics/loading_", "graphics/months_", "graphics/battle_guards",
                    "graphics/battle_plates_heroes", "graphics/battle_plates_enemies",
                    "stress/stress_max", "stress/karin_january", "stress/late_march", "stress/low_stats",
                    "stress/headers_zoom", "menus/", "battle/", "credits/", "story_", "choices_", "widest_", "exe_")
    missing = [p for p in req_prefixes if not any(i.startswith(p) for i in man)]
    if missing:
        print(f"FAIL manifest missing groups: {missing}")
        return False
    print(f"card title ok ({title}), {len(man)} manifest sheets cover all required groups")
    return True


def main():
    steps = [
        ("smoke", lambda: run("smoke", PY + [str(SCRIPTS / "emu.py"), "build/solblast_en.cue", "--out", "work/qa/smoke",
                                             "--route", "tools/routes/boot.txt", "--smoke"])),
        ("qa_gate", lambda: run("qa_gate", PY + [str(SCRIPTS / "qa_gate.py"), "check", "work/qa/manifest.tsv",
                                                 "work/qa/verdicts", "--polish", "docs/polish.md"])),
        ("textcover", lambda: run("textcover", PY + [str(SCRIPTS / "textcover.py"), "work/qa/cover", "build/strings.tsv",
                                                     "--waive", "docs/text_unshown.tsv"])),
        ("inkbox", check_inkbox),
        ("card_and_groups", check_card_and_groups),
    ]
    failed = [name for name, fn in steps if not fn()]
    print("check_qa: " + (f"FAILED ({', '.join(failed)})" if failed else "ok"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
