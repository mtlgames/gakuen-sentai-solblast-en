# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check (phase 6, translate, passed 2026-12-25). The whole game is in English: text and pictures.
- **Done:** recon (`docs/re/`), no earlier patch exists. Debug tool (`docs/re/debug-tool.md`): 393 scenes from a cold boot, string
  viewer, save editor. Identity build, extraction (`script/`, 9,019 entries), engine (`docs/re/vwf.md`), 19 boxes measured.
  Translation: all 9,019 entries, every batch reviewed, all 16 chapters through the story pass (`work/qa/story`, not in git).
  Pictures: 30 files redrawn by `tools/gfx.py` at build time (`docs/re/graphics.md`), seen in the game: title, loading, month
  cards, schedule and battle icons, name plates. `tools/check_translation.py` proves the phase.
  Both harness reviews of phase 6 (2026-12-25) are worked in: the battle % glyph is back, LOD06, LOD10, LOD11, the curry bag and
  the COV label are redrawn, every changed chapter has a fresh verdict from a reviewer, and the green bars above the curry bag
  are gone (seen in the game: scene `box_S_17A_177`).
- **Next:** phase 7.
  - `docs/polish.md`: tick everything (Minors of the story pass), then review the changed chapters again.
  - A check that nothing outside the allowed ranges of the EXE changes (`romdiff.py`; the ranges: text ranges in
    `docs/re/exe-text.md`, engine hooks in `docs/re/vwf.md`, two sprite tables in `docs/re/graphics.md`) and that only the story
    files, the EXE and the pictures of `gfx.PICTURES` differ on the disc. Put it in `tools/check.py` and make that the phase's check.
  - Then phase 8, the QA tour. Not seen in the game yet: the guard labels IRON, SUB and COV, the name plates other than SOL RED
    and MOOKOR. Scenes behind a battle: `box_<FILE>_<n>` (`docs/re/debug-tool.md`).
  - After editing `tools/gfx.py`, run it: `work/gfx/en` is what `ocr_jp.py` and reviewers look at.
- **After a text change:** `tools/batches.py fix FILE.tsv` (id<TAB>English; it carries repeated scenes along), then `check`. The story
  pass counts only for the chapter files as reviewed: `batches.py chapters`, `qa_gate.py init`, then `tools/story_review.py AGENT
  01 10 ..` for the changed chapters (it writes the verdicts; never write one by hand).
- **Known for later phases:**
  - The warps write fixed RAM addresses: keep the game's variables where they are when code is patched.
  - There is no game-over screen, and `S_26D.DAT` and `S_08B.DAT` are never loaded.
  - `[T]`, `[F]`, `[!!]`, `[?]`, `[6057,6073]` in `jp` are typos of the developers that draw nothing.
  - The system save title takes 11 characters, the save titles 31; both in the console's full-width letters (`windows.TITLE`).
- **Open bugs:** none.
- **Waiting on the user** (nothing here blocks):
  - The cast are school pupils, so about 60 boxes of sexual jokes, and one loading picture, are rewritten as harmless comedy instead
    of translated as written (`docs/decisions.md` D12 lists them).
  - Name spellings are plain Hepburn, as no official English was found (D11, `glossary.md`).
  - Keyboard input in the emulator's own window was not tried by hand (unattended run); scripted input works. To test: open
    `tools/pcsx/pcsx-redux.exe`, load the .cue and press Enter (Start) at the title.
