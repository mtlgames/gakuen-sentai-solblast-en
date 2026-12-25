# Glossary - Gakuen Sentai Solblast

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
`tools/batches.py check` enforces every table row: where the Japanese has the JP form, the English must have one of the EN forms
(separated by ` / `), and never an Avoid form. A person's name may become a pronoun, except as the speaker's label.

## Rulings (options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (Tatsui-san, Karin-kun, Kyoko-chan, Tennomaru-sama, -senpai; Hanada's はん is -han). Tatsui calls
  the girls -kun: it is his presidential manner. 先生 after a name is Mr. / Ms. (Mr. Suzuki, Ms. Sato).
- Name order: Western (given name first).
- Romanisation source: official English names where they exist, else an earlier fan patch, else Hepburn without macrons.
  Neither exists (searched 2026-12-25), so all names are Hepburn. A reading in brackets after a name is left out in English.
- Credits: English.
- Abbreviations: full names and terms everywhere, prefer engine changes over shortening.
- The cast are school pupils: no line comments on their bodies or hints at sex (D12, docs/translator-brief.md).

## Style rules
- Speech: `Name: "[S4]Text."`; a box that starts with 「 without a name: `"[S4]Text."`. Narration has no quotes and no indent.
- Punctuation map: 「」 -> "...", 『』 and “” -> '...' (names of events and works too), ・・・ and … -> ..., ！？ -> !?, ー/～ drawls -> stretched letters
- Classes: ３年Ｂ組 -> Class 3-B. Room captions: "After school. The library."
- Pet words: オーッホッホッホ -> Ohohoho! / とほほ -> Oh, brother... / お兄様 (Kazuki) -> dear Brother / ギャフン -> Yeowch

## How people address Tatsui as president
- 会長さん (Karin, Tsuiri, Chieri): Mr. President. Chieri keeps it until S_10E 74, Karin until S_10A, where dropping it is the payoff.
- 会長 (Izumi, Miori in meetings): President. 会長 (Kyoko, Shido 会長ォ): Prez.
- 会長はん (Hanada): Prez-han. 龍居はん: Tatsui-han.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 天王丸龍居 | Tatsui Tennomaru | | hero, male, 3-A, student council president, 僕 | Tatsuoki |
| 龍居 | Tatsui | | | |
| 天王丸 | Tennomaru | | family; 天王丸財閥 = Tennomaru conglomerate, 天王丸グループ = Tennomaru Group | Tenomaru, Tennoumaru |
| 天王丸華月 | Kazuki Tennomaru | | his younger sister, leader of the KS Gang, わたくし | |
| 華月 | Kazuki | | | Kaduki, Kagetsu |
| 百合沢美織 | Miori Yurisawa | | vice president, female, childhood friend; Sol White | |
| 百合沢 | Yurisawa | | | Yurizawa |
| 美織 | Miori | | | |
| 鳳火燐 | Karin Otori | | Sol Red, female, 2-C, ぼく | |
| 鳳 | Otori | | | Ootori, Ohtori |
| 火燐 | Karin | | | |
| 清伊泉 | Izumi Kiyoi | | Sol Blue, female, 3-B | |
| 清伊 | Kiyoi | | | |
| 泉 | Izumi | | | |
| 黄瀬京子 | Kyoko Kise | | Sol Yellow, female, 3-D, アタシ | |
| 黄瀬 | Kise | | | |
| 京子 | Kyoko | | | Kyouko |
| 花翠麗 | Tsuiri Fa | | Sol Green, female, 1-F, Chinese exchange student | Cuili, Suirei, Tsuirii, Tsuili |
| 翠麗 | Tsuiri | | calls herself by name | Cuili, Suirei, Tsuirii, Tsuili |
| ツイリィ | Tsuiree | | her stage name, S_10D 79 only | |
| 桜井智恵理 | Chieri Sakurai | | Sol Pink, female, 1-G | |
| 桜井 | Sakurai | | | |
| 智恵理 / 知恵理 | Chieri | | 知恵理 is a typo | |
| 海内敦也 | Atsuya Umiuchi | | male, 3-A, Tatsui's self-styled best friend, オレ | |
| 海内 | Umiuchi | | | Kaidai |
| 敦也 | Atsuya | | | |
| 花田紀子 | Noriko Hanada | | female, student reporter, Kansai dialect; Sol Orange | |
| 花田 | Hanada | | | |
| 藤井 | Fujii | | Hanada's camera operator, sex never shown | |
| 一ノ瀬一美 | Kazumi Ichinose | | KS Gang, female, tall, nearly silent | Hitomi |
| 一ノ瀬 | Ichinose | | | |
| 一美 | Kazumi | | | Hitomi |
| 和美 | Kazumi | | a friend of Karin's, not Ichinose (S_12B 101) | |
| 二藤二美絵 | Fumie Nito | | KS Gang, female, easygoing, tennis | |
| 二藤 | Nito | | | Nifuji |
| 三条三紀 | Miki Sanjo | | KS Gang's brains, female, tiny, glasses, archaic masculine speech | |
| 三条 | Sanjo | | | Sanjou |
| 三紀 | Miki | | | |
| 四戸リョージ | Ryoji Shido | | KS Gang, male, 3-F, Martial Arts Club | |
| 四戸 | Shido | | the game itself writes シド | Shinohe, Cid |
| リョージ | Ryoji | | | |
| 五藤 | Goto | | KS Gang, male, Hiroshi Goto (五藤博士) | Gotou |
| ハカセ | Professor | | everyone's nickname for Goto; he answers 博士です: "It's Hiroshi." | Hakase |
| 綾小路 | Ayanokoji | | Takako, 3rd year, head of the Noble Rose Society | |
| 貴子 | Takako | | | |
| 桐生 | Kiryu | | Chizuru, head of the Black Rose Society | |
| 千鶴 | Chizuru | | | |
| 草津 | Kusatsu | | Yuka | |
| 結花 | Yuka | | | |
| 楢橋 | Narahashi | | Miyuki, school nurse, an adult | |
| 深雪 | Miyuki | | Atsuya's first-name familiarity | |
| 佐藤先生 | Ms. Sato | | classics teacher, dreamy | |
| 鈴木先生 | Mr. Suzuki | | teacher, secret bookmaker | |
| 佐藤 | Ms. Sato | | also as speaker's label | |
| 鈴木 | Mr. Suzuki | | also as speaker's label | |
| 司書 | Librarian | | male, no name | |
| 司書さん | the librarian | | no honorific on a job | Librarian-san |
| 食堂の人 | Cafeteria Worker / cafeteria worker | | | |
| 書記 | Secretary | | | |
| ニセ翠麗 | Fake Tsuiri | | Kazuki in disguise, S_22A | |
| 叶先生 | Mr. Kanae | | science teacher, head of discipline | |
| 高橋祐司 | Yuji Takahashi | | council secretary | |
| 天剣絶刀 | Zetto Tenken | | female, never seen | |

