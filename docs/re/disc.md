# Disc and first look (phase 0 notes; phase 1 completes them)

Unpack (relative paths matter, see the skill's `platform-ps1.md`):

    tools/mkpsxiso/mkpsxiso-2.30-win64/dumpsxiso.exe -x work/disc/tree -s work/disc/layout.xml "rom/Gakuen Sentai Solblast (Japan).cue"

## Files (verified: dumpsxiso listing, 621 files)

- `SLPS_018.52` (751,616 bytes): the only executable; file names are plain strings in it (`\SOUND5\M56.SEQ;1`).
- `STORY1`-`STORY4/S_*.DAT`: 87 files, ~710 KB, the story scripts (below). `S_08B.DAT` is empty.
- `*.TIM`, loose and with the standard extension: `CHR1`-`CHR8` (portraits by name, `EG_nnn`), `EBG1`-`EBG2`,
  `IVENT1`-`IVENT4`, `LOD`, `OP`, `FIGHT1`-`FIGHT2`, `SCHE1`, `DATAM1`. No archives seen.
- `XA1/*.XA` (305 MB): one XA file, probably all the voices (guess). No .STR movie file.
- `SE`, `SOUND*`: VAB/SEQ sound. `DA/*.WAV`, `DAPLUS.WAV`: the CD audio tracks.

## Story scripts (verified: decodes as CP932 text; the meaning of the commands is a guess)

Plain Shift-JIS text, one command per line, CRLF. Read from S_01A, S_01B and S_07A only:

- `*` at a line start or after a command: a developer comment (scene title, portrait name, stage direction).
- `L0100`: label. `H5,1,1`: background. `C0,1,1`: portrait. `M52`: music. `V163,187`: voice clip start and end.
- `S0T...E`: text box; text can run over several lines, `R` = line break, `E` = wait for the button and end.
  A raw CRLF inside a box also appears where the box edge wraps the line. `W176` inside text: a timed wait.
- `S4`, `S04`, `S0`: text speed (guess), also inside a box after the opening bracket.
- Speaker = the name before `「` in the text itself; there is no separate name field.
- Commands are ASCII letters inside the text stream, so English text can't be stored as plain ASCII without
  changing the parser or using full-width / remapped codes.

## Boot (verified: `work/qa/boot`, `work/qa/ng`)

Logos (Caravan Interactive, Creative Heads), opening, title at about frame 3300: NEW GAME / LOAD GAME already in English,
the logo is Japanese. Start opens the first story scene (S_01A). Title copyright: (c)1998 Caravan Interactive Inc.,
Creative Heads Inc.
