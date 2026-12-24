"""Annotated listing of SLPS_018.52 for reverse engineering (needs capstone).

    python -X utf8 tools/re_listing.py build              write work/re/exe.lst and work/re/xref.tsv
    python -X utf8 tools/re_listing.py func ADDR..        print the function(s) holding ADDR
    python -X utf8 tools/re_listing.py xref ADDR [END]    who reaches ADDR (or any address in ADDR..END)
    python -X utf8 tools/re_listing.py calls ADDR         call sites of ADDR with the 8 instructions before each

The listing tracks lui/addiu/ori/load/store pairs and $gp-relative accesses inside straight-line code, so every
annotated address is what the code really builds; a register set in another block is not followed.
"""
import argparse
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / "work/disc/tree/SLPS_018.52"
OUT = ROOT / "work/re"
BASE = 0x8000F800  # RAM address of file offset 0

REG = ("zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra").split()
LOADS = {0x20: "lb", 0x21: "lh", 0x22: "lwl", 0x23: "lw", 0x24: "lbu", 0x25: "lhu", 0x26: "lwr"}
STORES = {0x28: "sb", 0x29: "sh", 0x2A: "swl", 0x2B: "sw", 0x2E: "swr"}
CALLER_SAVED = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 24, 25, 31]


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def text_at(data, addr):
    off = addr - BASE
    if not 0x800 <= off < len(data):
        return None
    end = data.find(b"\0", off, off + 400)
    if end <= off + 1:
        return None
    try:
        s = data[off:end].decode("cp932")
    except UnicodeDecodeError:
        return None
    return s if all(c.isprintable() or c in "\n\r\t\u3000" for c in s) else None


