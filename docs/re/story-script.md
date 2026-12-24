# Story scripts (STORY1-4/S_*.DAT)

87 files, 710,566 bytes, plain CP932 source text; all decode without an error (verified). The game **compiles the source at load
time**, so the build only has to write source text; no pointers or offsets exist on the disc.
Roughly 8,500 text boxes (5,900 different ones), 197,000 characters. `S_26D.DAT` and the empty `S_08B.DAT` are never named by
the EXE (unused). Files end with 0x1A.

## Loading (verified, code and run)

`0x800404EC` loads file number 0x800C6BCE (table of names at 0x800AD7F0, 85 entries) to 0x8015CA78; `0x8004575C` compiles it there:

1. 0x800458A8 strips: `*` to the end of the line (comment), space, tab, CR LF. **Half-width spaces never reach the text**
   and a line break in the source is not a break on screen.
2. 0x800459A8 collects labels (`L` + 4 characters) into a table at the head of the buffer: count byte, then 4 bytes each.
3. 0x80045A7C turns decimal arguments into raw bytes; 0x80046190 resolves labels.

4. The result is: label count, a 4-byte offset per label, then the code; the `L` commands themselves are gone.

`tools/story.py` is this compiler in Python; `tools/debug/check_compile.py` compares it with RAM for all 84 files that have
text and are loaded: identical (verified, run). Details that matter when writing source text:

- The compiler has no notion of a box: letters and digits inside `T...E` are commands too. A half-width character it doesn't
  know (`!`, `?`, a digit without a letter) is dropped.
- A number with a leading 0 is octal (`S04` = 4). `V` stores start, then end minus start.
- A `T` inside a box is ignored: where the developers forgot an `E`, two boxes became one (15 times, in 13 files; `[T]` in `script/`).

## Commands (jump table 0x80013564; verified in code, meaning seen in the run where marked +)

| Command | Meaning |
|---|---|
| `T...E` | text box + (inline codes: `text-engine.md`) |
| `Sn` | text speed + (before `T` and inside it) |
| `Ca,b,n` | portrait: slot, effect, picture `CHR*/EG_n` + |
| `Hn,b,c` | background `IVENT*/BG_n` + |
| `Mn` | music, 0 and 100 = stop + |
| `Va,b` | voice clip + |
| `Wn` | wait n frames |
| `Ln`, `Jn` | label, jump |
| `Bl1 l2 l3` | choice: the three rows of the last text box are the options, `----` = option not there |
| `D` | clear the text box |
| `Fn` | portrait flag for the next box (a3) |
| `X` | wait for the button |
| `Pn` | game command, below |
| `Z` | end of the file: back to the schedule |

`Pn`, n < 119: tens digit = girl and sign (even +10, odd -10), ones digit = stat (0-8). Otherwise (table 0x800135F4, all read in the code):

| `P` | Does |
|---|---|
| 140, 170; 171-173 | battle of type 0; types 1-3 (type in 0x800C6BCC, then story state 5) + |
| 141 | Karin joins: party slot 5 = 6, starting stats from 0x80035194 |
| 150-152; 153-154; 155-156; 157-158 | flag 0x801766CE = 1-3; 0x8017672E = 1-2; 0x80176738 = 1-2; 0x80176744 = 1-2 |
| 160-169 | 0x8001D960 with track 9, 11, 13, 19, 24, 8, 10, 12, 18, 23 (CD track or stream, guess) |
| 180 | credits of this ending (story state 8) |
| 190-191; 202-203; 204-205 | 0x80176750 = 1-2; 0x801766D6 = 1-2; 0x80176704 = 1-2 |
| 200 | the next `B` is not a menu: it takes the battle's result (0x800C6BE8: 0 won, 1 lost). Only in `S_13B` |
| 201 | stops the script and runs sprite effect 0x2A |

`S_16A` has a stray `PP67`: it compiles to P0 and P67, harmless. `S_26A` has no text, only `P140`.

## Game modes (verified, code: dispatch 0x8001C02C; seen in the run: 3 boot/title, 1 story)

Halfword 0x800C6BD0: 0 schedule (0x80020DA0), 1 story (0x80037DAC), 2 battle (0x80048340), 3 title (0x80043258), 4 credits
(0x80046508). Story file number = halfword 0x800C6BCE, chosen by 0x80034090 in the schedule. These two are the handles for
the phase-2 warp.

## For the translation

- Speaker = the name before `「` in the text. Most lines: 龍居 2,566, 敦也 560, 美織 559, 京子 268, 華月 246, 花田 241, 智恵理 217,
  火燐 196, 翠麗 151, 泉 115, 三条 108.
- Rows per box in the original: 1-3 in 96%, up to 8. A choice box is one box whose rows are the options.
- English must be written in 2-byte codes (letters, digits, space), because ASCII letters are commands and spaces are stripped.
- Keep `V`, `W`, `S`, `M`, `C`, `X` codes inside boxes at the matching point of the sentence.
