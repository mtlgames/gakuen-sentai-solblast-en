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

`Pn`, n < 119: tens digit = girl and sign (even +10, odd -10), ones digit = stat (0-8). Otherwise (table 0x800135F4):
140 and 170 = battle type 0, 171-173 = types 1-3 (type in 0x800C6BCC, then story state 5 in 0x800C6856); 141 = Karin joins
(guess); 150-158, 190, 191 = story flags at 0x801766CE and up; 160-169 = 0x8001D960 with a track number (CD audio, guess);
180 = story state 8 (guess: game over or ending); 200-205 = other flags and effects, not read yet.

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
