"""Redraw the Japanese in the pictures listed in docs/re/graphics.md. The build calls edits() and patch_exe().

    python -X utf8 tools/gfx.py [NAME..] [--out work/gfx/en]     PNGs of the English pictures (all, or LOD01 1X1 ..)

Every picture is made from the one on the disc: nothing of the game is stored in the repo. A Page holds the picture in
RGB; what a drawing step touched goes back to the nearest colour of the picture's own palette, all else stays as it is.
Small icon lettering is stretched from a 3x5 pixel alphabet (PIXEL) and written straight in palette numbers.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from tim import Tim, rgba  # noqa: E402

TREE = ROOT / "work/disc/tree"
FONTS = {"hand": "PatrickHand-Regular.ttf", "sans": "Arimo.ttf", "heavy": "Anton-Regular.ttf"}
WHITE, BLACK = (255, 255, 255), (0, 0, 0)
SS = 4  # text is drawn this much larger, then scaled down


# ---------------------------------------------------------------- pictures
class Page:
    def __init__(self, path):
        self.tim = Tim.parse((TREE / path).read_bytes())
        self.im = self.tim.image().convert("RGB")
        self.alpha = Image.fromarray(np.where(self.tim.palettes()[0][self.tim.indices] == 0, 0, 255).astype(np.uint8))
        self.dirty = Image.new("L", self.im.size, 0)

    def paint(self, mask, fill, at=(0, 0), opaque=True):
        """Blend fill (colour or RGB picture) in through mask (L), top left at `at`."""
        full = Image.new("L", self.im.size, 0)
        full.paste(mask, at)
        src = Image.new("RGB", self.im.size, fill) if isinstance(fill, tuple) else fill
        hit = full.point(lambda v: 255 if v > 24 else 0)
        # on see-through ground the colour is laid pure: there is nothing to blend with
        bare = ImageChops.subtract(hit, self.alpha)
        self.im = Image.composite(src, self.im, full)
        self.im.paste(src, (0, 0), bare)
        self.dirty = ImageChops.lighter(self.dirty, hit)
        if opaque:
            self.alpha = ImageChops.lighter(self.alpha, hit if bare.getbbox() is None else full.point(lambda v: 255 if v > 110 else 0))

    def clear(self, *boxes, fill=None):
        """Fill boxes (x0, y0, x1, y1) with a colour; without one they become see-through."""
        for b in boxes:
            self.dirty.paste(255, b)
            self.im.paste(fill or BLACK, b)
            self.alpha.paste(255 if fill else 0, b)

    def erase(self, box, wanted, fill, grow=1):
        """Inside box, paint over the pixels for which wanted(r, g, b) holds, plus `grow` pixels around them."""
        a = np.asarray(self.im.crop(box)).astype(int)
        m = Image.fromarray((wanted(a[:, :, 0], a[:, :, 1], a[:, :, 2]) * 255).astype(np.uint8))
        for _ in range(grow):
            m = m.filter(ImageFilter.MaxFilter(3))
        self.paint(m, fill, box[:2])

    def heal(self, mask, at=(0, 0)):
        """Rub out the pixels of mask: each takes the nearest pixel outside it, see-through ones included."""
        m = Image.new("L", self.im.size, 0)
        m.paste(mask, at)
        todo = np.asarray(m) > 0
        rgb, al = np.asarray(self.im).copy(), np.asarray(self.alpha).copy()
        self.dirty = ImageChops.lighter(self.dirty, m)
        while todo.any():
            before = todo.copy()
            for dy, dx in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                src = np.roll(before, (dy, dx), (0, 1))
                edge = np.zeros_like(todo)
                edge[max(dy, 0):todo.shape[0] + min(dy, 0), max(dx, 0):todo.shape[1] + min(dx, 0)] = True
                take = todo & ~src & edge
                rgb[take], al[take] = np.roll(rgb, (dy, dx), (0, 1))[take], np.roll(al, (dy, dx), (0, 1))[take]
                todo &= ~take
        self.im, self.alpha = Image.fromarray(rgb), Image.fromarray(al)

    def text(self, text, at, size, font="hand", fill=BLACK, halo=None, width=0, align="center", leading=1.0, xscale=1.0,
             shear=0.0, angle=0, bold=0, weight=None):
        """Text in a block whose middle (align center), left (left) or right (right) edge and top are at `at`."""
        m = lettering(text, size, font, align, leading, xscale, shear, angle, bold, weight)
        x = at[0] - {"center": m.width / 2, "left": 0, "right": m.width}[align]
        pos = round(x), round(at[1])
        if halo:
            big = Image.new("L", (m.width + 2 * width, m.height + 2 * width))
            big.paste(m, (width, width))
            self.paint(spread(big, width), halo, (pos[0] - width, pos[1] - width))
        self.paint(m, fill, pos)
        return pos + m.size

    def build(self):
        pal = self.tim.palettes()[0]
        idx, dirty = self.tim.indices, np.asarray(self.dirty) > 0
        colours = rgba(pal[None, :])[0].astype(int)
        usable = np.where(pal != 0)[0]
        clear = np.where(pal == 0)[0]
        px = np.asarray(self.im)[dirty].astype(int)
        weight = np.array([3, 4, 2])
        best = usable[(((px[:, None, :] - colours[None, usable, :3]) ** 2) * weight).sum(2).argmin(1)]
        see = np.asarray(self.alpha)[dirty] == 0
        if see.any():
            best[see] = clear[0]
        new = idx.copy()
        new[dirty] = best
        self.tim.indices = new
        return self.tim


def font(name, px, weight=None):
    f = ImageFont.truetype(str(ROOT / "fonts" / FONTS[name]), px, layout_engine=ImageFont.Layout.BASIC)
    if name == "sans":
        f.set_variation_by_axes([weight or 400])
    return f


def spread(mask, px):
    """mask grown by px in a round shape."""
    big = mask.resize((mask.width * 2, mask.height * 2), Image.BILINEAR)
    for _ in range(px):
        big = big.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MaxFilter(3))
    return big.resize(mask.size, Image.BOX)


def shifted(mask, dx, dy):
    """mask moved by dx, dy; what leaves the picture is gone (ImageChops.offset brings it back in on the other side)."""
    out = Image.new(mask.mode, mask.size)
    out.paste(mask, (dx, dy))
    return out


def lettering(text, size, name="hand", align="center", leading=1.0, xscale=1.0, shear=0.0, angle=0, bold=0, weight=None):
    """L mask of the text, cropped to its ink; size is the height of a capital in pixels."""
    f = font(name, 200, weight)
    cap = f.getbbox("H")
    f = font(name, round(200 * size * SS / (cap[3] - cap[1])), weight)
    rows = text.split("\n")
    step = round(size * SS * 1.45 * leading)
    pad = size * SS
    wide = max(round(f.getlength(r)) for r in rows)
    im = Image.new("L", (wide + 2 * pad, step * len(rows) + 2 * pad), 0)
    d = ImageDraw.Draw(im)
    for i, r in enumerate(rows):
        x = pad + (0 if align == "left" else (wide - f.getlength(r)) * (0.5 if align == "center" else 1))
        d.text((x, pad + i * step), r, 255, font=f, anchor="ls" if False else "la", stroke_width=bold)
    if shear:
        w = im.width + round(im.height * abs(shear))
        im = im.transform((w, im.height), Image.AFFINE, (1, shear, -shear * im.height if shear > 0 else 0, 0, 1, 0), Image.BICUBIC)
    if angle:
        im = im.rotate(angle, Image.BICUBIC, expand=True)
    im = im.crop(im.getbbox())
    im = im.resize((max(1, round(im.width * xscale / SS)), max(1, round(im.height / SS))), Image.LANCZOS)
    return im


# ---------------------------------------------------------------- pixel alphabet
PIXEL = {
    "A": ".#. #.# ### #.# #.#", "B": "##. #.# ##. #.# ##.", "C": ".## #.. #.. #.. .##", "D": "##. #.# #.# #.# ##.",
    "E": "### #.. ##. #.. ###", "F": "### #.. ##. #.. #..", "G": ".## #.. #.# #.# .##", "H": "#.# #.# ### #.# #.#",
    "I": "# # # # #", "J": "..# ..# ..# #.# .#.", "K": "#.# #.# ##. #.# #.#", "L": "#.. #.. #.. #.. ###",
    "M": "#...# ##.## #.#.# #...# #...#", "N": "#..# ##.# #.## #..# #..#", "O": ".#. #.# #.# #.# .#.",
    "P": "##. #.# ##. #.. #..", "R": "##. #.# ##. #.# #.#", "S": ".## #.. .#. ..# ##.", "T": "### .#. .#. .#. .#.",
    "U": "#.# #.# #.# #.# ###", "V": "#.# #.# #.# #.# .#.", "W": "#...# #...# #.#.# ##.## #...#", "Y": "#.# #.# .#. .#. .#.",
    "/": "..# ..# .#. #.. #..", " ": ". . . . .",
}


def pixel_word(word, cols=(1, 1, 1), rows=(1, 1, 1, 1, 1), gap=1):
    """Boolean picture of a word: each column and row of the 3x5 letters repeated as told (wide letters: middle columns once)."""
    parts = []
    for c in word:
        a = np.array([[p == "#" for p in r] for r in PIXEL[c].split()])
        n = a.shape[1]
        rep = {1: (cols[0],), 3: cols, 4: (cols[0], 1, 1, cols[2]), 5: (cols[0], 1, 1, 1, cols[2])}[n]
        a = np.repeat(np.repeat(a, rows, 0), rep, 1)
        if c == "V" and a.shape[0] > 6:
            a[-(a.shape[0] * 2 // 7):] = a[-1]  # else it reads as U
        if c == "K" and a.shape[0] > 8:
            a[2:-2] = a[a.shape[0] // 2]  # else it reads as H
        parts += [a, np.zeros((a.shape[0], gap), bool)]
    return np.hstack(parts[:-1])


def around(m):
    """m padded by one, grown by one pixel in all eight directions."""
    p = np.pad(m, 1)
    return np.logical_or.reduce([np.roll(p, (y, x), (0, 1)) for y in (-1, 0, 1) for x in (-1, 0, 1)])


def stamp(idx, m, x, y, ink, halo=None):
    """Write the word's pixels at x, y: ink = palette number per row or one number; halo = number for the rim."""
    h, w = m.shape
    if halo is not None:
        rim = around(m)
        for j, i in zip(*np.nonzero(rim)):
            if 0 <= y + j - 1 < idx.shape[0] and 0 <= x + i - 1 < idx.shape[1]:
                idx[y + j - 1, x + i - 1] = halo
    for j, i in zip(*np.nonzero(m)):
        idx[y + j, x + i] = ink if isinstance(ink, int) else ink[min(len(ink) - 1, j * len(ink) // h)]


def icon(idx, cell, blank, word, ink, halo):
    """A 32x24 hexagon: the blank one, with a word of one or two rows in the middle."""
    x, y = cell
    idx[y:y + 24, x:x + 32] = blank
    lines = word.split("|")
    if len(lines) == 2:
        for k, line in enumerate(lines):
            m = pixel_word(line, (2, 1, 2) if len(line) < 4 else (1, 2, 1) if len(line) < 5 else (1, 1, 1), (1, 2, 1, 2, 1))
            stamp(idx, m, x + (33 - m.shape[1]) // 2, y + 4 + 9 * k, ink, halo)
        return
    n = len(word)
    cols = (2, 2, 2) if n < 3 else (2, 1, 2) if n < 5 else (1, 2, 1) if n < 6 else (1, 1, 1)
    if pixel_word(word, cols).shape[1] > 22:
        cols = (1, 1, 1)
    wide = pixel_word(word, cols).shape[1] > 22
    rows = (1, 2, 1, 2, 1) if wide else (2, 3, 1, 3, 2)
    m = pixel_word(word, cols, rows)
    stamp(idx, m, x + (33 - m.shape[1]) // 2, y + (8 if wide else 6), ink, halo)


# ---------------------------------------------------------------- the logo
def logo_layers(scale=1.0):
    """The title logo in English, 256x125 at scale 1: RGBA picture with its black and grey rims."""
    w, h = 256, 125
    big = 2
    grad = [(0, (222, 0, 16)), (30, (238, 0, 8)), (45, (255, 32, 0)), (60, (255, 57, 8)), (90, (255, 106, 32)), (120, (255, 139, 57))]

    def ramp(points):
        ys = np.arange(h * big) / big
        a = np.stack([np.interp(ys, [p for p, _ in points], [c[i] for _, c in points]) for i in range(3)], 1)
        return Image.fromarray(np.repeat(a[:, None, :], w * big, 1).astype(np.uint8))

    def put(mask, box):
        m = mask.resize(((box[2] - box[0]) * big, (box[3] - box[1]) * big), Image.LANCZOS)
        full = Image.new("L", (w * big, h * big))
        full.paste(m, (box[0] * big, box[1] * big))
        return full

    def grow(m, r):
        for _ in range(r):
            m = m.filter(ImageFilter.MaxFilter(3))
        return m

    word = lettering("SOLBLAST", 60, "heavy", shear=0.24)
    top = lettering("GAKUEN SENTAI", 30, "heavy", xscale=1.25)
    out = Image.new("RGBA", (w * big, h * big), (0, 0, 0, 0))
    for m, face, light in ((put(word, (12, 34, 243, 113)), ramp(grad), (255, 180, 150)),
                           (put(top, (76, 5, 186, 23)), ramp([(4, (222, 222, 255)), (24, (150, 160, 190))]), None)):
        rim = 6 if light else 3
        shade = ImageChops.offset(grow(m, rim), 3 if light else 2, 3 if light else 2)
        for mask, colour in ((grow(shade, 2), (8, 8, 8)), (shade, (148, 148, 148)), (grow(m, rim), (8, 8, 8))):
            out.paste(colour + (255,), (0, 0), mask)
        if light:
            out.paste(light + (255,), (0, 0), m)
            m = m.filter(ImageFilter.MinFilter(3))
        out.paste(face.convert("RGBA"), (0, 0), m)
    return out.resize((round(w * scale), round(h * scale)), Image.LANCZOS)


def put_logo(page, at, scale, ground):
    """ground: colour behind the logo, or None for see-through."""
    lay = logo_layers(scale)
    a = lay.getchannel("A")
    if ground is None:
        a = a.point(lambda v: 255 if v > 127 else 0)
    src = Image.new("RGB", page.im.size)
    src.paste(lay.convert("RGB"), at)
    page.paint(a, src, at)


# ---------------------------------------------------------------- one function per picture
def title(path):
    p = Page(path)
    p.clear((0, 0, 256, 125))
    put_logo(p, (0, 0), 1.0, None)
    if path.startswith("OP/"):
        p.clear((0, 202, 156, 233))
        p.clear((156, 214, 208, 233))
        p.text("Creative Heads Inc.", (5, 220), 10, "sans", (206, 206, 206), align="left", xscale=1.45, weight=600)
    return p.build()


def dark(limit=150):
    return lambda r, g, b: (r < limit) & (g < limit) & (b < limit)


def lod00():
    p = Page("LOD/LOD00.TIM")
    p.clear((120, 168, 256, 236), fill=BLACK)
    put_logo(p, (126, 170), 0.49, BLACK)
    return p.build()


def lod01():
    p = Page("LOD/LOD01.TIM")
    p.clear((90, 40, 190, 112), (90, 112, 134, 154), (28, 66, 68, 150), fill=WHITE)
    p.erase((130, 100, 137, 128), dark(200), WHITE)
    p.text("Back in the day it was\nall tapes goin' bee-krrrr,\nand ya'd wait a good\nhalf hour, no sweat...", (180, 42), 9, leading=.95)
    p.text("Just how\nold are you?", (54, 112), 10, leading=.95)
    return p.build()


def lod02():
    p = Page("LOD/LOD02.TIM")
    p.clear((14, 22, 236, 78), fill=WHITE)
    p.clear((60, 100, 130, 142), fill=WHITE)
    p.text("Karin's special move No. 1:\n\"Karin Fire\"", (18, 32), 13, "sans", align="left", xscale=.93)
    p.text("FWOOOSH", (96, 112), 13, angle=-14, bold=3)
    return p.build()


def lod03():
    p = Page("LOD/LOD03.TIM")
    p.clear((82, 34, 250, 52), (92, 52, 230, 75), fill=WHITE)
    p.clear((0, 68, 46, 124), (31, 124, 41, 130), (0, 124, 24, 128), (0, 128, 13, 151), (150, 130, 155, 138), fill=WHITE)
    p.clear((108, 94, 156, 126), (120, 126, 152, 148), (136, 148, 151, 156), (200, 130, 250, 160), (232, 160, 250, 166), fill=WHITE)
    p.clear((81, 52, 92, 69), fill=WHITE)
    line = Image.new("L", (12 * SS, 18 * SS))
    ImageDraw.Draw(line).line((11.5 * SS, 1 * SS, 0, 14.5 * SS), 150, SS)
    p.paint(line.resize((12, 18), Image.BOX), BLACK, (81, 52))
    p.text("Karin's special move No. 2:\n\"Yeowch Chop\"", (248, 36), 11, "sans", align="right", xscale=.93)
    p.text("YEOWCH!", (24, 80), 11, angle=68, bold=4)
    p.text("WHAP!", (134, 100), 13, angle=-24, bold=4)
    p.text("Hi-YAH!", (222, 134), 12, angle=-14, bold=4)
    return p.build()


def lod04():
    p = Page("LOD/LOD04.TIM")
    p.clear((205, 10, 252, 50), (205, 60, 252, 200), (200, 50, 252, 62), fill=WHITE)
    p.text("What's\nthe idea,\nstickin'\nme in a\nsailor\nuniform?", (224, 62), 11, xscale=.95)
    return p.build()


def lod05():
    p = Page("LOD/LOD05.TIM")
    p.clear((10, 22, 256, 79), (10, 79, 64, 90), (10, 90, 38, 112), (218, 146, 256, 222), fill=WHITE)
    # the old lines lie on the hair: black letters with a white rim
    for box in ((38, 78, 142, 90), (38, 90, 240, 113)):
        a = np.asarray(p.im.crop(box)).astype(int)
        white = Image.fromarray(((a.min(2) > 150) * 255).astype(np.uint8))
        near = spread(white, 2)
        black = Image.fromarray(((a.max(2) < 40) * 255).astype(np.uint8))
        p.heal(ImageChops.lighter(near, ImageChops.multiply(black, spread(near, 1))), box[:2])
    corner = Image.new("L", (64, 40))
    ImageDraw.Draw(corner).polygon([(0, 0), (60, 0), (56, 6), (40, 7), (31, 14), (27, 24), (0, 24)], 255)
    p.paint(corner, WHITE, (38, 78))
    p.text("Q. If Tsuiri undid her hair buns,\n     how long would her hair be?", (12, 28), 12, "sans", halo=WHITE, width=2, align="left", xscale=.95)
    p.text("A. Actually, they're hairpieces.", (12, 91), 12, "sans", halo=WHITE, width=2, align="left")
    p.text("No\nway!?", (236, 160), 12, bold=2)
    return p.build()


def lod06():
    p = Page("LOD/LOD06.TIM")
    p.clear((79, 20, 246, 64), (10, 121, 64, 161), (24, 158, 45, 166), (45, 161, 57, 162), (160, 148, 175, 154), fill=WHITE)
    p.clear((88, 64, 120, 92), (100, 92, 120, 106), (115, 106, 172, 118), (125, 118, 172, 130), (138, 130, 172, 151), fill=WHITE)
    p.text("Karin's special move No. 3:\n\"Karin Jet\"", (246, 26), 11, "sans", align="right", xscale=.93)
    p.text("FWOOOSH", (134, 86), 13, angle=-50, bold=3)
    p.text("Buncha lies,\nthe lot\nof 'em!", (36, 114), 9, leading=1.05)
    return p.build()


def lod08():
    p = Page("LOD/LOD08.TIM")
    p.clear((36, 76, 74, 146), (33, 84, 76, 140), (44, 146, 60, 151), fill=WHITE)
    p.text("I'm\nhardly\neven\nthere...", (54, 84), 9)
    return p.build()


def lod09():
    p = Page("LOD/LOD09.TIM")
    p.clear((175, 82, 208, 184), fill=WHITE)
    p.text("I'm hardly\nin this\ngame...", (212, 100), 11)
    return p.build()


def lod10():
    p = Page("LOD/LOD10.TIM")
    p.clear((194, 55, 256, 118), (199, 118, 256, 137), (203, 137, 256, 162), (18, 94, 47, 164), fill=WHITE)
    p.text("Don't head-\nbands do\nthis when\nya wear 'em\ntoo long?", (223, 58), 9, xscale=.95, leading=1.15)
    p.text("Uh-oh...\ngotta fix\nthis...", (27, 104), 10, xscale=.97)
    return p.build()


def lod11():
    p = Page("LOD/LOD11.TIM")
    a = np.asarray(p.im).astype(int)
    blue = a[:, :, 2] - a[:, :, 0] > 30
    p.clear((0, 40, 19, 242), (19, 40, 32, 76), (19, 106, 22, 242), (111, 40, 126, 112), (205, 44, 238, 96),
            (216, 96, 238, 134), fill=WHITE)
    # beside the elbow: white up to the sleeve, but for its outline (1 px) and the pencil line over it (up to 4 px, grey)
    old = np.zeros(a.shape[:2], np.uint8)
    for y in range(76, 106):
        edge = next(x for x in range(19, 48) if blue[y, x:x + 4].all())
        old[y, 19:edge - 1] = 255
        if y < 84:
            line = np.arange(edge - 5, edge - 1)
            old[y, line[a[y, line].max(1) >= 90]] = 0
    p.paint(Image.fromarray(old), WHITE)
    p.text("Hey,\nTatsui...\nour\nschool\npool's got\nno water\nslide...", (27, 128), 10, xscale=.95)
    p.text("Is that\nreally\nworth\ncrying\nabout?", (232, 50), 10)
    return p.build()


def lod12():
    p = Page("LOD/LOD12.TIM")
    p.clear((13, 27, 246, 165), (146, 172, 256, 236), fill=BLACK)
    p.text("A Request", (130, 38), 15, "sans", WHITE)
    p.text("When you play this game,\nplease keep the room\nbright and sit well back\nfrom the television.", (130, 70), 13, "sans", WHITE, leading=1.1)
    put_logo(p, (146, 174), 0.42, BLACK)
    return p.build()


# the month cards
MONTHS = {1: "JAN", 2: "FEB", 3: "MAR", 5: "MAY", 6: "JUN", 7: "JUL", 8: "AUG", 9: "SEP", 10: "OCT", 11: "NOV", 12: "DEC"}


def parts(m):
    """Connected parts of a boolean picture, as lists of (y, x)."""
    left, out = set(zip(*np.nonzero(m))), []
    while left:
        todo, part = [left.pop()], []
        while todo:
            y, x = todo.pop()
            part.append((y, x))
            for n in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if n in left:
                    left.remove(n)
                    todo.append(n)
        out.append(part)
    return out


def month(n):
    p = Page(f"SCHE1/{n}X1.TIM")
    a = np.asarray(p.im).astype(int)
    old = np.zeros(a.shape[:2], np.uint8)
    for part in parts((a.min(2) > 235) & (np.asarray(p.alpha) > 0)):
        ys = [y for y, _ in part]
        if 28 <= max(ys) - min(ys) + 1 <= 42 and max(ys) >= 110:  # the numerals and the sign for month
            for y, x in part:
                old[y, x] = 255
    old = spread(Image.fromarray(old), 3)
    if n == 3:  # a photograph: cover the old sign with blossom from the left
        p.paint(old, ImageChops.offset(p.im, 64, 0))
    else:
        p.heal(old)
    m = lettering(MONTHS[n], 29, "sans", weight=700)
    p.text(MONTHS[n], (119 - m.width / 2, 86), 29, "sans", WHITE, halo=BLACK, width=3, weight=700)
    return p.build()


def pattern():
    """The outline lettering behind the text boxes: 64x64, tiled. Its 16 palettes are ramps, so numbers can be blended."""
    t = Tim.parse((TREE / "SCHE1/W_P_C.TIM").read_bytes())
    idx = t.indices
    word = lettering("SOLBLAST", 26, "heavy", shear=-.12, angle=14)
    word = word.resize((58, 38), Image.LANCZOS)
    full = Image.new("L", (64, 64))
    full.paste(word, (3, 13))
    inner = np.asarray(full) / 255
    rim = np.clip(np.asarray(spread(full, 1)) / 255, 0, 1)
    ramp = np.interp(np.arange(64), [13, 50], [8, 12])[:, None]
    v = 11 * (1 - rim) + 2 * rim
    v = v * (1 - inner) + ramp * inner
    idx[:, :64] = np.clip(np.round(v), 1, 13)
    t.indices = idx
    return t


# the red star on the curry bag, traced: tips and the corners between them, and the pale spot on it
STAR = [(82, 124), (83, 134), (92.5, 129), (92, 138), (102.7, 135.5), (100, 141), (114.4, 136.8), (107, 144.6), (122.3, 149.6),
        (110.6, 154.6), (112, 164.5), (102.3, 162), (109.4, 176.8), (90, 163.8), (87.7, 174.5), (81.5, 163.8), (69.8, 176.5),
        (67.3, 158.8), (56, 163.8), (60.7, 155.5), (46.5, 152), (58, 145), (53, 137.6), (64, 138.5), (62.3, 132), (69, 134.7),
        (69.4, 125), (75.6, 133.4)]
SHINE = [(73, 133), (83, 134.5), (88.5, 135), (93.5, 143), (93, 149.5), (84, 150), (80, 142), (76, 138)]


def curry():
    p = Page("CHR7/EG_199.TIM")
    size, big = p.im.size, 8

    def area(points):
        m = Image.new("L", (size[0] * big, size[1] * big))
        ImageDraw.Draw(m).polygon([(x * big, y * big) for x, y in points], 255)
        return m

    def small(m):
        return m.resize(size, Image.BOX)

    star, face = area(STAR), area(STAR)
    for _ in range(big * 5 // 4 // 2):
        face = face.filter(ImageFilter.MinFilter(5))
    clean = Image.new("RGB", size, (8, 0, 82))
    clean.paste((205, 0, 41), (0, 0), small(face))
    clean.paste((222, 131, 164), (0, 0), ImageChops.multiply(small(area(SHINE)), small(face)))

    # the old letters with their shadow: inside the star they give way to the traced star, outside to what lies around it
    a = np.asarray(p.im).astype(int)
    yellow = (a[:, :, 0] > 190) & (a[:, :, 1] > 150) & (a[:, :, 2] < 110)
    white = a.min(2) > 200
    old = np.zeros(a.shape[:2], np.uint8)
    old[128:168, 50:122] = yellow[128:168, 50:122] * 255
    kana = np.zeros_like(old)
    kana[162:192, 78:120] = white[162:192, 78:120] * 255
    old, kana = (spread(Image.fromarray(m), px).point(lambda v: 255 if v else 0) for m, px in ((old, 2), (kana, 1)))
    old, kana = (ImageChops.lighter(m, ImageChops.lighter(shifted(m, 1, 1), shifted(m, 1, 2))) for m in (old, kana))
    inside = small(star).point(lambda v: 255 if v > 127 else 0)
    p.paint(ImageChops.subtract(kana, inside), (148, 198, 0))
    p.heal(ImageChops.subtract(old, kana))
    p.paint(ImageChops.multiply(ImageChops.lighter(old, kana), inside), clean)
    for colour, d in ((BLACK, 1), ((255, 239, 0), 0)):
        p.text("EXTRA\nHOT!", (87 + d, 134 + d), 9, "sans", colour, angle=-12, weight=700, leading=.85)
    for colour, d in ((BLACK, 1), (WHITE, 0)):
        p.text("CURRY", (98 + d, 160 + d), 12, "sans", colour, angle=-38, weight=700)
    return p.build()


# ---------------------------------------------------------------- icons and name plates
SCHEDULE = {  # row, column of the 32x24 cells
    (1, 5): "MON", (1, 6): "TUE", (1, 7): "WED", (2, 0): "THU", (2, 1): "FRI", (2, 2): "SAT", (2, 3): "SUN", (2, 5): "SAVE",
    (2, 6): "RUN", (2, 7): "TRAIN", (3, 0): "DEV", (3, 1): "NORMAL", (3, 2): "WEAK", (3, 3): "SPECIAL", (3, 4): "IRON|FIST",
    (3, 5): "FOCUS", (3, 6): "COUNTER", (3, 7): "FORE|SIGHT", (4, 0): "HOT|BLOOD", (4, 1): "UP|GRADE", (4, 2): "WEAPON", (4, 4): "PLAN"}
STATS = [(0, "STUDY"), (16, "HEALTH"), (48, "SENSE"), (80, "LOVE"), (96, "GUTS"), (128, "SPORTS"), (160, "FIGHT"), (192, "HERO")]
STUDY_2 = (224, 232)  # the second half of STUDY: the original shares it with the word next to it
BATTLE = {
    (0, 0): "ATTACK", (0, 1): "MOVE", (0, 2): "END", (0, 5): "NORMAL", (0, 6): "ACTION", (0, 7): "DEFEND", (1, 0): "WEAPON",
    (1, 1): "SPECIAL", (1, 2): "SUPPORT", (1, 3): "COVER", (1, 4): "SUB", (1, 5): "JOINT", (1, 6): "IRON|WALL", (1, 7): "ABILITY",
    (2, 0): "YES", (2, 1): "NO"}


def schedule():
    t = Tim.parse((TREE / "SCHE1/EYE_C51.TIM").read_bytes())
    idx = t.indices
    blank = idx[160:184, 96:128].copy()
    blank[:, 16:] = blank[:, 15::-1]  # another frame touches its right half
    ink, rim = (17, 17, 18, 18, 19), 31
    for (row, col), word in SCHEDULE.items():
        icon(idx, (32 * col, 24 * row), blank, word, ink, rim)
    # the date reads month / day: a stroke for the first sign, nothing for the second
    idx[6:18, 224:256] = 30
    for x in (226, 242):
        idx[18, x:x + 12] = idx[19, x + 1:x + 11] = 30
    for j in range(12):
        x = 235 - j * 7 // 11
        idx[6 + j, x:x + 2] = ink[j * 5 // 12]
    # names of the abilities, 16 px high; STUDY gets cells of its own
    idx[118:136, 0:224] = 0
    for x, word in STATS:
        wide = pixel_word(word, (1, 1, 1) if word == "LOVE" else (1, 2, 1), (2, 2, 1, 2, 2))
        cell = np.zeros((16, 32), np.uint8)
        stamp(cell, wide, 0 if word == "LOVE" else max(1, (32 - wide.shape[1]) // 2), 4, (17, 18, 20), rim)
        if word == "STUDY":
            idx[120:136, 0:16] = cell[:, :16]
            idx[STUDY_2[1]:STUDY_2[1] + 16, STUDY_2[0]:STUDY_2[0] + 16] = cell[:, 16:]
        else:
            w = 16 if word == "LOVE" else 32
            idx[120:136, x:x + w] = cell[:, :w]
    # skill
    idx[240:249, 7:34] = 30
    stamp(idx, pixel_word("SKILL", (1, 2, 1), (1, 2, 1, 2, 1)), 9, 241, (17, 18, 20))
    t.indices = idx
    return t


# Plates in the battle picture: heroes are one strip (the EXE holds x, y, cells of 8 px), enemies are cells of 8x8.
HEROES = ["SOL RED", "SOL BLUE", "SOL YELLOW", "SOL GREEN", "SOL PINK", "SOL ORANGE", "SOL WHITE", "CAPTAIN D", "CAPTAIN ACE"]
ENEMIES = {"MOOKOR": (0, 3, 4, 5), "LACKEYOR": (1,), "HENCHOR": (2, 6), "HENCHOR M": (7,), "SHIDO": (20,)}  # rows of the cell table
HERO_TABLE, ENEMY_TABLE, ENEMY_ROWS, NO_CELL = 0x800B0380, 0x800B03CC, 22, (160, 192)
PERCENT = (160, 200)  # the % of the hit rates: 59 sprites in the EXE draw this cell


def plates():
    """{name: (x, y)} in the battle picture. The robots' letters at the right edge, y 192-223, stay, and so does the column
    x 160-167 beside them: the blank cell and PERCENT. KARIN stays at (216, 160) where FUN_80059b00 hardcodes u=0xd8 v=0xa0 w=24."""
    spots = [(160 if i < 7 else 168, 136 + 8 * i) for i in range(11)]
    out = dict(zip([*HEROES, "LACKEYOR", "HENCHOR"], spots))
    out["MOOKOR"], out["SHIDO"], out[""] = (216, 136), (216, 144), (216, 152)
    out["KARIN"], out["HENCHOR M"] = (216, 160), (216, 168)
    return out


def plate_width(x):
    """The plates in the right-hand column have 40 px, the others 56."""
    return 40 if x == 216 else 56


def battle():
    t = Tim.parse((TREE / "FIGHT1/BA_E_C4P.TIM").read_bytes())
    idx = t.indices
    blank = idx[48:72, 64:96].copy()
    core = blank[4:20, 7:25]
    core[np.isin(core, (17, 18, 19, 20, 21, 22, 23, 31))] = 30
    for (row, col), word in BATTLE.items():
        icon(idx, (32 * col, 24 * row), blank, word, (23, 23, 23, 19, 19), 31)
    idx[136:192, 160:256] = idx[192:224, 168:224] = idx[216:224, 224:256] = 0
    idx[208:216, 88:160] = idx[216:224, 72:80] = 0  # three names the game never draws
    for name, (x, y) in plates().items():
        if name:
            m = pixel_word(name, (1, 1, 1), (1, 2, 1, 1, 1))
            cell = np.zeros((8, plate_width(x)), np.uint8)
            stamp(cell, m, 1, 1, (103, 103, 97, 97, 97), 47)
            idx[y:y + 8, x:x + cell.shape[1]] = cell
    t.indices = idx
    return t


def guard_labels():
    """Four 16x8 labels over a defending unit: DEFEND, IRON WALL, SUB, COVER, cut to what 16 pixels hold."""
    t = Tim.parse((TREE / "FIGHT1/EF_P.TIM").read_bytes())
    idx = t.indices
    idx[248:256, 0:64] = 0
    for i, word in enumerate(("DEF", "IRON", "SUB", "COV")):
        cols = (1, 1, 1) if len(word) > 3 else (1, 2, 1)
        letters = [pixel_word(c, (1, 1, 1) if c == "V" else cols, (1, 2, 1, 2, 1)) for c in word]  # a V with a flat foot is a U
        m = np.hstack([np.pad(a, ((0, 0), (0, 1))) for a in letters])[:, :-1]
        x = 16 * i + (16 - m.shape[1]) // 2
        for j, k in zip(*np.nonzero(m)):
            idx[248 + j, x + k] = 1
    t.indices = idx
    return t


def patch_exe(exe, writes=None):
    """The EXE's sprite tables for the pictures that needed other cells."""
    new = bytearray(exe)

    def put(at, *values, by="gfx"):
        off = at - 0x8000F800
        raw = b"".join(v.to_bytes(2, "little") for v in values)
        if writes is not None:
            writes.append((off, bytes(exe[off:off + len(raw)]), raw, by))
        new[off:off + len(raw)] = raw

    def get(at):
        return int.from_bytes(exe[at - 0x8000F800:at + 2 - 0x8000F800], "little")

    def expect(at, value):
        if get(at) != value:
            raise ValueError(f"{at:#x}: {get(at)}, not {value}")

    expect(0x800AA3D6, 32)
    put(0x800AA3D6, *STUDY_2, by="gfx:study")
    at = plates()
    for i, name in enumerate(HEROES):
        expect(HERO_TABLE + 6 * i + 4, 6)
        put(HERO_TABLE + 6 * i, *at[name], plate_width(at[name][0]) // 8, by=f"gfx:hero:{i}")
    for row in range(ENEMY_ROWS):
        name = next((n for n, rows in ENEMIES.items() if row in rows), None)
        for i in range(7):
            cell = ENEMY_TABLE + 28 * row + 4 * i
            u, v = at[name or ""]
            if name:
                put(cell, *((u + 8 * i, v) if i < plate_width(u) // 8 else at[""]), by=f"gfx:enemy:{row}:{i}")
            elif (get(cell), get(cell + 2)) == NO_CELL:
                put(cell, *at[""], by=f"gfx:enemy:{row}:{i}")
    return bytes(new)


PICTURES = {
    "OP/OP_TI_3B.TIM": lambda: title("OP/OP_TI_3B.TIM"), "DATAM1/OP_TI_03.TIM": lambda: title("DATAM1/OP_TI_03.TIM"),
    "LOD/LOD00.TIM": lod00, "LOD/LOD01.TIM": lod01, "LOD/LOD02.TIM": lod02, "LOD/LOD03.TIM": lod03, "LOD/LOD04.TIM": lod04,
    "LOD/LOD05.TIM": lod05, "LOD/LOD06.TIM": lod06, "LOD/LOD08.TIM": lod08, "LOD/LOD09.TIM": lod09, "LOD/LOD10.TIM": lod10,
    "LOD/LOD11.TIM": lod11, "LOD/LOD12.TIM": lod12, **{f"SCHE1/{n}X1.TIM": (lambda n=n: month(n)) for n in MONTHS},
    "SCHE1/EYE_C51.TIM": schedule, "SCHE1/W_P_C.TIM": pattern, "FIGHT1/BA_E_C4P.TIM": battle, "FIGHT1/EF_P.TIM": guard_labels,
    "CHR7/EG_199.TIM": curry}


def edits():
    """{disc path: bytes} of all redrawn pictures."""
    out = {}
    for path, make in PICTURES.items():
        out[path] = make().build()
        if len(out[path]) != (TREE / path).stat().st_size:
            raise ValueError(f"{path}: the size changed")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*")
    ap.add_argument("--out", type=Path, default=ROOT / "work/gfx/en")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for path, make in PICTURES.items():
        stem = Path(path).stem
        if a.names and stem not in a.names:
            continue
        t = make()
        n = len(t.palettes())
        for c in range(n):
            t.image(c).save(a.out / f"{path.split('/')[0]}_{stem}{f'_c{c}' if n > 1 else ''}.png")
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
