"""Marker text for every string: the build that shows which string lands in which box (tools/build.py --marker).

A line of a text box becomes "[id] The quick brown fox ..." filled to the box's full width, on as many rows as the Japanese has
(up to 3); fixed fields are filled to their own width. Commands of the Japanese (waits, voices, portraits) stay, after the text.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import exetext  # noqa: E402
import story  # noqa: E402
import vwf  # noqa: E402
import windows  # noqa: E402

FOX = "The quick brown fox jumps over the lazy dog while 1234567890 wizards mix jugs of quartz! "


def fill(head, limit):
    """head, then as much of FOX as fits in limit px, to the last pixel a letter can use."""
    text = head
    for c in FOX * 4:
        if vwf.rows(text + c + "|")[0] > limit:
            break
        text += c
    return text.rstrip() + "|" * ((limit - vwf.rows(text.rstrip())[0]) // vwf.width("|"))


def line(e):
    """The marker for one script entry."""
    ident, jp, box = e["id"].removeprefix("0x800"), e["jp"], e["box"]
    if box in exetext.NO_END:
        return ident[:6]
    if box == "blank":
        return ""
    if box == "battle_move_cells":
        return "|".join(fill(ident + c, 127).replace("|", "l") for c in "abc")
    if box == "save_menu":  # labels too small for an id: the English itself
        return e["en"]
    if box == "credits":
        return "[n]".join(fill(f"{ident} {i}", 254) for i in range(16))
    if exetext.has_answers(box, jp):
        rows = [fill(f"{ident} {i + 1} ", vwf.WIDTH) for i in range(exetext.ANSWER_ROW[box] - 1)]
        return "[n]".join(rows) + "[n]" + fill("Yes ", exetext.ANSWER_PX) + exetext.ANSWERS + fill("No ", exetext.ANSWER_PX)
    count = windows.jp_rows(jp) if box == "choice" else min(jp.count("[n]") + 1, 3)
    tokens = [t for t in re.findall(r"\[[^\]]*\]", jp) if t != "[n]" and not story.is_typo(t)]
    return "[n]".join(fill(f"{ident} {i + 1} " if i else f"{ident} ", vwf.WIDTH) for i in range(count)) + "".join(tokens)


def mark(docs):
    for doc in docs.values():
        for e in doc["entries"]:
            e["en"] = line(e)
    return docs
