"""Story scripts (STORY*/S_*.DAT): a Python copy of the game's compiler, and the text boxes inside the source.

    python -X utf8 tools/story.py S_01A          list a file's boxes in the repo's text format

The game compiles the CP932 source when it loads a file (0x8004575C, docs/re/story-script.md). compile_source() gives the
same bytes the game has in RAM at 0x8015CA78 (proved on all 85 files by tools/debug/check_compile.py), so two sources that
compile alike are the same script to the game: that is what the roundtrip and coverage tests compare.

Text format of a box: the characters as they are, [n] = new row (R), and every other inline command as its source text in
brackets: [S4] speed, [W100] wait, [V12,34] voice, [M5] music, [C0,5,3] portrait, [X] button. Line breaks of the source
that are not an R are invisible to the game and are not kept. Any other bracket ([!!], [T], [F]) is a typo of the
developers that the game never draws; see is_typo().
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "work/disc/tree"
EOF = 0x1A
# command letter -> argument widths in bytes in the compiled script; "V" is special (start, then end - start)
ARGS = {b"D": 0, b"E": 0, b"R": 0, b"T": 0, b"X": 0, b"Z": 0, b"F": 1, b"M": 1, b"S": 1, b"P": 2, b"W": 2}
TOKEN = re.compile(r"\[([^\[\]\n]*)\]")


def wide(c):
    return 0x81 <= c <= 0x9F or c >= 0xE0


def source_length(data):
    """0x800464B4: up to the first 0x1A."""
    i = 0
    while data[i] != EOF:
        i += 2 if wide(data[i]) else 1
    return i


def strip(data):
    """0x800458A8: [(byte, offset in data)] without comments, spaces, tabs and line ends."""
    out, i, n = [], 0, source_length(data)
    while i < n:
        c = data[i]
        if c == 0x0D:
            i += 2
        elif c in b"\t ":
            i += 1
        elif c == 0x2A:
            end = data.find(b"\r\n", i + 1)
            i = len(data) if end < 0 else end + 2
        else:
            for _ in range(2 if wide(c) else 1):
                out.append((data[i], i))
                i += 1
    return out


def number(s, i):
    """The game's atoi (0x8008E130) at s[i:], a leading 0 meaning octal; returns (value, index after the digits)."""
    j = i
    while j < len(s) and 0x30 <= s[j] <= 0x39:
        j += 1
    digits = s[i:j]
    base = 8 if digits[:1] == b"0" else 10
    value = 0
    for d in digits:
        if d - 0x30 >= base:
            break
        value = value * base + d - 0x30
    return value, j


def tokens(data):
    """The compiler's view of a source (0x80045A7C): [(kind, compiled bytes, first, last source offset)].

    kind: "text" for a two-byte character, "skip" for a byte the compiler drops, else the upper-case command letter."""
    pairs = strip(data)
    s = bytes(c for c, _ in pairs)
    at = [o for _, o in pairs]
    labels, i = [], 0
    while i < len(s):  # 0x800459A8
        c = s[i]
        if wide(c) or c in b"Ii":
            i += 2
        elif c in b"Ll":
            labels.append(s[i + 1:i + 5])
            i += 5
        else:
            i += 1

    out, i = [], 0

    def args(k, widths):
        code = b""
        for w in widths:
            v, k = number(s, k)
            code += (v & (1 << 8 * w) - 1).to_bytes(w, "big")
            last = k
            k += 1  # the comma
        return code, last

    while i < len(s):
        first, c = i, s[i]
        if wide(c):
            kind, code, i = "text", s[i:i + 2], i + 2
        else:
            op = bytes([c]).upper()
            kind, i = op.decode("latin-1"), i + 1
            if op in ARGS:
                code = op
                if ARGS[op]:
                    more, i = args(i, [ARGS[op]])
                    code += more
            elif op in b"CH":
                more, i = args(i, [1, 1, 1])
                code = op + more
            elif op == b"V":
                start, i = number(s, i)
                end, i = number(s, i + 1)
                code = op + start.to_bytes(4, "big") + (end - start & 0xFFFF).to_bytes(2, "big")
            elif op in b"JB":
                code = op
                for _ in range(1 if op == b"J" else 3):
                    name = s[i:i + 4]
                    if op == b"B" and name == b"----":
                        code, i = code + b"\xff", i + 4
                    elif name in labels:
                        code, i = code + bytes([labels.index(name)]), i + 4
            elif op == b"L":
                code, i = s[i:i + 4], i + 4
            else:
                kind, code = "skip", b""
        out.append((kind, code, at[first], at[min(i, len(s)) - 1]))
    return out, labels


