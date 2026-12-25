"""Phase 7 build integrity checks: EXE romdiff, hook branch safety, pointer/relocation completeness,
leftover-Japanese scan of the built files, full disc leaf diff, and docs/polish.md ticked.

Needs the unpacked disc, armips and mkpsxiso (except the polish check); skipped in a clone without them.
"""
import os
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
import windows  # noqa: E402

GP = 0x800C67FC
MIPS_LOADS = {0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26}
MIPS_STORES = {0x28, 0x29, 0x2A, 0x2B, 0x2E, 0x30, 0x32, 0x38, 0x3A}
MIPS_LS = MIPS_LOADS | MIPS_STORES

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


def mips_addr_refs(buf, targets, start=0x800, end=None):
    """Scan 32-bit MIPS words in buf[start:end] for lui+imm/load/store and $gp-relative references to targets."""
    end = len(buf) if end is None else end
    hits = []
    recent_lui = {}
    for off in range(start, end - 3, 4):
        pc = off + vwf.EXE_BASE
        w = int.from_bytes(buf[off:off + 4], "little")
        op = w >> 26
        rs = (w >> 21) & 31
        rt = (w >> 16) & 31
        imm_u = w & 0xFFFF
        imm_s = imm_u - 0x10000 if imm_u & 0x8000 else imm_u
        if op == 0x0F and rs == 0:  # lui
            if rt:
                recent_lui[rt] = (pc, imm_u << 16)
            continue
        if op in (0x08, 0x09, 0x0D) or op in MIPS_LS:
            if rs in recent_lui:
                at, hi = recent_lui[rs]
                if pc - at <= 24:
                    val = ((hi | imm_u) if op == 0x0D else (hi + imm_s)) & 0xFFFFFFFF
                    if val in targets:
                        hits.append((pc, op, val))
            if rs == 28 and op != 0x0D:  # $gp-relative
                val = (GP + imm_s) & 0xFFFFFFFF
                if val in targets:
                    hits.append((pc, "gp", val))
        if op == 0:
            recent_lui.pop((w >> 11) & 31, None)
        elif op in (0x08, 0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x0E) or op in MIPS_LOADS:
            recent_lui.pop(rt, None)
    return hits


@pytest.fixture(scope="module")
def built_result():
    if not HAS_BUILD:
        pytest.skip("no dump, unpacked disc, armips, or mkpsxiso")
    exe_writes = []
    files = build.edits(writes=exe_writes)
    return files, exe_writes


@pytest.fixture(scope="module")
def built_edits(built_result):
    return built_result[0]


def test_polish_list_is_ticked():
    text = (ROOT / "docs/polish.md").read_text(encoding="utf-8")
    unticked = re.findall(r"^- \[ \] .+", text, re.M)
    assert unticked == [], f"unticked polish items: {unticked[:5]}"


