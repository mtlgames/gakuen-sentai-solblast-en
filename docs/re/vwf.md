# The proportional text engine

Code: `asm/engine.asm`; font, codes, wrapping and the patched EXE: `tools/vwf.py`. Verified: `tests/test_vwf.py` runs the assembled
code in unicorn and compares every pixel with the font files; the marker build shows it in every box (`tools/debug/box_shots.py`),
with the interpreter (`--debugger`) giving the same frames as the dynarec; `tools/debug/check_japanese.py` compares untranslated
Japanese drawn by it with the original disc.

## Codes in the text

| Bytes | Drawn |
|---|---|
| lead 0xEB-0xF8, trail 0x40-0xFF | a pair of letters: entry (lead - 0xEB) * 192 + trail - 0x40 of the pair table |
| lead 0xF9 | the pen moves to pixel (trail - 0x40) * 2, never back (`[x96]` in `script/`) |
| any other lead | a BIOS kanji, 16 px, as in the original |

- Two letters a code: English takes about the bytes of the Japanese, and appears at about its speed (the game counts codes).
  The build picks the pairs from the text it packs, so **the codes differ from build to build**.
- The BIOS ROM has nothing at 0xEB-0xF9. The game's compiler and its readers step over the byte after a lead without
  looking at it, so any trail byte is safe.

## Hooks

| Original | Now |
|---|---|
| 0x8001E74C box raster | `raster`: up to 9 codes a frame into 0x801785C0, cleared at the start of a box; the pen (0x800C6838) is in px |
| 0x8001E73C | start of a row beside a portrait: 48 px (was column 3) |
| 0x8001F488 in the reveal 0x8001ED48 | `reveal`: widens the row's two sprites by the width of the code. Raster and reveal wrap by the same rule |
| 0x8001FAF4 move list | `battle_list`; its records (0x80072FA4, 0x80072FE8) are now 128 bytes each, in our own table |
| 0x8001FC60 save menu | `save_menu`: reads our own copy of the labels; the game's copy has a fixed size |
| 0x8001FE40 credits | `credits`: `R` and `E` work there; 256 characters without either still fill a page |

`R` past the 8th row ends the box (the original wrote past its buffer).

## Memory

The EXE on the disc is longer: the console loads the new part at 0x800C7000, over variables that the game clears at start.
The new entry point there copies it to 0x8019B000 (free RAM, `debug-tool.md`), flushes the instruction cache and jumps to the
old entry point. Then: code, widths, glyphs, pair table, move records, save menu labels, string pool; room up to 0x801E8000.
The string viewer keeps the 16 KB from 0x80197000.

EXE strings go back into their slot if they fit, else into the pool; pointer tables and the `lui`/`addiu` pairs follow
(`exetext.rebuild_english`).

## Boxes (measured on the marker build; limits in `tools/windows.py`, shots in `docs/boxes.tsv`)

- Every text box row is 288 px; 3 rows show in story and schedule, 2 in battle. More than 3 scroll, up to 8.
- `tools/vwf.py` breaks rows at spaces at build time. `[n]` is only for a break that is meant.
- **The yes/no cursor sits on a fixed row** (3 in card messages, 2 in battle) because the Japanese questions wrap to fill the rows above.
  `exetext.layout` adds the blank rows. The cursor covers 0-127 and 144-271, so the last row is written `Yes[x144]No`.
- In a story choice the cursor covers the whole row, one row for each option.
- The save menu is one picture cut into sprites by a table (0x800AAAA2-0x800AADF1: x, y, u, v, w, h). `exetext.save_sprites` rewrites it so
  that "Page", "Month" and "Day" stand before their numbers. The code itself writes only the digits' u, the h of hidden
  sprites, and the fields of NEW (128, 32) and Next Page (112, 16): those three stay where the original has them.
- Points (`points`) are counted by 0x80042B80, called from the training-day code (a small game there: guess, not seen in a run);
  their shot is forced with `SHOW` in the schedule's box.
- Save titles are drawn only by the console's own memory card screen, in its own full-width font. The emulator doesn't get into
  that screen (tried without a disc and with an audio disc), so they are checked in the card file.
