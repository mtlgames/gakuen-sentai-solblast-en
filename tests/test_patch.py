"""Phase 7 build integrity checks: EXE romdiff, hook branch safety, pointer/relocation completeness,
leftover-Japanese scan of the built files, full disc leaf diff, and docs/polish.md ticked.

Needs the unpacked disc, armips and mkpsxiso (except the polish check); skipped in a clone without them.
"""
import re
import struct
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import exetext  # noqa: E402
import extract  # noqa: E402
import gfx  # noqa: E402
import romdiff  # noqa: E402
import story  # noqa: E402
import vwf  # noqa: E402

HAS_BUILD = (
    build.CUE.is_file()
    and build.MKPSXISO.is_dir()
    and (story.TREE / exetext.NAME).is_file()
    and vwf.ARMIPS.is_file()
)
DOC_HOOKS = [
    (0x8001E73C, 0x8001E740),
    (0x8001E74C, 0x8001E754),
    (0x8001F488, 0x8001F490),
    (0x8001FAF4, 0x8001FAFC),
    (0x8001FC60, 0x8001FC68),
    (0x8001FE40, 0x8001FE48),
    (0x80072FA4, 0x80072FBC),
    (0x80072FE8, 0x80073000),
]


def is_sjis_jp(b0, b1):
    c = (b0 << 8) | b1
    kana = 0x829F <= c <= 0x82F1 or 0x8340 <= c <= 0x8396
    kanji = (0x889F <= c <= 0x9FFC or 0xE040 <= c <= 0xEAA4) and 0x40 <= b1 <= 0xFC and b1 != 0x7F
    return kana or kanji


def ram_to_file(addr, orig_len):
    if vwf.EXE_BASE <= addr < vwf.EXE_BASE + orig_len:
        return addr - vwf.EXE_BASE
    if vwf.BODY <= addr < vwf.BODY_END:
        return orig_len + vwf.BOOT_SIZE + (addr - vwf.BODY)
    raise AssertionError(f"address out of EXE/BODY range: {addr:#x}")


@pytest.fixture(scope="module")
def built_edits():
    if not HAS_BUILD:
        pytest.skip("no dump, unpacked disc, armips, or mkpsxiso")
    return build.edits()


def test_polish_list_is_ticked():
    text = (ROOT / "docs/polish.md").read_text(encoding="utf-8")
    unticked = re.findall(r"^- \[ \] .+", text, re.M)
    assert unticked == [], f"unticked polish items: {unticked[:5]}"


