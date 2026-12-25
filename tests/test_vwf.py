"""The proportional text engine: codes, word wrap, the assembled code (run in unicorn) and the patched EXE.

Unicorn has no load delay, so the assembled code is also checked instruction by instruction for a register used too early.
"""
import re
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import exetext  # noqa: E402
import extract  # noqa: E402
import marker  # noqa: E402
import story  # noqa: E402
import vwf  # noqa: E402
import windows  # noqa: E402

pytestmark = pytest.mark.skipif(not (story.TREE / exetext.NAME).is_file() or not vwf.ARMIPS.is_file(), reason="no disc or no armips")

LINE = ('Tatsui: "[S4]Well, now... [W30]it is about time \u2014 don\'t you think? One more row, then another one after it, '
        'so that the box has to scroll at least twice before it ends, and here is some more to be sure of it."[X]')
TABS = "Yes[x144]No[n]A[x20]b[x10]c"
GP, BUF, WIDTHS = 0x800C67FC, 0x801785C0, 0x80188788
RETURN = 0x801FF000


@pytest.fixture(scope="module")
def built():
    """(codec, EXE) with LINE in the story and everything else left Japanese."""
    exe = (story.TREE / exetext.NAME).read_bytes()
    codec = vwf.Codec([vwf.wrap(LINE), TABS])
    new, *rest = exetext.rebuild_english(exe, {}, codec, vwf.POOL)
    assert new == exe
    return codec, vwf.patch(exe, codec, *rest)


# ---- codes and wrapping
def test_every_character_and_pair_comes_back():
    text = "".join(vwf.GLYPH).replace("[", "").replace("]", "")
    for codec in (vwf.Codec([text]), vwf.Codec([])):
        assert codec.decode(codec.encode(text)) == text
    assert len(vwf.Codec(["abcd"]).encode("abcd")) == 4 and len(vwf.Codec([]).encode("abcd")) == 8


def test_kanji_and_commands_pass_through():
    raw = vwf.Codec([]).encode("三[n][x96][V12,34]")
    assert raw == "三".encode("cp932") + b"R" + bytes([0xF9, 0x40 + 48]) + b"V12,34"
    with pytest.raises(ValueError):
        vwf.Codec([]).encode("ａé\u0416\uff76")


def test_the_story_compiler_keeps_our_codes():
    """Codes must survive the game's own compiler (tools/story.py), whatever their second byte is."""
    texts = [vwf.wrap(LINE), "".join(vwf.GLYPH).replace("[", "").replace("]", "")]
    codec = vwf.Codec(texts)
    codec.codes |= {f"#{n}": n for n in range(len(codec.codes), vwf.CODES)}
    every = b"".join(codec.code(n) for n in range(vwf.CODES))
    assert story.compile_source(b"T" + every + b"E\x1a") == b"\0T" + every + b"E"


def test_wrap_keeps_the_words_and_the_limit():
    out = vwf.wrap(LINE)
    assert max(vwf.rows(out)) <= vwf.WIDTH and out.count("[n]") >= 3
    assert out.replace("[n]", " ").replace("  ", " ").replace("\u2014 ", "\u2014") == vwf.plain(LINE).replace("\u2014 ", "\u2014")
    with pytest.raises(ValueError):
        vwf.wrap("W" * 60)


def test_wrap_avoids_one_word_last_line():
    w = vwf.wrap("Morning, before assembly. The student council room.")
    assert w == "Morning, before assembly. The student[n]council room."
    assert max(vwf.rows(w)) <= vwf.WIDTH
    w2 = vwf.wrap("The file is damaged and can't be loaded. Start anyway?[n]Yes[x144]No")
    assert w2 == "The file is damaged and can't be loaded.[n]Start anyway?[n]Yes[x144]No"


def test_answers_keep_the_row_of_the_cursor():
    s = windows.exe_string("0x800110B4")
    assert exetext.layout(s, "Create it?[n]Yes[x144]No") == "Create it?[n][n]Yes[x144]No"
    with pytest.raises(ValueError):
        exetext.layout(s, "One[n]Two[n]Three[n]Yes[x144]No")
    e = next(e for e in windows.entries() if e["id"] == s.id)
    assert windows.fit(e, "Create it?[n]Yes[x144]No") == [] and windows.fit(e, "Create it? Yes No")


