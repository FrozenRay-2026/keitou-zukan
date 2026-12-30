"""属の和名を公的なリストから集めて data/genus.psv を作る。使い方: python3 -I tools/genus_list.py 哺乳類リスト.xlsx 国交省リスト.xlsx"""
import collections, json, pathlib, re, sys, warnings
import openpyxl
warnings.simplefilter('ignore')
R = pathlib.Path(__file__).resolve().parent.parent
D = json.loads((R/'docs/taxa.json').read_text('utf8')); use = {t['cls'][5]: t['cls'][0] for t in D if t['rank'] == '種'}
ok = lambda s: re.fullmatch(r'[ァ-ヴー・ぁ-ん一-龥々]+属', s)
out = {}
for r in openpyxl.load_workbook(sys.argv[1], read_only=True).worksheets[0].iter_rows(min_row=3, values_only=True):
    g, j = str(r[12] or '').strip(), str(r[13] or '').strip()
    if g in use and ok(j): out.setdefault(g, (j, 'M'))
s = openpyxl.load_workbook(sys.argv[2], read_only=True).worksheets[0]; it = s.iter_rows(values_only=True); h = [str(c) for c in next(it)]
G, J = h.index('属'), h.index('属和名'); c = collections.defaultdict(collections.Counter)
for r in it:
    g, j = str(r[G] or '').strip().capitalize(), str(r[J] or '').strip()
    if g in use and ok(j): c[g][j] += 1
for g, x in c.items(): out.setdefault(g, (x.most_common(1)[0][0], 'K'))
if len(sys.argv) > 3: print('列', h)
(R/'data/genus.psv').write_text('# 属の和名。属の学名|和名|出典（M=日本哺乳類学会 世界哺乳類標準和名リスト2021年度版、K=国土交通省 河川水辺の国勢調査のための生物リスト 令和8年度版）\n' + ''.join(f'{g}|{j}|{s}\n' for g, (j, s) in sorted(out.items())), 'utf8')
print('属', len(use), '和名あり', len(out), collections.Counter(s for _, s in out.values()))