@pytest.mark.skipif(not HAS_BUILD, reason="no dump, unpacked disc, armips, or mkpsxiso")
def test_exe_romdiff_only_allowed_ranges(built_edits):
    orig = (story.TREE / exetext.NAME).read_bytes()
    new = built_edits[exetext.NAME]

    # Assemble asm/engine.asm onto all-00 and all-FF images to prove the exact hook spans it touches.
    def asm_touch(fill):
        vwf.WORK.mkdir(parents=True, exist_ok=True)
        (vwf.WORK / "in.exe").write_bytes(bytes([fill]) * len(orig))
        names = {
            "BOOT": vwf.EXE_BASE + len(orig), "BOOT_SIZE": vwf.BOOT_SIZE, "BODY": vwf.BODY, "BODY_SIZE": 0x800,
            "ADV": vwf.ADV, "GLYPHS": vwf.GLYPHS, "PAIRS": vwf.PAIRS, "SAVE_TEXT": vwf.SAVE_TEXT,
            "MOVES": vwf.MOVES, "MOVES_KARIN": vwf.MOVES + (vwf.KARIN << vwf.MOVE_SHIFT), "MOVE_SHIFT": vwf.MOVE_SHIFT,
        }
        files = {"EXE_IN": "in.exe", "EXE_OUT": "out.exe", "BOOT_BIN": "boot.bin", "BODY_BIN": "body.bin"}
        (vwf.WORK / "layout.inc").write_text(
            "".join(f"{k} equ {v:#x}\n" for k, v in names.items())
            + "".join(f'{k} equ "work/asm/{v}"\n' for k, v in files.items()), encoding="ascii")
        r = subprocess.run([str(vwf.ARMIPS), vwf.ASM.relative_to(ROOT).as_posix(), "-erroronwarning"],
                           cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        out = (vwf.WORK / "out.exe").read_bytes()
        return {i for i, b in enumerate(out) if b != fill}

    touched = asm_touch(0x00) | asm_touch(0xFF)
    doc_hook_bytes = {i for a, b in DOC_HOOKS for i in range(a - vwf.EXE_BASE, b - vwf.EXE_BASE)}
    assert touched == doc_hook_bytes

    allowed = [
        range(0x10, 0x14),                          # PS-X EXE entry point
        range(0x1C, 0x20),                          # PS-X EXE text load size
        range(len(orig), len(new)),                 # appended boot stub + engine + font + pool
    ]
    # Text ranges (docs/re/exe-text.md)
    allowed += [range(a, b) for a, b, _ in exetext.REGIONS]
    # Pointer tables (docs/re/exe-text.md)
    allowed += [range(a - vwf.EXE_BASE, b - vwf.EXE_BASE) for a, b, _ in exetext.TABLES]
    # Direct lui/addiu refs for relocatable code-addressed strings
    for addr, (box, refs) in exetext.CODE_REFS.items():
        if box not in ("save_menu", "system_title", "battle_move_cells"):
            for ref in refs:
                allowed += [range(ref - 4 - vwf.EXE_BASE, ref - 2 - vwf.EXE_BASE),
                            range(ref - vwf.EXE_BASE, ref + 2 - vwf.EXE_BASE)]
    # Save menu sprite layout (docs/re/vwf.md)
    for at, (x, u, v, w) in exetext.save_sprites().items():
        for i, val in ((0, x), (2, u), (3, v), (4, w)):
            if val is not None:
                allowed.append(range(at + 2 * i - vwf.EXE_BASE, at + 2 * i + 2 - vwf.EXE_BASE))
    # Engine hooks (docs/re/vwf.md)
    allowed += [range(a - vwf.EXE_BASE, b - vwf.EXE_BASE) for a, b in DOC_HOOKS]
    # Graphics sprite tables (docs/re/graphics.md)
    allowed += [
        range(0x800AA3D6 - vwf.EXE_BASE, 0x800AA3D6 + 4 - vwf.EXE_BASE),
        range(gfx.HERO_TABLE - vwf.EXE_BASE, gfx.HERO_TABLE + 6 * len(gfx.HEROES) - vwf.EXE_BASE),
        range(gfx.ENEMY_TABLE - vwf.EXE_BASE, gfx.ENEMY_TABLE + 28 * gfx.ENEMY_ROWS - vwf.EXE_BASE),
    ]

    errs, ok = romdiff.check(orig, new, allowed, [])
    assert errs == [], "\n".join(errs[:20])
    assert ok > 0


@pytest.mark.skipif(not HAS_BUILD, reason="no dump, unpacked disc, armips, or mkpsxiso")
def test_exe_hooks_swallow_no_branch_targets():
    from capstone import CS_ARCH_MIPS, CS_MODE_LITTLE_ENDIAN, CS_MODE_MIPS32, Cs
    orig = (story.TREE / exetext.NAME).read_bytes()
    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_LITTLE_ENDIAN)
    for start, end in DOC_HOOKS:
        if end - start <= 4:
            continue
        lo = max(0x800, (start - vwf.EXE_BASE) - 0x1000)
        hi = min(len(orig), (end - vwf.EXE_BASE) + 0x1000)
        for ins in md.disasm(orig[lo:hi], lo + vwf.EXE_BASE):
            if ins.mnemonic[0] not in ("b", "j") or ins.mnemonic in ("break", "jr", "jalr"):
                continue
            for hit in re.findall(r"0x8[0-9a-f]{7}", ins.op_str):
                target = int(hit, 16)
                assert not (start < target < end), f"{ins.address:#x} ({ins.mnemonic} {ins.op_str}) lands inside hook {start:#x}-{end:#x}"


