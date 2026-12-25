"""Plain reading copies of script/: work/read/<file>.txt, one line per entry (number, c = choice, Japanese, // developers' notes).

    python -X utf8 tools/dump_text.py [--en]     --en: the English instead of the Japanese where there is some
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import extract  # noqa: E402


def main():
    out = ROOT / "work/read"
    out.mkdir(parents=True, exist_ok=True)
    for path, doc in extract.load().items():
        rows = []
        for e in doc["entries"]:
            text = "-en" in "".join(sys.argv[1:]) and e["en"] or e["jp"]
            notes = f" // {' / '.join(e['notes'])}" if e.get("notes") else ""
            rows.append(f"{e['id'].split(':')[-1]}{' c' if e['box'] == 'choice' else ''} {text}{notes}")
        (out / f"{Path(path).stem}.txt").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    print(f"written to {out}")


if __name__ == "__main__":
    sys.exit(main())
