# Playtest bugs and rulings

Release-candidate playtest conducted on `build/solblast_en.cue` (PCSX-Redux + SCPH-5500 BIOS) via `play.py` across
all chapters, menus, save/load roundtrips, schedule execution, choices, battles, and credits.

## Playtest coverage (2026-12-25, release candidate v1.0)

| Session | Chapters / scope | Start | Result |
|---|---|---|---|
| `ch01_april` | Opening, Title screen, New Game, Ch 1 (April, `S_01A`) | Cold boot | Clean — title logo, menus, dialogue, portraits, watermark, paging |
| `ch02_aug` | Ch 2 (August, `S_02A`) | Fresh build state | Clean — narration, dialogue, portraits, line wrap |
| `ch03_nov` + `choice_live` | Ch 3 (November, `S_03A`) + 3-way choice branch | Fresh build state | Clean — choice highlight, selection, Atsuya route dialogue |
| `ch04_dec` + `ch05_xmas` | Ch 4 & 5 (December, `S_05A`, `S_06A`) | Fresh build state | Clean story & loading screen (see ruled item below for warp-only transition) |
| `ch06_07_jan` | Ch 6 & 7 (January), Load Game, `TRAIN` submenu, 8 stats, full Mon–Sat training week | `work/saves/karin_january.mcd` (`--sav`) | Clean — card load, `TRAIN`/`NORMAL`/`WEAK`/`SPECIAL`, stats 400→433, Mon–Sat execution, return to 1/17 |
| `ch08_feb` | Ch 8 (February, `S_09A`) | Fresh build state | Clean — Valentine dialogue and wrap |
| `ch09_march` + `credits_live` | Ch 9 (March), Load Game, `SYS` menu, Save to Slot 2, Ending/Credits (`credits_S_10A`) | `work/saves/late_march.mcd` (`--sav`) + fresh state | Clean — Save/Load roundtrip (`2: Month 3 Day 8`), centered credits |
| `ch10_karin` .. `ch14_chieri` | Ch 10–14 heroine routes (`S_11A`, `S_15A`, `S_17A`, `S_21A`, `S_23A`) | Fresh build states | Clean — multi-page scrolling, Hanada/Kazuki/Miori/Chieri scenes |
| `battle_live` | Battle HUD, Command menu, `DEFEND` submenu (`NORMAL`, `IRON WALL`, `COVER`, `SUB`), `DEF` guard label & BP deduction | Fresh build state (`bt_units`) | Clean — all battle hex icons, hero name plate, HP/BP, guard label |

## Open issues

None.

## Ruled / non-bugs

- [x] `ch04_dec` step 0001 — ruled (original-game warp artifact, not a translation bug): after warping directly into
  `story_S_05A` (which leaves the schedule week-plan array `0x801888A8` uninitialized at 0) and finishing its single box,
  the schedule's training-day screen draws `限` and corrupted day icons. Replaying the exact same step on the unpatched
  Japanese disc (`ch04_dec_jp`) reproduces the identical `限` and corrupted icons; in normal play from a real save
  (`ch06_07_jan`, Mon–Sat week assigned via `TRAIN`), every training day draws `"Training..."` and updates stats cleanly.
