"""script/ holds all of the disc's text and goes back in without a loss (phase 4).

Story files are compared as the game compiles them (tools/story.py; tools/debug/check_compile.py proves that compiler
against the running game). Needs work/disc/tree; skipped in a clone without it.
"""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import exetext  # noqa: E402
import extract  # noqa: E402
import story  # noqa: E402

pytestmark = pytest.mark.skipif(not story.TREE.is_dir(), reason="no unpacked disc")
KANA = re.compile(r"[\u3041-\u30fe]")


def disc(path):
    return (story.TREE / path).read_bytes()


def without_english(docs):
    return {path: doc | {"entries": [e | {"en": ""} for e in doc["entries"]]} for path, doc in docs.items()}


def test_script_is_what_the_extractor_finds():
    assert without_english(extract.load()) == extract.extract()


def test_ids_are_unique():
    ids = [e["id"] for doc in extract.load().values() for e in doc["entries"]]
    assert len(ids) == len(set(ids)) > 9000


def test_japanese_goes_back_byte_for_byte():
    files = extract.rebuilt(extract.load(), "jp")
    assert len(files) == 85  # the EXE and 84 story files: 87, less empty S_08B, unused S_26D, textless S_26A
    assert files.pop(exetext.NAME) == disc(exetext.NAME)
    for path, new in files.items():
        assert story.compile_source(new) == story.compile_source(disc(path)), path


def test_every_box_roundtrips():
    for path in story.files().values():
        data = disc(path)
        for box in story.boxes(data):
            again, _ = story.tokens(b"T" + story.encode(story.decode(data, box)) + b"E\x1a")
            assert b"".join(t[1] for t in again[1:-1]) == b"".join(t[1] for t in box.toks), (path, box.n)


def test_story_files_have_no_text_outside_the_script():
    """What the compiler keeps of each file: in a box, or a stray note of the developers (never drawn)."""
    stray = {}
    seen = {doc["file"] for doc in extract.load().values()}
    for f in sorted(story.TREE.glob("STORY*/*.DAT")):
        data = f.read_bytes()
        if not data:
            assert f.stem == "S_08B"
            continue
        inside = [(b.start, b.end) for b in story.boxes(data)]
        if f.stem not in extract.UNUSED:
            assert bool(inside) == (f.relative_to(story.TREE).as_posix() in seen), f
        text = b"".join(code for kind, code, first, _ in story.tokens(data)[0]
                        if kind == "text" and not any(a <= first < b for a, b in inside)).decode("cp932")
        if text.strip("\u3000"):
            stray[f.stem] = text
        assert not data[story.source_length(data):].strip(b"\x1a\0"), f"{f}: bytes after the end mark"
    assert sorted(stray) == ["S_03A", "S_03D", "S_05D", "S_10B", "S_10C", "S_10E", "S_10F", "S_10G", "S_12C", "S_14A",
                             "S_14B", "S_15B", "S_16A", "S_24B"]


def test_exe_ranges_are_fully_explained():
    data = disc(exetext.NAME)
    assert exetext.uncovered(data) == []
    ranges = sorted([(a, b) for a, b, _ in exetext.REGIONS] + list(exetext.NOT_TEXT))
    assert all(a[1] <= b[0] for a, b in zip(ranges, ranges[1:]))


def test_every_pointer_into_the_exe_text_hits_a_string():
    data = disc(exetext.NAME)
    starts = {s.at + exetext.BASE for s in exetext.strings(data)}
    tables = [(a, b) for a, b, _ in exetext.TABLES]
    for i in range(0, len(data) - 3, 4):
        v, a = int.from_bytes(data[i:i + 4], "little"), i + exetext.BASE
        if any(lo <= a < hi for lo, hi in tables):
            assert v in starts, f"table word {a:#x} -> {v:#x}"
        elif any(lo <= v - exetext.BASE < hi for lo, hi, _ in exetext.REGIONS):
            pytest.fail(f"{a:#x} points to {v:#x} from outside the known tables")


def test_no_other_kana_in_the_exe():
    """Kana runs outside the text ranges; the hits in the code section are instructions."""
    data = bytearray(disc(exetext.NAME))
    for a, b, _ in exetext.REGIONS:
        data[a:b] = bytes(b - a)
    code = (0xA000, 0x99000)
    for m in re.finditer(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96]|\x82[\x4f-\x9a]){2,}", bytes(data)):
        assert code[0] <= m.start() < code[1], (hex(m.start()), m.group().decode("cp932"))


def test_no_text_in_other_files():
    """A run of kana that ends like a sentence or a box; pictures, sound and film give none."""
    kana = rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96]|\x81\x5b)"
    for f in story.TREE.rglob("*"):
        if f.is_file() and f.suffix not in (".DAT", ".WAV", ".XA") and f.name != exetext.NAME:
            for m in re.finditer(kana + rb"{8,}", f.read_bytes()):
                assert len(set(m.group().decode("cp932"))) < 5, (f, m.group().decode("cp932"))


def test_english_lands_in_the_script_and_nowhere_else():
    name, path = "S_01A", story.files()["S_01A"]
    data = disc(path)
    new = story.rebuild(data, {2: 'Tatsui: "[S4]Well, now...[n]it\'s about time."'})
    old_boxes, new_boxes = story.boxes(data), story.boxes(new)
    assert story.decode(new, new_boxes[1]) == "Ｔａｔｓｕｉ：　”[S4]Ｗｅｌｌ，　ｎｏｗ．．．[n]ｉｔ’ｓ　ａｂｏｕｔ　ｔｉｍｅ．”"
    assert len(old_boxes) == len(new_boxes)
    assert [story.decode(data, b) for b in old_boxes if b.n != 2] == [story.decode(new, b) for b in new_boxes if b.n != 2]
    assert new.replace(new[new_boxes[1].start:new_boxes[1].end], data[old_boxes[1].start:old_boxes[1].end]) == data, name


def test_exe_english_stays_in_its_slot():
    data = disc(exetext.NAME)
    new = exetext.rebuild(data, {"0x80010D84": "What?", "0x800AFBEC": "Blow", "0x80012274": "Save"})
    by_id = {s.id: s for s in exetext.strings(new)}
    assert by_id["0x80010D84"].text == "Ｗｈａｔ？"
    assert by_id["0x800AFBEC"].text == "Ｂｌｏｗ".ljust(24, "\u3000")
    assert by_id["0x80012274"].text.startswith("Ｓａｖｅ".ljust(16, "\u3000") + "[n]")
    changed = [i for i, (a, b) in enumerate(zip(data, new)) if a != b]
    slots = [(s.at, s.at + s.size) for s in exetext.strings(data) if s.id in ("0x80010D84", "0x800AFBEC", "0x80012274")]
    assert len(new) == len(data) and all(any(a <= i < b for a, b in slots) for i in changed)
    with pytest.raises(ValueError, match="needs relocation"):
        exetext.rebuild(data, {"0x80010D84": "What would you like to do?"})


def test_half_width_katakana_and_ascii_never_reach_the_disc():
    with pytest.raises(ValueError):
        story.encode("\uff76\uff85")
    assert story.encode("A b") == "Ａ　ｂ".encode("cp932")


def test_kana_only_where_japanese_is():
    """English columns stay free of kana; speakers come out of the text they lead."""
    for doc in extract.load().values():
        for e in doc["entries"]:
            assert not KANA.search(e["en"]), e["id"]
            assert not e.get("speaker") or e["speaker"] in e["jp"]
