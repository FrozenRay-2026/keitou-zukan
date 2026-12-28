"""data/*.psv + NCBI Taxonomy(オフライン版) → docs/taxa.json
使い方: pip install taxoniq && python tools/build.py
親子関係はNCBIの系統から自動で決める。科だけは data/family_overrides.psv で図鑑の扱いを優先できる。"""
import json, sys
from importlib.metadata import version
from pathlib import Path
import taxoniq
R = Path(__file__).resolve().parent.parent
RANK = dict(domain='ドメイン', kingdom='界', phylum='門', subphylum='亜門', superclass='上綱', **{'class': '綱'},
  subclass='亜綱', infraclass='下綱', superorder='上目', order='目', suborder='亜目', infraorder='下目', superfamily='上科', family='科', species='種')
def rows(f): return [l.split('|') for l in (R/'data'/f).read_text('utf8').splitlines() if l.strip() and l[0] != '#']
def find(names):
    if '@' in names:  # 同名の別分類群があるときは「学名@taxid」で指定
        n, i = names.split('@'); return taxoniq.Taxon(int(i)), n
    for n in names.split('/'):
        try: return taxoniq.Taxon(scientific_name=n), n
        except Exception: pass
    return None, None
import zlib
OV = [(a, b, c) for a, b, c in rows('family_overrides.psv')]
MANUAL = {b: c for _, b, c in OV if c}
bad, G, S, lin = [], {}, [], {}
for sci, ja, desc in rows('groups.psv'):
    if sci in MANUAL:  # NCBIに科として無いものは負のIDを付ける
        i = -(zlib.crc32(sci.encode()) & 0x7fffffff); p = find(MANUAL[sci])[0]
        G[i] = dict(id=i, sci=sci, ja=ja, rank='科', note=desc); lin[i] = [i] + [x.tax_id for x in p.lineage]; continue
    t, n = find(sci)
    if not t: bad.append(('group', sci)); continue
    G[t.tax_id] = dict(id=t.tax_id, sci=n, ja=ja, rank=RANK.get(t.rank.name, '系統群'), note=desc); lin[t.tax_id] = [x.tax_id for x in t.lineage]
for ja, sci, note in rows('species.psv'):
    t, n = find(sci)
    if not t: bad.append(('species', ja, sci)); continue
    if t.rank.name != 'species': print('RANK', ja, n, t.rank.name)
    S.append(dict(id=t.tax_id, sci=n, ja=ja, rank='種', note=note, alt=[a for a in sci.split('/') if a != n])); lin[t.tax_id] = [x.tax_id for x in t.lineage]
    names = [x.scientific_name for x in t.lineage]
    fam = [x.scientific_name for x in t.lineage if x.rank.name == 'family']
    o = next((b for a, b, _ in OV if a in names), None)
    if o:
        g = next((k for k, x in G.items() if x['sci'] == o), None)
        if g is None: bad.append(('override', o)); continue
        lin[t.tax_id] = [t.tax_id] + lin[g]; S[-1]['ncbi_family'] = fam[0] if fam else ''
    elif not fam or taxoniq.Taxon(scientific_name=fam[0]).tax_id not in G: bad.append(('nofamily', ja, n, fam))
out = list(G.values()) + S
ids = [x['id'] for x in out]
if len(ids) != len(set(ids)): bad.append(('dup', [i for i in ids if ids.count(i) > 1]))
for x in out: x['parent'] = next((i for i in lin[x['id']][1:] if i in G), None)
SRC = {'H': '日本産爬虫両生類標準和名リスト（2026年7月2日版）', 'B': '日本鳥類目録 改訂第8版（準拠リストで照合）'}
J, P = {x['ja']: x for x in S}, {x['id']: x for x in out}
for ja, sci, fam, src in rows('checklist.psv'):  # 学名は目録を優先し、NCBIの学名は別名に回す
    x = J.get(ja)
    if not x: bad.append(('checklist', ja)); continue
    if P[x['parent']]['ja'] != fam: bad.append(('科の不一致', ja, P[x['parent']]['ja'], fam))
    if sci != x['sci']: x['alt'] = [x['sci']] + [a for a in x['alt'] if a != sci]; x['sci'] = sci
    x['checked'] = SRC[src]
# 界・門・綱・目・科・属（学名）。和名は docs/ranks.json に分ける
RJ = {a: [b, c] for a, b, c in rows('ranks.psv')}
KING = {'Metazoa': 'Animalia', 'Viridiplantae': 'Plantae', 'Rhodophyta': 'Plantae', 'Fungi': 'Fungi', 'Stramenopiles': 'Chromista', 'Bacteria': 'Bacteria'}
PHY = {'Tracheophyta': 'Tracheophyta', 'Marchantiophyta': 'Marchantiophyta', 'Bryophyta': 'Bryophyta', 'Phaeophyceae': 'Ochrophyta'}
CLS = {'Testudines': 'Reptilia', 'Lepidosauria': 'Reptilia', 'Actinopterygii': 'Actinopterygii', 'Tricladida': 'Rhabditophora'}
GJ = {x['sci']: x['ja'].split('（')[0] for x in G.values()}
used = {}
def classify(ids):
    L = [taxoniq.Taxon(i) for i in ids if i > 0]; names = [t.scientific_name for t in L]; r = {t.rank.name: t.scientific_name for t in L}
    pick = lambda m, k: next((m[n] for n in names if n in m), r.get(k, ''))
    return [pick(KING, 'kingdom'), pick(PHY, 'phylum'), pick(CLS, 'class'), r.get('order', '')]
for x in out:
    n = {'種': 4, '科': 4, '目': 3, '綱': 2}.get(x['rank'])
    if not n: continue
    c = classify(lin[x['id']])[:n]
    for s in c:
        if s and s not in used:
            if s in RJ: used[s] = RJ[s]
            elif s in GJ: used[s] = [GJ[s], '']
            else: bad.append(('階級の和名なし', s, x['ja']))
    x['cls'] = c + ([P[x['parent']]['sci'], x['sci'].split()[0]] if x['rank'] == '種' else [])
ART = {a: (b, c) for a, b, c in rows('articles.psv')}
for a in ART:
    if a not in J: bad.append(('articles', a))
for x in S:
    t, g = ART.get(x['ja'], (x['ja'].split('（')[0], ''))
    x['wiki'] = t
    if g: x['wiki_group'] = 1
TR = []
JS = {x['ja'].split('（')[0]: x for x in S} | {x['ja']: x for x in S}
for q, y, n, why, *ref in rows('traits.psv'):
    y, n = y.split(','), n.split(',')
    for a in y + n:
        if a not in JS: bad.append(('traits', q, a))
    if set(y) & set(n) or len(n) < 3: bad.append(('traits 重複か不足', q))
    TR.append(dict(q=q, yes=y, no=n, why=why, **({'ref': ref} if ref else {})))
if bad: print(*bad, sep='\n'); sys.exit('未解決の項目があります')
(R/'docs/taxa.json').write_text('[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False) for x in out) + '\n]\n', 'utf8')
(R/'docs/ranks.json').write_text(json.dumps(used, ensure_ascii=False, indent=0) + '\n', 'utf8')
(R/'docs/traits.json').write_text('[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False) for x in TR) + '\n]\n', 'utf8')
print('ncbi-taxon-db', version('ncbi-taxon-db'), 'groups', len(G), 'species', len(S))
