# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release (phase 8, QA in the emulator, passed 2026-12-25). All 113 EN|JP visual-QA contact sheets, 100% drawable text coverage, graphics cold-boot verification, stress saves, `inkbox.py` alignment, and smoke test pass.
- **Done:** recon (`docs/re/`), no earlier patch exists. Debug tool (`docs/re/debug-tool.md`): 393 scenes from a cold boot, string
  viewer, save editor. Identity build, extraction (`script/`, 9,019 entries), engine (`docs/re/vwf.md`), 19 boxes measured.
  Translation: all 9,019 entries, every batch reviewed, all 16 chapters through the story pass (`work/qa/story`, not in git).
  Pictures: 30 files redrawn by `tools/gfx.py` at build time (`docs/re/graphics.md`), seen in the game: title, loading, month
  cards, schedule and battle icons, all 10 hero and all enemy name plates, all 4 guard labels (DEF/IRON/SUB/COV), curry bag (`S_17A:177`), and `W_P_C` watermark. `tools/check_translation.py` proves phase 6.
  Phase 7 (insert, fit, check): all 51 items in `docs/polish.md` ticked, all 13 changed chapters + 4 battle move consistency fixes re-reviewed (`antigravity:gemini-4-neon-high`, all `ok`), `tools/romdiff.py` + `tests/test_patch.py` in `tools/check.py`.
  Phase 8 (QA in the emulator):
  - Built `tools/tour.py` (on `pool.py`, 391 EN jobs -> 113 2x-zoomed contact sheets in `work/qa/tour/` + matching JP reference twins in `work/qa/tour_jp/`), `tools/check_qa.py`, `docs/visual-qa-brief.md`, and `docs/text_unshown.tsv`. Added `build/strings.tsv` + `build/text.tsv` export to `tools/build.py` and passive `TEXT <hex>` logging to `warp.lua` and `viewer.lua`.
  - Fixed 4 real bugs caught during Phase 8 QA:
    1. Battle name plate `KARIN` (`カリン`) was hardcoded in `FUN_80059b00` at `(216, 160, w=24)` for the Karin vs Shido fight where `HENCHOR M` had been placed -> restored `KARIN` at `(216, 160)` and moved `HENCHOR M` to `(216, 168)` in `tools/gfx.py`.
    2. `DEVELOP` and wide 6-7 letter schedule hex icons overflowed their hexagon borders -> updated `tools/gfx.py` (`DEV`, `UP|GRADE`, and tighter 7px-tall fit for wide hex labels; updated D13).
    3. One-word last lines (widows) across story/EXE boxes -> added widow-avoiding wrapping in `tools/vwf.py` (0 widows across all 508 EXE strings and 64 widest story boxes; regression-tested in `tests/test_vwf.py`).
    4. Credits roll lines zig-zagged by 8 px because `FUN_800479ac` shifts rows with `0x800AEE4C` entry `> 9999` right by 8 px -> added `credits_shifts()` compensation in `tools/exetext.py` so every credits line shares one centre axis.
  - Fixed `warp.lua` board cursor selection (`focus_unit`) for `bt_special_1..4` and hero/enemy plate scenes, and `curry_bag` (`S_17A:177`).
  - Independent visual-QA review (`vqa.py antigravity:gemini-4-neon-high` with `--jp work/qa/tour_jp`): **113/113 sheets `ok`**, 0 issues, 0 stale, 0 unticked polish items.
  - `textcover.py`: **9,001/9,019 strings shown** (100% of game-rendered strings), 18 PS1 BIOS memory card titles waived in `docs/text_unshown.tsv` (and English card title `Ｓｏｌｂｌａｓｔ　Ｄａｔａ　０` verified directly in `memcard1.mcd`), 0 failing.
  - `ocr_jp.py` on menus/graphics/battle/credits/stress: 0 real Japanese remnants. `inkbox.py` + layout checks pass on credits, all 3 Yes/No prompts, and all 142 choice boxes.
  - `tools/check_qa.py`, `tools/check.py` (61/61 tests), `tools/check_boxes.py`, `tools/check_translation.py`, and `tools/debug/check_japanese.py` all pass.
- **Next:** phase 9, Release.
  - Write `tools/release.py` (from `$SKILL/assets/release.py`), verify `qa_gate.py scope` is empty, run agent playtest across chapters on the release candidate (`references/emulator-qa.md` §Agent playtest), fix or rule any findings in `docs/bugs.md`, verify `README.md` has base ROM hashes and no placeholders, and build + verify the release xdelta patch and zip (`python -X utf8 tools/release.py --version X.Y`; never run `gh release create`).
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
