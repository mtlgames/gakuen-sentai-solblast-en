"""The English text engine: font, two-letter codes, word wrap, and the patched EXE (asm/engine.asm, docs/re/vwf.md).

    python -X utf8 tools/vwf.py "text" [WIDTH]     wrap a line for a box and print each row with its width in px

Every text character is two bytes for the game. Codec gives a pair of letters one such code (leads 0xEB-0xF8, unused by the
BIOS kanji ROM), so English takes about the bytes and the reveal time of the Japanese. [x96] in a text moves the pen to pixel 96
of the row (even numbers). Rows are broken here, at spaces, so script/ needs no [n] where a line is merely long.
"""
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import story  # noqa: E402

FONTS = [ROOT / "fonts/ark12.txt", ROOT / "fonts/extra.txt"]  # docs/fonts.md
ASM = ROOT / "asm/engine.asm"
WORK = ROOT / "work/asm"
ARMIPS = ROOT / "tools/armips/armips.exe"

WIDTH = 288                 # a text box row
TOP = 2                     # the font's first line inside the 16 lines of a row
SAME = {"\u201c": '"', "\u201d": '"', "\u2018": "'", "\u2019": "'", "\u2026": "...", "\u2014": "\u2014"}

LEADS, TRAILS = range(0xEB, 0xF9), range(0x40, 0x100)
CODES = len(LEADS) * len(TRAILS)
TAB = 0xF9

EXE_BASE = 0x8000F800
BOOT_SIZE = 0x80
BODY = 0x8019B000           # free RAM (docs/re/debug-tool.md); the string viewer uses the 16 KB below
BODY_END = 0x801E8000
ADV = BODY + 0xA00
GLYPHS = ADV + 0x80
PAIRS = GLYPHS + 0x80 * 32
MOVES = PAIRS + CODES * 2
MOVE_SHIFT = 7              # bytes in one record of the battle move list: 1 << 7
MOVE_RECORDS = 20
KARIN = 18                  # records 18 and 19 are a table of their own in the original
SAVE_TEXT = MOVES + (MOVE_RECORDS << MOVE_SHIFT)  # the save menu's labels: the game's own copy of them has a fixed size
SAVE_SIZE = 0x200
POOL = SAVE_TEXT + SAVE_SIZE

# Expected original bytes at every fixed hook site in asm/engine.asm and the PS-X EXE header.
HOOK_ORIG = {
    0x8001E73C: bytes.fromhex("03006330"),
    0x8001E74C: bytes.fromhex("58ffbd279c00b1af"),
    0x8001F488: bytes.fromhex("2e00829728008387"),
    0x8001FAF4: bytes.fromhex("d0febd272401b3af"),
    0x8001FC60: bytes.fromhex("d0febd272401b3af"),
    0x8001FE40: bytes.fromhex("58ffbd279000b0af"),
    0x80072FA4: bytes.fromhex("402002002120820000210400212082000b80023c60ff4224"),
    0x80072FE8: bytes.fromhex("402002002120820000210400212082000b80023cecfb4224"),
}
HEADER_ORIG = {
    0x10: bytes.fromhex("54e00880"),  # original entry point (0x8008E054)
    0x1C: bytes.fromhex("00700b00"),  # original text load size (0xB7000)
}


def load_font():
    """{char: (advance, [16 rows of 16-bit pixels, leftmost in bit 15])}"""
    font, char = {}, None
    for line in "".join(f.read_text(encoding="utf-8") for f in FONTS).splitlines():
        if line.startswith("= "):
            char, adv = line[2], int(line[4:])
            font[char] = (adv, [0] * TOP)
        else:
            font[char][1].append(int(line.replace(".", "0").replace("#", "1").ljust(16, "0"), 2))
    return {c: (a, rows + [0] * (16 - len(rows))) for c, (a, rows) in font.items()}


GLYPH = load_font()


def plain(text):
    """Typographic quotes and dots as the font has them."""
    return "".join(SAME.get(c, c) for c in text)


def width(char):
    return GLYPH[char][0] if char in GLYPH else 16


