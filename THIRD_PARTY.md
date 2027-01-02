# 出典とライセンスの一覧

2027年1月1日に、各資料の公開ページで利用条件を確かめてまとめた。法律の専門家の確認は受けていない。

## このリポジトリのライセンス

| 対象 | ライセンス |
|---|---|
| データと文章（`data/`、`db/`、`docs/*.json`、`docs/index.html` の説明文、`*.md`） | [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt)。JMdictと日本語版Wikipediaをもとにした部分があり、同じ条件で配る必要があるため |
| プログラム（`tools/`、`tests/`、`docs/quiz.js`、`docs/index.html` のスクリプトとスタイル） | [MIT License](LICENSES/MIT.txt)。著作権表示と許諾文を残せば、改変も販売もできる |
| 写真 | 含まない。表示のたびに公開元から読み込む。条件は1枚ごとに違う |

使うときの表示例:

> 「系統図鑑」（https://github.com/FrozenRay-2026/keitou-zukan）のデータ。CC BY-SA 4.0。NCBI Taxonomy、JMdict（EDRDG）、日本語版Wikipediaなどをもとに作成。

個々の和名・学名・科名そのものは事実であり、このライセンスで権利を主張するものではない。

## 中身を取り込んでいるもの

| 資料 | 使っている所 | 条件 | 守り方 |
|---|---|---|---|
| [JMdict](https://www.edrdg.org/wiki/index.php/JMdict-EDICT_Dictionary_Project)（Electronic Dictionary Research and Development Group） | `data/jmdict.psv`、英名、一部の和名 | [CC BY-SA 4.0 と EDRDG の利用条件](https://www.edrdg.org/edrdg/licence.html)。出典の表示、同じ条件での配布、定期的な更新 | 全画面の下に表示。月1回を目安に `tools/update_jmdict.py` を動かす。学名がNCBIと一致した語だけを選び、形を変えている |
| [日本語版Wikipedia](https://ja.wikipedia.org/)（各記事の執筆者） | 種と科の説明文、`data/notes_wiki.psv`、`data/area.psv`（分布）、`data/genus.psv` の W、`data/mammal_names.psv` | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.ja) | 文章は写さず書き直した。種のページに元の記事へのリンクがあり、執筆者は記事の履歴で分かる |
| [NCBI Taxonomy](https://www.ncbi.nlm.nih.gov/taxonomy)（PyPIの ncbi-taxon-db） | 学名、親子関係、ID | 米国政府機関のデータ。利用の制限は付けられていない | 出典を表示 |
| [国土交通省 河川水辺の国勢調査のための生物リスト 令和8年度版](https://www.nilim.go.jp/lab/fbg/ksnkankyo/) | `data/ksn.psv`、`data/genus.psv` の K、`data/orders.psv`・`data/fish_old_orders.psv` | [公共データ利用規約 第1.0版](https://www.mlit.go.jp/link.html)。出典と、加工したことの表示 | 「河川水辺の国勢調査のための生物リスト 令和8年度版」（国土交通省）を加工して作成 |
| [GBIF](https://www.gbif.org/)（各データ提供者） | `data/gbif.psv`（どの種を足すかを、日本の出現記録の件数で選んだ） | 記録ごとに CC0 1.0 か [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.ja)。非営利限定のデータは使っていない | 出典を表示。記録そのもの（場所、日付、写真）は入れていない。2027年1月1日に持ち主が抽出したもので、データ提供者の一覧とダウンロードのDOIは手元にない。受け取ったら書く |
| 環境省の一覧とレッドリスト | `data/laws.psv`、`data/redlist.psv` | [公共データ利用規約 第1.0版](https://www.env.go.jp/mail.html)。同上 | 環境省の各資料（URLは `docs/laws.json` と `data/redlist.psv`）を加工して作成 |
| 法令（種の保存法施行令など） | `data/laws.psv` | 法令の条文や告示は著作権の対象にならない | 出典を表示 |
| [日本産魚類全種目録 ver. 44](https://www.museum.kagoshima-u.ac.jp/staff/motomura/jaf.html)（本村浩之、2026年） | `data/fish44.psv`（1,387種の和名・学名・科・目）、`data/fish.psv`（2020年版） | エクセル版は「利用は自由ですが，できればご一報ください」。引用の形が決まっている | 下の「引用」。収録種の名前だけを使い、分布や備考の欄は入れていない |
| [日本鳥類目録 改訂第8版 掲載鳥類リスト](https://ornithology.jp/checklist.html)（日本鳥学会、2024年10月8日 ver.1） | `data/checklist.psv` の OSJ、`data/genus.psv` の O | ファイルの注意書きに「利用者の責任において二次的に加工して使用することができます」とある | 出典を表示。和名・学名・科だけを使う |
| [日本産爬虫両生類標準和名リスト 2026年7月2日版](https://herpetology.jp/wamei/index_j.php)（日本爬虫両棲類学会） | `data/checklist.psv` の H | 典拠を示さず自由に使える | 出典を表示 |

## 名前の確認に使ったもの

どれも和名・学名・科名が合っているかを見るために使い、文章、図、写真は写していない。

| 資料 | 使っている所 | 条件と扱い |
|---|---|---|
| [世界哺乳類標準和名リスト 2021年度版](https://www.mammalogy.jp/list/index.html)（日本哺乳類学会） | `data/mammal_checked.txt`（同じだった508種の名簿） | **リストの再配布と、改変したものの出版は禁止。** 表は入れない。ほかの資料から付けた名前が同じだったという結果だけを持つ |
| [資源評価対象魚種一覧](https://www.fra.go.jp/shigen/fisheries_resources/stock_assessment_result/enshi_kokushi_betsu.html)（水産研究・教育機構、令和8年7月15日現在） | `data/fra.txt`（載っている種の名前） | 種名だけを使い、別名、海域、系群の表は写していない |
| [国際漁業資源の現況](https://kokushi.fra.go.jp/)（水産庁、水産研究・教育機構） | 海外の水産資源の学名、`data/notes_wiki.psv` の2種の説明 | 事実だけを自分の言葉で書いた。文章、図、写真は写していない |
| [日本産クモ類目録](https://www.asahi-net.or.jp/~dp7a-tnkw/japan.pdf)（谷川明男） | `data/more.psv` の一部（82種） | 条件は未確認。名前の確認だけ |
| [BISMaL](https://www.godac.jamstec.go.jp/bismal/j/)（海洋研究開発機構） | `data/more.psv` の JA（37種） | データの権利は元の提供者にある。名前の確認だけ |
| 大学、博物館、自治体の目録や論文など | `data/more.psv`（資料の記号は `tools/build.py` の `SRC`、URLは `docs/index.html` の `SRCS`） | 1資料につき数種から数十種。名前の確認だけ |
| [Eschmeyer's Catalog of Fishes](https://www.calacademy.org/eschmeyers-catalog-of-fishes-classification) | `data/orders.psv` の一部 | 科がどの目に入るかの確認だけ |

九州大学のMOKUROKUは転載を断っているため使っていない。

## 写真

- **Wikipediaの写真**: ウィキメディア・コモンズの自由なライセンスの画像だけを読み込む（`pilicense=free`）。作者、ライセンス、元のページへのリンクを出す。
- **iNaturalistの写真**: CC0、CC BY、CC BY-SA、パブリックドメインだけを使う。非営利限定（NC）と改変禁止（ND）は使わない。
- **目で見て選んだ写真**: `data/photo_ids.psv` には番号だけを置く。画像そのもの、作者名、ライセンスは持たず、表示のたびにiNaturalistかウィキメディア・コモンズから読み込む。自由に使えないライセンスに変わっていたら出さない。
- クイズでは答えが分かってしまうので、作者名は答えのあとに出す。

## 文字とプログラム

- フォント: Zen Kaku Gothic New と Spectral（SIL Open Font License 1.1）。Google Fontsから読み込み、リポジトリには含まない。
- 作成に使う taxoniq などの部品はリポジトリに含まない。ページは外部のJavaScriptを使わない。

## 過去問

検定の過去問の文章は使っていない。問題はすべて自作。受験者が公開している記録は、出題の形と割合の目安にだけ使った。検定の主催団体とは関係がない。

## 引用

- 本村浩之．2026．日本産魚類全種目録．これまでに記録された日本産魚類全種の現在の標準和名と学名．Online ver. 44．https://www.museum.kagoshima-u.ac.jp/staff/motomura/jaf.html
- 川田伸一郎・岩佐真宏・福井 大・新宅勇太・天野雅男・下稲葉さやか・樽 創・姉崎智子・鈴木 聡・押田龍夫・横畑泰志．2021．世界哺乳類標準和名リスト2021年度版．https://www.mammalogy.jp/list/index.html
- 日本鳥学会．2024．日本鳥類目録 改訂第8版．https://ornithology.jp/checklist.html
- 日本爬虫両棲類学会．2026．日本産爬虫両生類標準和名リスト（2026年7月2日版）．https://herpetology.jp/wamei/
- JMdict is the property of the Electronic Dictionary Research and Development Group, and is used in conformance with the Group's licence.