def analyse(data):
    """Return (lines, xrefs): lines = [(addr, text)], xrefs = [(target, source, kind)]."""
    from capstone import CS_ARCH_MIPS, CS_MODE_LITTLE_ENDIAN, CS_MODE_MIPS32, Cs
    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_LITTLE_ENDIAN)
    words = struct.unpack(f"<{(len(data) - 0x800) // 4}I", data[0x800:0x800 + (len(data) - 0x800) // 4 * 4])
    start = 0x80010000
    gp = find_gp(words)
    targets = set()
    for i, w in enumerate(words):
        op = w >> 26
        if op in (4, 5, 6, 7, 1):
            targets.add(start + i * 4 + 4 + (s16(w & 0xFFFF) << 2))
    lines, xrefs = [], []
    regs = {0: 0, 28: gp}
    clear = 0
    for i, w in enumerate(words):
        pc = start + i * 4
        if pc in targets:
            regs = {0: 0, 28: gp}
        op, rs, rt, rd, imm = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w & 0xFFFF
        note = ""
        dst, val, ref, kind = None, None, None, None
        if op == 0x0F:
            dst, val = rt, imm << 16
        elif op in (0x08, 0x09):
            dst = rt
            if rs in regs:
                val = (regs[rs] + s16(imm)) & 0xFFFFFFFF
                ref, kind = val, "addr"
        elif op == 0x0D:
            dst = rt
            if rs in regs:
                val = regs[rs] | imm
                ref, kind = val, "addr"
        elif op in LOADS:
            dst = rt
            if rs in regs:
                ref, kind = (regs[rs] + s16(imm)) & 0xFFFFFFFF, "load"
        elif op in STORES:
            if rs in regs:
                ref, kind = (regs[rs] + s16(imm)) & 0xFFFFFFFF, "store"
        elif op == 3 or op == 2:
            ref, kind = 0x80000000 | (w & 0x3FFFFFF) << 2, "call" if op == 3 else "jump"
        elif op == 0:
            f = w & 63
            if f == 0x21 and w:  # addu: keep the base through an index (lui/addu/lw %lo)
                dst = rd
                if rs in regs and rt in regs:
                    val = (regs[rs] + regs[rt]) & 0xFFFFFFFF
                else:
                    known = [regs[r] for r in (rs, rt) if r in regs and regs[r] >= 0x80010000]
                    if known:
                        val = known[0]
                        note = " ; +index"
            elif f in (8, 9, 0x0C, 0x0D, 0x11, 0x13, 0x18, 0x19, 0x1A, 0x1B):
                dst = rd if f == 9 else None
            else:
                dst = rd
        elif op in (0x0A, 0x0B, 0x0C, 0x0E):
            dst = rt
        if dst:
            if val is None:
                regs.pop(dst, None)
            else:
                regs[dst] = val
        if ref is not None and (0x80010000 <= ref < 0x80200000 or 0x1F800000 <= ref < 0x1F803000):
            if kind != "jump":
                xrefs.append((ref, pc, kind))
            note += f" ; {ref:08x}"
            s = text_at(data, ref) if kind == "addr" else None
            if s:
                note += f" {s[:60]!r}"
        if clear:
            clear -= 1
            if not clear:
                for r in CALLER_SAVED:
                    regs.pop(r, None)
        if op == 3 or (op == 0 and w & 63 == 9):
            clear = 1
        ins = next(md.disasm(struct.pack("<I", w), pc), None)
        txt = f"{ins.mnemonic} {ins.op_str}".replace("$", "") if ins else f".word 0x{w:08x}"
        mark = ">" if pc in targets else " "
        lines.append((pc, f"{pc:08x}{mark} {txt}{note}"))
    for i, w in enumerate(words):
        if 0x80010000 <= w < 0x80010000 + len(data) - 0x800:
            xrefs.append((w, start + i * 4, "word"))
    return lines, xrefs


def find_gp(words):
    for i in range(len(words) - 1):
        a, b = words[i], words[i + 1]
        if a >> 16 == 0x3C1C and b >> 16 == 0x279C:
            return ((a & 0xFFFF) << 16) + s16(b & 0xFFFF)
    return 0


def build():
    data = EXE.read_bytes()
    lines, xrefs = analyse(data)
    OUT.mkdir(parents=True, exist_ok=True)
    called = {t for t, _, k in xrefs if k == "call"}
    with open(OUT / "exe.lst", "w", encoding="utf-8", newline="\n") as f:
        for pc, txt in lines:
            if pc in called:
                f.write(f"\n==== {pc:08x} ====\n")
            f.write(txt + "\n")
    with open(OUT / "xref.tsv", "w", encoding="utf-8", newline="\n") as f:
        for t, s, k in sorted(xrefs):
            f.write(f"{t:08x}\t{s:08x}\t{k}\n")
    print(f"{len(lines)} lines, {len(called)} call targets, {len(xrefs)} xrefs, gp={find_gp_file(data):08x} -> {OUT}")


def find_gp_file(data):
    return find_gp(struct.unpack(f"<{(len(data) - 0x800) // 4}I", data[0x800:0x800 + (len(data) - 0x800) // 4 * 4]))


def load():
    if not (OUT / "exe.lst").exists():
        build()
    funcs, cur = [], None
    for line in (OUT / "exe.lst").read_text(encoding="utf-8").splitlines():
        if line.startswith("===="):
            cur = [int(line[5:13], 16), []]
            funcs.append(cur)
        elif line and cur:
            cur[1].append(line)
    return funcs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["build", "func", "xref", "calls"])
    ap.add_argument("addr", nargs="*", type=lambda v: int(v, 16))
    a = ap.parse_args()
    if a.cmd == "build":
        return build()
    funcs = load()
    starts = [f[0] for f in funcs]

    def owner(pc):
        best = max((s for s in starts if s <= pc), default=0)
        return best
    if a.cmd == "func":
        for addr in a.addr:
            f = next(f for f in funcs if f[0] == owner(addr))
            print(f"==== {f[0]:08x} ({len(f[1])} instructions) ====")
            print("\n".join(f[1]))
        return
    rows = [r.split("\t") for r in (OUT / "xref.tsv").read_text().splitlines()]
    if a.cmd == "xref":
        lo, hi = a.addr[0], a.addr[-1]
        for t, s, k in rows:
            if lo <= int(t, 16) <= hi:
                print(f"{t} <- {s} {k} in {owner(int(s, 16)):08x}")
        return
    sites = {int(s, 16) for t, s, k in rows if int(t, 16) == a.addr[0] and k == "call"}
    for f in funcs:
        for i, line in enumerate(f[1]):
            if re.match(r"[0-9a-f]{8}", line) and int(line[:8], 16) in sites:
                print(f"-- in {f[0]:08x}")
                print("\n".join(f[1][max(0, i - 8):i + 2]))


if __name__ == "__main__":
    sys.exit(main())
