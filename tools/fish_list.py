"""日本産魚類全種目録（本村浩之, 2020）から読み取った /tmp/jaf.json と図鑑の魚を突き合わせ、data/fish.psv を作る（収録する種だけ）
使い方: python tools/fish_list.py 追加する和名のファイル"""
import json, re, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
J = json.load(open('/tmp/jaf.json')); D = json.load(open(R/'docs/taxa.json')); S = {v[0]: k for k, v in J.items()}
short = lambda x: x.split('（')[0]
# 目録より新しい扱い、または法令の学名を優先するもの
KEEP = set('オオクチバス ビワマス コウライギギ カラドジョウ スイゲンゼニタナゴ ギンブナ ハリヨ イトヨ'.split())
FISH = {'Actinopterygii', 'Chondrichthyes', 'Myxini', 'Hyperoartia', 'Petromyzonti', 'Elasmobranchii', 'Holocephali'}
B = {x['sci'] for x in D} | {'Cobitis striata', 'Cobitis minamorii', 'Rhodeus ocellatus'}
seen, out, skip = set(), [], []
def put(ja, old):
    if ja in seen or ja not in J or ja == 'アカウオ': return
    seen.add(ja); sci, fam, lat, multi = J[ja]; use = sci; o, s = old.split(), sci.split()
    if ja in KEEP: use = old
    elif old and (old == sci or old in multi): use = old
    elif s[1] in ('sp', 'subsp'): use = old if old and ja not in ('マゴチ', 'ヤマトカマス', 'シマイソハゼ') else ''
    elif len(s) == 3 and (o[:2] == s[:2] or not old and s[1] == s[2] or s[2] == 'subsp'):
        use = old if o[:2] == s[:2] and ja != 'ビワヒガイ' else ' '.join(s[:2])
        if not old and use in B: use = sci
    if not use: skip.append((ja, old, sci)); return
    out.append((ja, use, fam, sci if sci != use else '', '和名のみ' if s[1] == 'sp' or ja in KEEP and old != sci and not (len(s) == 3 and o[:2] == s[:2]) else ''))
for x in D:
    if x['rank'] == '種' and x['cls'][1] == 'Chordata' and x['cls'][2] in FISH:
        for k in [short(x['ja'])] + re.findall('（(.+?)）', x['ja']):
            if k in J: put(k, x['sci']); break
        else:
            if x['sci'] in S: put(S[x['sci']], x['sci'])
for f in sys.argv[1:]:
    for w in open(f).read().split(): put(w, '')
(R/'data/fish.psv').write_text('# 日本産魚類全種目録（本村浩之, 2020年5月, 鹿児島大学総合研究博物館）と照合した魚。図鑑に載せる種だけ\n# 和名|図鑑で使う学名|目録の科|目録の学名（違うとき）|印\n' + '\n'.join('|'.join(r) for r in sorted(out)) + '\n', 'utf8')
print(len(out), '使わない', skip); print([r for r in out if r[3]][:400])
