# Text in SLPS_018.52

Plain Shift-JIS, `E` = end, `R` = new row, then a NUL (same codes as `text-engine.md`). `tests/test_recon.py` checks that every
string with kana lies inside these ranges (file offsets, end exclusive). `tools/exetext.py` holds the exact cuts (`REGIONS`,
`NOT_TEXT`), the pointer tables (`TABLES`) and the box each string is drawn in; `tests/test_extract.py` checks that every byte
is explained and every pointer into the ranges hits a string start:

| Range | Text |
|---|---|
| 0x001308-0x002956 | save titles, system and memory card messages, schedule help, girls' profiles |
| 0x002A74-0x002B34 | save menu labels (one string of 16-cell rows), system save title |
| 0x00680C-0x00721D | credits, 5 blocks of exactly 256 characters |
| 0x0072C0-0x009ED0 | battle: names, moves, move descriptions, help |
| 0x09F924-0x09F961 | "Is this formation OK?" yes/no |
| 0x0A03EC-0x0A07C3 | move list for the battle menu: 20 records of 3 moves x 8 cells + `E` = 49 bytes, reached by index |
| 0x0AFCC0-0x0AFCF7 | cursor type A/B option |
| 0x0B7048-0x0B72E4 | short strings (two `%d` debug formats among them): blank box, points, short move names, ミス！, 混乱, 成功！ |

## References (verified, code: words that point into the ranges)

- Pointer tables: 0x800A9654-0x800A9698, 0x800A9A90-0x800A9C10, 0x800A9C24-0x800A9C3C, 0x800AAE2C-0x800AAEB0,
  0x800AD9F4-0x800ADABC (points), 0x800ADFDC-0x800AE000, 0x800AE3EC-0x800AE414, 0x800AE434-0x800AE43C, 0x800AEE38-0x800AEE4C
  (credits), 0x800AF164-0x800AF564, 0x800BF268-0x800BF4C0, 0x800BF708-0x800BF714.
- Direct `lui`/`addiu` references: save menu 0x8002FA3C, schedule 0x8002CA18, formation 0x80048DA8, 0x800C687C (blank box).
  0x8002F690 copies a 10-byte table at 0x80012268 the same way (data, not text).
- **Copied to a fixed size by inline code, so they can't grow:** the save menu labels (150 bytes, 0x8002FA3C) and the system
  save title (23 bytes with its NUL, 0x80031B20). Save titles and the system title have no `E`: the console reads them.
- Fixed cells: the 0x0A03EC list and "name + ＢＰ + cost" lines are padded with full-width spaces to line up columns.

## Not text: leave alone

- `BISLPS-01852SOLDATA0`..`G` at 0x001170: memory card file names, compared by the game.
- `\XXX\NAME.EXT` paths.
- Kana-like hits between 0x00A000 and 0x099000 are machine code.