def test_marker_fits_every_box():
    for doc in marker.mark(extract.load()).values():
        for e in doc["entries"]:
            assert windows.fit(e) == [], (e["id"], e["en"])


# ---- the EXE
def test_only_the_hooks_change(built):
    old, new = (story.TREE / exetext.NAME).read_bytes(), built[1]
    changed = [i for i in range(len(old)) if old[i] != new[i]]
    spans = [(0x10, 0x20)] + [(a - vwf.EXE_BASE, b - vwf.EXE_BASE) for a, b in (
        (0x8001E73C, 0x8001E740), (0x8001E74C, 0x8001E754), (0x8001F488, 0x8001F490), (0x8001FAF4, 0x8001FAFC),
        (0x8001FC60, 0x8001FC68), (0x8001FE40, 0x8001FE48), (0x80072FA4, 0x80072FBC), (0x80072FE8, 0x80073000))]
    assert all(any(a <= i < b for a, b in spans) for i in changed)
    assert len(new) % 0x800 == 0 and int.from_bytes(new[0x1C:0x20], "little") == len(new) - 0x800


def test_strings_move_with_their_pointers():
    exe = (story.TREE / exetext.NAME).read_bytes()
    texts = {"0x80010D84": "What would you like to do today, with all of these long words?", "0x800C687C": "a longer string", "0x800C6890": "49"}
    codec = vwf.Codec()
    new, _, _, pool = exetext.rebuild_english(exe, texts, codec, vwf.POOL)
    s = windows.exe_string("0x80010D84")
    for ref in s.refs:
        at = int.from_bytes(new[ref - vwf.EXE_BASE:][:4], "little") - vwf.POOL
        assert pool[at:].startswith(codec.encode(vwf.wrap(texts[s.id])) + b"E")
    for ref in windows.exe_string("0x800C687C").refs:  # built by lui, addiu
        lui, addiu = struct.unpack("<II", new[ref - 4 - vwf.EXE_BASE:][:8])
        low = addiu & 0xFFFF
        at = ((lui & 0xFFFF) << 16) + (low - 0x10000 if low & 0x8000 else low)
        assert lui >> 16 == 0x3C04 and addiu >> 16 == 0x2484
        assert pool[at - vwf.POOL:].startswith(codec.encode("a longer string") + b"E")
    assert new[0x800C6890 - vwf.EXE_BASE:][:5] == codec.encode("49") + b"E"


def test_no_register_is_used_in_its_load_delay(built):
    from capstone import CS_ARCH_MIPS, CS_MODE_LITTLE_ENDIAN, CS_MODE_MIPS32, Cs
    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_LITTLE_ENDIAN)
    md.detail = True
    for name, base in (("boot.bin", vwf.EXE_BASE + 751616), ("body.bin", vwf.BODY)):
        code = {i.address: i for i in md.disasm((vwf.WORK / name).read_bytes(), base)}
        for at, i in code.items():
            if i.mnemonic not in ("lw", "lh", "lhu", "lb", "lbu"):
                continue
            target = i.op_str.split(",")[0]
            after = {at + 4}
            if (before := code.get(at - 4)) and before.mnemonic[0] in "bj":  # the load is in a delay slot
                after = {at + 4} if before.mnemonic[0] == "b" and before.mnemonic != "b" else set()
                after |= {int(x, 16) for x in re.findall(r"0x8[0-9a-f]{7}", before.op_str)}
            for a in after & set(code):
                ops = code[a].op_str.split(", ")
                stores = code[a].mnemonic in ("sw", "sh", "sb", "beq", "bne", "beqz", "bnez", "jr", "blez", "bgtz", "bgez", "bltz")
                read = ops if stores else ops[1:]
                assert not any(re.search(re.escape(target) + r"\b", o) for o in read), f"{at:#x} {i.mnemonic} {i.op_str}"


