"""python -m unittest discover tests"""
import json, sqlite3, sys, tempfile, unittest
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R/'tools'))
import make_db
D = json.loads((R/'docs/taxa.json').read_text('utf8')); M = {x['id']: x for x in D}; J = {x['ja']: x for x in D}
def line(n):
    x, a = J[n], []
    while x: a.append(x['ja']); x = M.get(x['parent'])
    return a
class T(unittest.TestCase):
    def test_area(self):
        """国内の自然分布は、調べた分類群の種にだけ付いている（同じ名前の別の種に付かない）"""
        L = [x for x in D if 'ar' in x]
        self.assertEqual(len(L), 329)
        for x in L:
            self.assertRegex(x['ar'], '^北?本?四?九?$')
            self.assertIn(x['cls'][2], {'Insecta', 'Mammalia', 'Amphibia', 'Reptilia', 'Actinopterygii', 'Hyperoartia'}, x['ja'])
            self.assertTrue(x.get('jp'), x['ja'])

    def test_order_filled(self):
        """NCBIに目がない種も、補った目を持つ。目が補えていないのは魚以外の6種だけ"""
        import json, pathlib
        T = json.loads((pathlib.Path(__file__).parents[1]/'docs/taxa.json').read_text('utf8')); M = {t['id']: t for t in T}
        left = [t['ja'] for t in T if t['rank'] == '種' and not t['cls'][3] and not M[t['parent']].get('od')]
        self.assertEqual(sorted(left), sorted(['ナミコムカデ', 'トゲカワムシ', 'ホウキムシ', 'ギボシムシ', 'チンウズムシ', 'ニハイチュウ']))
        m = next(t for t in T if t.get('sci') == 'Radix auricularia'); f = M[m['parent']]
        self.assertEqual((f['od'][0], M[f['parent']]['ja']), ('モノアラガイ目', 'モノアラガイ目'))

    def test_photos(self):
        """写真を差し替えた種が全部入っていて、写真のない種は写真問題に出ない"""
        import json, pathlib
        R = pathlib.Path(__file__).parents[1]; T = {t['ja']: t for t in json.loads((R/'docs/taxa.json').read_text('utf8')) if t['rank'] == '種'}
        for l in (R/'data/photos.psv').read_text('utf8').splitlines():
            if l[0] == '#': continue
            n, f, _ = l.split('|'); n = {'スナヤツメ（北方種）': 'キタスナヤツメ（スナヤツメ北方種）'}.get(n, n); self.assertEqual(T[n].get('pic'), f or '-'); self.assertEqual(bool(T[n].get('np')), not f and 'inat' not in T[n] and 'ph' not in T[n])
        P = [t for t in T.values() if 'ph' in t]; self.assertGreater(len(P), 600); self.assertEqual(len({t['ph'] for t in P}), len(P))
        for t in P: self.assertRegex(t['ph'], r'^[ic]\d+$'); self.assertNotIn('np', t)
        self.assertEqual(T['オオタニシ']['cls'][3], 'Viviparida')
        D = json.loads((R/'docs/desc.json').read_text('utf8')); I = {str(t['id']) for t in T.values() if 'na' not in t}
        self.assertGreaterEqual(len(D), 5217); self.assertFalse(set(D) - I, '記事のない種に要約がある')
        for d in D.values(): self.assertFalse([w for v in d.values() for w in ('見分け', '照合', '　') if w in v]); self.assertTrue(all(len(v) < 160 for v in d.values()), d)
        for n in ('スズメ', 'カンタン', 'クロサギ'): self.assertNotIn('na', T[n])
        self.assertEqual(T['クロサギ']['wiki'], 'クロサギ (鳥)'); self.assertIn('na', T['ヘキチョウ']); self.assertFalse([n for n, t in T.items() if 'na' in t and 'wt' in t])

    def test_fish_orders(self):
        """魚は全種に目がある。目の移り変わりが科についている"""
        import json, pathlib
        T = json.loads((pathlib.Path(__file__).parents[1]/'docs/taxa.json').read_text('utf8')); M = {t['id']: t for t in T}
        F = [t for t in T if t['rank'] == '種' and t['cls'][2] in ('Actinopterygii', 'Chondrichthyes', 'Hyperoartia', 'Myxini')]
        self.assertGreater(len(F), 1300); self.assertEqual([t['ja'] for t in F if not t['cls'][3]], [])
        f = {t['sci']: t for t in T if t['rank'] == '科'}
        self.assertEqual(f['Pomacentridae']['oh'], ['スズキ目', '未定', 'ギンポ目']); self.assertEqual(f['Chaetodontidae']['oh'][1:], ['チョウチョウウオ目', 'ニザダイ目'])
        self.assertEqual({t['cls'][3] for t in F} - {t['sci'] for t in T if t['rank'] == '目'}, set())

    def test_fish44(self):
        """目録 ver. 44 の魚は、科・目・和名が目録のとおり"""
        import json, pathlib
        R = pathlib.Path(__file__).parents[1]; T = json.loads((R/'docs/taxa.json').read_text('utf8')); M = {t['id']: t for t in T}
        V = [t for t in T if 'ver. 44' in t.get('checked', '')]; rows = [l.rstrip('\n').split('|') for l in (R/'data/fish44.psv').read_text('utf8').splitlines() if l[0] != '#']
        self.assertEqual(len(V), len(rows)); N = {t['ja']: t for t in V} | {t['ja'].split('（')[0]: t for t in V}
        for o, nj, sci, fj, fam, od, un in rows:
            t = N[nj or o]; f = M[t['parent']]; self.assertEqual((t['cls'][4], t['cls'][3], f['sci'], f.get('cls', [None]*4)[3]), (fam, od, fam, od), o)
            if fj: self.assertEqual(f['ja'].split('（')[0], fj)
            if sci: self.assertEqual(t['sci'], sci)
        self.assertEqual(N['マゴチ']['un'], 'Platycephalus sp. 2'); self.assertEqual(N['サンマ']['pf'], 'サンマ科'); self.assertNotIn('pf', N['マハタ']); self.assertEqual(N['ヒラメ']['cls'][3], 'Carangiformes')
        self.assertNotIn('アカネキンチャクダイ', N)

    def test_shell_priority(self):  # 貝の名前は BISMaL → 法令 → 国勢調査
        for n, s in {'ヒザラガイ': 'Liolophura japonica', 'カガミガイ': 'Dosinia japonica', 'アコヤガイ': 'Pinctada fucata martensii', 'クボガイ': 'Chlorostoma lischkei', 'ツメタガイ': 'Glossaulax didyma'}.items():
            self.assertEqual(J[n]['sci'], s); self.assertIn('BISMaL', J[n]['checked'])
        self.assertNotIn('アラムシロガイ', J); self.assertEqual(J['ドブシジミ']['sci'], 'Musculium japonicum')

    def test_notes_checked(self):
        """確かめていない説明が載っていない"""
        import json, pathlib
        R = pathlib.Path(__file__).parents[1]; T = json.loads((R/'docs/taxa.json').read_text('utf8'))
        nv = {l.strip() for l in (R/'data/unverified.txt').read_text('utf8').splitlines() if l[:1] != '#'}; nw = dict(l.split('|') for l in (R/'data/notes_wiki.psv').read_text('utf8').splitlines() if l[0] != '#')
        for t in T:
            if t['ja'] in nw: self.assertEqual(t['note'], nw[t['ja']])
            elif t['ja'] in nv: self.assertFalse(t.get('note'), t['ja'])
        for f in ('index.html', 'quiz.js', 'taxa.json'): self.assertNotIn('照合', (R/'docs'/f).read_text('utf8'))

    def test_homonym_genus(self):
        """綴りが同じ別の仲間の属と取り違えていない"""
        g = json.loads((R/'docs/study.json').read_text('utf8'))['gen']; f = lambda n: g.get(J[n]['cls'][5] + '@' + J[n]['cls'][4], g.get(J[n]['cls'][5]))
        for n, w in {'モンシロチョウ': 'モンシロチョウ属', 'アセビ': 'アセビ属', 'クサウオ': 'クサウオ属', 'キョウジョシギ': 'キョウジョシギ属', 'セリ': 'セリ属', 'ウツボグサ': 'ウツボグサ属', 'イワヒバリ': 'カヤクグリ属', 'カラフトシシャモ': ''}.items(): self.assertEqual(f(n), w, n)
        self.assertEqual(J['マルテンスマツムシ']['cls'][1:5:3], ['Mollusca', 'Columbellidae'])

    def test_birds_osj(self):
        """鳥は日本鳥学会の掲載鳥類リストのとおり"""
        V = [l.split('|') for l in (R/'data/checklist.psv').read_text('utf8').splitlines() if l.endswith('|OSJ')]; self.assertEqual(sum(len(v[1].split()) == 2 for v in V), 681)
        for ja, sci, fam, _ in V: self.assertEqual((J[ja]['sci'], M[J[ja]['parent']]['ja'].split('（')[0], J[ja]['jp']), (sci, fam, 1)); self.assertIn('日本鳥類目録', J[ja]['checked'])

    def test_licence(self):
        """再配布できない表や改変禁止の写真が入っておらず、出典の表示がある"""
        self.assertFalse((R/'data/mammal.psv').exists()); self.assertFalse(list(R.glob('**/*.xlsx')) + list(R.glob('**/*.pdf')))
        self.assertFalse([l for l in (R/'data/genus.psv').read_text('utf8').splitlines() if l.endswith('|M')])
        self.assertFalse([x['ja'] for x in D if 'inat' in x and (x['inat'][3] not in ('cc0', 'pd', 'cc-by', 'cc-by-sa') or not x['inat'][2])])
        for p in ('docs/index.html', 'THIRD_PARTY.md', 'README.md'): self.assertNotIn('naturalism', (R/p).read_text('utf8'))
        h = (R/'docs/index.html').read_text('utf8'); f = h[h.index('<footer'):h.index('</footer>')]
        for w in ('JMdict', 'edrdg.org/edrdg/licence', 'Wikipedia', 'by-sa/4.0', 'THIRD_PARTY.md'): self.assertIn(w, f)
        for p in ('LICENSE.md', 'LICENSES/CC-BY-SA-4.0.txt', 'LICENSES/MIT.txt', 'THIRD_PARTY.md', 'SPEC.md', 'AGENTS.md'): self.assertTrue((R/p).exists(), p)

    def test_order_nodes(self):
        """種の分類に書かれた目は、必ず樹の節にもある"""
        M = {x['id']: x for x in D}
        for x in D:
            if x['rank'] != '種' or not x['cls'][3]: continue
            up, y = [], M.get(x['parent'])
            while y: up.append(y['sci']); y = M.get(y['parent'])
            self.assertIn(x['cls'][3], up, x['ja'])

    def test_unique(self): self.assertEqual(len(D), len(M)); self.assertEqual(len(D), len(J))
    def test_species_in_family(self):
        for x in D:
            if x['rank'] == '種': self.assertEqual(M[x['parent']]['rank'], '科', x['ja'])
    def test_laws(self):  # 公式の一覧の件数と合うか
        L = json.loads((R/'docs/laws.json').read_text('utf8')); n = {l['name']: sum(any(k[0] == i for k in x.get('law', [])) for x in D) for i, l in enumerate(L)}
        self.assertEqual(n['国内希少野生動植物種'], 458); self.assertEqual(n['狩猟鳥獣'], 46); self.assertGreaterEqual(n['特定外来生物'], 151)
        for a, b in {'オオクチバス': '特定外来生物', 'アメリカザリガニ': '条件付特定外来生物', 'ゲンゴロウ': '国内希少野生動植物種', 'オオサンショウウオ': '特別天然記念物', 'トラ': '国際希少野生動植物種'}.items(): self.assertIn(b, [L[k[0]]['name'] for k in J[a]['law']])
        plants = [x['ja'] for x in D if x['rank'] == '種' and x['cls'][0] == 'Plantae']; self.assertIn('オキナワスミレ', plants); self.assertNotIn('ヒサマツサイカブト', plants)
    def test_world_quiz(self):  # 海外の種は代表種だけをクイズに出す
        self.assertTrue(J['ニシツバメチドリ'].get('rare')); self.assertTrue(J['ヘキチョウ'].get('na') and J['ヘキチョウ'].get('ph')); self.assertFalse(J['ヘキチョウ'].get('rare')); self.assertFalse(J['イシチドリ'].get('rare')); self.assertFalse(J['スズメ'].get('np')); self.assertFalse(J['ヘリグロヒキガエル'].get('rare'))
        L = json.loads((R/'docs/laws.json').read_text('utf8')); self.assertIn('天然記念物', [L[k[0]]['name'] for k in J['シラコバト']['law']]); self.assertIn('天然記念物', [L[k[0]]['name'] for k in J['カタマイマイ']['law']]); self.assertTrue(J['ウミネコ']['law'][0][1].startswith('地域指定'))
    def test_only_family_leaves(self):
        used = {x['parent'] for x in D}
        for x in D:
            if x['rank'] == '科': self.assertIn(x['id'], used, x['ja'])
    def test_known_families(self):
        for s, f in {'オナガ':'カラス科','ルリビタキ':'ヒタキ科','ホオジロ':'ホオジロ科','ウグイス':'ウグイス科','ヤマサナエ':'サナエトンボ科','コオニヤンマ':'サナエトンボ科',
                     'オイカワ':'クセノキプリス科','ヤマカガシ':'ナミヘビ科','ヤマセミ':'カワセミ科','ニホンカモシカ':'ウシ科','カワネズミ':'トガリネズミ科','ラッコ':'イタチ科'}.items(): self.assertEqual(line(s)[1], f)
    def test_homonyms(self):  # 同じ綴りの別分類群と取り違えていないか
        self.assertIn('脊索動物', line('脊椎動物')); self.assertEqual(line('カワゲラ目')[1], '昆虫綱'); self.assertIn('カワゲラ目', line('カワゲラ科'))
    def test_checklist(self):
        self.assertEqual(sum('checked' in x for x in D), 7824)
        self.assertEqual(J['ニホンスッポン']['sci'], 'Pelodiscus japonicus'); self.assertIn('Astur gentilis', J['オオタカ']['alt'])
    def test_fra(self):  # 水産資源の評価対象は全部あり、クイズに出る。同じ名前の木や鳥と取り違えない
        F = [x for x in D if x.get('fr')]; self.assertEqual(len(F), 245)
        for x in F: self.assertFalse(x.get('rare'), x['ja']); self.assertEqual(x['cls'][0], 'Animalia'); self.assertNotEqual(x['cls'][2], 'Aves')
        self.assertIn('小型のカモ', J['シマアジ（鳥）']['note']); self.assertIn('アジ', J['シマアジ（魚）']['note']); self.assertEqual(J['サワラ']['cls'][0], 'Plantae'); self.assertEqual(J['キハダ']['cls'][0], 'Plantae')
    def test_gbif(self):  # GBIFから足した種は、分類に目があり、記事と写真を確かめるまでクイズに出さない
        G = [l.split('|') for l in (R/'data/gbif.psv').read_text('utf8').splitlines() if l[:1] != '#']; self.assertEqual(len(G), 1378); P = {x['id']: x for x in D}
        for ja, sci, _ in G:
            x = J[ja]; self.assertEqual(x['sci'], sci); self.assertTrue(x.get('rare') and x.get('np') and x.get('jp'), ja); self.assertIn(x['cls'][2], ('Insecta', 'Gastropoda', 'Bivalvia', 'Polyplacophora'), ja); self.assertTrue(x['cls'][3] or P[x['parent']].get('od'), ja)
    def test_birds(self): self.assertGreaterEqual(sum(x['rank'] == '種' and x['cls'][2] == 'Aves' and x.get('jp', 0) for x in D), 680); self.assertEqual(J['ベニスズメ（鳥）']['cls'][2], 'Aves'); self.assertEqual(J['シマアジ（鳥）']['cls'][2], 'Aves')
    def test_fish(self):  # 日本産魚類全種目録との照合
        self.assertEqual(J['アオギハゼ']['sci'], 'Trimma caudomaculatum'); self.assertEqual(J['サドルラス'].get('jp', 0), 0); self.assertEqual(line('アカアマダイ')[1], 'アマダイ科'); self.assertEqual(J['アカメガシワ']['cls'][0], 'Plantae')
    def test_classification(self):
        rn = json.loads((R/'docs/ranks.json').read_text('utf8'))
        for x in D:
            if x['rank'] == '種':
                self.assertEqual(len(x['cls']), 6, x['ja']); self.assertEqual(x['cls'][5], x['sci'].split()[0])
                for s in x['cls'][:4]: self.assertTrue(s in rn or s == '', (x['ja'], s))
        self.assertEqual(J['オナガ']['cls'], ['Animalia', 'Chordata', 'Aves', 'Passeriformes', 'Corvidae', 'Cyanopica'])
        self.assertFalse([k for k, v in rn.items() if v[0] == 'スズキ目'])
        self.assertEqual(J['ニホンイシガメ']['cls'][2], 'Reptilia'); self.assertEqual(J['ホオジロ']['cls'][3:5], ['Passeriformes', 'Emberizidae'])
        self.assertEqual(J['ワカメ']['cls'][:3], ['Chromista', 'Ochrophyta', 'Phaeophyceae'])
    def test_stamp(self):
        import stamp; self.assertIn('?v=' + stamp.stamp(), (R/'docs/index.html').read_text('utf8'), 'python tools/stamp.py を実行してください')
    def test_latin(self):  # 直訳の名前が、収録している学名に実在するか
        g, e = json.loads((R/'docs/study.json').read_text('utf8'))['lat']; S = [x['sci'].split() for x in D if x['rank'] == '種']
        self.assertFalse(set(g) - {w[0] for w in S}); self.assertFalse(set(e) - {w for x in S for w in x[1:]})
    def test_db(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)/'x.sqlite'; self.assertEqual(make_db.build(p), len(D)); c = sqlite3.connect(p)
            n = c.execute("SELECT count(*) FROM closure c JOIN taxon a ON a.id=c.ancestor JOIN taxon s ON s.id=c.descendant WHERE a.ja='鳥綱' AND s.rank='種'").fetchone()[0]; c.close()
            self.assertEqual(n, sum('鳥綱' in line(x['ja']) for x in D if x['rank'] == '種'))