def compile_source(data):
    """The bytes the game leaves at 0x8015CA78: label count, a 4-byte offset per label, then the code."""
    toks, labels = tokens(data)
    code, offsets = b"", []
    for kind, part, _, _ in toks:
        if kind == "L":
            offsets.append(len(code))
        else:
            code += part
    return bytes([len(offsets)]) + b"".join(o.to_bytes(4, "little") for o in offsets) + code


class Box:
    """One T...E of a source. body: (start, end) offsets of what stands between the T and the E."""

    def __init__(self, n, start):
        self.n, self.start, self.end, self.toks, self.choice = n, start, start, [], False


def boxes(data):
    toks, _ = tokens(data)
    found, box = [], None
    for kind, code, first, last in toks:
        if box:
            if kind == "E":
                box.end = first
                found.append(box)
                box = None
            else:
                box.toks.append((kind, code, first, last))
        elif kind == "T":
            box = Box(len(found) + 1, last + 1)
        elif kind == "B" and found:
            found[-1].choice = True
    if box:
        raise ValueError(f"box {box.n} has no E")
    return found


def decode(data, box):
    """A box in the repo's text format."""
    out, typo = "", False
    for kind, code, first, last in box.toks:
        if kind == "text":
            out += code.decode("cp932")
        elif kind == "R":
            out += "[n]"
        else:
            source = re.sub(r"\s", "", data[first:last + 1].decode("cp932"))
            if kind == "skip" and typo:  # one bracket for a run of dropped characters: [!!]
                out = out[:-1] + source + "]"
            else:
                out += f"[{source}]"
        typo = kind == "skip"
    return out


def is_typo(token):
    """A bracket that does nothing in a box: English may leave it out."""
    return not re.fullmatch(r"\[(n|X|[SM]\d+|W\d*|V\d+,\d+|C\d+,\d+,\d+)\]", token)


# ASCII letters are commands and spaces are dropped, so English goes in as the font's full-width characters.
WIDE = {c: c + 0xFEE0 for c in range(0x21, 0x7F)} | {0x20: 0x3000, 0x22: 0x201D, 0x27: 0x2019, 0x5C: 0xFF3C, 0x7E: 0xFF5E}


def widen(text):
    return "".join(p if i % 2 else p.translate(WIDE) for i, p in enumerate(re.split(r"(\[[^\[\]\n]*\])", text)))


def encode(text):
    """The repo's text format -> source bytes between T and E. Half-width katakana can't be drawn: an error."""
    out = b""
    for i, part in enumerate(TOKEN.split(widen(text))):
        if i % 2:
            out += b"R" if part == "n" else part.encode("ascii")
        elif re.search("[\x00-\x7f\uff61-\uff9f]", part):
            raise ValueError(f"half-width character in {part!r}")
        else:
            out += part.encode("cp932")
    return out


SPEAKER = re.compile(r"(?:\[[^\]]*\])*([^「」『』（）\[\]\u3000。、…！？]{1,10})(?:\[[^\]]*\])*「")


def speaker(text):
    """The name before 「 at the start of a box, or ""."""
    m = SPEAKER.match(text)
    return m[1] if m else ""


def notes(data, start, end):
    """The developers' own notes (after a *) between two offsets, and text they left outside any box (never shown)."""
    out = []
    for line in data[start:end].decode("cp932", "replace").split("\r\n"):
        live, _, note = line.partition("*")
        stray = "".join(re.findall(r"[^\x00-\x7f]+", live))
        out += [f"not shown: {stray}"] if stray.strip("\u3000") else []
        note = note.strip(" \t\u3000-*")
        out += [note] if re.search(r"[^\x00-\x7f]", note) else []  # commands switched off say nothing to a translator
    return out


def rebuild(data, texts, encode=encode):
    """The source with boxes replaced: texts = {box number: text in the repo's format}. Everything else stays.
    encode: vwf.Codec.encode for the build, full-width characters by default."""
    out, at = b"", 0
    for box in boxes(data):
        if box.n in texts:
            out += data[at:box.start] + encode(texts.pop(box.n))
            at = box.end
    if texts:
        raise ValueError(f"no such box: {sorted(texts)}")
    return out + data[at:]


def files():
    """{"S_01A": "STORY1/S_01A.DAT"}, in story order; not the empty S_08B."""
    return {p.stem: p.relative_to(TREE).as_posix() for p in sorted(TREE.glob("STORY*/*.DAT")) if boxes_in(p)}


def boxes_in(path):
    data = path.read_bytes()
    return EOF in data and len(boxes(data)) > 0


if __name__ == "__main__":
    source = (TREE / files()[sys.argv[1]]).read_bytes()
    for b in boxes(source):
        print(f"{b.n}{' choice' if b.choice else ''}\t{decode(source, b)}")
