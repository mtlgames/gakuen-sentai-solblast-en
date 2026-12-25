# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release (passed 2026-12-25). Built and verified `release/Gakuen_Sentai_Solblast_EN_v1.0.zip` (Track 1 xdelta3 patch + `README.md`); all 10 phases (0–9) pass. The owner played it in a human QA session, filed no reports, and approved publishing (D14).
- **Done:** recon (`docs/re/`), no earlier patch exists. Debug tool (`docs/re/debug-tool.md`): 393 scenes from a cold boot, string
  viewer, save editor. Identity build, extraction (`script/`, 9,019 entries), engine (`docs/re/vwf.md`), 19 boxes measured.
  Translation: all 9,019 entries, every batch reviewed, all 16 chapters through the story pass (`work/qa/story`, not in git).
  Pictures: 30 files redrawn by `tools/gfx.py` at build time (`docs/re/graphics.md`), seen in the game: title, loading, month
  cards, schedule and battle icons, all 10 hero and all enemy name plates, all 4 guard labels (DEF/IRON/SUB/COV), curry bag (`S_17A:177`), and `W_P_C` watermark. `tools/check_translation.py` proves phase 6.
  Phase 7 (insert, fit, check): all 51 items in `docs/polish.md` ticked, all 13 changed chapters + 4 battle move consistency fixes re-reviewed (`antigravity:gemini-4-neon-high`, all `ok`), `tools/romdiff.py` + `tests/test_patch.py` in `tools/check.py`.
  Phase 8 (QA in the emulator): 113/113 EN|JP visual-QA sheets `ok`, 9,001/9,019 drawable strings shown (100%, 18 PS1 BIOS memory card titles waived in `docs/text_unshown.tsv`, English card title verified in `memcard1.mcd`), 0 `ocr_jp.py` remnants, `inkbox.py` + choice/Yes-No layout checks green, `tools/check_qa.py` passes.
  Phase 9 (Release):
  - Wrote `docs/playtester-brief.md` and playtested the release candidate (`build/solblast_en.cue`, PCSX-Redux + SCPH-5500) turn-by-turn across all chapters (April cold boot, August, November + 3-way choice branch, December, January save load + `TRAIN` + full Mon–Sat training week, February, March save load + `SYS` Save to Slot 2 roundtrip + Ending/Credits, Ch 10–14 heroine routes, and live battle `DEFEND` / `DEF` guard label & BP deduction); recorded coverage and the one warp-only original-game quirk (`S_05A` uninitialized week plan, reproduced identically on the unpatched Japanese disc) in `docs/bugs.md`.
  - Wrote `tools/check_jp_left.py` (uses `$SKILL/scripts/jp_left.py --sjis --dbcs --kanji-runs --min 2 --slots` on built `SLPS_018.52` [647 slots] and all 84 built `STORY*/*.DAT` files [8,466 boxes]: 0 Japanese runs, 0 bytes; 0 unchanged Shift-JIS runs outside `exetext.REGIONS`).
  - Added 4 native 320x240 showcase screenshots in `docs/screenshots/` (`01_title.png`, `02_story.png`, `03_schedule.png`, `04_battle.png`).
  - Finalized `README.md` (with Redump Track 1 hashes: 343,253,232 bytes, CRC32 `0843D6D0`, MD5 `56ba056063ab121f6e45e70c4a82b975`, SHA-1 `7f6eeffb490055d6aed0188901e59e318f733ba7`) and `docs/release-README.md` (bundled in the zip as `README.md` with auto-filled `{VERSION}`, `{BASE}`, `{PATCHED}`, Track 1 patching instructions, cold-boot note, and full SIL OFL 1.1 font licence notices).
  - Wrote `tools/release.py` and verified `python -X utf8 tools/release.py --version 1.0 --force` exit 0: `build`, `tests` (61/61), `smoke`, `jp_left`, `qa_gate` (113 tour sheets + 16 story chapters + 0 scenes to re-tour), `textcover`, `boxes`, `polish`, `readme`, `debug_off`, Track 1 slice + Tracks 2–7 byte-identity + multi-file `.cue` smoke boot, xdelta3 patch (`release/Gakuen_Sentai_Solblast_EN_v1.0.xdelta`, 596,435 bytes, SHA-1 `74759507515e8354f88c589d8d5f448bc8f8b3ed`), clean re-apply byte-match (`build/solblast_en_track1.bin`, 343,377,888 bytes, CRC32 `2A05F25C`, SHA-1 `9b961f53133c3a680ce38e1fbf696862afff37b9`), `patchaudit.py` (0.9 MB carried, 0 original data), and `release/Gakuen_Sentai_Solblast_EN_v1.0.zip` (604,332 bytes).
- **Next:** player reports (`gh issue list --label bug`). After `tools/clean.py --yes`, restore the emulator with `fetch_emu.py pcsx` and run `tools/build.py` first.
- **Human QA:** `humanqa.py serve --orca --rom build/solblast_en.cue --play-arg=--strings=build/strings.tsv --play-arg=--hook=tools/debug/textlog.lua --play-arg=--sav=CARD.mcd` (the hook names the string on screen in each report; `CARD.mcd` is any PS1 memory card image).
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