# ---- the code, run
class Machine:
    def __init__(self, exe):
        import faulthandler
        faulthandler.disable()  # pytest's handler reports the page faults unicorn handles itself
        import unicorn
        from unicorn import mips_const as m
        self.m, self.uc = m, unicorn.Uc(unicorn.UC_ARCH_MIPS, unicorn.UC_MODE_MIPS32 | unicorn.UC_MODE_LITTLE_ENDIAN)
        self.uc.mem_map(0, 0x200000)
        self.write(0x80010000, exe[0x800:])
        self.write(0xA0, struct.pack("<II", 0x03E00008, 0))                     # the console's function table: return
        self.write(0x8008E120, struct.pack("<II", 0x03E00008, 0x2402FFFF))      # no BIOS font: "no such glyph"
        self.write(vwf.BODY - 0x100, b"\xA5" * 0x100)
        self.run(int.from_bytes(exe[0x10:0x14], "little"), until=0x8008E054)

    def write(self, a, data):
        self.uc.mem_write(a & 0x1FFFFFFF, bytes(data))

    def read(self, a, n):
        return bytes(self.uc.mem_read(a & 0x1FFFFFFF, n))

    def half(self, a):
        return int.from_bytes(self.read(a, 2), "little")

    def put(self, a, v, size=2):
        self.write(a, v.to_bytes(size, "little"))

    def run(self, at, a0=0, until=RETURN):
        r, saved = self.uc.reg_write, range(self.m.UC_MIPS_REG_S0, self.m.UC_MIPS_REG_S7 + 1)
        for reg in saved:
            r(reg, 0x1234 + reg)
        r(self.m.UC_MIPS_REG_GP, GP)
        r(self.m.UC_MIPS_REG_SP, 0x801FF800)
        r(self.m.UC_MIPS_REG_RA, RETURN)
        r(self.m.UC_MIPS_REG_A0, a0)
        self.uc.emu_start(at, until, count=20_000_000)
        assert self.uc.reg_read(self.m.UC_MIPS_REG_PC) & 0xFFFFFFFF == until
        assert self.uc.reg_read(self.m.UC_MIPS_REG_SP) & 0xFFFFFFFF == 0x801FF800
        assert [self.uc.reg_read(reg) for reg in saved] == [0x1234 + reg for reg in saved]

    def open_box(self, text, portrait=0):
        self.write(0x801F0000, text)
        self.write(GP + 0x304, struct.pack("<II", 0x801F0000, 0x801F0000))
        self.put(GP + 0x30, portrait, 4)
        for a, v in ((0x38, 1), (0x3A, 0), (0x3C, 48 if portrait else 0), (0x3E, 0), (0x28, 0), (0x2E, 0), (0x20, 0)):
            self.put(GP + a, v)
        for i in range(6):
            self.put(WIDTHS + 0x24 * i, 0)
            self.write(WIDTHS + 0x24 * i + 7, [16 * i])


def picture(text, start=0, lines=256):
    """The pixels {(x, y)} that a text should set, 32 lines a row."""
    out, row, pen = set(), 0, start
    for token, p in vwf.pieces(text):
        if token:
            if p == "n":
                row, pen = row + 1, start
            elif p[0] == "x":
                pen = max(pen, int(p[1:]))
            continue
        for c in p:
            adv, bits = vwf.GLYPH[c]
            out |= {(pen + b, row * 32 + y) for y, line in enumerate(bits) for b in range(16) if line >> (15 - b) & 1}
            pen += adv
    return out


