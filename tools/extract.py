"""Write script/ from the unpacked disc (work/disc/tree), and read it back for the build.

    python -X utf8 tools/extract.py        write script/story/S_*.json and script/exe/<box>.json

English already in script/ is kept by id. If a line's Japanese changed under existing English, nothing is written.
Entry fields: id ("S_01A:12" = 12th box of the file, "0x80010D30" = address in the EXE; both work in tools/debug/viewer.lua),
box (where it is drawn), speaker, notes (the developers' own comments before the line), max (cells in a row, fixed layouts
only), jp, en. The text format is described in tools/story.py and tools/exetext.py.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import exetext  # noqa: E402
import story  # noqa: E402
import vwf  # noqa: E402

SCRIPT = ROOT / "script"
UNUSED = {"S_26D"}  # a story file the EXE never names (docs/re/story-script.md)
STORY_BUFFER = 0xF800  # the game loads a story file into 64 KB, whole sectors; its compiler takes 65,000 bytes


def extract():
    """{path under script/: document} from the disc, all English empty."""
    docs = {}
    for name, path in story.files().items():
        if name in UNUSED:
            continue
        data, at, entries = (story.TREE / path).read_bytes(), 0, []
        for box in story.boxes(data):
            text = story.decode(data, box)
            e = {"id": f"{name}:{box.n}", "box": "choice" if box.choice else "story", "speaker": story.speaker(text)}
            if note := story.notes(data, at, box.start):
                e["notes"] = note
            entries.append(e | {"jp": text, "en": ""})
            at = box.end
        docs[f"story/{name}.json"] = {"file": path, "entries": entries}
    for s in exetext.strings((story.TREE / exetext.NAME).read_bytes()):
        e = {"id": s.id, "box": s.box}
        if s.box in exetext.FIXED:
            e["max"] = exetext.FIXED[s.box]
        doc = docs.setdefault(f"exe/{s.box}.json", {"file": exetext.NAME, "entries": []})
        doc["entries"].append(e | {"jp": s.text, "en": ""})
    return docs


def load():
    """{path under script/: document} as committed."""
    return {p.relative_to(SCRIPT).as_posix(): json.loads(p.read_text(encoding="utf-8"))
            for folder in ("story", "exe") for p in sorted((SCRIPT / folder).glob("*.json"))}


def texts(docs, field="en"):
    """{disc file: {id: text}} for the entries whose field is filled."""
    out = {}
    for doc in docs.values():
        for e in doc["entries"]:
            if e[field]:
                out.setdefault(doc["file"], {})[e["id"]] = e[field]
    return out


def rebuilt(docs, field="en"):
    """{disc file: new bytes} with that field's text in place of the disc's; a file without any is left out."""
    out = {}
    for path, found in texts(docs, field).items():
        data = (story.TREE / path).read_bytes()
        if path == exetext.NAME:
            out[path] = exetext.rebuild(data, found)
        else:
            out[path] = story.rebuild(data, {int(i.split(":")[1]): t for i, t in found.items()})
    return out


def english(docs, writes=None):
    """{disc file: new bytes} of the translation: English in the proportional font, untranslated lines as they are.
    The EXE is always in it: it carries the engine."""
    found = texts(docs)
    exe = (story.TREE / exetext.NAME).read_bytes()
    strings = {s.id: s for s in exetext.strings(exe)}
    drawn = []
    for path, lines in found.items():
        for i, t in lines.items():
            s = strings.get(i)
            try:
                if not s:
                    lines[i] = vwf.wrap(t)
                    drawn.append(lines[i])
                elif s.box not in exetext.NO_END:
                    drawn.append(exetext.layout(s, t))
            except ValueError as e:
                sys.exit(f"{i}: {e}")
    codec = vwf.Codec(drawn)
    out = {}
    for path, lines in found.items():
        if path != exetext.NAME:
            data = (story.TREE / path).read_bytes()
            out[path] = story.rebuild(data, {int(i.split(":")[1]): t for i, t in lines.items()}, codec.encode)
            if len(out[path]) > STORY_BUFFER:
                sys.exit(f"{path}: {len(out[path])} bytes, over the game's {STORY_BUFFER}")
    exe, *rest = exetext.rebuild_english(exe, found.get(exetext.NAME, {}), codec, vwf.POOL, writes=writes)
    out[exetext.NAME] = vwf.patch(exe, codec, *rest, writes=writes)
    return out


def main():
    new, old = extract(), {}
    for doc in load().values():
        old |= {e["id"]: e for e in doc["entries"] if e["en"]}
    lost = []
    for doc in new.values():
        for e in doc["entries"]:
            if was := old.pop(e["id"], None):
                if was["jp"] == e["jp"]:
                    e["en"] = was["en"]
                else:
                    lost.append(e["id"])
    lost += list(old)
    if lost:
        sys.exit(f"nothing written: {len(lost)} translated lines changed or vanished: {', '.join(lost[:20])}")
    for path, doc in new.items():
        target = SCRIPT / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    for stale in set(load()) - set(new):
        (SCRIPT / stale).unlink()
    print(f"{len(new)} files, {sum(len(d['entries']) for d in new.values())} entries")


if __name__ == "__main__":
    main()