@pytest.mark.skipif(not HAS_BUILD, reason="no dump, unpacked disc, armips, or mkpsxiso")
def test_exe_pointers_and_relocations_are_complete(built_edits):
    from capstone import CS_ARCH_MIPS, CS_MODE_LITTLE_ENDIAN, CS_MODE_MIPS32, Cs
    orig = (story.TREE / exetext.NAME).read_bytes()
    new = built_edits[exetext.NAME]
    orig_len = len(orig)
    docs = extract.load()
    exe_entries = {e["id"]: e for doc in docs.values() if doc["file"] == exetext.NAME for e in doc["entries"]}
    orig_strings = exetext.strings(orig)
    assert len(exe_entries) == len(orig_strings)
    for e in exe_entries.values():
        assert e["en"] or not re.search(r"\S", story.TOKEN.sub("", e["jp"])), f"{e['id']}: missing English"

    # Recompute the codec used by extract.english() to verify every written string byte-for-byte.
    found = extract.texts(docs)
    drawn = []
    by_id = {s.id: s for s in orig_strings}
    for path, lines in found.items():
        for i, t in lines.items():
            s = by_id.get(i)
            if not s:
                drawn.append(vwf.wrap(t))
            elif s.box not in exetext.NO_END:
                drawn.append(exetext.layout(s, t))
    codec = vwf.Codec(drawn)

    relocated_old = set()
    move_idx = 0
    for s in orig_strings:
        old_addr = s.at + vwf.EXE_BASE
        en = exe_entries[s.id]["en"]
        want = exetext.encode_english(s, en, codec) if en else orig[s.at:s.at + s.size]
        if s.box == "save_menu":
            off = ram_to_file(vwf.SAVE_TEXT, orig_len)
            assert new[off:off + len(want)] == want, f"{s.id}: SAVE_TEXT mismatch"
            continue
        if s.box == "battle_move_cells":
            off = ram_to_file(vwf.MOVES, orig_len) + (move_idx << vwf.MOVE_SHIFT)
            assert new[off:off + len(want)] == want, f"{s.id}: MOVES[{move_idx}] mismatch"
            move_idx += 1
            continue
        if s.box == "system_title":
            assert new[s.at:s.at + len(want)] == want, f"{s.id}: system_title mismatch"
            continue
        if old_addr in exetext.CODE_REFS:
            for ref in s.refs:
                i = ref - vwf.EXE_BASE
                lui, addiu = struct.unpack("<II", orig[i - 4:i + 4])
                low = addiu & 0xFFFF
                got_old = ((lui & 0xFFFF) << 16) + (low - 0x10000 if low & 0x8000 else low)
                assert got_old == old_addr, f"{s.id}: orig lui/addiu at {ref:#x} gave {got_old:#x}"
                lui2, addiu2 = struct.unpack("<II", new[i - 4:i + 4])
                low2 = addiu2 & 0xFFFF
                got_new = ((lui2 & 0xFFFF) << 16) + (low2 - 0x10000 if low2 & 0x8000 else low2)
                off = ram_to_file(got_new, orig_len)
                assert new[off:off + len(want)] == want, f"{s.id}: target {got_new:#x} bytes mismatch"
                if got_new != old_addr:
                    assert vwf.POOL <= got_new < vwf.BODY_END
                    relocated_old.add(old_addr)
        else:
            targets = set()
            for ref in s.refs:
                i = ref - vwf.EXE_BASE
                assert int.from_bytes(orig[i:i + 4], "little") == old_addr
                t = int.from_bytes(new[i:i + 4], "little")
                targets.add(t)
                if t != old_addr:
                    assert vwf.POOL <= t < vwf.BODY_END
                    relocated_old.add(old_addr)
            assert len(targets) == 1, f"{s.id}: inconsistent repointed targets {targets}"
            off = ram_to_file(next(iter(targets)), orig_len)
            assert new[off:off + len(want)] == want, f"{s.id}: table target bytes mismatch"
    assert move_idx == vwf.MOVE_RECORDS

    # No word in the built EXE still points to a relocated string's vacated address.
    for i in range(0, len(orig) - 3, 4):
        v = int.from_bytes(new[i:i + 4], "little")
        assert v not in relocated_old, f"stale pointer at {i + vwf.EXE_BASE:#x} -> {v:#x}"

    # No MIPS lui/addiu pair in the code section still computes a relocated string's vacated address.
    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_LITTLE_ENDIAN)
    recent_lui = {}
    for ins in md.disasm(new[0xA000:0x99000], 0xA000 + vwf.EXE_BASE):
        if ins.mnemonic == "lui":
            reg, imm = ins.op_str.split(", ")
            recent_lui[reg] = (ins.address, int(imm, 16) << 16)
        elif ins.mnemonic == "addiu":
            parts = ins.op_str.split(", ")
            if len(parts) == 3 and parts[1] in recent_lui:
                at, hi = recent_lui[parts[1]]
                if ins.address - at <= 24:
                    lo = int(parts[2], 0)
                    val = (hi + lo) & 0xFFFFFFFF
                    assert val not in relocated_old, f"stale lui/addiu at {ins.address:#x} -> {val:#x}"


