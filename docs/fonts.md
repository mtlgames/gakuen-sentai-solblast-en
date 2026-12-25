# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/ark12.txt` | Ark Pixel, 12 px proportional, latin: https://github.com/TakWolf/ark-pixel-font release 2026.11.10 | OFL 1.1 (`fonts/ark-pixel-OFL.txt`) | yes, as rendered glyphs; keep the licence text in the release | all English text | 102 glyphs baked to text (copied from the owner's haunted-junction-en, `tools/bake_font.py` there) |
| `fonts/extra.txt` | drawn for this project (2026-12-25) | same as the repo | yes | α and β of the move names | - |
| `fonts/Anton-Regular.ttf` | Anton: https://github.com/google/fonts `ofl/anton`, main, 2026-12-25 | OFL 1.1 (`fonts/anton-OFL.txt`) | yes, as drawn pixels; keep the licence text in the release | logo and pattern in the pictures (`tools/gfx.py`) | - |
| `fonts/Arimo.ttf` | Arimo: same repository, `ofl/arimo` | OFL 1.1 (`fonts/arimo-OFL.txt`) | yes, same | loading pictures, month cards | - |
| `fonts/PatrickHand-Regular.ttf` | Patrick Hand: same repository, `ofl/patrickhand` | OFL 1.1 (`fonts/patrickhand-OFL.txt`) | yes, same | handwriting in the loading pictures | - |
