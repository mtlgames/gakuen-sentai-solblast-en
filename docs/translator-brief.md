# Translator brief - Gakuen Sentai Solblast (PlayStation, 1999)

You translate part of the Japanese script of Gakuen Sentai Solblast into English for a fan patch: a school comedy in the style of
a TV sentai show. Student council president Tatsui Tennomaru recruits five girls to fight his sister's KS Gang. Dry narrator, running gags, puns.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next.
Do all translation yourself; do not dispatch subagents, and don't write scripts that translate or patch text.
Read files over ~4 KB in parts (Read with offset/limit, about 60 lines at a time); a whole read of a big file comes back cut.

## Read first
1. `docs/style-reference.md` - voices and approved pairs. Match them. `script/story/S_01A.json` is the approved sample.
2. `glossary.md`, the part above "## Characters"; then `build/terms_<batch>.txt` - binding rows for this batch.
3. `docs/synopsis.md` - in it the `### S_xxx` sections of your files, and "Traps" lines that name them. Don't give a reveal away early.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>rows // developers' notes<TAB>Japanese`. The notes are scene numbers, music, who is on screen, and the heads of the branches
(《龍居２択》 = a choice of two, ＃２Ａ● = the scene after the first answer). In story order: use neighbours for context. Where a file repeats a scene of
an earlier file, those lines are left out; the whole file in Japanese is `work/read/<FILE>.txt`, English so far is in `script/story/`.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. For a big batch write the file in one go, then fix lines with the edit tool.

## Text format
- Speech: `Tatsui: "[S4]Text."`: the label, colon, space, quote, then the codes where the Japanese has them. No name in the Japanese = no name in English,
  often on purpose (the speaker is unseen). Narration: no quotes, no leading blank.
- Copy every code in brackets: `[S4]` `[S0]` text speed, `[W100]` pause, `[X]` wait for the button, `[V..]` voice, `[M..]` music, `[C..]` portrait. Put it
  at the same point of the sentence. A pause needs its surrounding space: `...at once. [W100]But...`. Codes are free text only where you see letters
  that aren't one of these: `[T]`, `[F]`, `[!!]` are typos that draw nothing; leave them out.
- `[n]` is a row break. Rows break by themselves, so leave `[n]` out unless a new row is meant (a list, a sound after a pause, layout jokes).
- A row holds about 45 letters. 3 rows show at once; the fourth column says how many a box may have. Aim for 125 characters, label included.
- `choice` boxes: one option per row, separated by `[n]`, exactly as many rows as the Japanese, each at most 45 letters, no quotes unless the Japanese has them.
- Characters: ASCII, – — é × ♥ ★ ♪ α β. No `[` `]` as text, no `*emphasis*`. A dash is — (not --).
- A sentence that runs over several boxes must break at a place where each box still reads well.

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root: fix every reported id until it prints OK.
Try one line: `python -X utf8 tools/batches.py fit 'text' --id S_02A:5`.

## Style
- Faithful: keep the information and the order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Puns and parodies must land as jokes in
  English; no translator's notes. The synopsis' "Terms" tables have proposals: use them where they are good, and always where the glossary has them.
- Keep the speaker audible (style-reference). Kansai, archaic, gyaru and learner's Japanese must turn into the English devices listed there.
- Narration is in the present tense, third person for Tatsui.
- Honorifics are kept. Tatsui says "Karin-kun". Lines that repeat word for word in the Japanese repeat word for word in English.
- **The cast are school pupils.** No English line comments on a pupil's body, figure or underwear, or hints at sex. Where the Japanese does (a few
  lines in S_02B, S_06F, S_10C, S_19A), keep the comic beat and the length but move it to something harmless (swimsuit fashion reviewed like a sports
  commentator, "clings to his arm", "a beauty like me", an awkward crush), and list the ids as `TONED: id` in your report.
- Mistakes from earlier reviews:
  - Fluent but flat: Chieri without her restarts, Kazuki with contractions, Izumi in long sentences.
  - A name repeated in every narration box: use "he" and "she" where it's clear.

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, look in `docs/synopsis.md`, pick a form, use it consistently and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`, `TONED: id`.
