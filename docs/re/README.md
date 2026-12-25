# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `disc.md` | Disc layout, how to unpack it, boot route | verified |
| `text-engine.md` | Font (BIOS), text box, inline codes, other text drawing, memory map, free space | verified |
| `vwf.md` | Our proportional text engine: codes, hooks, memory, measured boxes | verified (`tools/check_boxes.py`) |
| `story-script.md` | STORY*.DAT source format, commands, compiler, game modes | verified (`tools/debug/check_compile.py`) |
| `debug-tool.md` | Warps, string viewer, save editor; game states, calendar, save format, free RAM | verified (`tools/debug/check_scenes.py`) |
| `exe-text.md` | Japanese in the EXE: ranges, pointer tables, what is not text | verified (`tests/test_recon.py`, `tests/test_extract.py`) |
| `graphics.md` | Every picture with drawn Japanese, every picture without | verified (`tests/test_recon.py`) |

No compression and no archives anywhere on the disc. No earlier patch in any language: web searches on 2026-12-25 found none.

Text: `tools/extract.py` (disc -> `script/`, format of the entries), `tools/story.py` and `tools/exetext.py` (codecs, reinsertion).

Tools: `tools/re_listing.py` (annotated disassembly, xrefs), `tools/tim.py` (TIM read/write), `tools/montage.py` (contact sheets),
`tools/debug/recon.lua` (font, text-box and RAM trap probe for `emu.py`).
