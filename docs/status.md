# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (phase 1, recon, passed 2026-12-25). No build yet.
- **Done:** text engine, story script format, EXE text ranges and graphics survey written up in `docs/re/` and checked by
  `tests/test_recon.py`. No earlier patch exists. Scope: ~8,500 story boxes (197,000 characters, ~5,900 different boxes),
  ~530 EXE strings plus credits, 29 pictures to redraw.
- **Next:** phase 2. Warp from a cold boot: write the story file number (0x800C6BCE) and game mode (0x800C6BD0), see
  `docs/re/story-script.md` §Game modes. Battle types are 0x800C6BCC. With the warps, also:
  - run the free-RAM trap (`tools/debug/recon.lua`, `NOHOOKS=true`) in battle, schedule, save menu and credits;
  - look for the leftover strip of `EF_P.TIM` in battle, and settle the `P` codes marked "guess".
- **Known for phase 5:** no font on the disc (BIOS kanji ROM, two converter routines); a box is 288 px x 8 rows, 3 visible;
  ASCII letters are commands and spaces are stripped at load, so English needs 2-byte codes and a VWF.
- **Open bugs:** none.
- **Waiting on the user:**
  - Not blocking: keyboard input in the emulator's own window was not tried by hand (unattended run); scripted input
    works. To test: open `tools/pcsx/pcsx-redux.exe`, load the .cue and press Enter (Start) at the title.
