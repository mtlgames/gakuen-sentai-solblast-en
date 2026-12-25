"""Phase 6 in one command: every line in English and clean, every chapter through its story pass, every picture redrawn.

The story pass lives in work/qa/story (chapter files, manifest, verdicts). After a text change that needs a new pass:
tools/batches.py chapters, then the skill's qa_gate.py init, a review of the changed chapters, new verdicts.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

STEPS = [
    ["tools/batches.py", "check"],
    [str(Path(SKILL) / "scripts/qa_gate.py"), "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"],
    ["-m", "pytest", "-q", "tests/test_gfx.py", "tests/test_batches.py"],
]


def main():
    running = [subprocess.Popen([sys.executable, "-X", "utf8", *step], cwd=ROOT, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, encoding="utf-8") for step in STEPS]
    failed = []
    for step, run in zip(STEPS, running):
        out = run.communicate()[0]
        print(f"== {' '.join(step)}\n{out.strip()[-1500:]}")
        if run.returncode:
            failed.append(Path(step[0]).name)
    print("translation: " + (f"FAILED ({', '.join(failed)})" if failed else "ok"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
