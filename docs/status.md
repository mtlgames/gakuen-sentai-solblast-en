# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate (phase 5, engine and width gate, passed 2026-12-25). Only the save menu labels are English so far.
- **Done:** recon (`docs/re/`), no earlier patch exists. Debug tool (`docs/re/debug-tool.md`): 393 scenes from a cold boot (every
  story file, choice, battle, ending, month card, loading picture, menu), string viewer, save editor, free RAM proven in every
  mode. Scope: ~8,500 story boxes (197,000 characters, ~5,900 different boxes), ~530 EXE strings plus credits, 30 pictures to redraw.
  Identity build: all 7 tracks byte for byte. Extraction: `script/` holds 9,019 entries (8,466 story boxes in 84 files, 143 of them
  choices, 553 EXE strings in 19 box groups).
  Engine (`docs/re/vwf.md`): proportional font everywhere, letter pairs in 2-byte codes, rows broken at build time, EXE strings
  relocated by themselves, save list laid out for English. All 19 boxes measured on the marker build (`docs/boxes.tsv`).
- **Next:** phase 6.
  - Copy the skill's `batches.py` and fit its adapter: `windows.fit(entry, text)` is the whole width check, `story.is_typo` names the
    tokens English may drop; `[x144]` and `|` are layout, not commands. Its `check` must be the phase's check.
  - Glossary first (names, move names, school and club terms), then the batches; then the 30 pictures (`docs/re/graphics.md`).
- **For the translators' brief:**
  - A story row is 288 px, about 45 letters; 3 rows show, more scroll (up to 8, and only as many as the Japanese has). No [n] needed
    for a line that is merely long. `python -X utf8 tools/vwf.py "text"` shows the rows.
  - Yes/no strings end in `[n]Yes[x144]No`; the move list is `a|b|c` (128 px each); credits rows are centred by the build.
  - The font has ASCII, – — é × ♥ ★ ♪ α β; curly quotes and … are converted. `[` and `]` are not available as text.
  - "Name + BP + cost + effect" lines: `[x..]` lines up columns (even numbers).
- **Known for later phases:**
  - The warps write fixed RAM addresses: keep the game's variables where they are when code is patched.
  - `FIGHT1/EF_P.TIM` is real text (labels over defending units), not a leftover: it needs redrawing.
  - There is no game-over screen, and `S_26D.DAT` and `S_08B.DAT` are never loaded.
  - `[T]`, `[F]`, `[!!]`, `[?]`, `[6057,6073]` in `jp` are typos of the developers that draw nothing.
  - The system save title takes 11 characters, the save titles 31; both in the console's full-width letters (`windows.TITLE`).
- **Open bugs:** none.
- **Waiting on the user:**
  - Not blocking: keyboard input in the emulator's own window was not tried by hand (unattended run); scripted input
    works. To test: open `tools/pcsx/pcsx-redux.exe`, load the .cue and press Enter (Start) at the title.