Labels for the rest: 全員 Everyone, 生徒 Student, 女生徒 Schoolgirl, 食堂の人 Cafeteria Worker, 運営委員 Committee Member,
アナウンス Announcer, 日直 Class Monitor, 審判 Referee, 養護教諭 School Nurse, 急須 Teapot, 龍居・一ノ瀬 Tatsui and Ichinose.

## Places and clubs
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 天照学園 | Amaterasu Academy | | | Tensho |
| 天照ワイド | Amaterasu Wide | | Hanada's school TV show; 天ワイ = Ama-Wide | |
| 天ワイ | Ama-Wide | | | |
| 生徒会室 | student council room / Student Council Room | | numbered ones: Student Council Room 8 | |
| 副会長 | vice president | | | |
| 図書室 / 図書館 | library | | | |
| 保健室 | nurse's office | | | |
| 学食 / 食堂 | cafeteria | | | dining hall |
| 渡り廊下 / わたり廊下 | covered walkway | | plain 廊下 is always "corridor" | |
| 踊り場 | landing | | stair landing; the word is a clue in S_24B | |
| 格闘部 / 格闘技部 | Martial Arts Club | | | |
| 新体操部 | Rhythmic Gymnastics Club | | | |
| 化学部 / 化学同好会 | Chemistry Club | | | |
| 占い愛好会 | Fortune-Telling Society | | | |
| 未来予測委員会 | Future Prediction Committee | | its pompous official name | |
| 報道研究会 | News Reporting Club | | | |
| 気高きバラの会 | Noble Rose Society | | | |
| 黒バラ会 | Black Rose Society | | | |
| 中華のジャック | Jack's Chinese | | restaurant | |
| ベニーズ | Benny's | | family restaurant, parody of Denny's | |
| 第３校舎 | School Building 3 | | | |
| 中庭 | courtyard | | 校庭 is schoolyard | |
| 欠席届 / 欠席届け | absence note | | | |
| 激辛カレーパン | Extra-Hot Curry Bun | | also on the bag drawn in EG_199 | |
| 校庭 | schoolyard / yard | | | |
| 屋上 | roof / rooftop | | | |
| 化学室 | chemistry room | | | |
| 準備室 | preparation room / back room | | | |
| 運営本部 | headquarters | | sports festival | |
| 情報伝達研究会 | Information Transmission Society | | | |
| マスメディア研究委員会 | Mass Media Research Committee | | | |

