"""PS1 TIM images: read, render to PNG, and write edited pixels back into the same file layout.

    python -X utf8 tools/tim.py info  FILE.TIM..                 size, depth, VRAM position, CLUT count
    python -X utf8 tools/tim.py png   FILE.TIM OUT.png [--clut N]
    python -X utf8 tools/tim.py tree  DIR OUTDIR                 every *.TIM under DIR -> OUTDIR/<name>[_cN].png + index.tsv

Library: t = Tim.parse(bytes); t.indices (numpy, 4/8 bpp) or t.words (16 bpp); t.build() gives the file back
(byte-identical when nothing changed; tests/test_tim.py).
"""
import argparse
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

BPP = {0: 4, 1: 8, 2: 16, 3: 24}


class Tim:
    def __init__(self):
        self.flag = self.clut_pos = self.clut_dim = self.pos = self.size_words = None
        self.clut = None      # uint16 array, rows x colours
        self.pixels = b""     # raw image bytes
        self.tail = b""       # bytes after the image block
        self.clut_len = self.img_len = 0

    @classmethod
    def parse(cls, data):
        t = cls()
        magic, t.flag = struct.unpack_from("<II", data, 0)
        if magic != 0x10 or t.flag & ~0xF or (t.flag & 7) > 3:
            raise ValueError("not a TIM")
        p = 8
        if t.flag & 8:
            t.clut_len, x, y, w, h = struct.unpack_from("<IHHHH", data, p)
            t.clut_pos, t.clut_dim = (x, y), (w, h)
            t.clut = np.frombuffer(data, "<u2", w * h, p + 12).reshape(h, w).copy()
            t.clut_extra = data[p + 12 + w * h * 2:p + t.clut_len]
            p += t.clut_len
        t.img_len, x, y, w, h = struct.unpack_from("<IHHHH", data, p)
        t.pos, t.size_words = (x, y), (w, h)
        t.pixels = bytes(data[p + 12:p + 12 + w * h * 2])
        if len(t.pixels) != w * h * 2:
            raise ValueError("truncated TIM")
        t.tail = bytes(data[p + 12 + w * h * 2:])
        return t

    @property
    def bpp(self):
        return BPP[self.flag & 7]

    @property
    def width(self):
        return self.size_words[0] * 16 // self.bpp

    @property
    def height(self):
        return self.size_words[1]

    @property
    def indices(self):
        a = np.frombuffer(self.pixels, np.uint8).reshape(self.height, -1)
        if self.bpp == 8:
            return a.copy()
        if self.bpp == 4:
            out = np.empty((self.height, a.shape[1] * 2), np.uint8)
            out[:, 0::2], out[:, 1::2] = a & 15, a >> 4
            return out
        raise ValueError(f"{self.bpp} bpp has no indices")

    @indices.setter
    def indices(self, a):
        a = np.asarray(a, np.uint8)
        if a.shape != (self.height, self.width):
            raise ValueError(f"size {a.shape[::-1]}, the TIM is {self.width}x{self.height}")
        if self.bpp == 8:
            self.pixels = a.tobytes()
        elif self.bpp == 4:
            if a.max() > 15:
                raise ValueError("index over 15 in a 4 bpp TIM")
            self.pixels = (a[:, 0::2] | a[:, 1::2] << 4).astype(np.uint8).tobytes()
        else:
            raise ValueError(f"{self.bpp} bpp has no indices")

    @property
    def words(self):
        return np.frombuffer(self.pixels, "<u2").reshape(self.height, self.width).copy()

    @words.setter
    def words(self, a):
        a = np.asarray(a, "<u2")
        if self.bpp != 16 or a.shape != (self.height, self.width):
            raise ValueError("shape or depth mismatch")
        self.pixels = a.tobytes()

    def palettes(self):
        """CLUT split into palettes of 16 or 256 colours."""
        if self.clut is None:
            return []
        n = 16 if self.bpp == 4 else 256
        flat = self.clut.reshape(-1)
        return [flat[i:i + n] for i in range(0, len(flat), n)]

    def image(self, clut=0):
        """RGBA picture; colour 0x0000 is transparent as on the console."""
        if self.bpp == 16:
            return Image.fromarray(rgba(self.words), "RGBA")
        pals = self.palettes()
        pal = pals[clut] if pals else (np.arange(16 if self.bpp == 4 else 256) * 31 // (15 if self.bpp == 4 else 255)).astype("<u2") * 0x421
        pal = np.pad(pal, (0, 256 - len(pal)))
        return Image.fromarray(rgba(pal[self.indices]), "RGBA")

    def build(self):
        out = struct.pack("<II", 0x10, self.flag)
        if self.clut is not None:
            out += struct.pack("<IHHHH", self.clut_len, *self.clut_pos, *self.clut_dim) + self.clut.astype("<u2").tobytes()
            out += self.clut_extra
        out += struct.pack("<IHHHH", self.img_len, *self.pos, *self.size_words) + self.pixels
        return out + self.tail


def rgba(w):
    w = w.astype(np.uint32)
    ch = [((w >> s & 31) * 255 // 31).astype(np.uint8) for s in (0, 5, 10)]
    return np.dstack(ch + [np.where(w == 0, 0, 255).astype(np.uint8)])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("info")
    p.add_argument("files", nargs="+")
    p = sub.add_parser("png")
    p.add_argument("file")
    p.add_argument("out")
    p.add_argument("--clut", type=int, default=0)
    p = sub.add_parser("tree")
    p.add_argument("dir")
    p.add_argument("out")
    a = ap.parse_args()
    if a.cmd == "info":
        for f in a.files:
            t = Tim.parse(Path(f).read_bytes())
            print(f"{f}: {t.width}x{t.height} {t.bpp}bpp vram={t.pos} cluts={len(t.palettes())} at {t.clut_pos} tail={len(t.tail)}")
    elif a.cmd == "png":
        Tim.parse(Path(a.file).read_bytes()).image(a.clut).save(a.out)
    else:
        src, out = Path(a.dir), Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        rows = []
        for f in sorted(p for p in src.rglob("*") if p.suffix.upper() == ".TIM"):
            name = "_".join(f.relative_to(src).with_suffix("").parts)
            t = Tim.parse(f.read_bytes())
            n = max(1, len(t.palettes()))
            for c in range(n):
                t.image(c).save(out / (f"{name}_c{c}.png" if n > 1 else f"{name}.png"))
            rows.append(f"{f.relative_to(src).as_posix()}\t{t.width}x{t.height}\t{t.bpp}\t{t.pos[0]},{t.pos[1]}\t{n}\t{len(t.tail)}")
        (out / "index.tsv").write_text("file\tsize\tbpp\tvram\tcluts\ttail\n" + "\n".join(rows) + "\n", encoding="utf-8", newline="\n")
        print(f"{len(rows)} TIMs -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
