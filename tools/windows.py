"""The boxes of the game, as measured in-game (docs/boxes.tsv holds a shot of each), and the fit check for the English.

    python -X utf8 tools/windows.py          problems of the whole script, exit 1 if there are any
    python -X utf8 tools/windows.py export   work/boxes/text.tsv, the input of the skill's boxes.py

fit(entry) is the one place that knows how much text a box takes; the build, tools/check_boxes.py and the translation batches
use it. Rows are broken by tools/vwf.py at build time: write a [n] only where a new row is meant.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import exetext  # noqa: E402
import extract  # noqa: E402
import vwf  # noqa: E402

# Rows on screen; a row is vwf.WIDTH px everywhere. Fixed layouts (exetext.FIXED) check their own fields.
ROWS = {
    "story": 3, "choice": 3, "blank": 1, "schedule_message": 3, "schedule_help": 3, "training": 3, "memory_card": 3, "points": 3,
    "formation": 2, "cursor_option": 2, "battle_unit_title": 2, "battle_unit_name": 2, "battle_attack_name": 2,
    "battle_move_line": 2, "battle_help": 2, "battle_bonus": 2,
}
SCROLL = 8  # rows a text box holds in all; what doesn't show at once scrolls up while it is written
# Full-width characters: the card header's field of 64 bytes with its NUL (31 tried on a card), the game's copy of fixed size
TITLE = {"save_title": 31, "system_title": 11}
EXE_STRINGS = {}


def exe_string(ident):
    if not EXE_STRINGS:
        data = (extract.story.TREE / exetext.NAME).read_bytes()
        EXE_STRINGS.update((s.id, s) for s in exetext.strings(data))
    return EXE_STRINGS[ident]


def jp_rows(jp):
    """Rows of the Japanese, which also break by themselves: a choice option of exactly 18 cells is followed by no [n]."""
    cells = vwf.WIDTH // 16
    return sum(max(1, -(-len(vwf.story.TOKEN.sub("", row)) // cells)) for row in jp.split("[n]"))


def rows_allowed(e):
    """A box may be as long as the Japanese one; past the rows on screen it scrolls."""
    return max(ROWS[e["box"]], min(jp_rows(e["jp"]), SCROLL))


def fit(e, text=None):
    """Problems of an entry's English in its box; [] = it fits."""
    text, box = e["en"] if text is None else text, e["box"]
    if not text:
        return []
    if box in TITLE:
        return [] if len(text) <= TITLE[box] else [f"{len(text)} characters, the title takes {TITLE[box]}"]
    try:
        wrapped = vwf.wrap(text) if box in ("story", "choice") else exetext.layout(exe_string(e["id"]), text)
    except ValueError as error:
        return [str(error)]
    if box in exetext.FIXED:
        return []
    rows = ROWS[box]
    count, bad = wrapped.count("[n]") + 1, []
    if box == "choice":
        if count != (options := jp_rows(e["jp"])):
            bad.append(f"{count} rows for {options} options: one row each")
    if count > rows_allowed(e):
        bad.append(f"{count} rows, the box shows {rows}")
    if exetext.has_answers(box, e["jp"]) and exetext.ANSWERS not in wrapped.rsplit("[n]", 1)[-1]:
        bad.append(f"the last row is \"Yes{exetext.ANSWERS}No\"")
    return bad


def entries():
    return [e for doc in extract.load().values() for e in doc["entries"]]


def export(out, skip=()):
    out.parent.mkdir(parents=True, exist_ok=True)
    clean = lambda t: "\\n".join(vwf.story.TOKEN.sub("", p) for p in t.split("[n]")).replace("\t", " ")  # noqa: E731
    out.write_text("".join(f"{e['id']}\t{e['box']}\t{clean(e['jp'])}\t{clean(e['en'])}\n" for e in entries() if e["box"] not in skip),
                   encoding="utf-8", newline="\n")


def main():
    if sys.argv[1:] == ["export"]:
        export(ROOT / "work/boxes/text.tsv")
        return 0
    bad = [f"{e['id']} ({e['box']}): {p}" for e in entries() for p in fit(e)]
    print("\n".join(bad + [f"windows: {len(bad)} problems"]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
