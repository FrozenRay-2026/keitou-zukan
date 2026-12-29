# 系統図鑑

公開ページ: https://frozenray-2026.github.io/keitou-zukan/

生き物の分類を階層でたどって学ぶ、日本語の学習ページです。生物分類技能検定2級動物部門の学習を念頭に、日本の動物を中心に収録しています。検定の公式教材ではありません。

- 階層: ドメインから種までたどる。円形の系統樹で現在地がわかる
- 種は3段階: 法令種（公式一覧の種）、国内、世界。クイズの範囲も同じ3段階で選べる
- 法令種: 国内希少・国際希少野生動植物種、特定外来生物、狩猟鳥獣、天然記念物の一覧
- 似た種の見分け方、レッドリストの区分、固有種・分布・渡り
- 模擬試験（時間制限と分野別の点数）、間違えた問題を日をおいて出し直す復習、共通問題
- 種ごとに、界・門・綱・目・科・属・種の表（学名つき）と、日本語の解説ページへのリンク
- 比較: 2〜3種をすべて含む最も小さい分類群を調べる
- 写真: 日本語版Wikipediaの記事の写真を、作者とライセンス付きで表示（画像はこのリポジトリに含みません）
- 答え合わせ: 正解と不正解のすべての選択肢に、写真、解説ページ、参考文献を表示
- クイズ: 門・綱・目・科・属、学名、近縁、生態、特徴、記述、写真。出題傾向に合わせて重み付け

## 構成

| 場所 | 内容 |
|---|---|
| `docs/` | 学習ページ（GitHub Pagesでそのまま公開できます） |
| `docs/taxa.json`, `docs/ranks.json`, `docs/laws.json` | ページが読むデータ（種と分類群、階級の和名） |
| `db/keitou.sqlite` | 同じ内容のSQLiteデータベース |
| `docs/quiz.js`, `docs/traits.json` | 出題エンジンと、生態・分布の問題データ |
| `data/` | 編集用の元データ |
| `tools/`, `tests/` | データの作成と検査 |

## 公開する

GitHubの Settings → Pages で、Source を「Deploy from a branch」、ブランチを `main`、フォルダを `/docs` にします。

手元で見るとき: `python -m http.server -d docs` を実行し、http://localhost:8000 を開きます。

## 生き物を増やす

1. `data/species.psv` に `和名|学名|特徴` を足します。学名の候補は `/` で区切ります。特徴がまだないものは `data/extra.psv`（国内）か `data/world.psv`（世界）に `和名|学名` で足します。
2. 新しい科の和名は `data/family_names.txt`、特徴も書くなら `data/groups.psv` に足します。目などの和名は `data/rank_names.txt` です。
3. 法令の区分は `data/laws.psv`、国内と世界の区別は `data/regions.txt` で直します。
4. 種の説明は `data/notes.psv`、科の説明は `data/family_notes.psv`、見分け方は `data/similar.psv`、共通問題は `data/common.psv`、レッドリストは `data/redlist.psv`、分布と渡りは `data/status.psv` です。
5. 次を実行します。

```
pip install taxoniq
python tools/build.py
python tools/make_db.py
python tools/stamp.py
python -m unittest discover tests
node tests/quiz.mjs
```

親子関係はNCBIの系統から自動で決まります。図鑑とNCBIで科が違うものは `data/family_overrides.psv` で図鑑側に合わせています。

## クイズの重み

`docs/quiz.js` の先頭にある表で調整します。

| 表 | 意味 |
|---|---|
| `AREA` | 分類群ごとの割合。受験者が公開している2級動物部門の問題数を目安にした |
| `areaW` | 最近出した20問を見て、同じ分類群の連続や偏りをならす |
| `TIER` | 「おまかせ」での法令種・国内・世界の割合 |
| `CAT` | 問題の種類ごとの割合 |
| `MEAN` | その階級を問う意味。鳥に「何綱？」のような問題は0 |
| `score`, `giveaway` | 名前だけで分かる問題を下げ、名前にだまされる問題を上げる |

- 複数の説がある目や、別の属名が使われている種は、その階級の問題に使いません。
- 海の魚は、2級動物部門ではほとんど出ないとされるため控えめにしています。
- 生態・分布の問題は `data/traits.psv` に足せます。過去問の文章は使っていません。

## SQLの例

```sql
-- 鳥綱に含まれる種
SELECT s.ja, s.sci FROM closure c
JOIN taxon a ON a.id = c.ancestor JOIN taxon s ON s.id = c.descendant
WHERE a.ja = '鳥綱' AND s.rank = '種';
```

## データについて

- 学名と親子関係: NCBI Taxonomy（PyPIの ncbi-taxon-db 2026.10.22）
- 鳥類（照合済みの種）の学名と科: 日本鳥類目録 改訂第8版に準拠した公開リスト（日本鳥類リスト2024）と照合。自然分布644種と外来46種を全種収録
- 爬虫類・両生類（照合済みの種）の学名と科: 日本産爬虫両生類標準和名リスト 2026年7月2日版（日本爬虫両棲類学会）と照合
- 魚類（照合済みの種）の和名・学名・科: 日本産魚類全種目録（本村浩之 2020年5月、鹿児島大学総合研究博物館）を利用して照合。`data/fish.psv` に収録種だけを入れた。国内かどうかもこの目録で決めている
- 目録と照合済みなのは2,127種（日本の魚類1,238種と、`data/checklist.psv` の鳥類・爬虫類・両生類890種）。哺乳類、昆虫、貝、甲殻類などは日本の目録と未照合
- 法令種: 環境省の国内希少野生動植物種一覧と特定外来生物等一覧、種の保存法施行令 別表第二（動物のみ）、狩猟鳥獣の資料、文化庁のデータベースなど。属や科ごとの指定は代表種だけを載せている。指定は変わるので、最新の公式一覧で確認してください
- レッドリスト: 環境省 第5次（鳥類、爬虫類・両生類。令和8年3月公表）と2020年版（哺乳類、汽水・淡水魚類、昆虫類、貝類、その他無脊椎動物。昆虫と無脊椎動物は収録種だけ）。公開PDFから書き写したもの
- 見分け方、共通問題、固有種・分布・渡りの区分はClaudeが作成。過去問ではなく、専門家の確認も受けていません
- 国内・世界の区別は、魚類と鳥類以外はClaudeが一般的な知識で付けたもので、分布の目録とは未照合
- `data/jmdict.psv` は [JMdict](https://www.edrdg.org/wiki/index.php/JMdict-EDICT_Dictionary_Project) から作ったもの。著作権は Electronic Dictionary Research and Development Group にあり、[EDRDGのライセンス](https://www.edrdg.org/edrdg/licence.html)（CC BY-SA 4.0）に従う。`docs/taxa.json` と `db/keitou.sqlite` にも、この和名と英名が含まれる
- NCBIに学名がない種は同じ属か科の位置に置き、`manual` の印を付けている
- 和名を確かめられない科や目は、学名だけを示している
- 和名、特徴の説明、照合していない科の扱いの調整: Claudeが作成。専門家の校閲は受けていません
- 途中の階級の一部は省いています。IDはNCBI Taxonomy ID、負の数はNCBIに科がないものです
