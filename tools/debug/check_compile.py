"""Prove tools/story.py's compiler against the game: every story file the EXE names is loaded in the emulator and the bytes
the game compiled into RAM must equal compile_source() of the source on the disc.

  python -X utf8 tools/debug/check_compile.py [--jobs 4]                              the original disc
  python -X utf8 tools/debug/check_compile.py --rom build/solblast_en.cue --built     a build, against script/
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import story  # noqa: E402
from skill import SKILL  # noqa: E402

UNUSED = {"S_26D"}  # never named by the EXE, like the empty S_08B


def run(job):
    n, names, rom, to = job
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), rom, "--out", f"{to}/run{n}",
                        "--script", "tools/debug/dump_compiled.lua", "--var", f"FILES='{','.join(names)}'",
                        "--var", f"TO='{to}'", "--frames", "60000"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    return [] if r.returncode == 0 else [f"run {n}: exit {r.returncode} {r.stdout[-400:]}"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default="rom/Gakuen Sentai Solblast (Japan).cue")
    ap.add_argument("--built", action="store_true", help="compare with the sources build.py makes from script/")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    sources = {name: (story.TREE / path).read_bytes() for name, path in story.files().items() if name not in UNUSED}
    if a.built:
        import build
        edited = build.edits()
        sources = {name: edited.get(story.files()[name], data) for name, data in sources.items()}
    to = "work/re/compiled"
    (ROOT / to).mkdir(parents=True, exist_ok=True)
    for old in (ROOT / to).glob("*.bin"):
        old.unlink()
    names = list(sources)
    with ThreadPoolExecutor(a.jobs) as ex:
        bad = [b for r in ex.map(run, [(n, names[n::a.jobs], a.rom, to) for n in range(a.jobs)]) for b in r]
    for name, source in sources.items():
        dump = ROOT / to / f"{name}.bin"
        want = story.compile_source(source)
        if not dump.is_file():
            bad.append(f"{name}: not dumped")
            continue
        got = dump.read_bytes()[:len(want)]
        if got != want:
            at = next(i for i, (x, y) in enumerate(zip(got, want)) if x != y)
            bad.append(f"{name}: differs at {at:#x} of {len(want):#x}: game {got[at:at + 8].hex()}, ours {want[at:at + 8].hex()}")
    print("\n".join(bad))
    print(f"{len(names)} files compiled by the game, {len(bad)} problems")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
