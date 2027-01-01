"""日本産魚類全種目録 エクセル版（本村浩之）と、いまの docs/taxa.json を突き合わせて data/fish44.psv を作る
使い方: python -I tools/fish44.py 目録.xlsx   （学名がいったん変わったあとで作り直すときは、先に fish44.psv を見出しだけにして build.py を動かす）"""
import openpyxl, warnings, re, json, sys
from pathlib import Path
warnings.simplefilter('ignore'); R = Path(__file__).resolve().parent.parent
J, S, RAW = {}, {}, {}
for r in list(openpyxl.load_workbook(sys.argv[1], read_only=True).worksheets[0].iter_rows(values_only=True))[1:]:
    if not r[6]: continue
    one = lambda v: str(v).split('\n')[0].strip()
    s = re.sub(r'\s+', ' ', str(r[6]).replace('\n', ' ')).strip()
    m = re.match(r'([A-Z][a-z\-]+)(?: \([A-Z][a-z]+\))? (sp\.|[a-z\-]{2,})(?: ([a-z\-]{4,}|subsp\b\.?)(?= [A-Z(0-9]|$))?', s)
    if not m: print('読めない', r[5], s); continue
    J[str(r[5]).strip()] = (' '.join(x for x in m.groups() if x), one(r[3]), one(r[4]), str(r[2]).split('\n')[-1].strip()); S.setdefault(J[str(r[5]).strip()][0], (str(r[5]).strip(), *J[str(r[5]).strip()])); RAW[str(r[5]).strip()] = s
SAME = {'ヤマメ（サクラマス）': 'サクラマス・ヤマメ', 'スナヤツメ（北方種）': 'キタスナヤツメ', 'ノコギリエイ': 'オオノコギリエイ'}   # 目録の備考欄で対応を確かめたもの
KEEPJA = {'ベニザケ（ヒメマス）', 'カマキリ（アユカケ）', 'アマゴ（サツキマス）', 'ヤマメ（サクラマス）', 'アリゲーターガー', 'スポッテッドガー', 'ロングノーズガー', 'カワイワシ'}
out, held = [], []
for t in json.load(open(R/'docs/taxa.json')):
    if t['rank'] != '種' or t['cls'][2] not in ('Actinopterygii', 'Chondrichthyes', 'Hyperoartia', 'Myxini'): continue
    ks = [SAME.get(t['ja'], t['ja'])] + [t['ja'].split('（')[0]] + re.findall('（(.+?)）', t['ja']); k = next((k for k in ks if k in J), None); rec = (k, *J[k]) if k else S.get(t['sci'])
    if not rec: continue
    k, sci, fj, fam, od = rec; fj = fj.replace('？', '').replace('和名なし', ''); old = t['sci']; nj = '' if k in ks[1:] or t['ja'] in KEEPJA or k == '和名なし' else k
    w = sci.split(); use = sci
    if w[1].startswith('sp') and len(w[1]) < 4 or len(w) > 2 and w[2].startswith('subsp') or sci == old or len(w) == 3 and w[:2] == old.split()[:2]: use = ''
    un = RAW[k] if w[1] == 'sp.' and ' sp. ' not in t['sci'] and k != 'ギンブナ' or 'subsp' in w[-1] else ''   # 目録で学名が決まっていない種（ギンブナは、C. langsdorfii も併記されている）
    if use and 'law' in t: held.append((t['ja'], old, sci)); use = ''   # 法令の一覧の学名を優先
    out.append('|'.join([t['ja'], nj if nj != t['ja'] else '', use, fj, fam, od, un]))
(R/'data/fish44.psv').write_text('# 日本産魚類全種目録 エクセル版 ver. 44（本村浩之、2026年12月3日、鹿児島大学総合研究博物館）で確かめた魚。図鑑に載せる種だけ\n# いまの和名|新しい和名|新しい学名|目録の科|目録の科の学名|目録の目|目録で学名が未確定のときの表記\n' + '\n'.join(out) + '\n')
print(len(out), '和名', [o.split('|')[:2] for o in out if o.split('|')[1]], '学名', sum(bool(o.split('|')[2]) for o in out), '法令のため据え置き', held)
