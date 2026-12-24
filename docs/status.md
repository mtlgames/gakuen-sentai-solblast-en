# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build (phase 2, debug tool, passed 2026-12-25). No build yet.
- **Done:** recon (`docs/re/`), no earlier patch exists. Debug tool (`docs/re/debug-tool.md`): 393 scenes from a cold boot (every
  story file, choice, battle, ending, month card, loading picture, menu), string viewer, save editor, free RAM proven in every
  mode. Scope: ~8,500 story boxes (197,000 characters, ~5,900 different boxes), ~530 EXE strings plus credits, 30 pictures to redraw.
- **Next:** phase 3. Rebuild the disc from `work/disc/tree` and `layout.xml` with `tools/mkpsxiso/` and prove it identical to the dump
  (`docs/re/disc.md`), as a test; write `tools/build.py` around it.
- **Known for later phases:**
  - No font on the disc (BIOS kanji ROM, two converter routines); a box is 288 px x 8 rows, 3 visible; ASCII letters are commands and
    spaces are stripped at load, so English needs 2-byte codes and a VWF. Free RAM for it: 0x80197000-0x801E8000.
  - The warps write fixed RAM addresses: keep the game's variables where they are when code is patched.
  - `FIGHT1/EF_P.TIM` is real text (labels over defending units), not a leftover: it needs redrawing.
  - There is no game-over screen, and `S_26D.DAT` and `S_08B.DAT` are never loaded.
- **Open bugs:** none.
- **Waiting on the user:**
  - Not blocking: keyboard input in the emulator's own window was not tried by hand (unattended run); scripted input
    works. To test: open `tools/pcsx/pcsx-redux.exe`, load the .cue and press Enter (Start) at the title.
