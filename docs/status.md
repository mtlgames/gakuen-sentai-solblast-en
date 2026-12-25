# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator (phase 7, insert/fit/check, passed 2026-12-25). The whole game is in English: text and pictures, polished, inserted and checked.
- **Done:** recon (`docs/re/`), no earlier patch exists. Debug tool (`docs/re/debug-tool.md`): 393 scenes from a cold boot, string
  viewer, save editor. Identity build, extraction (`script/`, 9,019 entries), engine (`docs/re/vwf.md`), 19 boxes measured.
  Translation: all 9,019 entries, every batch reviewed, all 16 chapters through the story pass (`work/qa/story`, not in git).
  Pictures: 30 files redrawn by `tools/gfx.py` at build time (`docs/re/graphics.md`), seen in the game: title, loading, month
  cards, schedule and battle icons, name plates. `tools/check_translation.py` proves phase 6.
  Phase 7 (insert, fit, check): all 51 items in `docs/polish.md` ticked (49 text polish items applied -> 63 entries with twins,
  1 credits check verified where available, 1 waived), all 13 changed chapters re-reviewed plus 4 battle move consistency fixes
  re-reviewed in chapter 16 (`antigravity:gemini-4-neon-high`, all `ok`), `tools/romdiff.py` copied into `tools/`, and
  `tests/test_patch.py` added to `tools/check.py` (EXE `romdiff` with full write log and original-byte assertions on hooks and
  `save_sprites`, live variable `0x800C6AD0` split into `NOT_TEXT`, full-EXE 32-bit MIPS hook branch-target and pointer/relocation
  scans, built leftover-Japanese scan, full disc leaf diff, `docs/boxes.tsv` gate, and ticked polish list).
  `build/solblast_en.cue` rebuilt (115 files changed) and passes `emu.py --smoke`, `tools/check.py`, `tools/check_translation.py`,
  and `tools/check_boxes.py`.
- **Next:** phase 8, QA in the emulator.
  - Tour all changed scenes (using the debug tool / `tools/debug/scenes.tsv`) to produce contact sheets (dialogue as text-box
    crops at `--zoom 2`) and get read-only visual-QA verdicts (`qa_gate.py check work/qa/manifest.tsv work/qa/verdicts`).
  - Verify every redrawn picture in `docs/re/graphics.md` in zoomed cold-boot shots — not seen in the game yet: the guard labels
    IRON, SUB and COV, and the name plates other than SOL RED and MOOKOR. Scenes behind a battle: `box_<FILE>_<n>` (`docs/re/debug-tool.md`).
  - Run `inkbox.py` on choice and centred boxes, stress-save menu sheets, and `textcover.py`.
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