@pytest.mark.skipif(not HAS_BUILD, reason="no dump, unpacked disc, armips, or mkpsxiso")
def test_built_text_has_no_leftover_japanese(built_edits):
    orig = (story.TREE / exetext.NAME).read_bytes()
    new = built_edits[exetext.NAME]
    orig_len = len(orig)

    def scan_box_bytes(raw, label):
        i = 0
        while i < len(raw):
            b0 = raw[i]
            if b0 == 0 or b0 == ord("E"):
                break
            if story.wide(b0):
                assert i + 1 < len(raw), f"{label}: truncated wide char"
                assert not is_sjis_jp(b0, raw[i + 1]), f"{label}: leftover SJIS {raw[i:i + 2].hex()}"
                i += 2
            else:
                i += 1

    # Walk every pointed-to EXE string (all tables + code refs + MOVES + SAVE_TEXT).
    for start, end, box in exetext.TABLES:
        for a in range(start, end, 4):
            ptr = int.from_bytes(new[a - vwf.EXE_BASE:a - vwf.EXE_BASE + 4], "little")
            off = ram_to_file(ptr, orig_len)
            stop = new.index(b"\0", off)
            scan_box_bytes(new[off:stop], f"{box}@{a:#x}->{ptr:#x}")
    for addr, (box, refs) in exetext.CODE_REFS.items():
        if box == "save_menu":
            off = ram_to_file(vwf.SAVE_TEXT, orig_len)
            scan_box_bytes(new[off:off + vwf.SAVE_SIZE], "save_menu")
        elif box == "battle_move_cells":
            continue
        elif box == "system_title":
            off = addr - vwf.EXE_BASE
            stop = new.index(b"\0", off)
            scan_box_bytes(new[off:stop], "system_title")
        else:
            i = refs[0] - vwf.EXE_BASE
            lui, addiu = struct.unpack("<II", new[i - 4:i + 4])
            low = addiu & 0xFFFF
            ptr = ((lui & 0xFFFF) << 16) + (low - 0x10000 if low & 0x8000 else low)
            off = ram_to_file(ptr, orig_len)
            stop = new.index(b"\0", off)
            scan_box_bytes(new[off:stop], f"{box}->{ptr:#x}")
    moves_off = ram_to_file(vwf.MOVES, orig_len)
    stride = 1 << vwf.MOVE_SHIFT
    for r in range(vwf.MOVE_RECORDS):
        scan_box_bytes(new[moves_off + r * stride:moves_off + (r + 1) * stride], f"moves[{r}]")

    # Walk every box in every translated story file.
    for path, data in built_edits.items():
        if not path.startswith("STORY"):
            continue
        for box in story.boxes(data):
            for kind, code, _, _ in box.toks:
                if kind == "text":
                    assert not is_sjis_jp(code[0], code[1]), f"{path}:{box.n}: leftover SJIS {code.hex()}"


@pytest.mark.skipif(not HAS_BUILD, reason="no dump, unpacked disc, armips, or mkpsxiso")
def test_disc_changes_only_allowed_files(built_edits, tmp_path):
    docs = extract.load()
    story_files = {doc["file"] for doc in docs.values() if doc["file"].startswith("STORY")}
    allowed_files = {exetext.NAME} | set(gfx.PICTURES) | story_files
    assert set(built_edits) == allowed_files

    out = ROOT / "build/test_patch.bin"
    try:
        build.pack(built_edits, out)
        r = subprocess.run(
            [str(build.MKPSXISO / "dumpsxiso.exe"), "-x", str(tmp_path / "tree"), "-s",
             str(tmp_path / "layout.xml"), str(out.with_suffix(".cue"))],
            capture_output=True, text=True,
        )
        assert r.returncode == 0, r.stdout + r.stderr
        orig_files = {p.relative_to(build.DISC / "tree").as_posix() for p in (build.DISC / "tree").rglob("*") if p.is_file()}
        new_files = {p.relative_to(tmp_path / "tree").as_posix() for p in (tmp_path / "tree").rglob("*") if p.is_file()}
        assert new_files == orig_files

        changed = set()
        for name in sorted(orig_files):
            old_b = (build.DISC / "tree" / name).read_bytes()
            new_b = (tmp_path / "tree" / name).read_bytes()
            if old_b != new_b:
                changed.add(name)
                assert name in allowed_files, f"unexpected disc file changed: {name}"
                assert new_b == built_edits[name], f"disc file {name} does not match build.edits()"
        assert changed == allowed_files
    finally:
        out.unlink(missing_ok=True)
        out.with_suffix(".cue").unlink(missing_ok=True)
        (build.DISC / "test_patch.xml").unlink(missing_ok=True)
        shutil.rmtree(build.DISC / "patched/test_patch", ignore_errors=True)