def box_pixels(raw):
    """Pixels of the text box buffer, the strips joined: row n at line 32 n."""
    out = set()
    for y in range(256):
        for x in range(144):
            if raw[y * 72 + x // 2] >> (x % 2 * 4) & 15:
                right = y % 32 >= 16
                out.add((x + 144 * right, y - 16 * right))
    return out


@pytest.mark.parametrize("portrait", [0, 3])
@pytest.mark.parametrize("text", [LINE, TABS])
def test_raster_draws_and_reveal_uncovers_the_same_text(built, text, portrait):
    codec, exe = built
    start = 48 if portrait else 0
    shown = vwf.wrap(text, vwf.WIDTH - start) if text == LINE else text
    bare = re.sub(r"\[[^nx\]][^\]]*\]", "", shown)
    m = Machine(exe)
    m.write(BUF, b"\x55" * 0x4800)  # what the last box left
    m.open_box(codec.encode(bare) + b"E", portrait)
    for _ in range(100):
        m.run(0x8001E74C)
        if m.half(GP + 0x38) == 0:
            break
    assert m.half(GP + 0x20) == 1
    assert box_pixels(m.read(BUF, 0x4800)) == picture(bare, start)

    # reveal: one call a character; rows change at R in the game's own code, which only shifts the widths
    row_ends = vwf.rows(bare)
    encoded = codec.encode(bare.split("[n]")[0])
    for _ in range(len(encoded) // 2):
        m.run(0x8001F488, until=0x8001F730)
    left, right = m.half(WIDTHS), m.half(WIDTHS + 0x24)
    if text == LINE:
        blank = vwf.width(" ") if bare.split("[n]")[0].endswith(" ") else 0
        assert start + left + right == start + row_ends[0] + blank
    assert left <= 144 - start and (right == 0 or left == 144 - start)


def test_reveal_wraps_and_scrolls_like_the_raster(built):
    """No R in the text: raster and reveal must break the rows at the same characters."""
    codec, exe = built
    text = codec.encode(re.sub(r"\[[^\]]*\]", "", LINE + LINE[:90]))
    m = Machine(exe)
    m.open_box(text + b"E")
    while m.half(GP + 0x38):
        m.run(0x8001E74C)
    ends, m2 = [], Machine(exe)
    m2.open_box(text + b"E")
    last = 0
    for _ in range(len(text) // 2):
        before = [m2.half(WIDTHS + 0x24 * i) for i in range(6)]
        m2.run(0x8001F488, until=0x8001F730)
        row = m2.half(GP + 0x28)
        if row != last:
            slot = min(last, 2)
            ends.append(before[2 * slot] + before[2 * slot + 1])
            last = row
    slot = min(last, 2)
    assert last == m.half(GP + 0x3A) and last >= 3
    assert m2.half(WIDTHS + 0x48 * slot) + m2.half(WIDTHS + 0x48 * slot + 0x24) == m.half(GP + 0x3C)
    assert m2.read(WIDTHS + 7, 1)[0] == 32 * (last - 2)     # the first sprite shows the third row from the end
    assert max(ends) <= vwf.WIDTH


def test_fixed_layouts(built):
    """Move list (two fields and a second row), save menu, credits: each into its own buffer format."""
    codec, exe = built
    m = Machine(exe)
    m.write(0x8008FEF8, struct.pack("<II", 0x03E00008, 0))  # the upload
    m.write(0x801F0000, codec.encode("Blow[x128]Knuckle[n]Wing") + b"E")
    m.run(0x8001FAF4, 0x801F0000)
    want = {(x, y // 32 * 16 + y % 32) for x, y in picture("Blow[x128]Knuckle[n]Wing")}
    raw = m.read(BUF, 0x2000)
    assert {(i % 256, i // 256) for i, v in enumerate(raw) if v} == want and set(raw) == {0, 1}

    m.write(vwf.SAVE_TEXT, codec.encode("Save[n][n][n][n]Title") + b"E")
    m.run(0x8001FC60, 0x801F0000)
    raw = m.read(BUF, 0x5000)
    assert {(i % 256, i // 256) for i, v in enumerate(raw) if v} == \
        {(x, y // 32 * 16 + y % 32) for x, y in picture("Save[n][n][n][n]Title")}

    m.write(0x801F0000, codec.encode("[x100]Staff[n][n]Name") + b"E")
    m.put(0x800AEE38 + 8, 0x801F0000, 4)
    m.write(BUF, b"\x55" * 0x8000)
    m.run(0x8001FE40, 2)
    raw = m.read(BUF, 0x8000)
    assert {(i % 128 * 2 + k, i // 128) for i, v in enumerate(raw) for k in (0, 1) if v >> 4 * k & 15} == \
        {(x, y // 32 * 16 + y % 32) for x, y in picture("[x100]Staff[n][n]Name")}


def test_boot_moves_the_engine_and_nothing_else(built):
    codec, exe = built
    m = Machine(exe)
    body = exe[751616 + vwf.BOOT_SIZE:]
    assert m.read(vwf.BODY, len(body)) == body and vwf.BODY + len(body) <= vwf.BODY_END
    assert m.read(vwf.BODY - 0x100, 0x100) == b"\xA5" * 0x100
    assert m.read(vwf.PAIRS, vwf.CODES * 2) == codec.tables()[vwf.PAIRS - vwf.ADV:]
