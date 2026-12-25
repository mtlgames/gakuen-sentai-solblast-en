"""The one-command check (the pre-commit hook runs it): dump hash, every test, then the script lint once tools/batches.py exists.

Exit 1 if any step fails. A clone without the dump skips the hash step; a wrong dump still fails.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    steps = []
    if any((ROOT / "rom").glob("*.bin")):
        steps.append(["tools/check_rom.py"])
    else:
        print("no dump in rom/: hash check skipped")
    steps.append(["-m", "pytest", "-q", "tests"])
    if (ROOT / "tools/batches.py").exists():
        steps.append(["tools/batches.py", "check"])
    failed = []
    for step in steps:
        print(f"== {' '.join(step)}", flush=True)
        if subprocess.run([sys.executable, "-X", "utf8", *step], cwd=ROOT).returncode:
            failed.append(" ".join(step))
    print("check: " + (f"FAILED ({'; '.join(failed)})" if failed else "ok"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
