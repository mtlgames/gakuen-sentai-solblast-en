# Text engine (SLPS_018.52)

RAM address = file offset + 0x8000F800. `gp` = 0x800C67FC. Read the code with `tools/re_listing.py` (build, func, xref, calls).
"verified (code)" = read in the disassembly; "verified (run)" = seen in the emulator with `tools/debug/recon.lua`.

## Font: BIOS kanji ROM (verified, run)

No font on the disc. `Krom2RawAdd` (B0:51, stub 0x8008E120) returns a 16x15 1-bit glyph for a Shift-JIS code. In a
16,000-frame run from boot through two story files its only callers were these two routines:

| Routine | Does | Used by |
|---|---|---|
| 0x8001F778 (a0 text, a1 buffer) via 0x8001F884 | glyph -> 16x16 4bpp (8 bytes x 16 rows) | text box 0x8001E74C, 0x8001EA58, credits 0x8001FE40 |
| 0x8001F9D8 (a0 text, a1 buffer) | glyph -> 16x16 8bpp (16 bytes x 16 rows) | 0x8001FAF4 (battle), 0x8001FC60 (save menu) |

Colour tables: 0x800A9568 (4bpp) and 0x800A9588 (8bpp), 16 entries each, 4 font bits -> 4 pixels.
A missing glyph is drawn as a solid block. Every string goes through one of these, so a hook in the two converters (or their
callers, for VWF) covers all text on the disc.

## Text box (verified, code and run)

- `0x8001E65C(a0 text, a1 speed, a2 flags, a3 portrait)` starts a box; -1 keeps the old speed/flags. Everything but the
  battle list, save menu and credits uses it: story, help lines, prompts, battle messages.
- `0x8001E74C` rasterises up to 9 characters a frame into the buffer at 0x801785C0, then 0x8001E5F8 uploads it to
  VRAM (960,256), 36x256 halfwords = 144x256 px at 4bpp.
- Buffer layout: 18 columns x 8 text rows of 16x16 cells; one text row is two strips of 9 cells (144 px), the right half stored
  under the left. **One box holds at most 8 rows of 18 cells = 288 px; 3 rows (48 px) show at once** and the rest scroll up.
- a3 not 0: text starts at column 3 of each row (0x800C6838), 15 columns.
- After 18 columns the text wraps by itself, at any character. `R` = new row, `E` = end.
- `0x8001ED48` reveals the text: it widens the row's two sprites (structs of 0x24 bytes at 0x80188788) by 16 px a character.
  A VWF must change the raster step, the 9-column split and this 16 px step together.
- Inline codes are ASCII bytes in the text (jump tables 0x800108C0 raster, 0x80010918 reveal), arguments are raw bytes:

| Code | Argument bytes | Meaning |
|---|---|---|
| `R` | 0 | new row |
| `E` | 0 | end of the box |
| `S` | 1 | text speed (0xFF = at once) |
| `M` | 1 | music |
| `W` | 2 | wait, frames (big-endian) |
| `V` | 6 | voice clip: start (4), length or end (2), in units of 5 sectors |
| `C` | 3 | portrait change |
| `X` | 0 | wait for the voice clip, then the button |

  Any other single byte below 0x81 or in 0xA0-0xDF is skipped, so half-width ASCII is never drawn.

## Other text drawing (verified, code)

- `0x8001FAF4`: battle special-move list (one caller, 0x80072F3C): 16 cells a row, uploaded to (0x180,0xE0), 0x80x0x20
  halfwords = 256x32 px at 8bpp: two rows only.
- `0x8001FC60`: save menu labels, one string of fixed 16-cell rows (0x80012274), uploaded to (0x300,0x100), 256x80 px.
- `0x8001FE40`: credits (mode 4): five pages at the pointers in 0x800AEE38, each exactly 256 characters = 16x16 cells, no
  terminator read (a 256-character block is copied).
- 0x8001EA58 (20 columns a row): no reference found (guess: unused).

## Memory (verified, run, as far as the run went)

- BSS 0x800C6AE8-0x80196F88 is cleared at start. The game never calls malloc (no A0:33 stub).
- Stack from 0x80200000 down; biggest frames 0x12D00 (story compiler) and 0x11040 (TIM loader).
- **Free RAM: 0x80197000-0x801E8000 stayed untouched** (trap fill 0xA5, title, two story files, a loading screen:
  `emu.py ... --script tools/debug/recon.lua --var NOHOOKS=true`). Not yet run in battle, schedule, save or credits: repeat
  there with the phase-2 warps before code depends on it, and prefer the low end.
- **Dead code in the EXE**, no reference found (guess until trapped): 0x800407A0-0x80041EE8 (a leftover stat editor,
  5.9 KB), 0x800452F8-0x80045758 (stat printout), 0x8001EA58-0x8001ED44.
- Story file buffer 0x8015CA78; next variable used by code is past 0x8016CA78 (64 KB). Compiler buffer: 65,000 bytes for the
  stripped script. Largest story file: 34,609 bytes (`S_08A.DAT`).