def pieces(text):
    """[(is a token, text)] of a string in the repo's format."""
    return [(i % 2 == 1, p) for i, p in enumerate(story.TOKEN.split(plain(text))) if p or i % 2]


def rows(text):
    """The width in px of each row of a string, trailing blanks not counted."""
    out, pen, ink = [], 0, 0
    for token, p in pieces(text):
        if token and p == "n":
            out.append(ink)
            pen = ink = 0
        elif token and re.fullmatch(r"x\d+", p):
            pen = max(pen, int(p[1:]))
        elif not token:
            for c in p:
                pen += width(c)
                ink = ink if c in " \u3000" else pen
    return out + [ink]


def _wrap_para(text, limit):
    """Wrap one paragraph (no [n] or [xN]) at spaces/em-dashes, avoiding a one-word last line when it fits."""
    items = []  # [(gap, word, w)]
    gap, word, w = "", "", 0

    def push():
        nonlocal gap, word, w
        if w:
            if w > limit:
                raise ValueError(f"wider than {limit} px: {word}")
            items.append((gap, word, w))
            gap = ""
        elif word:
            # standalone trailing token(s) with zero width: attach to previous word or keep as empty-width item
            if items:
                g0, wd0, w0 = items[-1]
                items[-1] = (g0, wd0 + word, w0)
            else:
                items.append((gap, word, 0))
                gap = ""
        word, w = "", 0

    for token, p in pieces(text):
        if token:
            word += f"[{p}]"
        else:
            for c in p:
                if c == " ":
                    push()
                    gap += c
                else:
                    word, w = word + c, w + width(c)
                    if c == "\u2014":
                        push()
    push()
    if not items:
        return gap

    # Greedy line breaking
    lines = []  # [[(gap, word, w), ...]]
    cur, pen = [], 0
    for g, wd, ww in items:
        sp = sum(map(width, g))
        if cur and pen + sp + ww > limit:
            lines.append(cur)
            cur, pen = [("", wd, ww)], ww
        else:
            if cur:
                cur.append((g, wd, ww))
                pen += sp + ww
            else:
                cur.append((g, wd, ww))
                pen += sp + ww
    if cur:
        lines.append(cur)

    # Widow avoidance: if the last line has a single word, pull the last word of the previous line down when it fits
    # and doesn't strand a single word (or speaker tag) on the previous line.
    if len(lines) >= 2 and len(lines[-1]) == 1 and len(lines[-2]) >= 3:
        prev, last = lines[-2], lines[-1]
        mg, mwd, mw = prev[-1]
        _, lwd, lw = last[0]
        join_gap = "" if mwd.endswith("\u2014") else " "
        if mw + sum(map(width, join_gap)) + lw <= limit:
            prev.pop()
            lines[-1] = [("", mwd, mw), (join_gap, lwd, lw)]

    return "[n]".join("".join(g + wd for g, wd, _ in line) for line in lines)


def _wrap_greedy(text, limit):
    """Single-pass greedy wrap for paragraphs with explicit [xN] pixel tabs."""
    res, pen, gap, word, w = "", 0, "", "", 0

    def flush():
        nonlocal res, pen, gap, word, w
        if w:
            space = sum(map(width, gap))
            if w > limit:
                raise ValueError(f"wider than {limit} px: {word}")
            if pen + space + w > limit and pen:
                res, pen = res + "[n]", 0
            else:
                res, pen = res + gap, pen + space
            gap = ""
        res, pen, word, w = res + word, pen + w, "", 0

    for token, p in pieces(text):
        if token and (p == "n" or re.fullmatch(r"x\d+", p)):
            flush()
            res, gap = res + f"[{p}]", ""
            pen = 0 if p == "n" else max(pen, int(p[1:]))
        elif token:
            word += f"[{p}]"
        else:
            for c in p:
                if c == " ":
                    flush()
                    gap += c
                else:
                    word, w = word + c, w + width(c)
                    if c == "\u2014":
                        flush()
    flush()
    return res


