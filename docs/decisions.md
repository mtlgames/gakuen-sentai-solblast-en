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
| D8 | 2026-12-25 | Review agent | agent[:model[:effort]] | `claude:claude-opus-5-6:high` (set by the harness) |
| D9 | 2026-12-25 | English font and widths | full-width BIOS letters (18 a row), half-width, VWF | Default, not asked: proportional 12 px Ark Pixel through our own engine, about 45 letters a row (`docs/re/vwf.md`) |
| D10 | 2026-12-25 | Dates and pages in the save list | keep number + word, or word + number | Default, not asked: "Page 1: Solblast Data 0", "Month 6 Day 7" (the sprite table is rewritten) |