## Team, gear and catchphrases
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| ソルブラスト | Solblast | | | SolBlast, Sol Blast |
| ソルブラストプロジェクト | Project Solblast | | | |
| ソルレッド | Sol Red | | | SolRed |
| ソルブルー | Sol Blue | | | SolBlue |
| ソルイエロー | Sol Yellow | | | SolYellow |
| ソルグリーン | Sol Green | | | SolGreen |
| ソルピンク | Sol Pink | | | SolPink |
| ソルオレンジ | Sol Orange | | | SolOrange |
| ソルホワイト | Sol White | | | SolWhite |
| キャプテンＡ / キャプテンエース | Captain Ace | | Atsuya | Captain A |
| キャプテンＤ | Captain D | | Tatsui | |
| ソルチャージ | Sol Charge | | the transformation call: Sol Charge! | SolCharge |
| チャージフォン | Charge Phone | | | |
| ＫＳ団 | KS Gang | | | KS-dan, KS Dan |
| ニュー華月ロボ１号 | New Kazuki Robo No. 1 | | initials NKR-1 | |
| サンジョウ８号 | Sanjo No. 8 | | | |
| 『影』 | Shadows | | Tatsui's hidden bodyguards | |
| マグナム | Magnum | | Shido's punch | |
| トモダチ通り魔 | Friendship Slasher | | Tsuiri | |
| 学園のアイドル | school idol | | | |
| ハリセン | paper fan | | giant paper fan | |
| 体育祭 | sports festival / Sports Festival | | | |
| エキシビジョンレース | exhibition race | | | |
| 強化スーツ | power suit | | | |
| 戦闘メカ | battle mech | | | |
| マジックハンド | grabber | | on Kazuki's robots | magic hand |
| 私設警備隊 | private guard | | | |
| 果たし状 | letter of challenge | | | |
| 幽霊部員 | ghost member | | | |
| 修行の旅 | training journey | | | |
| 学園公認アイドル | Official School Idol | | | |
| 十一目チャーハン | Eleven-Treasure Fried Rice | | one more than the usual ten | |
| 偽者 | impostor | | ニセ as a prefix: fake | |
| かなだらい | washtub | | falls on heads, slapstick | |
| 騎馬戦 | cavalry battle | | | |
| トトカルチョ | betting pool | | | |
| 裏庭 | back garden | | | |

- 今、学園は巨大な悪の影に覆われようとしている -> Even now, a vast shadow of evil is about to engulf our academy. (identical every time)
- 出動 -> "Solblast, move out!"
- 説明しよう -> Allow me to explain!
- 覚えてなさいよォ～ (Kazuki) -> You shall be sorry for thiiis!
- こんなこともあろうかと -> I thought something like this might happen, so...
- ギャフンと言わせる -> make you all say 'Yeowch!' (S_05A 2, S_08A 422; as a cry S_09G 74, S_10I 74 and 83: Yeowch!)
- 成敗 -> judgment (S_09: "Judgment!")
- お仕置き -> punishment
- 博士です / 博士（ひろし）です (Goto) -> "It's Hiroshi." (S_05D, S_09, S_19A)
- 『強敵』と書いて『とも』 -> It's spelled 'rival', but it's read 'friend'
- トホホ / とほほ -> Oh, brother...
- 脱兎のごとく逃げ出した -> bolted like a rabbit (S_09, S_22A 84, 113: same words)

## Battle terms (EXE)
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 必殺技 | special attack | | | |
| 合体技 | Joint attack | | | |
| 熱血 | Hot Blood | | training skill | |
| 見切り | Foresight | | training skill | |
| 鉄拳 | Iron Fist | | training skill | |
| 特殊訓練 | Special Training | | | |
| 弱点克服 | Overcome Weakness / weakness training | | | |
| 通常訓練 | Normal Training | | | |

- テシター (手下) Henchor, シタッパー (下っぱ) Lackeyor, ザッカー / ザカー (雑魚) Mookor: comic monster names made from the Japanese for henchman, lackey, small fry.
- サート: Dirt (blackmail with secrets; the Japanese word has no clear source). グンニグル: Gungnir. ペリファイ: Purify. パイルボール: Pile Ball.
