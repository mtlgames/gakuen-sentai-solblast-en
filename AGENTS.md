# Gakuen Sentai Solblast (PS1, SLPS-01852) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `~/.claude/plugins/marketplaces/retro-translation/skills/translate-retro-game/SKILL.md`). `python tools/skill.py` prints its folder. Read it before ROM, text or QA work.

## Commands (run from repo root, in a POSIX shell)
Set first: SKILL is the folder printed by `python tools/skill.py`.

    export SKILL="$(python tools/skill.py)"

- Hooks:    `git config core.hooksPath tools/hooks` (once per clone)
- Build:    `python -X utf8 tools/build.py` -> `build/solblast_en.cue` + `.bin` (checks the dump against `rom.sha1` first; `--identity`: pack without edits and compare with the dump; changed files go in `edits()`, never into `work/disc/tree`)
- Marker:   `tools/build.py --marker` -> `build/marker.cue` (every string shows its id at full width); `--set 'ID=text'` -> `build/qa.cue` (try one line)
- Boxes:    `python -X utf8 tools/check_boxes.py` (width gate; limits in `tools/windows.py`, shots `tools/debug/box_shots.py`); `python -X utf8 tools/vwf.py "text"` wraps a line; after engine changes also `python -X utf8 tools/debug/check_japanese.py`
- Check:    `python -X utf8 tools/check.py` (tests + lint; the pre-commit hook runs this)
- Text:     `python -X utf8 tools/batches.py fix FILE.tsv` (id<TAB>English), then `check`; pictures: `python -X utf8 tools/gfx.py` (PNGs in `work/gfx/en`); all of phase 6: `python -X utf8 tools/check_translation.py`
- Extract:  `python -X utf8 tools/extract.py` (disc -> `script/`, keeps English; entry fields and text format in its docstring); `python -X utf8 tools/debug/check_compile.py [--rom build/solblast_en.cue --built]` compares the scripts the game compiles in RAM with ours
- Smoke:    `python -X utf8 "$SKILL/scripts/emu.py" build/solblast_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke` (original disc: `python -X utf8 tools/doctor_check.py`)
- Warp:     `python -X utf8 "$SKILL/scripts/emu.py" build/solblast_en.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='NAME'" --frames 20000` (scenes: `tools/debug/scenes.tsv`; several on one sheet: `sh tools/debug/try.sh A B`; string viewer, save editor: `docs/re/debug-tool.md`; never ask the user to play to a scene)
- Scenes:   `python -X utf8 tools/debug/check_scenes.py [--rom build/solblast_en.cue]` (all 393 scenes, edited saves, viewer; run it in the background)
- Release:  `python -X utf8 tools/release.py --version X.Y` (patch + verify; written in phase 9; never publish without the user)
- Clean:    `python -X utf8 tools/clean.py` (lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original disc: `rom/Gakuen Sentai Solblast (Japan).cue` + 7 track .bin files (gitignored; SHA-1 of Track 1, the data track, in `rom.sha1`, checked by `tools/check_rom.py`). Unpacked tree: `work/disc/tree`, layout `work/disc/layout.xml` (dumpsxiso, see `docs/re/README.md`).
- Emulator: this repo's own PCSX-Redux QA fork in `tools/pcsx/` (release `qa-2`, `https://github.com/mtlgames/pcsx-redux/releases/download/qa-2/pcsx-redux-qa-70bd9f85-win64.zip`), BIOS `tools/bios/scph5500.bin`. Tools: `tools/mkpsxiso/` v2.30, `tools/armips/` v0.11.0, `tools/xdelta3/` v3.1.0. All gitignored; restore with `fetch_emu.py pcsx|psx-bios|mkpsxiso|armips|xdelta3`.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose. Independent reviews: review agent `claude:claude-opus-5-6:high` through the skill's `scripts/review_agent.py`.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Circle confirms (`--mash-key circle`). Lines starting with `*` in `STORY*/*.DAT` are the developers' own comments: context for translators.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
