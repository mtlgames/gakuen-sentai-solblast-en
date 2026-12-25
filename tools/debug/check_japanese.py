"""The engine draws untranslated Japanese exactly as the original does: the same boxes and screens on both discs, pixel by pixel.

    python -X utf8 tools/debug/check_japanese.py        builds build/solblast_ja.cue (engine, no English) and compares
    ... --compare                                       only compares the last run's pictures

Exit 1 on any difference. Pictures: work/qa/ja/{old,new}/<job>/.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import extract  # noqa: E402
from skill import SKILL  # noqa: E402

DISCS = {"old": "rom/Gakuen Sentai Solblast (Japan).cue", "new": "build/solblast_ja.cue"}
VIEW = {  # boxes with waits, voices, 1 to 8 rows, rows that wrap by themselves
    "view_story": "S_01A:1-10", "view_long": "S_08A:20-28", "view_exe": "0x800110B4,0x80011EB8,0x80017310,0x800117E8,0x80018810",
}
ICON = (294, 165, 306, 177)  # the page icon blinks: left out
# Scenes with a moving background: only the letters (the brightest pixels) in these areas are compared.
SCENES = {"save_done": [(12, 32, 308, 52), (12, 80, 308, 164), (12, 176, 308, 228)], "sched_system": [(12, 64, 308, 164)],
          "bt_special_who": [(46, 130, 184, 146), (12, 192, 308, 228)], "credits_S_10A": []}


def view(path, name):
    im = Image.open(path).convert("RGB")
    if name in VIEW:
        im.paste((0, 0, 0), ICON)
    elif SCENES[name]:
        grey, im = im.convert("L"), Image.new("RGB", im.size)
        for area in SCENES[name]:
            letters = grey.crop(area)
            top = letters.getextrema()[1]
            letters = letters.point(lambda v: 255 * (v >= max(top, 160)))
            if letters.getbbox() is None:
                raise ValueError(f"{path}: no text in {area}")
            im.paste(letters, area[:2])
    return im


def job(args):
    disc, name = args
    out = ROOT / "work/qa/ja" / disc / name
    script = ["viewer.lua", "--var", f"TEXT='{VIEW[name]}'", "--var", "SPEED=255"] if name in VIEW else \
        ["warp.lua", "--var", f"SCENE='{name}'"]
    r = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", DISCS[disc], "--out", str(out), "--script",
                        f"tools/debug/{script[0]}", *script[1:], "--frames", "40000"], cwd=ROOT, capture_output=True, text=True)
    done = "VIEWED" if name in VIEW else "REACHED"
    return [] if r.returncode == 0 and done in (out / "log.txt").read_text(errors="replace") else [f"{disc}/{name}: did not run"]


def main():
    names, bad, count = [*VIEW, *SCENES], [], 0
    if sys.argv[1:] != ["--compare"]:
        docs = extract.load()
        for doc in docs.values():
            for e in doc["entries"]:
                e["en"] = ""
        build.pack(build.edits(docs, pictures=False), ROOT / "build/solblast_ja.bin")
        with ThreadPoolExecutor(7) as pool:
            bad = sum(pool.map(job, [(d, n) for d in DISCS for n in names]), [])
    for name in names:
        shots = [{p.name for p in (ROOT / "work/qa/ja" / d / name).glob("*.png")} for d in DISCS]
        bad += [f"{name}: other pictures: {sorted(shots[0] ^ shots[1])}"] if shots[0] != shots[1] else []
        for shot in sorted(shots[0] & shots[1]):
            a, b = (view(ROOT / "work/qa/ja" / d / name / shot, name) for d in DISCS)
            count += 1
            if box := ImageChops.difference(a, b).getbbox():
                bad.append(f"{name}/{shot}: differs in {box}")
    print("\n".join(bad + [f"japanese: {count} pictures, {len(bad)} problems"]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
