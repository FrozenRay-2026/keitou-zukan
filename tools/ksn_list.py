"""令和8年度 河川水辺の国勢調査のための生物リスト（国土交通省）から作った /tmp/w/r08.json と、図鑑の国内の動物を突き合わせ、data/ksn.psv を作る
使い方: python tools/ksn_list.py 追加する和名のファイル。先に一度 build.py を実行しておく"""
import collections, difflib, json, re, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
D = json.load(open(R/'docs/taxa.json')); L = [x for x in json.load(open('/tmp/w/r08.json')) if x['ph'] and not x['ph'].endswith('PHYTA')]
short = lambda s: s.split('（')[0]
CL = {'Osteichthyes': 'Actinopterygii', 'Oligochaeta': 'Clitellata', 'Hirudinea': 'Clitellata', 'Cephalaspidomorphi': 'Hyperoartia', 'Eurotatorea': 'Eurotatoria', 'Sipunculidea': 'Sipuncula'}
REN = dict(l.split('|') for l in open(R/'data/rename.psv').read().splitlines() if '|' in l and l[0] != '#')
# リストの学名を使わない種。NCBIや法令の扱いのほうが新しいか、リスト側が「sp.」のもの
KEEP = set('キクガシラコウモリ ノレンコウモリ クロアカコウモリ ヒメヤチネズミ カタユウレイボヤ アオオビハエトリ ムネアカハラビロカマキリ カラドジョウ ギンブナ マゴチ スイゲンゼニタナゴ ビワマス ハリヨ イトヨ オオクチバス コウライギギ ジョロウグモ ネッタイイエカ'.split())
SAME = set('ヒメトビウンカ シマミミズ イガイ チスイビル'.split())  # 綴りだけの違い
J, S = collections.defaultdict(list), collections.defaultdict(list)
for x in L:
    x['c'] = CL.get(x['cl'], x['cl'])
    for n in re.split('[（(・]', x['ja'].replace('）', '').replace(')', '')): J[n].append(x)
    S[' '.join(x['sci'].split()[:2])].append(x)
bi = lambda s: ' '.join(s.split()[:2]); out, log = [], collections.Counter()
for x in D:
    if x['rank'] != '種' or not x.get('jp') or x['cls'][0] != 'Animalia' or ('checked' in x and '国勢調査' not in x['checked']): continue
    names = [short(x['ja'])] + re.findall('（(.+?)）', x['ja'])
    ok = lambda y: y['c'] == x['cls'][2] or y['c'] not in ('Insecta', 'Bivalvia', 'Gastropoda', 'Mammalia', 'Aves', 'Arachnida', 'Actinopterygii', 'Malacostraca')
    y = next((y for n in names for y in J.get(n, []) if ok(y)), None) or next((y for y in S.get(bi(x['sci']), []) if ok(y)), None)
    if not y: log['リストにない'] += 1; continue
    a, b = x['sci'], y['sci']; use, mark = a, ''
    if bi(a) != bi(b):
        g1, e1, g2, e2 = *a.split()[:2], *b.split()[:2]; near = difflib.SequenceMatcher(None, e1, e2).ratio() > .75
        if short(x['ja']) in KEEP: mark = '和名のみ'
        elif short(x['ja']) in SAME or near and difflib.SequenceMatcher(None, g1, g2).ratio() > .85: log['綴りの違い'] += 1
        else: use = b if len(b.split()) > 2 and x.get('ssp') else bi(b); log['学名を直した'] += 1
    else: log['一致'] += 1
    out.append((x['ja'], use, y['fam'] or '', b if b != use else '', mark))
seen = {r[0] for r in out}; have = {short(x['ja']) for x in D}
new = []
for f in sys.argv[1:]:
    for l in open(f):
        n = l.split('|')[0].strip(); y = next((y for y in J.get(n, []) if y['ja'] == n), None)
        if y and n not in have and l.split('|')[1].strip(): new.append((n, bi(y['sci']), l.split('|')[1].strip())); out.append((n, bi(y['sci']), y['fam'] or '', '', ''))
(R/'data/ksn.psv').write_text('# 令和8年度 河川水辺の国勢調査のための生物リスト（国土交通省）と照合した種。図鑑に載せる種だけ\n# 和名|図鑑で使う学名|リストの科|リストの学名（違うとき）|印\n' + '\n'.join('|'.join(r) for r in out) + '\n', 'utf8')
json.dump(new, open('/tmp/w/ksnnew.json', 'w'), ensure_ascii=False); print(len(out), dict(log), '追加', len(new))
