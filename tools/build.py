"""Build the translated disc: build/solblast_en.cue + .bin (all 7 tracks in one .bin).

    python -X utf8 tools/build.py              # the translation
    python -X utf8 tools/build.py --identity   # no edits: exit 1 unless the image equals the dump byte for byte
    python -X utf8 tools/build.py --marker     # build/marker.cue: every string shows its id and fills its box

Checks the dump against rom.sha1, unpacks it to work/disc/ if that is missing, then packs it again with mkpsxiso.
edits() returns the changed files. They reach the image through `source` attributes in a generated layout, so
work/disc/tree stays the original disc: never edit it.
"""
import argparse
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom
import exetext
import extract
import gfx
import marker
import vwf
import windows

DISC = ROOT / "work/disc"
LAYOUT = DISC / "layout.xml"
CUE = ROOT / "rom/Gakuen Sentai Solblast (Japan).cue"
MKPSXISO = ROOT / "tools/mkpsxiso/mkpsxiso-2.30-win64"
SECTOR = 2352


def tool(name, *args):
    exe = MKPSXISO / f"{name}.exe"
    if not exe.is_file():
        sys.exit(f"missing {exe.relative_to(ROOT)}: restore it with the skill's fetch_emu.py mkpsxiso --version v2.30")
    # Paths stay relative to ROOT: dumpsxiso writes the one it is given into layout.xml.
    r = subprocess.run([str(exe), *args], cwd=ROOT, capture_output=True, text=True, errors="replace")
    if r.returncode:
        sys.exit(f"{name} failed ({r.returncode}):\n{r.stdout[-2000:]}{r.stderr[-2000:]}")


def unpack():
    if not LAYOUT.is_file() or not (DISC / "tree").is_dir():
        tool("dumpsxiso", "-x", "work/disc/tree", "-s", "work/disc/layout.xml", CUE.relative_to(ROOT).as_posix())


def tracks():
    """The dump's track files, in disc order."""
    return [CUE.parent / name for name in re.findall(r'^FILE "(.+?)"', CUE.read_text(encoding="utf-8"), re.M)]


def pack(files, out):
    """Write out (.bin) and its .cue: the original disc with files ({"STORY1/S_01A.DAT": bytes}) replaced."""
    unpack()
    tree = ET.parse(LAYOUT)
    left = dict(files)
    new = DISC / "patched" / out.stem
    shutil.rmtree(new, ignore_errors=True)

    def walk(node, folder):
        for child in node:
            path = folder + child.get("name", "")
            if child.tag == "dir":
                walk(child, path + "/")
            elif child.tag == "file" and path in left:
                target = new / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(left.pop(path))
                child.set("source", target.relative_to(DISC).as_posix())

    walk(tree.find("track/directory_tree"), "")
    if left:
        sys.exit(f"not on the disc: {', '.join(sorted(left))}")
    layout = DISC / f"{out.stem}.xml"  # beside layout.xml: its paths resolve from its own folder
    tree.write(layout, encoding="utf-8")
    cue = out.with_suffix(".cue")
    out.parent.mkdir(parents=True, exist_ok=True)
    for old in (out, cue):
        old.unlink(missing_ok=True)  # a failed run must not leave the last image looking new
    tool("mkpsxiso", "-y", "-q", "-o", str(out), "-c", str(cue), layout.relative_to(ROOT).as_posix())
    if not out.is_file() or not cue.is_file():
        sys.exit(f"mkpsxiso wrote no {out.name}")


