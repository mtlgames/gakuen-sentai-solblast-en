# Debug tool: warps, string viewer, save editor

Everything works from a cold boot with RAM writes only (no `--debugger`, no patch), so the same scripts run on the original
disc and on a build **as long as the addresses below stay put**. Verified by `tools/debug/check_scenes.py` unless marked.

## Use

| What | Command |
|---|---|
| One scene | `emu.py DISC --out DIR --script tools/debug/warp.lua --var "SCENE='story_S_05D'" --frames 20000` |
| Several, on one sheet | `sh tools/debug/try.sh SCENE1 SCENE2 ..` (`CUE=build/solblast_en.cue` for a build) -> `work/qa/try/sheet.png` |
| Explore menus by key | `sh tools/debug/keys.sh "sched_keys:right circle circle" "title_keys:down circle"` -> `work/qa/keys/N.png` |
| All scenes, saves, viewer | `python -X utf8 tools/debug/check_scenes.py [--rom build/solblast_en.cue] [--resume]` -> `work/states/` |
| Any text in the game's box | `emu.py DISC --out DIR --script tools/debug/viewer.lua --var "TEXT='S_01A:1-5,S_10A:all,0x80011550'" --frames 60000` |
| Saves | `python -X utf8 tools/debug/save.py show CARD.mcd`, `edit`, `cases` |

Options of `warp.lua` (`--var NAME=1`): `GOD`, `FAST` (maximum stats), `HOLD=N` (keep running N frames after the scene), `TRACE`
(log every state change). `pcwatch.lua` beside it logs the story interpreter.

Any box with its pictures up, also behind a battle: `box_<FILE>_<n>` (numbered like the viewer ids below; not in `scenes.tsv`; use
`--frames 20000`). It starts after the last jump before the box and presses Circle up to it.

Scene names (`scenes.tsv`, written by `gen_scenes.py`): `story_<FILE>`, `choice_<FILE>_<n>`, `battle_<FILE>_<n>[_m<month>]`,
`credits_<FILE>` (last page), `loading_0`-`12`, `month_1`-`12` (no 4: the game never shows it), `sched_*`, `save_*`, `load_*`,
`title*`, `newgame`, `bt_*` (menus inside a battle), `bt_special_<unit 0-4>_<f|b>_<n>` (special attacks, front or back row).

Viewer ids: `<FILE>:<n>` counts the `T` commands of a file from 1. `check_viewer.py` proves that the compiled script in RAM has
the same number of boxes as the source file, for all 85 files. EXE strings go by address.

## Main loop and states (code; the values used by the warps are seen in the run)

0x8001BF08, one thread, one pass a frame: mode dispatch 0x8001C02C, pad 0x8001DB0C, box raster 0x8001E74C, draw 0x8002008C, box
reveal 0x8001ED48. 0x8001C12C sets the new-game state (month 4, day 8, party empty, flags 0).

| Halfword | Holds |
|---|---|
| 0x800C6BD0 | mode: 0 schedule, 1 story, 2 battle, 3 title, 4 credits |
| 0x800C6A24 | title state: 0x22 menu; writing 0x20 at any state from 4 on skips the opening |
| 0x800C6840 | schedule state (below) |
| 0x800C6856 | story state: 0-2 load, 3 running, 4 to schedule, 5 to battle, 6-7 back from battle, 8 to credits |
| 0x800C6AD0 | battle state (below) |
| 0x800C6A30, 0x800C6A32 | credits state (4 = last page, waits for a button), ending number (story file - 43) |
| 0x800C6BCE | story file number (table 0x800AD7F0) |
| 0x800C6BCC, 0x800C6BA2 | battle type, battle stage |
| 0x800C6BBA, 0x800C6C04, 0x800C6BBC, 0x800C6BB8 | month, day, weekday, week |
| 0x800C6C06 | 1 = came from LOAD GAME, 2 = new or loaded game |
| 0x800C6C0C | cursor type option |
| 0x801765D8 | party: 6 halfwords, character 0-4, slot 5 = 6 (Karin), -1 = absent |
| 0x80194248 | stats: 10 characters x 31 halfwords; 0-7 stats (max 999), 8 (max 9999), 14-16 weapon levels, 19-21 specials learned |
| 0x801766C0 | story flags, 100 halfwords; [file number] = seen |
| 0x801888A8 | week plan: 6 pairs of bytes (who, what) |
| 0x800C6BE4, 0x800C6BFC | pad: pressed, held |

