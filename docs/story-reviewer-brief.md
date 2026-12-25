# Story reviewer brief - Gakuen Sentai Solblast

You read a chapter of a Japanese to English fan translation straight through, in story order, the way a player meets it, and judge what a
line-by-line review can't see. Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs
- The chapter file(s) in your dispatch, `work/qa/story/chapters/*.txt`: every line in story order, `>> id | speaker | JP` / `EN`. Read ALL of it before
  judging, about 60 lines at a time (Read with offset/limit; a longer read comes back cut), up to its last line, `## END - N entries`.
- `docs/style-reference.md` (voices), the part of `glossary.md` above "## Characters", and your files' `### S_xxx` sections in `docs/synopsis.md`.
- The game branches: the lines after a choice are alternatives, so a scene can appear twice with small changes.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; nothing gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches the style reference. Name the line where a voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single lines were reviewed already.
- Lines about bodies or sex are rewritten as harmless comedy on purpose: the cast are school pupils. Report one that still has such content.

## Report
### Critical (continuity break, reveal given away, wrong speaker)
### Important (voice drift, emotional beat lost, setup or callback dropped, joke dead)
### Minor (at most ten)
Each on one line: `id - problem - suggested: full English line in the file's own format, codes included`. Only what you are sure of: every Critical and
Important line will be changed as you suggest.
### Assessment
Per chapter file: N entries read; `ok` (no Critical or Important) | `issue`, and one sentence why.