def differences(image):
    """{track file name: [sectors that differ]}; a track with none is left out. "length" when the sizes differ."""
    found = {}
    with open(image, "rb") as new:
        for track in tracks():
            bad = []
            with open(track, "rb") as old:
                at = 0
                while a := old.read(SECTOR * 4096):
                    b = new.read(len(a))
                    if a != b:
                        bad += [at + i // SECTOR for i in range(0, len(a), SECTOR) if a[i:i + SECTOR] != b[i:i + SECTOR]]
                    at += len(a) // SECTOR
            if bad:
                found[track.name] = bad
    if image.stat().st_size != sum(t.stat().st_size for t in tracks()):
        found["length"] = [image.stat().st_size]
    return found


def edits(docs=None, pictures=True, writes=None):
    """{disc path: new bytes} for the translation: the EXE with the text engine, the files with English in script/ and the
    redrawn pictures (pictures=False: text only)."""
    unpack()
    files = extract.english(docs or extract.load(), writes=writes)
    if not pictures:
        return files
    files[exetext.NAME] = gfx.patch_exe(files[exetext.NAME], writes=writes)
    return files | gfx.edits()


def story_file_numbers(exe):
    """{story stem: index 0..84 in the EXE's story file table 0x800AD7F0}."""
    out = {}
    base = 0x800AD7F0 - vwf.EXE_BASE
    for i in range(85):
        ptr = int.from_bytes(exe[base + 4 * i:base + 4 * i + 4], "little")
        off = ptr - vwf.EXE_BASE
        end = exe.index(b"\0", off)
        m = re.search(rb"(S_\w+)", exe[off:end])
        if m:
            out[m.group(1).decode("ascii")] = i
    return out


def string_addresses(orig_exe, built_exe, docs):
    """[(id, hex_addr)] matching runtime pointers (EXE) and 0x01FFNNNN ids (story boxes)."""
    rows = []
    fnum = story_file_numbers(orig_exe)
    for doc in docs.values():
        if not doc["file"].startswith("STORY"):
            continue
        for e in doc["entries"]:
            stem, n = e["id"].split(":")
            rows.append((e["id"], f"{0x01000000 + (fnum[stem] << 16) + int(n):08X}"))
    move_idx = 0
    for s in exetext.strings(orig_exe):
        old_addr = s.at + vwf.EXE_BASE
        if s.box == "save_menu":
            addr = vwf.SAVE_TEXT
        elif s.box == "battle_move_cells":
            addr = vwf.MOVES + (move_idx << vwf.MOVE_SHIFT)
            move_idx += 1
        elif s.box == "system_title":
            addr = old_addr
        elif old_addr in exetext.CODE_REFS:
            i = s.refs[0] - vwf.EXE_BASE
            lui = int.from_bytes(built_exe[i - 4:i], "little")
            addiu = int.from_bytes(built_exe[i:i + 4], "little")
            low = addiu & 0xFFFF
            addr = ((lui & 0xFFFF) << 16) + (low - 0x10000 if low & 0x8000 else low)
        else:
            i = s.refs[0] - vwf.EXE_BASE
            addr = int.from_bytes(built_exe[i:i + 4], "little")
        rows.append((s.id, f"{addr:08X}"))
    return rows


def export_metadata(docs, built_exe):
    """Write build/strings.tsv (for textcover.py) and build/text.tsv (for qa_gate.py --export)."""
    orig_exe = (DISC / "tree" / exetext.NAME).read_bytes()
    rows = string_addresses(orig_exe, built_exe, docs)
    (ROOT / "build/strings.tsv").write_text(
        "# id\taddr\n" + "".join(f"{i}\t{a}\n" for i, a in rows), encoding="utf-8", newline="\n")
    clean = lambda t: "\\n".join(vwf.story.TOKEN.sub("", p) for p in t.split("[n]")).replace("\t", " ")  # noqa: E731
    lines = ["#id\tgroup\tjp\ten\n"]
    for doc in docs.values():
        for e in doc["entries"]:
            lines.append(f"{e['id']}\t{e['box']}\t{clean(e['jp'])}\t{clean(e['en'])}\n")
    (ROOT / "build/text.tsv").write_text("".join(lines), encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--identity", action="store_true", help="pack with no edits and compare with the dump")
    ap.add_argument("--marker", action="store_true", help="every string replaced by its id and filler (tools/marker.py)")
    ap.add_argument("--set", action="append", metavar="ID=TEXT", help="build/qa.cue: this string gets this English (repeatable)")
    args = ap.parse_args()
    check_rom.check()
    if args.identity:
        out = ROOT / "build/identity.bin"
        pack({}, out)
        bad = differences(out)
        for name, sectors in bad.items():
            print(f"{name}: {len(sectors)} differ, first {sectors[:5]}")
        print("identity: " + ("FAILED" if bad else f"ok, {len(tracks())} tracks, {out.stat().st_size} bytes"))
        out.unlink()
        out.with_suffix(".cue").unlink()
        return 1 if bad else 0
    docs = marker.mark(extract.load()) if args.marker else extract.load()
    if args.set:
        left = dict(s.split("=", 1) for s in args.set)
        for e in (e for doc in docs.values() for e in doc["entries"]):
            e["en"] = left.pop(e["id"], e["en"])
        if left:
            sys.exit(f"no such string: {', '.join(left)}")
    out = ROOT / f"build/{'qa' if args.set else 'marker' if args.marker else 'solblast_en'}.bin"
    files = edits(docs)
    pack(files, out)
    if not args.marker and not args.set:
        export_metadata(docs, files[exetext.NAME])
    print(f"{out.with_suffix('.cue').relative_to(ROOT).as_posix()}: {len(files)} files changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