**Story warps must go through the schedule** (state 0x4B with the file number set): it loads the picture with the text box's
frame. Straight from the title the text shows without a frame.

Schedule states: 3/4 main menu, 7/8 weekday, 0x12 whose training, 0x18 training menu, 0x24 skills, 0x34 whose weapon, 0x3C "is this
schedule OK", 0x42-0x45 training day, 0x49 picks the day's story file (0x80034090), 0x4B/0x4C to the story, 0x55 system menu, 0x5B-0x79
card access and messages, 0x6D slot list, 0x70 overwrite?, 0x77 load?, 0x7A-0x7E quick save, 0x84-0x86 from LOAD GAME, 0x8B quit?,
0xB5 month card. 8 April runs by itself without a menu.

Battle states: 6/7 placing units, 0x82 formation OK?, 8/9 unit choice, 0xC command menu, 0x10 move, 0x18 defence menu, 0x21 attack
menu, 0x26 normal attack level, 0x33 weapon target, 0x3E special list, 0x44 alone or together, 0x52/0x53 attack runs, 0x5C-0x68 enemy
turn, 0x6E special or joint attack, 0x75 won, 0x7A lost, 0x7C status, 0x85 cursor type. Units 0x801948A0, 0x34 bytes each: 0-4 party,
6.. enemies (count 0x800C6B7A); +0 HP, +2 max HP, +4 BP, +0x14 actions left (name is a guess). Cell y / 24 = 5 is the front row (normal attacks and the
first set of specials), 6 the back row (second set). A win returns to the running story script, so battles are entered through it.
The first defeat revives the party once, the second goes to the title: **there is no game-over screen**.

Battle stage: 0x800197B0 by month (January-December: 10 13 14 0 1 2 3 4 5 6 8 9), changed by the type; story files 8, 10, 12 and
59 have special single fights.

## Story calendar (0x80034090; code only, not played through)

April 9-13 files 0-4; August 16-17 files 5-6; November 6, 16, 20 files 7-12; December 1-24 files 13-28; January 17-18 files 59, 80;
February 14 files 35-42; March 15 files 43-53 (the endings); May-July and September-October Mondays the rest, by flags.

Loading pictures: 0x8004301C picks `LOD00` 3 times in 4 (always until 14 April), else one of `LOD01`-`LOD12`; `loading_<n>` repoints the name table
(0x800ADCBC, ids 0x1EC-0x1F8).

## Save file (verified: written by the game, edited, loaded back)

`BISLPS-01852SOLDATA<n>`, one block, four slots; `BISLPS-01852SOLSYSTM` holds the system data. Fields and checksum: `tools/debug/save.py`.

## Free RAM (verified)

0x80197000-0x801E8000 stays untouched in title, story, schedule, training week, month card, card save, three battles with special,
joint and enemy attacks, and a full credits roll: `warp.lua` and `recon.lua` together with `NOHOOKS=true`, checked every 100 frames.
The viewer uses the first 16 KB at 0x80197000.

## Decompiling

`tools/debug/ghidra/SolPre.java` and `SolExport.java` are pre and post scripts for Ghidra's `analyzeHeadless` (raw image of the EXE at
0x8000F800, MIPS:LE:32): every function becomes `work/re/c/<address>.c`. Function starts come from `tools/re_listing.py`.
