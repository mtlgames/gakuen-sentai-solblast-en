# Disc

Unpack (relative paths matter, see the skill's `platform-ps1.md`):

    tools/mkpsxiso/mkpsxiso-2.30-win64/dumpsxiso.exe -x work/disc/tree -s work/disc/layout.xml "rom/Gakuen Sentai Solblast (Japan).cue"

## Files (verified: dumpsxiso listing, 621 files)

- `SLPS_018.52` (751,616 bytes): the only executable; file names are plain strings in it (`\SOUND5\M56.SEQ;1`).
- `STORY1`-`STORY4/S_*.DAT`: 87 files, ~710 KB, the story scripts (below). `S_08B.DAT` is empty.
- `*.TIM`, loose and with the standard extension: `CHR1`-`CHR8` (portraits by name, `EG_nnn`), `EBG1`-`EBG2`,
  `IVENT1`-`IVENT4`, `LOD`, `OP`, `FIGHT1`-`FIGHT2`, `SCHE1`, `DATAM1`. No archives seen.
- `XA1/SOL_XA0.XA` (305 MB): one XA file, the voice clips of the story's `V` command. No .STR movie file.
- `SE`, `SOUND*`: VAB/SEQ sound. `DA/*.WAV`, `DAPLUS.WAV`: the CD audio tracks.

Story scripts: `story-script.md`. File names the EXE never uses, and names it uses that aren't on the disc (`4X1.TIM`,
`EG_223`-`EG_250` and others), are normal here: the game ships with leftovers.

## Rebuild (verified: `tools/build.py --identity`, `tests/test_build.py`)

`mkpsxiso` 2.30 packs `work/disc/tree` + `layout.xml` back to all 7 tracks byte for byte. `tools/build.py` never touches the tree:
changed files go to `work/disc/patched/` and a generated layout points at them with `source=`. The result is one `.bin`
holding all tracks. The audio tracks stay the dump's, so a release can patch `(Track 1).bin` alone: it is the image minus the
length of tracks 2-7.

**Files may grow and move.** Nothing in the game holds a sector number:
- Files load by name; the voice file is found with `CdSearchFile` (0x8001D960, start kept at 0x800C6BF8) and `V` offsets count from it
  (0x8001DA40); music plays by track number from the disc's table of contents (`CdlPlay` in 0x80098CA4). Read in the code only: nobody listened.
- With every file after the EXE 64 sectors later, all 393 warp scenes passed (2026-12-25): 338 proof shots matched the original's,
  55 differed; the 6 compared by eye differ in animation frames and a random attack target.

RAM limits still apply to longer files: story and compiler buffers, EXE and free RAM are in `text-engine.md`.

## Boot (verified: `work/qa/boot`, `work/qa/ng`)

Logos (Caravan Interactive, Creative Heads), opening, title at about frame 3300: NEW GAME / LOAD GAME already in English,
the logo is Japanese. Start opens the first story scene (S_01A). Title copyright: (c)1998 Caravan Interactive Inc.,
Creative Heads Inc.
