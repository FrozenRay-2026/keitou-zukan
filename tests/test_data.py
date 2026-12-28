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
    def test_unique(self): self.assertEqual(len(D), len(M)); self.assertEqual(len(D), len(J))
    def test_species_in_family(self):
        for x in D:
            if x['rank'] == '種': self.assertEqual(M[x['parent']]['rank'], '科', x['ja'])
    def test_only_family_leaves(self):
        used = {x['parent'] for x in D}
        for x in D:
            if x['rank'] == '科': self.assertIn(x['id'], used, x['ja'])
    def test_known_families(self):
        for s, f in {'オナガ':'カラス科','ルリビタキ':'ヒタキ科','ホオジロ':'ホオジロ科','ウグイス':'ウグイス科','ヤマサナエ':'サナエトンボ科','コオニヤンマ':'サナエトンボ科',
                     'オイカワ':'コイ科','ヤマカガシ':'ナミヘビ科','ヤマセミ':'カワセミ科','ニホンカモシカ':'ウシ科','カワネズミ':'トガリネズミ科','ラッコ':'イタチ科'}.items(): self.assertEqual(line(s)[1], f)
    def test_homonyms(self):  # 同じ綴りの別分類群と取り違えていないか
        self.assertIn('脊索動物', line('脊椎動物')); self.assertEqual(line('カワゲラ目')[1], '昆虫綱'); self.assertIn('カワゲラ目', line('カワゲラ科'))
    def test_checklist(self):
        for x in D:
            if x['rank'] == '種' and x['ja'] != 'ニワトリ' and {'鳥綱', '両生綱', 'カメ目', '有鱗目'} & set(line(x['ja'])): self.assertIn('checked', x, x['ja'])
        self.assertEqual(J['ニホンスッポン']['sci'], 'Pelodiscus japonicus'); self.assertIn('Astur gentilis', J['オオタカ']['alt'])
    def test_classification(self):
        rn = json.loads((R/'docs/ranks.json').read_text('utf8'))
        for x in D:
            if x['rank'] == '種':
                self.assertEqual(len(x['cls']), 6, x['ja']); self.assertTrue(x['wiki']); self.assertEqual(x['cls'][5], x['sci'].split()[0])
                for s in x['cls'][:4]: self.assertTrue(s in rn or (s == '' and x['ja'] == 'カワニナ'), (x['ja'], s))
        self.assertEqual(J['オナガ']['cls'], ['Animalia', 'Chordata', 'Aves', 'Passeriformes', 'Corvidae', 'Cyanopica'])
        self.assertFalse([k for k, v in rn.items() if v[0] == 'スズキ目'])
        self.assertEqual(J['ニホンイシガメ']['cls'][2], 'Reptilia'); self.assertEqual(J['ホオジロ']['cls'][3:5], ['Passeriformes', 'Emberizidae'])
        self.assertEqual(J['ワカメ']['cls'][:3], ['Chromista', 'Ochrophyta', 'Phaeophyceae'])
    def test_stamp(self):
        import stamp; self.assertIn('?v=' + stamp.stamp(), (R/'docs/index.html').read_text('utf8'), 'python tools/stamp.py を実行してください')
    def test_db(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)/'x.sqlite'; self.assertEqual(make_db.build(p), len(D)); c = sqlite3.connect(p)
            n = c.execute("SELECT count(*) FROM closure c JOIN taxon a ON a.id=c.ancestor JOIN taxon s ON s.id=c.descendant WHERE a.ja='鳥綱' AND s.rank='種'").fetchone()[0]; c.close()
            self.assertEqual(n, sum('鳥綱' in line(x['ja']) for x in D if x['rank'] == '種'))
