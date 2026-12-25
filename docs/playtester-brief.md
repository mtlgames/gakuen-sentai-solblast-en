# Playtester brief - Gakuen Sentai Solblast

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test: `build/solblast_en.cue`), a session dir of your own (`work/qa/playtest/<session>`), and a
  goal ("play through Chapter 1 and the first battle"). Optional: `--sav` (a memory card `.mcd` from `work/saves/`;
  preferred, it survives rebuilds) or `--state` made on the same build to start near the scene.
- Turn budget (default 80 calls). Stop at the goal or the budget, whichever comes first.
- Genre notes from this file's last section, and `glossary.md` for names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 $SKILL/scripts/play.py SESSION --rom build/solblast_en.cue --bios tools/bios/scph5500.bin --wait 3400
python -X utf8 $SKILL/scripts/play.py SESSION start --wait 240
python -X utf8 $SKILL/scripts/play.py SESSION circle --wait 180
python -X utf8 $SKILL/scripts/play.py SESSION circle circle circle --gap 200 --every 60
python -X utf8 $SKILL/scripts/play.py SESSION --back 2
```
Each call prints one PNG path. Read that PNG, then decide the next press. Never read a PNG in the same batch of tool
calls as the command that makes it.
- PS1 buttons: `cross`, `circle`, `square`, `triangle`, `l1`, `r1`, `l2`, `r2`, `start`, `select`, `up`, `down`,
  `left`, `right`.
- One to four presses per call. Batch presses only on a screen you understand; on a new screen, press once and look.
- Typed text: if a box is still filling, call again with `--wait 60`.
- Long dialogue and cutscenes: batch `circle` presses with `--gap` long enough for a page to type out, plus `--every`
  so no page goes unread (sheets of 12 frames each; read all of them). Size the batch to end inside the scene so extra
  presses don't pick a default choice.
- `--back` reuses step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row): try `cross`, `start`, then `--back` and take another path.

## Watch for (each shot)
- Japanese left on screen (text or graphics); garbage or missing glyphs; text clipped by or spilling out of its box;
  a line cut mid-word, a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes (Gakuen Sentai Solblast)
- **Controls:** `start` skips the opening / starts from the title screen; `circle` confirms menus and advances
  dialogue; `cross` cancels / backs out; D-pad moves cursors; `l1`/`r1` cycle units or pages in status/schedule screens.
- **Game structure:** Visual-novel story chapters interleaved with weekly schedule management (April through March)
  and turn-based 2-row tactical battles.
  - **Title screen:** `NEW GAME` / `LOAD GAME`. Cold boot reaches the title around frame 3300 (`--wait 3400`).
  - **Schedule menu:** Hexagonal action icons (`TRAIN`, `DEV`, `ITEM`, `STATUS`, `RUN`, `SYS`). Check training submenus,
    skill learning, weapon development, save/load/quick-save, and week execution.
  - **Battle:** Unit formation screen -> Yes/No confirmation -> select unit -> Command menu (`MOVE`, `ATTACK`, `DEFEND`,
    `STATUS`, `OPTION`) -> front/back row special moves and combo attacks -> Victory returns to the story script.
  - **Choices:** Choices appear in the bottom dialogue box with a cursor; confirm with `circle`.
  - **Known intentional behaviour:** Some ~60 school-pupil comedy lines and `LOD11` were rewritten as harmless comedy
    per `docs/decisions.md` D12. There is no game-over screen (first defeat revives the party, second returns to title).

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.<state>`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned (which button confirms, how to end a turn), for the next playtester.
