# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build (phase 4, extract, passed 2026-12-25). No English yet: `tools/build.py` builds the
  original disc plus whatever `en` is filled in `script/`.
- **Done:** recon (`docs/re/`), no earlier patch exists. Debug tool (`docs/re/debug-tool.md`): 393 scenes from a cold boot (every
  story file, choice, battle, ending, month card, loading picture, menu), string viewer, save editor, free RAM proven in every
  mode. Scope: ~8,500 story boxes (197,000 characters, ~5,900 different boxes), ~530 EXE strings plus credits, 30 pictures to redraw.
  Identity build: all 7 tracks byte for byte (`tests/test_build.py`); files may grow and move on the disc (`docs/re/disc.md`).
  Extraction (`tools/extract.py`): `script/` holds 9,019 entries, 8,466 story boxes in 84 files (143 are choices) and 553 EXE
  strings in 19 box groups; roundtrip and coverage in `tests/test_extract.py`; our copy of the story compiler equals the game's RAM.
- **Next:** phase 5. Decide font and VWF (hook the two BIOS glyph converters, `text-engine.md`), then a marker build and the width
  gate per box group (`box` in `script/`). Still to write: EXE string relocation (`exetext.rebuild` raises "needs relocation";
  `String.refs` lists every pointer), and the English character codes (`story.widen` writes full-width characters for now).
- **Known for later phases:**
  - No font on the disc (BIOS kanji ROM, two converter routines); a box is 288 px x 8 rows, 3 visible; ASCII letters are commands and
    spaces are stripped at load, so English needs 2-byte codes and a VWF. Free RAM for it: 0x80197000-0x801E8000.
  - The warps write fixed RAM addresses: keep the game's variables where they are when code is patched.
  - `FIGHT1/EF_P.TIM` is real text (labels over defending units), not a leftover: it needs redrawing.
  - There is no game-over screen, and `S_26D.DAT` and `S_08B.DAT` are never loaded.
  - `[T]`, `[F]`, `[!!]`, `[?]`, `[6057,6073]` in `jp` are typos of the developers that draw nothing (`story.is_typo`): the
    `batches.py` adapter must let English drop them.
  - The save menu labels and the system save title are copied to a fixed size: no longer than the original.
- **Open bugs:** none.
- **Waiting on the user:**
  - Not blocking: keyboard input in the emulator's own window was not tried by hand (unattended run); scripted input
    works. To test: open `tools/pcsx/pcsx-redux.exe`, load the .cue and press Enter (Start) at the title.
