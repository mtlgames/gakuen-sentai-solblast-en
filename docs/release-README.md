# Gakuen Sentai Solblast (PlayStation) - English Translation v{VERSION}

Unofficial English fan translation of **Gakuen Sentai Solblast** (学園戦隊ソルブラスト, SLPS-01852,
Caravan Interactive / Creative Heads, 1998).

This archive contains only the xdelta3 patch and this README. It contains no game data; you must
provide your own legal dump of the Japanese PlayStation disc. Do not share pre-patched discs.

## Translation status

| Part | Status |
|---|---|
| Dialogue and story | Translated |
| Menus, battle UI, and system messages | Translated |
| Title screen, logos, graphics with text | Translated |
| Memory card save titles | Translated |
| Credits | Translated |

## Base dump & patched checksums

The patch targets **Track 1** only (`Gakuen Sentai Solblast (Japan) (Track 1).bin`, Redump).
Keep your original `.cue` file and audio Tracks 2–7 untouched in the same folder.

- **Original Track 1:** {BASE}
  (MD5 `56ba056063ab121f6e45e70c4a82b975`)
- **Patched Track 1:** {PATCHED}

## How to patch

1. Make a copy of your Redump folder containing `Gakuen Sentai Solblast (Japan).cue` and
   `Gakuen Sentai Solblast (Japan) (Track 1).bin` through `(Track 7).bin`.
2. Apply `Gakuen_Sentai_Solblast_EN_v{VERSION}.xdelta` to `Gakuen Sentai Solblast (Japan) (Track 1).bin`
   using **xdelta UI**, **Delta Patcher**, or the `xdelta3` CLI:
   ```sh
   xdelta3 -d -s "Gakuen Sentai Solblast (Japan) (Track 1).bin" Gakuen_Sentai_Solblast_EN_v{VERSION}.xdelta "Track1_EN.bin"
   ```
3. Replace `Gakuen Sentai Solblast (Japan) (Track 1).bin` in your copy folder with the patched file
   (keeping the exact same filename so the `.cue` sheet references it).
4. Load `Gakuen Sentai Solblast (Japan).cue` in your PlayStation emulator.

## Playing & compatibility notes

- **Emulator tested in:** PCSX-Redux with Japanese BIOS (`scph5500.bin`).
- **Controls:** Circle confirms, Cross cancels (original Japanese PS1 layout).
- **Cold boot required:** Always start from a cold boot after patching. Savestates created on the
  original Japanese disc or a different patch version carry old RAM pointers and VRAM and will show
  garbled or Japanese text. In-game memory card saves (`.mcd`) work cleanly across versions.
- **Known issues:** None known. Note that because the cast are school pupils, about 60 dialogue
  boxes of sexual jokes and one loading screen (`LOD11`) were rewritten as harmless comedy rather
  than translated literally. Report any bugs at:
  https://github.com/mtlgames/gakuen-sentai-solblast-en/issues

## Credits & AI disclosure

- Original game: *Gakuen Sentai Solblast* (c) 1998 Caravan Interactive Inc. and Creative Heads Inc.
  This is an unofficial fan translation and is not affiliated with them.
- Source code, script, and build tools: https://github.com/mtlgames/gakuen-sentai-solblast-en (MIT).
- AI assistance disclosure: This translation, tooling, and QA were made with extensive AI assistance
  (Claude by Anthropic and Gemini by Google).

## Font licences (SIL Open Font License 1.1)

Rendered glyphs from the following OFL 1.1 fonts are embedded in the patched game:

- **Ark Pixel Font** — Copyright (c) 2021, TakWolf (https://takwolf.com)
  https://github.com/TakWolf/ark-pixel-font
- **Anton** — Copyright 2020 The Anton Project Authors (https://github.com/googlefonts/AntonFont.git)
- **Arimo** — Copyright 2026 The Arimo Project Authors (https://github.com/googlefonts/arimo)
- **Patrick Hand** — Copyright (c) 2010-2012 Patrick Wagesreiter (mail@patrickwagesreiter.at)

```text
SIL OPEN FONT LICENSE Version 1.1 - 26 February 2007

PREAMBLE
The goals of the Open Font License (OFL) are to stimulate worldwide development of collaborative
font projects, to support the font creation efforts of academic and linguistic communities, and to
provide a free and open framework in which fonts may be shared and improved in partnership with
others.

The OFL allows the licensed fonts to be used, studied, modified and redistributed freely as long as
they are not sold by themselves. The fonts, including any derivative works, can be bundled,
embedded, redistributed and/or sold with any software provided that any reserved names are not used
by derivative works. The fonts and derivatives, however, cannot be released under any other type of
license. The requirement for fonts to remain under this license does not apply to any document
created using the fonts or their derivatives.

DEFINITIONS
"Font Software" refers to the set of files released by the Copyright Holder(s) under this license
and clearly marked as such. This may include source files, build scripts and documentation.
"Reserved Font Name" refers to any names specified as such after the copyright statement(s).
"Original Version" refers to the collection of Font Software components as distributed by the
Copyright Holder(s).
"Modified Version" refers to any derivative made by adding to, deleting, or substituting -- in part
or in whole -- any of the components of the Original Version, by changing formats or by porting the
Font Software to a new environment.
"Author" refers to any designer, engineer, programmer, technical writer or other person who
contributed to the Font Software.

PERMISSION & CONDITIONS
Permission is hereby granted, free of charge, to any person obtaining a copy of the Font Software,
to use, study, copy, merge, embed, modify, redistribute, and sell modified and unmodified copies of
the Font Software, subject to the following conditions:
1) Neither the Font Software nor any of its individual components, in Original or Modified
   Versions, may be sold by itself.
2) Original or Modified Versions of the Font Software may be bundled, redistributed and/or sold
   with any software, provided that each copy contains the above copyright notice and this license.
   These can be included either as stand-alone text files, human-readable headers or in the
   appropriate machine-readable metadata fields within text or binary files as long as those fields
   can be easily viewed by the user.
3) No Modified Version of the Font Software may use the Reserved Font Name(s) unless explicit
   written permission is granted by the corresponding Copyright Holder. This restriction only
   applies to the primary font name as presented to the users.
4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font Software shall not be used to
   promote, endorse or advertise any Modified Version, except to acknowledge the contribution(s) of
   the Copyright Holder(s) and the Author(s) or with their explicit written permission.
5) The Font Software, modified or unmodified, in part or in whole, must be distributed entirely
   under this license, and must not be distributed under any other license. The requirement for
   fonts to remain under this license does not apply to any document created using the fonts or
   their derivatives.

TERMINATION
This license becomes null and void if any of the above conditions are not met.

DISCLAIMER
THE FONT SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING
BUT NOT LIMITED TO ANY WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
NONINFRINGEMENT OF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE COPYRIGHT
HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT
OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS
IN THE FONT SOFTWARE.
```
