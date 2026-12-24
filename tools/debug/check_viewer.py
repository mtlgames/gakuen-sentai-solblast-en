"""Prove the string viewer on every story file: the first, longest and last box of each file, and that the number of boxes
the game's compiled script holds equals the number in the source file, so ids mean the same thing on both sides.

  python -X utf8 tools/debug/check_viewer.py [--rom CUE] [--jobs 4]        shots: work/qa/viewer/<n>/
"""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
sys.path.append(str(Path(__file__).parent))
from gen_scenes import story_files, strip_comments  # noqa: E402
from skill import SKILL  # noqa: E402


def boxes(data):
    """Length in bytes of each T...E box of a story source file."""
    data, out, i, start = strip_comments(data), [], 0, None
    while i < len(data):
        c = data[i]
        if 0x81 <= c <= 0x9F or c >= 0xE0:
            i += 2
            continue
        if start is None and c in b"Tt":
            start = i
        elif start is not None and c in b"Ee":
            out.append(i - start)
            start = None
        i += 1
    return out


def run(job):
    n, files, rom = job
    ids = []
    for f in files:
        b = boxes(f.read_bytes())
        if b:
            ids += [f"{f.stem}:{k}" for k in sorted({1, b.index(max(b)) + 1, len(b)})]
    out = ROOT / f"work/qa/viewer/{n}"
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), rom, "--out", str(out), "--script",
                        "tools/debug/viewer.lua", "--var", f"TEXT='{','.join(ids)}'", "--frames", "60000"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    log = (out / "log.txt").read_text(encoding="utf-8") if (out / "log.txt").exists() else ""
    bad = [] if r.returncode == 0 else [f"run {n}: exit {r.returncode} {r.stdout[-300:]}"]
    counts = dict(re.findall(r"^FILE (\S+) boxes=(\d+)", log, re.M))
    for f in files:
        want = len(boxes(f.read_bytes()))
        if want and counts.get(f.stem) != str(want):
            bad.append(f"{f.stem}: {want} boxes in the source, {counts.get(f.stem)} in the game")
    seen = set(re.findall(r"^TEXT (\S+) rows=", log, re.M))
    return bad + [f"{i}: not shown" for i in ids if i not in seen], len(ids)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default="rom/Gakuen Sentai Solblast (Japan).cue")
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()
    files = story_files()
    jobs = [(n, files[n::a.jobs], a.rom) for n in range(a.jobs)]
    with ThreadPoolExecutor(a.jobs) as ex:
        res = list(ex.map(run, jobs))
    bad = [b for r in res for b in r[0]]
    print("\n".join(bad))
    print(f"{sum(r[1] for r in res)} boxes of {len(files)} files, {len(bad)} problems")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
