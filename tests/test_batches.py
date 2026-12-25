"""The batch checks catch what they are for: lost codes, wrong names, rows past the box. Needs no dump."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import batches
import windows


def entry(jp, box="story", speaker=None):
    return {"id": "S_01A:1", "box": box, "speaker": speaker, "jp": jp, "en": ""}


def found(jp, en, **kw):
    return batches.problems(entry(jp, **kw), en, batches.glossary())


def test_a_good_line_passes():
    assert found("美織「[S4]そうですか？」", 'Miori: "[S4]Is that so?"', speaker="美織") == []


def test_lost_code_wrong_name_and_japanese_are_reported():
    assert found("美織「[S4]そうですか？」", 'Miori: "Is that so?"', speaker="美織")
    assert found("美織「[S4]そうですか？」", 'Mioli: "[S4]Is that so?"', speaker="美織")
    assert found("　廊下", "廊下")


def test_too_many_rows_are_reported():
    assert found("　廊下", "A corridor that goes on and on and on. " * 12)


def test_a_full_width_option_needs_no_break():
    """18 cells fill a row: the Japanese has two options without [n] between them."""
    jp = "「あ" + "い" * 15 + "」" + "「うえ」"
    assert len(jp.split("」")[0]) + 1 == 18
    assert windows.fit(entry(jp, box="choice"), '"One."[n]"Two."') == []
    assert windows.fit(entry(jp, box="choice"), '"One."')
