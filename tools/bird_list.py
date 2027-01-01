"""日本鳥学会「日本鳥類目録 改訂第8版 掲載鳥類リスト」（xlsx）と図鑑の鳥を突き合わせ、data/checklist.psv の鳥の行（OSJ）を作り直す
使い方: python3 -I tools/bird_list.py jpbirdlist8ed_ver1.xlsx   リストにあって図鑑にない種があれば知らせるので、data/extra.psv に足してから作り直す"""
import json, pathlib, re, sys, warnings
import openpyxl
warnings.simplefilter('ignore')
R = pathlib.Path(__file__).resolve().parent.parent; sh = lambda s: re.sub('（.*', '', s)
T = json.loads((R/'docs/taxa.json').read_text('utf8')); M = {t['id']: t for t in T}; B = {}
for t in T:
    if t['rank'] == '種' and t['cls'][2] == 'Aves':
        for n in [sh(t['ja'])] + re.findall('（(.+?)）', t['ja']): B.setdefault(n, t)
L, sub, fam = [], [], ''
for r in openpyxl.load_workbook(sys.argv[1])['リスト'].iter_rows(min_row=2, values_only=True):
    kind, sci, ja = (str(r[i] or '').strip() for i in (2, 5, 7))
    if kind == '科': fam = ja
    elif kind in ('種', '亜種'): (L if kind == '種' else sub).append((ja, sci, fam))
out, lack = {}, []
for ja, sci, f in L:  # 同じ種が自然分布と外来種の両方に出ることがあるので、図鑑の種ごとに1行にする
    t = B.get(ja) or B.get(sh(ja))
    if t: out[t['ja']] = f"{t['ja']}|{sci}|{f}|OSJ"
    else: lack.append((ja, sci, f))
for ja, sci, f in sub:  # 亜種は、法令などで図鑑に国内の種として載せているものだけ
    t = B.get(ja)
    if t and t.get('jp') and t['ja'] not in out: out[t['ja']] = f"{t['ja']}|{sci}|{f}|OSJ"
P = R/'data/checklist.psv'; old = P.read_text('utf8').splitlines(); keep = [l for l in old if not l.endswith('|OSJ')]
P.write_text('\n'.join(keep + list(out.values())) + '\n', 'utf8')
print('リストの種', len(L), '書いた行', len(out), '図鑑にない種', lack, '変わった行', sorted(set(out.values()) - set(old)))
