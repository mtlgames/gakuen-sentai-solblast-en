# Gakuen Sentai Solblast English translation

Unofficial English fan translation of **Gakuen Sentai Solblast** (学園戦隊ソルブラスト, PlayStation, Caravan Interactive /
Creative Heads, 1998): the source text and tools that build the patch.

**Just want to play?** Once released, download the patch from [Releases](../../releases) and follow its README. This
repository holds no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
or memory card helps most.

## Translation status

Work in progress, nothing released yet.

| Part | Status |
|---|---|
| Dialogue and story | Translated, being tested |
| Menus and system messages | Translated, being tested |
| Title screen, logos, graphics with text | Translated, being tested |
| Credits | Translated, being tested |

Known issues: see [Issues](../../issues).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched disc

Needs Python 3.12+ and your own dump of the Japanese game (one .cue, seven .bin tracks).

```sh
git clone https://github.com/mtlgames/gakuen-sentai-solblast-en
cd gakuen-sentai-solblast-en
# copy your dump to rom/, named "Gakuen Sentai Solblast (Japan).cue" and "... (Track 1).bin" to "(Track 7).bin"
#   (Track 1: 343253232 bytes, SHA-1 7f6eeffb490055d6aed0188901e59e318f733ba7; the build refuses any other dump)
python -X utf8 tools/build.py                          # -> build/solblast_en.cue
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` belongs to Caravan Interactive and Creative
Heads and is included only so the translation can be checked against it. Gakuen Sentai Solblast is (c) 1998 Caravan
Interactive Inc. and Creative Heads Inc.; this project is not affiliated with them. Do not share patched discs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