def test_boxes_tsv_covers_every_group(tmp_path):
    rows = [line.split("\t") for line in (ROOT / "docs/boxes.tsv").read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")]
    assert rows and all(len(r) == 5 and r[3] for r in rows), "malformed docs/boxes.tsv row"
    measured = {r[0] for r in rows}
    script_groups = {e["box"] for e in windows.entries()} - set(windows.TITLE)
    assert script_groups <= measured, f"unmeasured box groups: {sorted(script_groups - measured)}"
    skill = os.environ.get("TRANSLATE_SKILL") or os.path.expanduser(
        "~/.claude/plugins/marketplaces/retro-translation/skills/translate-retro-game")
    boxes_py = Path(skill) / "scripts/boxes.py"
    if boxes_py.is_file() and (ROOT / "work/qa/shots").is_dir():
        exported = tmp_path / "text.tsv"
        windows.export(exported, skip=windows.TITLE)
        r = subprocess.run([sys.executable, "-X", "utf8", str(boxes_py), str(exported), "docs/boxes.tsv"],
                           cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.skipif(not HAS_BUILD, reason="no dump, unpacked disc, armips, or mkpsxiso")
def test_exe_romdiff_only_allowed_ranges(built_result, tmp_path):
    built_edits, exe_writes = built_result
    orig = (story.TREE / exetext.NAME).read_bytes()
    new = built_edits[exetext.NAME]

    # Assemble asm/engine.asm onto all-00 and all-FF images in tmp_path to prove the exact hook spans it touches.
    def asm_touch(fill):
        root = tmp_path / f"asm_{fill:02x}"
        work = root / "work/asm"
        work.mkdir(parents=True)
        (work / "in.exe").write_bytes(bytes([fill]) * len(orig))
        names = {
            "BOOT": vwf.EXE_BASE + len(orig), "BOOT_SIZE": vwf.BOOT_SIZE, "BODY": vwf.BODY, "BODY_SIZE": 0x800,
            "ADV": vwf.ADV, "GLYPHS": vwf.GLYPHS, "PAIRS": vwf.PAIRS, "SAVE_TEXT": vwf.SAVE_TEXT,
            "MOVES": vwf.MOVES, "MOVES_KARIN": vwf.MOVES + (vwf.KARIN << vwf.MOVE_SHIFT), "MOVE_SHIFT": vwf.MOVE_SHIFT,
        }
        files = {"EXE_IN": "in.exe", "EXE_OUT": "out.exe", "BOOT_BIN": "boot.bin", "BODY_BIN": "body.bin"}
        (work / "layout.inc").write_text(
            "".join(f"{k} equ {v:#x}\n" for k, v in names.items())
            + "".join(f'{k} equ "work/asm/{v}"\n' for k, v in files.items()), encoding="ascii")
        r = subprocess.run([str(vwf.ARMIPS), str(vwf.ASM), "-erroronwarning"],
                           cwd=root, capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        out = (work / "out.exe").read_bytes()
        return {i for i, b in enumerate(out) if b != fill}

    touched = asm_touch(0x00) | asm_touch(0xFF)
    doc_hook_bytes = {i for a, b in DOC_HOOKS for i in range(a - vwf.EXE_BASE, b - vwf.EXE_BASE)}
    assert touched == doc_hook_bytes
    assert {(a, a + len(b)) for a, b in vwf.HOOK_ORIG.items()} == set(DOC_HOOKS)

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

    # Live halfword variable at 0x800C6AD0 (0x0B72D0-0x0B72DC) must never be whitelisted or modified.
    assert not any(0x0B72D0 < r.stop and r.start < 0x0B72DC for r in allowed)
    assert new[0x0B72D0:0x0B72DC] == bytes(12)

    assert len(exe_writes) > 500
    # Every logged write must fall inside allowed ranges.
    for off, want_orig, _, by in exe_writes:
        end = off + len(want_orig)
        assert all(any(i in r for r in allowed) for i in range(off, end)), f"{by} at {off:#x}-{end:#x} outside allowed"

    # Full romdiff with write log: verifies original bytes, no overlaps, no clobbered writes, no unlogged diffs.
    errs, ok = romdiff.check(orig, new, allowed, exe_writes)
    assert errs == [], "\n".join(errs[:20])
    assert ok > 0
    errs_unlogged, _ = romdiff.check(orig, new, [], exe_writes)
    assert errs_unlogged == [], "\n".join(errs_unlogged[:20])

    # Original-byte guards must reject tampered hook and save_sprite bytes.
    bad_hook = bytearray(orig)
    bad_hook[DOC_HOOKS[0][0] - vwf.EXE_BASE] ^= 0xFF
    with pytest.raises(ValueError, match="hook site"):
        vwf.patch(bytes(bad_hook), vwf.Codec([]), [b"E"] * vwf.MOVE_RECORDS, b"E", b"")
    bad_sprite = bytearray(orig)
    bad_sprite[0x800AAADE - vwf.EXE_BASE] ^= 0xFF
    with pytest.raises(ValueError, match="save_sprite"):
        exetext.rebuild_english(bytes(bad_sprite), {"0x80012274": "Save"}, vwf.Codec(["Save"]), vwf.POOL)


@pytest.mark.skipif(not HAS_BUILD, reason="no dump, unpacked disc, armips, or mkpsxiso")
def test_exe_hooks_swallow_no_branch_targets():
    orig = (story.TREE / exetext.NAME).read_bytes()
    jumps = branches = 0
    for off in range(0x800, len(orig) - 3, 4):
        pc = off + vwf.EXE_BASE
        w = int.from_bytes(orig[off:off + 4], "little")
        op = w >> 26
        target = None
        if op in (2, 3):  # j, jal
            target = ((pc + 4) & 0xF0000000) | ((w & 0x03FFFFFF) << 2)
            jumps += 1
        elif op in (4, 5, 6, 7) or (op == 1 and ((w >> 16) & 31) in (0, 1, 2, 3, 16, 17, 18, 19)):
            imm = (w & 0xFFFF) - 0x10000 if (w & 0x8000) else (w & 0xFFFF)
            target = (pc + 4 + (imm << 2)) & 0xFFFFFFFF
            branches += 1
        if target is not None:
            for start, end in DOC_HOOKS:
                if end - start > 4:
                    assert not (start < target < end), f"{pc:#x} (op={op:#x}) lands inside hook {start:#x}-{end:#x}"
    assert jumps > 1000 and branches > 1000


@pytest.mark.skipif(not HAS_BUILD, reason="no dump, unpacked disc, armips, or mkpsxiso")
def test_exe_pointers_and_relocations_are_complete(built_edits):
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

    # Sanity-check the full-EXE MIPS address scanner against all 8 known CODE_REFS lui/addiu sites in orig.
    orig_code_hits = {pc for pc, _, _ in mips_addr_refs(orig, set(exetext.CODE_REFS), end=len(orig))}
    want_code_hits = {0x8002FA48, 0x80031B60, 0x80038518, 0x800402CC, 0x80048DA8, 0x80049BF4, 0x80072FB8, 0x80072FFC}
    assert want_code_hits <= orig_code_hits, f"missed CODE_REFS in orig: {sorted(map(hex, want_code_hits - orig_code_hits))}"

    # No MIPS lui+addiu/ori/load/store or $gp-relative ref in the built EXE computes a relocated address.
    stale = mips_addr_refs(new, relocated_old | {0x800AFBEC, 0x800AFF60}, end=len(orig))
    assert stale == [], f"stale MIPS refs: {[(hex(pc), op, hex(val)) for pc, op, val in stale[:10]]}"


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
