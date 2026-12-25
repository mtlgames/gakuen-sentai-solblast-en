# Text drawn as graphics

Survey done on all 393 pictures on the disc (they are all plain TIM files, no archives, no movie file): rendered with
`python -X utf8 tools/tim.py tree work/disc/tree work/gfx/orig` and read on contact sheets (`tools/montage.py`), 2026-12-25.
`tools/tim.py` also writes edited pixels back. `tests/test_recon.py` checks that every TIM is in one of the two lists.
An 8bpp TIM has one 256-colour palette. "Unused" = the EXE never names the file: no redraw needed.

## Japanese to redraw

All redrawn in English 2026-12-25: `tools/gfx.py` has one function per file and draws from the disc's own picture at build
time (`python -X utf8 tools/gfx.py` writes PNGs to `work/gfx/en`); `tests/test_gfx.py` fails when a file of this table is
missing there. What each says is in the code; choices that are not a plain translation: `docs/decisions.md` D13.
Two sprite tables in the EXE changed with them (`gfx.patch_exe`): the second cell of the stat label 学力 at 0x800AA3D6, and the
battle name plates (heroes 0x800B0380: u, v, width in 8 px; enemies 0x800B03CC: 22 rows of 7 cells; blank cell 160,192).
Cell 160,200 of the battle picture is the % of the hit rates (59 sprite records in the EXE), so the plates leave x 160-167
free from y 192 on. Row 7 of the enemies is テシターM, HENCHOR M.

| File | Where | Japanese |
|---|---|---|
| `OP/OP_TI_3B.TIM` | title | logo 学園戦隊ソルブラスト; 株式会社クリエイティブ ヘッズ (menu already English) |
| `DATAM1/OP_TI_03.TIM` | title logo, second copy | logo |
| `LOD/LOD00.TIM` | loading | logo |
| `LOD/LOD01.TIM` | loading | 昔はテープでピ～ガ～ッて30分ぐらい平気でかかってなァ… / あんたトシいくつだ |
| `LOD/LOD02.TIM` | loading | 火燐の必殺技その１「火燐ファイア」 / ごあーッ |
| `LOD/LOD03.TIM` | loading | 火燐の必殺技その２「ギャフンチョップ」 / ギャフンッ / びしッ / とおッ！ |
| `LOD/LOD04.TIM` | loading | アタシにセーラー服着せてどーすんのよ？ |
| `LOD/LOD05.TIM` | loading | Q.ツイリィの頭の「お団子」を解くとどのくらいの長さになりますか？ A.っていうか、付け毛です。 / ウソ!? |
| `LOD/LOD06.TIM` | loading | 火燐の必殺技その３「火燐ジェット」 / ごあ～ッ / ウソばっかついてんじゃねーよ |
| `LOD/LOD08.TIM` | loading | 私…影、うすいわ… / …… |
| `LOD/LOD09.TIM` | loading | 出番少ないなー… |
| `LOD/LOD10.TIM` | loading | ヘアバンドって長くしてるとこうならない？ / アカン…なおさな… |
| `LOD/LOD11.TIM` | loading | なァたつい… / この学校って女子はブルマじゃないんだよな… / 泣くほどのことか |
| `LOD/LOD12.TIM` | loading | お願い ゲームをする時は部屋を明るくし、テレビモニターとの距離を十分に取ってプレイしてください。 + logo |
| `SCHE1/1X1.TIM` | month card | 1月 |
| `SCHE1/2X1.TIM` | month card | 2月 |
| `SCHE1/3X1.TIM` | month card | 3月 |
| `SCHE1/5X1.TIM` | month card | 5月 (the EXE names 4X1, which is not on the disc) |
| `SCHE1/6X1.TIM` | month card | 6月 |
| `SCHE1/7X1.TIM` | month card | 7月 (火 on the fan is art) |
| `SCHE1/8X1.TIM` | month card | 8月 |
| `SCHE1/9X1.TIM` | month card | 9月 |
| `SCHE1/10X1.TIM` | month card | 10月 |
| `SCHE1/11X1.TIM` | month card | 11月 |
| `SCHE1/12X1.TIM` | month card | 12月 |
| `SCHE1/EYE_C51.TIM` | schedule screen icons, 32x24 cells | 月 日 (date); 月火水木金土日; セーブ 実行 特訓 開発 通常 弱点 特殊 鉄拳 集中 反撃 見切 熱血 改良 兵器 予定; 学 体力 センス 愛 根性 運動 格闘 ヒーロー; スキル |
| `SCHE1/W_P_C.TIM` | pattern under the story text box (4bpp, 16 palettes) | ソルブラスト, outline lettering |
| `FIGHT1/BA_E_C4P.TIM` | battle icons, 32x24 cells | 攻撃 移動 終了 通常 行動 防御 武器 必殺 サポート かばう 身代り 合体 鉄壁 能力 はい いいえ |
| `FIGHT1/BA_E_C4P.TIM` | battle name plates, slanted, 8 px | ソルレッド ソルブルー ソルイエロー テシター ソルグリーン カリン ソルピンク シタッパー ザカーシタッパー ザッカー ソルオレンジ ソルホワイト キャプテンD キャプテンA シド カヅキ サンジョウ キ (NKR_ SJ_ KSR_ N_ stay; カリン is hardcoded at (216,160, w=24) in `FUN_80059b00` for Karin vs Shido; テシター カヅキ サンジョウ キ are never drawn, so they are left out) |
| `FIGHT1/EF_P.TIM` | strip at x 0-63, y 248-255 (4bpp) | four labels, 16x8 each, shown over a unit's head while it defends: 防御 鉄壁 身代り かばう (防御 seen in game: scene `bt_support_act`; the order of the last two is read from the pixels) |
| `CHR7/EG_199.TIM` | curry bag, S_17A only | 激辛 カレー (cut off by the picture's edge) |

## No Japanese to redraw

- Portraits: `CHR1/*.TIM` `CHR2/*.TIM` `CHR3/*.TIM` `CHR4/*.TIM` `CHR5/*.TIM` `CHR6/*.TIM` `CHR7/*.TIM` `CHR8/*.TIM`
  (EG_193 and EG_195 are the placeholder 仮; no script shows them)
- Backgrounds and event pictures: `IVENT1/*.TIM` `IVENT2/*.TIM` `IVENT3/*.TIM` `IVENT4/*.TIM` `EBG1/*.TIM` `EBG2/*.TIM`
- Opening pictures: `OP/OP_0?.TIM` `OP/OP_BG_1.TIM`
- English only: `LOD/LOD07.TIM`
- Schedule: `SCHE1/I_CON1.TIM` `SCHE1/TR_0?.TIM` `SCHE1/TRA_022.TIM` `SCHE1/SAVEPIC.TIM`
- Battle sprites and fields: `FIGHT1/B_*.TIM` `FIGHT1/BT_*.TIM` `FIGHT1/BOSS_*.TIM` `FIGHT1/H_KA_P?.TIM` `FIGHT2/BA_SI_P1.TIM`
  `FIGHT2/BOSS_E3.TIM` `FIGHT2/FIELD31.TIM` `FIGHT2/ZAKO_CLT.TIM`
- Unused files: `FIGHT1/EYE_C51.TIM` `FIGHT1/FIELD2.TIM` `FIGHT2/BT_BA.TIM` `OP/OP_TI_3A.TIM` `SCHE1/EYE_C4.TIM`
  `SCHE1/SC_BA.TIM` `SCHE1/TRA_02.TIM` `SCHE1/W_P_21.TIM`
