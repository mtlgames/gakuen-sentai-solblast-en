# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-25 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order, given name first (owner's standing answer) |
| D2 | 2026-12-25 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons (owner's standing answer) |
| D3 | 2026-12-25 | Credits | stay Japanese, translate | English (owner's standing answer) |
| D4 | 2026-12-25 | Abbreviations | engine work first (default), abbreviate | Default: full names and terms, engine work before shortening |
| D5 | 2026-12-25 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); the original logo stays only if it has no official English version (owner's standing answer) |
| D6 | 2026-12-25 | Specs and plans | need approval, pre-approved | Pre-approved; every checkpoint too. Never `gh release create`, never change the repo's visibility: the run ends at a built and verified release zip |
| D7 | 2026-12-25 | Saves the user already has | - | None provided; build the debug tool |
| D8 | 2026-12-25 | Review agent | agent[:model[:effort]] | `claude:claude-opus-5-6:high` (set by the harness). A harness prompt that names another agent wins: the second story pass of phase 6 ran on `antigravity:gemini-4-neon-high` |
| D9 | 2026-12-25 | English font and widths | full-width BIOS letters (18 a row), half-width, VWF | Default, not asked: proportional 12 px Ark Pixel through our own engine, about 45 letters a row (`docs/re/vwf.md`) |
| D10 | 2026-12-25 | Dates and pages in the save list | keep number + word, or word + number | Default, not asked: "Page 1: Solblast Data 0", "Month 6 Day 7" (the sprite table is rewritten) |
| D11 | 2026-12-25 | Name spellings (no official English found) | official, earlier patch, Hepburn | Per D2, Hepburn: Tatsui and Kazuki Tennomaru, Miori Yurisawa, Karin Otori, Izumi Kiyoi, Kyoko Kise, Tsuiri Fa, Chieri Sakurai, Atsuya Umiuchi, Miki Sanjo, Amaterasu Academy...; the comic villain names become Henchor, Lackeyor, Mookor. All in `glossary.md`. Default, not asked |
| D12 | 2026-12-25 | Lines that sexualise the cast, who are school pupils | - | Not translated as written: each is rewritten as harmless comedy that keeps the scene's reactions, in about 60 boxes (S_02A 41; S_02B 16-28; S_06F 78, 86; S_07A 22; S_08A 109-111, 127, 267, 268, 305, 309; S_10C 79-86; S_10K 54, 58; S_11A 148, 235-243; S_15B 48-78, 124-132; S_18C 26, 44; S_19A 67, 92, 146-161, 195; S_21A 48; S_22A 94, 95; S_24B 114-119) and in the loading picture LOD11. It overrides anything `docs/synopsis.md` says about those lines |
| D13 | 2026-12-25 | Words in the redrawn pictures | - | Default, not asked: month cards JAN to DEC; the date shows 6 / 7; icons use short full words (UP GRADE, COUNTER, FORE SIGHT), only SYS, DEV, STA, OPT, SUB cut; the 16-pixel labels over defending units are DEF, IRON, SUB, COV; hero name strips made 56 px wide instead of cutting the names |
| D14 | 2026-12-25 | Publish v1.0 | - | Owner's go-ahead after a human QA session with no reports: repo public, as the published sibling repos are, and GitHub release v1.0. Lifts D6's limit for this release only |
