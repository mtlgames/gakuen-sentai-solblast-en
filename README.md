# Gakuen Sentai Solblast English translation

Unofficial English fan translation of **Gakuen Sentai Solblast** (学園戦隊ソルブラスト, PlayStation, Caravan Interactive /
Creative Heads, 1998): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a memory
card (`.mcd`) or screenshot helps most.

## Translation status

Complete (v1.0). All 9,019 extracted strings (story scripts, menus, system messages, battle moves, memory card titles,
and credits) and all 30 graphics files with drawn Japanese text are translated. Verified with zero leftover Japanese in
playable text (`jp_left.py`), 100% drawable text coverage (`textcover.py`), 113 EN/JP visual-QA contact sheets, and
chapter playtests.

| Part | Status |
|---|---|
| Dialogue and story | Translated |
| Menus, battle UI, and system messages | Translated |
| Title screen, logos, graphics with text | Translated |
| Memory card save titles | Translated |
| Credits | Translated |

- **Emulator tested in:** PCSX-Redux (SCPH-5500 Japanese BIOS).
- **Cold-boot note:** Start from a cold boot after patching. Savestates taken on the Japanese disc (or an older patch)
  hold the old executable, text pointers, and VRAM and will show garbled or Japanese text; in-game memory card saves
  (`.mcd`) carry over cleanly.
- **Known issues:** None open (`docs/bugs.md`). Note that because the cast are school pupils, about 60 dialogue boxes of
  sexual jokes and one loading screen (`LOD11`) were rewritten as harmless comedy rather than translated literally (see
  `docs/decisions.md`, D12). See [Issues](../../issues) for any player reports.

## Supported base dump (Redump)

Patch applies to **Track 1** only (`Gakuen Sentai Solblast (Japan) (Track 1).bin`). Audio Tracks 2–7 and the `.cue`
sheet stay untouched.

- **Name:** `Gakuen Sentai Solblast (Japan) (Track 1).bin` (SLPS-01852, Redump)
- **Size:** 343,253,232 bytes
- **CRC32:** `0843D6D0`
- **MD5:** `56ba056063ab121f6e45e70c4a82b975`
- **SHA-1:** `7f6eeffb490055d6aed0188901e59e318f733ba7`

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, tour, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/bugs.md` | Playtest coverage and ruled findings. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched disc

Needs Python 3.12+ and your own dump of the Japanese game (one `.cue`, seven `.bin` tracks).

```sh
git clone https://github.com/mtlgames/gakuen-sentai-solblast-en
cd gakuen-sentai-solblast-en
# copy your dump to rom/, named "Gakuen Sentai Solblast (Japan).cue" and "... (Track 1).bin" to "(Track 7).bin"
#   (Track 1: 343,253,232 bytes, SHA-1 7f6eeffb490055d6aed0188901e59e318f733ba7; the build refuses any other dump)
python -X utf8 tools/build.py                          # -> build/solblast_en.cue
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Credits & Licence

- **Original game:** *Gakuen Sentai Solblast* (c) 1998 Caravan Interactive Inc. and Creative Heads Inc. This is an
  unofficial fan translation and is not affiliated with them. Do not share pre-patched discs or ROMs.
- **Tools and English translation:** MIT (`LICENSE`). The original Japanese text in `script/` belongs to Caravan
  Interactive and Creative Heads and is included only so the translation can be checked against it.
- **Fonts:** Ark Pixel 12px Latin (TakWolf, OFL 1.1), Anton, Arimo, and Patrick Hand (Google Fonts, OFL 1.1); see
  `docs/fonts.md` and `fonts/*-OFL.txt`.
- **AI disclosure:** The translation, tooling, and QA were made with extensive AI assistance (Claude by Anthropic and
  Gemini by Google). Corrections and bug reports are very welcome.
