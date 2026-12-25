"""Release-gate leftover-Japanese scan via $SKILL/scripts/jp_left.py on the built EXE and all story files.

    python -X utf8 tools/check_jp_left.py

Checks:
1. Built SLPS_018.52 with --slots (all pointer tables, code refs, save_menu, system_title, battle_move_cells),
   --sjis --dbcs --kanji-runs --min 2: 0 Japanese runs reachable.
2. Every built STORY*/*.DAT box payload (excluding developer `*` comments) packed with --slots,
   --sjis --dbcs --kanji-runs --min 2: 0 Japanese runs reachable.
3. Unchanged Shift-JIS runs in SLPS_018.52 (--orig --sjis --min 4): 0 runs outside exetext.REGIONS.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import exetext  # noqa: E402
import story  # noqa: E402
import vwf  # noqa: E402
from skill import SCRIPTS  # noqa: E402

JP_LEFT = str(Path(SCRIPTS) / "jp_left.py")
PY = [sys.executable, "-X", "utf8"]


def ram_to_file(addr, orig_len):
    if vwf.EXE_BASE <= addr < vwf.EXE_BASE + orig_len:
        return addr - vwf.EXE_BASE
    if vwf.BODY <= addr < vwf.BODY_END:
        return orig_len + vwf.BOOT_SIZE + (addr - vwf.BODY)
    raise ValueError(f"address out of range: {addr:#x}")


def check_exe(orig_exe_path, built_exe_path):
    orig_exe = orig_exe_path.read_bytes()
    built_exe = built_exe_path.read_bytes()
    orig_len = len(orig_exe)
    slots = []
    for start, end, _ in exetext.TABLES:
        for a in range(start, end, 4):
            ptr = int.from_bytes(built_exe[a - vwf.EXE_BASE:a - vwf.EXE_BASE + 4], "little")
            slots.append((a - vwf.EXE_BASE, ram_to_file(ptr, orig_len)))
    for addr, (box, refs) in exetext.CODE_REFS.items():
        if box == "save_menu":
            slots.append((refs[0] - vwf.EXE_BASE, ram_to_file(vwf.SAVE_TEXT, orig_len)))
        elif box == "battle_move_cells":
            continue
        elif box == "system_title":
            slots.append((refs[0] - vwf.EXE_BASE, addr - vwf.EXE_BASE))
        else:
            i = refs[0] - vwf.EXE_BASE
            lui = int.from_bytes(built_exe[i - 4:i], "little")
            addiu = int.from_bytes(built_exe[i:i + 4], "little")
            low = addiu & 0xFFFF
            ptr = ((lui & 0xFFFF) << 16) + (low - 0x10000 if low & 0x8000 else low)
            slots.append((i, ram_to_file(ptr, orig_len)))
    moves_off = ram_to_file(vwf.MOVES, orig_len)
    stride = 1 << vwf.MOVE_SHIFT
    for r in range(vwf.MOVE_RECORDS):
        slots.append((moves_off + r * stride, moves_off + r * stride))

    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8", newline="\n") as f:
        for s, t in slots:
            f.write(f"{s:X} {t:X}\n")
        sf = Path(f.name)
    try:
        r = subprocess.run(
            PY + [JP_LEFT, str(built_exe_path), "--sjis", "--dbcs", "--kanji-runs", "--min", "2", "--slots", str(sf)],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        print(f"jp_left EXE ({len(slots)} slots): {r.stdout.strip()}")
        if r.returncode != 0:
            print(r.stderr.strip())
            return False
    finally:
        sf.unlink(missing_ok=True)

    # Confirm no unchanged Shift-JIS runs remain outside exetext.REGIONS (which are all verified unreachable).
    regs = [(a, b) for a, b, _ in exetext.REGIONS]
    r2 = subprocess.run(
        PY + [JP_LEFT, str(built_exe_path), "--orig", str(orig_exe_path), "--sjis", "--min", "4"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    outside = []
    for line in r2.stdout.splitlines():
        if line.startswith("0x"):
            off = int(line.split()[0], 16)
            if not any(a <= off < b for a, b in regs):
                outside.append(line)
    if outside:
        print("FAIL unchanged SJIS outside exetext.REGIONS:\n" + "\n".join(outside[:20]))
        return False
    return True


def check_stories(patched_root):
    blob = bytearray()
    slots = []
    files = sorted(patched_root.rglob("S_*.DAT"))
    if len(files) < 84:
        print(f"FAIL expected >=84 patched story files under {patched_root}, found {len(files)}")
        return False
    for path in files:
        for box in story.boxes(path.read_bytes()):
            start = len(blob)
            for kind, code, _, _ in box.toks:
                if kind == "text":
                    blob.extend(code)
            blob.append(0)
            slots.append((start, start))

    with tempfile.TemporaryDirectory() as tmp:
        bin_p = Path(tmp, "stories.bin")
        sl_p = Path(tmp, "slots.txt")
        bin_p.write_bytes(blob)
        sl_p.write_text("".join(f"{s:X} {t:X}\n" for s, t in slots), encoding="utf-8", newline="\n")
        r = subprocess.run(
            PY + [JP_LEFT, str(bin_p), "--sjis", "--dbcs", "--kanji-runs", "--min", "2", "--slots", str(sl_p)],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        print(f"jp_left STORY ({len(files)} files, {len(slots)} boxes): {r.stdout.strip()}")
        if r.returncode != 0:
            print(r.stderr.strip())
            return False
    return True


def main():
    orig_exe = build.DISC / "tree" / exetext.NAME
    patched_root = build.DISC / "patched/solblast_en"
    built_exe = patched_root / exetext.NAME
    if not built_exe.is_file():
        sys.exit(f"missing {built_exe}: run tools/build.py first")
    ok = check_exe(orig_exe, built_exe) and check_stories(patched_root)
    print("check_jp_left: " + ("ok" if ok else "FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
