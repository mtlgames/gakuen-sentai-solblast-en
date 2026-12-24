"""Labelled contact sheet of PNGs: python tools/montage.py OUT.png COLS CELL FILE.png..  (CELL = longest side in px)."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw


def main():
    out, cols, cell, files = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
    rows = -(-len(files) // cols)
    sheet = Image.new("RGB", (cols * (cell + 4), rows * (cell + 16)), (40, 40, 60))
    d = ImageDraw.Draw(sheet)
    for i, f in enumerate(files):
        im = Image.open(f).convert("RGBA")
        s = cell / max(im.size)
        if s != 1:
            im = im.resize((round(im.width * s), round(im.height * s)), Image.NEAREST if s > 1 else Image.LANCZOS)
        x, y = i % cols * (cell + 4), i // cols * (cell + 16)
        sheet.paste(im, (x, y + 12), im)
        d.text((x + 2, y), Path(f).stem, fill=(255, 255, 0))
    sheet.save(out)
    print(out, sheet.size)


if __name__ == "__main__":
    main()
