# Disc

Unpack (relative paths matter, see the skill's `platform-ps1.md`):

    tools/mkpsxiso/mkpsxiso-2.30-win64/dumpsxiso.exe -x work/disc/tree -s work/disc/layout.xml "rom/Gakuen Sentai Solblast (Japan).cue"

## Files (verified: dumpsxiso listing, 621 files)

- `SLPS_018.52` (751,616 bytes): the only executable; file names are plain strings in it (`\SOUND5\M56.SEQ;1`).
- `STORY1`-`STORY4/S_*.DAT`: 87 files, ~710 KB, the story scripts (below). `S_08B.DAT` is empty.
- `*.TIM`, loose and with the standard extension: `CHR1`-`CHR8` (portraits by name, `EG_nnn`), `EBG1`-`EBG2`,
  `IVENT1`-`IVENT4`, `LOD`, `OP`, `FIGHT1`-`FIGHT2`, `SCHE1`, `DATAM1`. No archives seen.
- `XA1/*.XA` (305 MB): one XA file, probably all the voices (guess). No .STR movie file.
- `SE`, `SOUND*`: VAB/SEQ sound. `DA/*.WAV`, `DAPLUS.WAV`: the CD audio tracks.

Story scripts: `story-script.md`. File names the EXE never uses, and names it uses that aren't on the disc (`4X1.TIM`,
`EG_223`-`EG_250` and others), are normal here: the game ships with leftovers.

## Boot (verified: `work/qa/boot`, `work/qa/ng`)

Logos (Caravan Interactive, Creative Heads), opening, title at about frame 3300: NEW GAME / LOAD GAME already in English,
the logo is Japanese. Start opens the first story scene (S_01A). Title copyright: (c)1998 Caravan Interactive Inc.,
Creative Heads Inc.
