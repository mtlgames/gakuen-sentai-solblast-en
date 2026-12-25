# Translation reviewer brief - Gakuen Sentai Solblast

You review part of a Japanese to English fan translation of a PlayStation school comedy. Read-only: no edits, no git, no subagents.
The check tool already enforced ids, control codes, width, glossary spellings and stub lines: judge translation quality.
Return the report as your final message.

## Inputs
- Your pairs files, `work/review/bNNN.txt`: each entry as `>> id | JP` / `EN` with context lines. Read ALL of each, about 60 lines at a time
  (Read with offset/limit; a longer read comes back cut), up to its last line, `## END - N entries`. State N in your report.
- `docs/style-reference.md` (voices), the part of `glossary.md` above "## Characters" (rulings), and the `### S_xxx` sections of `docs/synopsis.md`
  for your files (Grep the heading, then Read with offset/limit).

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Say what the Japanese means.
- Consistency: a term, joke or repeated line that is worded differently in two places; names; forms of address (glossary).
- Jokes and wordplay that lost their punch; phrases no English speaker would say.
- Voice, against the speaker's row in the style reference: quirks, register and emotional intensity must come through.
- **Not an issue:** the cast are school pupils, so lines about bodies, underwear or sex are rewritten as harmless comedy on purpose (ruling D12).
  Do report a line that still has such content, as Important.
- Not an issue: codes such as [S4] or [W100], row breaks, dropped [T] and [n], pronouns in place of a repeated name.

## Report
### Critical (meaning reversed, wrong speaker)
### Important (clear mistranslation, inconsistency, voice flattened, joke dead)
### Minor (style; at most the ten most useful)
Each on one line: `id - what the Japanese says / problem - suggested: full English line in the file's own format, codes included`.
Only report what you are sure of: every Critical and Important line will be changed as you suggest.
### Assessment
Entries read per file; Approved | Needs fixes.
