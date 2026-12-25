# Visual-QA reviewer brief - Gakuen Sentai Solblast

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok` (the game's own design and approved rulings from `docs/decisions.md`):
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet;
- story and schedule text boxes show 3 rows at once (battle boxes show 2 rows), left-aligned; longer boxes scroll up row by row;
- Yes/No and Type A/Type B prompts have left-aligned labels starting at x=0 and x=144 under fixed-width cursors (0-127 and 144-271), matching the original game's layout;
- robot enemy battle name plates (`KSR_1`..`KSR_5`, `SJ_1`..`SJ_3`, `NKR_1`..`NKR_4`, `N_`) are English codes in the original Japanese game and stay as-is;
- the decorative kanji 火 on the handheld fan in the July month card (`7X1.TIM`) is artwork, not a label;
- the 16x8 defending-unit head labels (`DEF`, `IRON`, `SUB`, `COV`) and 32x24 icons (`SYS`, `DEV`, `STA`, `OPT`, `SUB`, `IRON FIST`, `FORE SIGHT`, `HOT BLOOD`, `UP GRADE`, `IRON WALL`) are approved in `docs/decisions.md` D13;
- the date display in the schedule header uses `month / day` (`6 / 7`), approved in D13;
- the save list uses `Page 1: Solblast Data 0` and `Month 6 Day 7`, approved in D10;
- battle status/menu icons and `BRATWP` / `Lv.` / `HP` / `BP` / `%` labels are original English graphics;
- the string viewer (`viewer/*`) displays story boxes over a single loaded background with inline portrait/voice commands stripped — check the text rendering, wrapping, glyphs, and box fit only (not the background or portrait);
- there is no game-over screen (the second battle defeat returns straight to the title screen).

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