def wrap(text, limit=WIDTH):
    """Break rows at spaces (or after a dash) so that none is wider than limit. A word wider than a row is an error."""
    parts = plain(text).split("[n]")
    return "[n]".join(_wrap_greedy(p, limit) if re.search(r"\[x\d+\]", p) else _wrap_para(p, limit) for p in parts)


class Codec:
    """Codes for the letters and pairs that a set of wrapped texts needs, the commonest pairs first."""

    def __init__(self, texts=()):
        count = Counter()
        for t in texts:
            for token, p in pieces(t):
                if not token:
                    for run in self.runs(p):
                        count.update(run[i:i + 2] for i in range(0, len(run) - 1, 2))
        self.glyphs = {c: i + 1 for i, c in enumerate(GLYPH)}  # 0 = nothing
        self.wanted = len(count)
        pairs = sorted(count, key=lambda p: (-count[p], p))[:CODES - len(GLYPH)]
        self.codes = {p: i for i, p in enumerate(list(GLYPH) + sorted(pairs))}

    @staticmethod
    def runs(text):
        """Stretches of our font's characters."""
        return re.findall("[" + re.escape("".join(GLYPH)) + "]+", text)

    @staticmethod
    def code(n):
        return bytes([LEADS[n // len(TRAILS)], TRAILS[n % len(TRAILS)]])

    def encode(self, text):
        """The repo's text format -> the bytes the game reads. A character neither font has is an error."""
        out = b""
        for token, p in pieces(text):
            if token:
                if m := re.fullmatch(r"x(\d+)", p):
                    x = int(m[1])
                    if x % 2 or x > 2 * (0xFF - 0x40):
                        raise ValueError(f"[{p}]: even numbers up to {2 * (0xFF - 0x40)}")
                    out += bytes([TAB, 0x40 + x // 2])
                else:
                    out += b"R" if p == "n" else p.encode("ascii")
                continue
            i = 0
            while i < len(p):
                if p[i:i + 2] in self.codes and len(p) > i + 1:
                    out, i = out + self.code(self.codes[p[i:i + 2]]), i + 2
                elif p[i] in GLYPH:
                    out, i = out + self.code(self.codes[p[i]]), i + 1
                else:
                    kanji = p[i].encode("cp932", "replace")
                    if len(kanji) != 2 or not (0x81 <= kanji[0] < 0xEB) or p[i] in SAME:
                        raise ValueError(f"no glyph for {p[i]!r} in {text!r}")
                    out, i = out + kanji, i + 1
        return out

    def decode(self, raw):
        """What the game draws for these bytes: letters, [n], [x..]. For the tests."""
        back, out, i = {v: k for k, v in self.codes.items()}, "", 0
        while i < len(raw):
            c = raw[i]
            if c == TAB:
                out += f"[x{(raw[i + 1] - 0x40) * 2}]"
            elif c in LEADS:
                out += back[(c - LEADS[0]) * len(TRAILS) + raw[i + 1] - TRAILS[0]]
            elif story.wide(c):
                out += raw[i:i + 2].decode("cp932")
            else:
                out, i = out + ("[n]" if c == 0x52 else chr(c)), i - 1
            i += 2
        return out

    def tables(self):
        """ADV, GLYPHS and PAIRS as the engine reads them."""
        adv, bits = bytearray(0x80), bytearray(0x80 * 32)
        for c, n in self.glyphs.items():
            adv[n] = GLYPH[c][0]
            bits[n * 32:n * 32 + 32] = b"".join(r.to_bytes(2, "big") for r in GLYPH[c][1])
        pairs = bytearray(CODES * 2)
        for p, n in self.codes.items():
            pairs[n * 2:n * 2 + 2] = bytes([self.glyphs[c] for c in p]).ljust(2, b"\0")
        return bytes(adv + bits + pairs)


def patch(exe, codec, moves, save, pool, writes=None):
    """The EXE with the engine: hooks, and font, codes, move records, save menu labels and string pool appended.

    The disc's loader puts the appended part at the end of the image, over variables the game clears at start; a stub that
    runs first moves it to BODY. When writes is a list, every EXE write is logged as (offset, orig_bytes, new_bytes, writer)."""
    if not ARMIPS.is_file():
        sys.exit("missing tools/armips: restore it with the skill's fetch_emu.py armips")
    for at, want in HOOK_ORIG.items():
        off = at - EXE_BASE
        if exe[off:off + len(want)] != want:
            raise ValueError(f"hook site {at:#x}: expected {want.hex()}, got {exe[off:off + len(want)].hex()}")
    for off, want in HEADER_ORIG.items():
        if exe[off:off + len(want)] != want:
            raise ValueError(f"EXE header {off:#x}: expected {want.hex()}, got {exe[off:off + len(want)].hex()}")
    boot = EXE_BASE + len(exe)
    records = b"".join(m.ljust(1 << MOVE_SHIFT, b"\0") for m in moves)
    if len(moves) != MOVE_RECORDS or len(records) != MOVE_RECORDS << MOVE_SHIFT:
        raise ValueError(f"battle move list: a record is longer than {1 << MOVE_SHIFT} bytes")
    if len(save) > SAVE_SIZE:
        raise ValueError(f"save menu labels: {len(save)} bytes, room for {SAVE_SIZE}")
    data = codec.tables() + records + save.ljust(SAVE_SIZE, b"\0") + pool
    size = -(-(ADV - BODY + len(data)) // 0x800) * 0x800 - BOOT_SIZE  # stub and body fill whole sectors
    size += 0x800 if size < ADV - BODY + len(data) else 0
    if BODY + size > BODY_END:
        raise ValueError(f"{BODY + size - BODY_END} bytes too many for the free RAM")
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "in.exe").write_bytes(exe)
    names = {"BOOT": boot, "BOOT_SIZE": BOOT_SIZE, "BODY": BODY, "BODY_SIZE": size, "ADV": ADV, "GLYPHS": GLYPHS, "PAIRS": PAIRS,
             "SAVE_TEXT": SAVE_TEXT, "MOVES": MOVES, "MOVES_KARIN": MOVES + (KARIN << MOVE_SHIFT), "MOVE_SHIFT": MOVE_SHIFT}
    files = {"EXE_IN": "in.exe", "EXE_OUT": "out.exe", "BOOT_BIN": "boot.bin", "BODY_BIN": "body.bin"}
    (WORK / "layout.inc").write_text(
        "".join(f"{k} equ {v:#x}\n" for k, v in names.items())
        + "".join(f'{k} equ "work/asm/{v}"\n' for k, v in files.items()), encoding="ascii")
    r = subprocess.run([str(ARMIPS), ASM.relative_to(ROOT).as_posix(), "-erroronwarning", "-sym", "work/asm/engine.sym"],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode or r.stdout.strip() or r.stderr.strip():
        raise RuntimeError(f"armips: {r.stdout}{r.stderr}")
    out = bytearray((WORK / "out.exe").read_bytes())
    code = (WORK / "body.bin").read_bytes().ljust(ADV - BODY, b"\0")
    appended = ((WORK / "boot.bin").read_bytes() + code + data).ljust(BOOT_SIZE + size, b"\0")
    out += appended
    if len(out) % 0x800:
        raise RuntimeError("the EXE must fill whole sectors")
    out[0x10:0x14] = boot.to_bytes(4, "little")                 # entry point
    out[0x1C:0x20] = (len(out) - 0x800).to_bytes(4, "little")   # bytes to load
    if writes is not None:
        for at, want in HOOK_ORIG.items():
            off = at - EXE_BASE
            writes.append((off, want, bytes(out[off:off + len(want)]), f"hook:{at:#x}"))
        writes.append((0x10, HEADER_ORIG[0x10], bytes(out[0x10:0x14]), "header:entry"))
        writes.append((0x1C, HEADER_ORIG[0x1C], bytes(out[0x1C:0x20]), "header:size"))
        writes.append((len(exe), b"\xff" * len(appended), appended, "vwf:append"))
    return bytes(out)


if __name__ == "__main__":
    lines = wrap(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else WIDTH)
    for line, px in zip(lines.split("[n]"), rows(lines)):
        print(f"{px:4} {line}")
