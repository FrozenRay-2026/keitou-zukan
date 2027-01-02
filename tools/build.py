"""data/ の元データ + NCBI Taxonomy(オフライン版) → docs/taxa.json, ranks.json, traits.json, laws.json
使い方: pip install taxoniq && python tools/build.py
種の優先順: species.psv（手書き）→ laws.psv（法令種）→ extra.psv・world.psv → jmdict.psv（辞書）。先に入ったものを残す。
親子関係はNCBIの系統から自動で決める。科だけは data/family_overrides.psv で図鑑の扱いを優先できる。
NCBIに学名がない種は、属（なければ genus_family.psv の科）の位置に置き、manual の印を付ける。"""
import collections, json, re, sys, zlib
from functools import lru_cache
from importlib.metadata import version
from pathlib import Path
import taxoniq
R = Path(__file__).resolve().parent.parent
RANK = dict(domain='ドメイン', kingdom='界', phylum='門', subphylum='亜門', superclass='上綱', **{'class': '綱'},
  subclass='亜綱', infraclass='下綱', superorder='上目', order='目', suborder='亜目', infraorder='下目', superfamily='上科', family='科', species='種')
def rows(f): return [[c.strip() for c in l.split('|')] for l in (R/'data'/f).read_text('utf8').splitlines() if l.strip() and l[0] != '#']
@lru_cache(None)
def one(n):
    try: return taxoniq.Taxon(scientific_name=n)
    except Exception: return None
@lru_cache(None)
def path(i): return [(x.tax_id, x.scientific_name, x.rank.name) for x in taxoniq.Taxon(i).lineage]
def find(names):
    if '@' in names:  # 同名の別分類群があるときは「学名@taxid」で指定
        n, i = names.split('@'); return taxoniq.Taxon(int(i)), n
    for n in names.split('/'):
        if one(n): return one(n), n
    return None, None
fake = lambda s: -(zlib.crc32(s.encode()) & 0x7fffffff)
short = lambda j: re.sub('（.*', '', j)
OV = [(a, b, c) for a, b, c in rows('family_overrides.psv')]
MANUAL = {b: c for _, b, c in OV if c}
GF = {a: b for a, b in rows('genus_family.psv')}
bad, G, S, lin = [], {}, [], {}
for sci, ja, desc in rows('groups.psv'):
    if sci in MANUAL:  # NCBIに科として無いものは負のIDを付ける
        i = fake(sci); G[i] = dict(id=i, sci=sci, ja=ja, rank='科', note=desc); lin[i] = [i] + [x[0] for x in path(find(MANUAL[sci])[0].tax_id)]; continue
    t, n = find(sci)
    if not t: bad.append(('group', sci)); continue
    G[t.tax_id] = dict(id=t.tax_id, sci=n.split(' (in:')[0], ja=ja, rank=RANK.get(t.rank.name, '系統群'), note=desc); lin[t.tax_id] = [x[0] for x in path(t.tax_id)]
for l in (R/'data/family_names.txt').read_text('utf8').splitlines():
    if not l.strip() or l[0] == '#': continue
    for w in l.split():
        a, b = w.split('='); t = find(a)[0]; a = a.split('@')[0]
        b = re.sub(r'(（.*)?$', lambda m: '科' + (m[1] or ''), b, count=1)
        if t and t.tax_id not in G: G[t.tax_id] = dict(id=t.tax_id, sci=a, ja=b, rank='科', note=''); lin[t.tax_id] = [x[0] for x in path(t.tax_id)]
GS = {x['sci']: k for k, x in G.items()}
FN = {}
for ja, note in rows('family_notes.psv'): FN[ja] = note
# 国内・世界の区分
REG = {}; key = None
for l in (R/'data/regions.txt').read_text('utf8').splitlines():
    if l.startswith('['): key = l[1:3]; REG.setdefault(key, set())
    elif l.strip() and l[0] != '#': REG[key] |= set(l.split())
RENAME = dict(x.split('=') for x in REG.get('名前', ())); DROP = REG['使わ']
LOAN = re.compile('フィッシュ|フィシュ|ダムゼル|クロミス$|エンジェル|エンゼル|サージャント|サージョン|バタフライ|パファー|トビー|ゴビー|コリス$|テトラ|シクリッド|パロット|ガー$|ブレニー|ーバス$|シャーク|スナッパー|グルーパー|スパインフット|グレゴリー|ヨーロピアン|ヨーロッパ|アメリカ|アフリカ|オーストラリア|ニュージーランド|タイセイヨウ')
IDS, JA = {}, {x['ja']: k for k, x in G.items()}
# 魚は日本産魚類全種目録（2020年5月）の和名と学名を優先する
FISH, FT = {}, {'Actinopteri', 'Actinopterygii', 'Chondrichthyes', 'Myxini', 'Hyperoartia'}
for ja, use, fam, cat, mark in rows('fish.psv'): FISH[ja] = (use, fam, cat, mark)
FSCI = {v[0]: k for k, v in FISH.items()}
def isfish(sci):
    t, _ = find(sci); t = t or one(sci.split('/')[0].split()[0])
    return bool(t) and bool(FT & {x[1] for x in path(t.tax_id)})
REN2 = dict(rows('rename.psv')); KSN = {r[0]: r[1:] + ['K'] for r in rows('ksn.psv')} | {r[0]: r[1:] for r in rows('more.psv')} | {r[0]: [r[1], r[2], '', '', 'K'] for r in rows('gbif.psv')}  # 国土交通省の生物リストと、それを補う目録
def add(ja, sci, src, **kw):
    """種か亜種を1つ登録する。すでに同じ和名か学名があれば、それを返す"""
    ja = REN2.get(ja, ja)
    if ja in KSN and not isfish(sci):
        use, old = KSN[ja][0], sci.split('/')[0].split('@')[0]
        if use != old: sci = '/'.join(dict.fromkeys([use, *sci.split('/')])) if old.split()[-1][:4] == use.split()[-1][:4] or old.split()[:2] == use.split()[:2] else use
    if short(ja) in FISH and isfish(sci):
        use = FISH[short(ja)][0]; old = sci.split('/')[0].split('@')[0]
        if old.split()[-1][:5] == use.split()[-1][:5] or FISH[short(ja)][3]: sci = '/'.join(dict.fromkeys([use, *sci.split('/')]))
        else: sci = use
    if ja in JA: return next((x for x in S if x['ja'] == ja), None)
    if short(ja) in SH and src != 'hand' and not re.search('（(植物|貝|昆虫|藻|鳥|魚)）', ja): return SH[short(ja)]
    t, n = find(sci); man = 0
    if not t: n = sci.split('/')[0]
    tri = len(re.sub(r' (subsp|var|ssp)\.', '', n).split()) > 2
    if t and t.rank.name not in ('species', 'subspecies', 'varietas', 'variety', 'strain', 'species_group', 'forma', 'no_rank'): print('RANK', ja, n, t.rank.name)
    if t and t.tax_id in IDS:
        if not tri: return IDS[t.tax_id]
        t = None
    if t: i, L = t.tax_id, path(t.tax_id)
    else:
        i, w = fake(n), n.split(); b = one(' '.join(w[:2])) or one(w[0])
        if b and b.scientific_name.split()[0] != w[0] and b.rank.name == 'genus': b = one(w[0])
        if w[0] in GF: b = one(GF[w[0]])
        if not b: bad.append(('属も見つからない', src, ja, n)); return
        L = [(i, n, 'species')] + path(b.tax_id); man = 1
    L = [x for x in L if x[0] == i or x[2] not in ('species', 'subspecies')]
    if not any(x[2] == 'family' for x in L) and n.split()[0] in GF: L = [L[0]] + path(one(GF[n.split()[0]]).tax_id)
    fam = [x for x in L if x[2] == 'family']; names = {x[1] for x in L} | {n.split()[0]}; ids = [x[0] for x in L]
    o = next((b for a, b, _ in OV if set(a.split('+')) <= names), None)
    x = dict(id=i, sci=n, ja=ja, rank='種', note='', alt=[a for a in sci.split('/') if a != n], **kw)
    if tri: x['ssp'] = 1
    if man: x['manual'] = 1
    if o: ids = [i] + lin[GS[o]]; x['ncbi_family'] = fam[0][1] if fam else ''
    elif not fam:
        need['?' + n].append(ja); return
    elif fam[0][0] not in G:  # 和名を確かめられない科は学名のまま載せる
        k, f = fam[0][:2]; G[k] = dict(id=k, sci=f, ja=f + '（和名未確認）', rank='科', note='', nameless=1); lin[k] = [y[0] for y in path(k)]; GS[f] = k
    lin[i] = ids; x['_n'] = names; x['src'] = src; IDS[i] = x; JA[ja] = i; SH.setdefault(short(ja), x); S.append(x)
    if ja in REN2.values() and '（' in ja: SH.setdefault(re.search('（(.+?)）', ja)[1], x)
    return x
need = collections.defaultdict(list); SH = {}
for ja, sci, note in rows('species.psv'):
    x = add(ja, sci, 'hand')
    if x: x['note'] = note; x['jp'] = int(short(ja) not in REG['世界'])
# 法令
LAWS, wide = [], []
JP = {'国内希少野生動植物種', '狩猟鳥獣', '特別天然記念物', '天然記念物'}
SCI = {}
for r in rows('laws.psv'):
    if r[0][0] not in '@=' and len(r) > 1 and r[1]: SCI.setdefault(r[0], r[1])
for f in ('extra.psv', 'world.psv', 'jmdict.psv'):
    for r in rows(f): SCI.setdefault(r[0], r[1])
for r in rows('laws.psv'):
    if r[0][0] == '@': LAWS.append(dict(name=r[0][1:], law=r[1], ref=r[2], url=r[3])); k = len(LAWS) - 1; continue
    if r[0][0] == '=': wide.append((k, r[0][1:], r[1])); continue
    x = SH.get(short(r[0])) or add(r[0], (r[1] if len(r) > 1 and r[1] else SCI.get(r[0], r[0])), 'law')
    if not x: 
        if r[0] not in sum(need.values(), []): bad.append(('law', r)); 
        continue
    x.setdefault('law', {})[k] = r[2] if len(r) > 2 else ''
    if LAWS[k]['name'] in JP or short(x['ja']) in REG['国内']: x['jp'] = 1
    x.setdefault('jp', 0)
    if LAWS[k]['ref'].startswith('環境省 国内') or LAWS[k]['ref'].startswith('環境省 特定') or '別表第二' in LAWS[k]['ref']:
        if len(r) > 1 and r[1] and r[1].split('/')[0].split()[1:] == x['sci'].split()[1:]: x.setdefault('_lawok', k)
    if len(r) > 1 and r[1] and r[1].split('/')[0] != x['sci']: x.setdefault('lawsci', {})[k] = r[1].split('/')[0]
for f in ('extra.psv', 'world.psv'):
    for ja, sci in rows(f):
        x = add(ja, sci, f[:-4])
        if x: x.setdefault('jp', int((f == 'extra.psv' and short(ja) not in REG['世界']) or short(ja) in REG['国内']))
per = collections.Counter()
for ja, sci, en, alt in sorted(rows('jmdict.psv'), key=lambda r: bool(LOAN.search(r[0]))):
    if ja in DROP: continue
    if ja not in FISH and sci in FSCI: ja = FSCI[sci]  # 同じ種の別名は目録の標準和名にそろえる
    x0 = one(sci) and IDS.get(one(sci).tax_id)
    if x0: x0.setdefault('en', en); continue
    names = {x[1] for x in path(one(sci).tax_id)}
    tet = names & {'Mammalia', 'Aves', 'Lepidosauria', 'Testudines', 'Crocodylia', 'Amphibia'}
    jp = int(ja in REG['国内'] if tet else not (ja in REG['世界'] or LOAN.search(ja)))
    fam = next((x[1] for x in path(one(sci).tax_id) if x[2] == 'family'), '')
    if not jp:  # 世界の種は、1つの科に偏らないように上限を付ける
        if ja not in FISH and per[fam] >= (6 if 'Viridiplantae' in names else 9): continue
    x = add(RENAME.get(ja, ja), sci, 'jmdict')
    if x and x['src'] == 'jmdict': x.setdefault('jp', jp); x['en'] = en; per[fam] += not jp
    elif x is None and not jp: per[fam] += 1
for ja, sci, _ in rows('gbif.psv'):  # GBIFの日本の記録と国土交通省のリストで名前が同じ昆虫と貝
    x = add(ja, sci, 'gbif')
    if x and x['src'] == 'gbif': x['jp'] = 1
    else: print('gbif.psv の種が収録済み', ja, x and x['ja'])
for x in S:  # 目録にある魚は国内、ない魚は世界
    k = next((a for a in [short(x['ja'])] + re.findall('（(.+?)）', x['ja']) if a in FISH), None)
    if FT & x['_n']:
        x['jp'] = int(bool(k) or short(x['ja']) in REG['国内']); x['_f'] = k
KOKU = 0
for ja, note in rows('notes.psv'):
    ja = REN2.get(ja, ja)
    x = next((y for y in S if y['ja'] == ja), None) or SH.get(short(ja))
    if x and not x.get('note'): x['note'] = note
    elif not x: bad.append(('説明の相手がない', ja))
for k, ja, sci in wide:  # 属・科の全種指定
    for x in S:
        if sci in x['_n'] | {x['sci'].split()[0]} and KOKU not in x.get('law', {}) and x['ja'] != 'アメリカザリガニ' and short(x['ja']) not in ('ニホンザリガニ', 'アカオビゴケグモ'):
            x.setdefault('law', {}).setdefault(k, ja.split('（')[0] + 'の全種が指定')
if need:
    print('科の和名が必要', len(need)); json.dump(need, open('/tmp/need.json', 'w'), ensure_ascii=False)
    if '--need' in sys.argv: print(' '.join(f"{k}:{v[0]}" for k, v in sorted(need.items())))
SRC = {'OSJ': '日本鳥類目録 改訂第8版 掲載鳥類リスト（日本鳥学会、2024年10月8日 ver.1）', 'H': '日本産爬虫両生類標準和名リスト（2026年7月2日版）', 'F': '日本産魚類全種目録（本村浩之、2020年5月版）', 'K': '河川水辺の国勢調査のための生物リスト（国土交通省、令和8年度版）', 'S': '日本産クモ類目録（谷川明男、ver. 2026 R4）', 'E': '愛媛県の野生動物目録（貝類）', 'Y': '京都府自然環境目録2015（陸産貝類）', 'C': '山陰沖日本海における頭足類相（和田・増田、2013年）', 'T': '館山の海産動物相リスト（2022年版、お茶の水女子大学）', 'G': '国立科学博物館の新種発表資料',
  'A': '相模湾・東京湾沿岸で記録されたハクジラ亜目マイルカ科について（花上ほか、2021年）',
  'W': '相模湾・東京湾沿岸で記録されたハクジラ亜目（神奈川自然誌資料43、2022年）',
  'U': '三浦半島潮間帯産棘皮動物（池田・倉持、2005年）',
  'O': '隠岐臨海実験所周辺の動物リスト（島根大学、2011年改訂）',
  'R': '日本海南西部鳥取県沿岸およびその周辺に生息するカニ類（武田ほか、2011年）',
  'D': '北海道産の十脚甲殻類の分布リスト（駒井ほか、1992年）',
  'M': '植物防疫法施行規則に基づく有害動物の告示（農林水産省）',
  'P': '寄生虫の学名・和名・英名の論文（牧ほか、松山大学、2018年）',
  'N': '身の回りの「むし」たち（名古屋市衛生研究所）',
  'V': '東シナ海大陸斜面域で採集されたエビ類（山本・長澤、2011年）',
  'L': '岡山県野生生物目録2019（ver.2.1、甲殻類）',
  'IK': '皇居の寄生虫調査で採集された貝類（髙野ほか、国立科学博物館）',
  'RL': '環境省レッドリスト2018 貝類の和名・学名対照表',
  'CA': '国産の生鮮魚介類の名称例（消費者庁の検討会資料、2025年）',
  'MH': 'トコジラミとその効果的な防除法（日本環境衛生センター、厚生労働省の研修資料）',
  'LG': '光を利用した害虫防除のための手引き（農林水産省の委託研究）',
  'KI': '京都府自然環境目録2015（昆虫類）',
  'EV': '外来生物種リスト 昆虫類（環境省の会議資料）',
  'MF': 'ツマジロクサヨトウに関する情報（農林水産省）',
  'EN': '我が国における天敵の生物農薬的利用（環境省）',
  'VJ': 'わが国における犬および猫寄生ノミの種別分布（日本獣医師会雑誌、1995年）',
  'TM': '東京都で捕集されたネッタイイエカとその交雑種（田中ほか、衛生動物、2021年）',
  'PQ': 'アブラムシの寄主レース分化と無性生殖集団の起源（秋元・神戸、植物防疫、2012年）',
  'KH': 'ウマノオバチの生活史（加賀ほか、神奈川県立博物館研究報告、2018年）',
  'RG': 'ルリゴキブリ属の新種の発表資料（鹿児島大学ほか、2021年）',
  'MY': '松山市の脈翅類の目録（レッドデータブックまつやまの資料）',
  'SG': '沖縄島の Neotermes sugioi の研究（杉尾幸司、京都大学、2021年）',
  'PB': 'ブドウネアブラムシの付着したブドウ苗木の消毒試験（横浜植物防疫所、1985年）',
  'SH': '日本のシロアリ（属による分類）',
  'SJ': '白蟻辞典',
  'JA': 'BISMaL（海洋研究開発機構の海洋生物データベース）',
  'CH': '美ら海生き物図鑑（沖縄美ら海水族館）',
  'SA': '日本のサンゴ礁（環境省の資料）',
  'UT': '頭足類標本データベース（東京大学総合研究博物館）',
  'HI': '兵庫県立人と自然の博物館の貝類標本目録',
  'NI': '侵入生物データベース（国立環境研究所）',
  'FU': '福岡県レッドデータブック',
  'TU': '筑波大学のカタツムリ図鑑（佐伯ほか、2020年）',
  'GI': 'GBIFの日本の記録（CC0とCC BY、2027年1月1日に抽出）',
  'HR': '北海道立総合研究機構の資料',
  'HK': '噴火湾およびその沖合におけるクロザコエビの産卵と成長（武藤ほか、水産海洋研究、1992年）',
  'KH2': '国立科学博物館の動物プランクトンのデータベース',
  'KG': '国際漁業資源の現況（水産庁、水産研究・教育機構）',
  'GB': '博物館の標本データ（GBIF日本ノード）',
  'EH': '愛媛県のクモガタ類の種名一覧（愛媛県の公開資料）',
  'CB': '千葉県の多足類の記録（萩野、千葉県立中央博物館自然誌研究報告、2016年）'}
# レッドリストと分布
RL, FW = [], set('Cyprinidae Cobitidae Nemacheilidae Bagridae Siluridae Amblycipitidae Salmonidae Osmeridae Plecoglossidae Adrianichthyidae Gasterosteidae Odontobutidae Petromyzontidae Botiidae'.split()); lost = []
for r in rows('redlist.psv'):
    if r[0][0] == '@': RL.append(dict(name=r[0][1:], url=r[1])); continue
    for w in r[1].split(','):
        n, _, to = w.partition('>'); x = SH.get(short(to or n))
        if not x: lost.append(w); continue
        if to: x.setdefault('rlp', []).append([r[0], n])
        else: x['rl'] = r[0]
        x['rs'] = len(RL) - 1
print('レッドリストにあり、図鑑にない種', len(lost), ' '.join(lost))
ST = {}
for a, names in rows('status.psv'):
    ST[a] = len(ST)
    for n in names.split(','):
        x = SH.get(n)
        if x: x.setdefault('st', []).append(ST[a])
        else: bad.append(('status', a, n))
SIM, seen = [], set()
for t, how, *v in rows('similar.psv'):
    m = []
    for w in v:
        n, _, d = w.partition('='); x = JA.get(n) and next((y for y in S if y['ja'] == n), None) or SH.get(n)
        if not x: bad.append(('similar', t, n)); continue
        m.append([x['id'], d])
    SIM.append(dict(t=t, how=how, m=m))
COM = [dict(g=r[0], q=r[1], a=r[2], n=r[3:6], e=r[6], **({'ref': r[7:9]} if len(r) > 8 else {})) for r in rows('common.psv')]
for c in COM:
    if len({c['a'], *c['n']}) != 4: bad.append(('common', c['q']))
# 種の系統にある門・綱・目のうち、樹に入っていないものを足す（綱や門の下に科が直接並ばないようにする）
RJ = {w.split('=')[0]: [w.split('=')[1].rstrip('*'), '以前はスズキ目とされ、図鑑により扱いが違う' if w[-1] == '*' else ''] for l in (R/'data/rank_names.txt').read_text('utf8').splitlines() if l[0] != '#' for w in l.split()}
RJ |= {a: [b, c] for a, b, c in rows('ranks.psv')}
JR, SKIP = {'phylum': '門', 'class': '綱', 'order': '目'}, {'Actinopteri', 'Cladistia', 'Lepidosauria'}
for x in S:
    for i in lin[x['id']]:
        if i < 0 or i in G: continue
        t = taxoniq.Taxon(i); r, n = JR.get(t.rank.name), t.scientific_name
        if not r or n in SKIP or n in GS: continue
        G[i] = dict(id=i, sci=n, ja=RJ[n][0] if n in RJ else n + '（和名未確認）', rank=r, note='', **({} if n in RJ else {'nameless': 1})); lin[i] = [y[0] for y in path(i)]; GS[n] = i
# NCBIに目がない科に、公的なリストの目を当てる。種の分類(cls)は変えず、表示と樹にだけ使う
OD, GONE, OLD = {}, set(), dict(rows('fish_old_orders.psv'))
for f, n, j, c in rows('orders.psv'):
    if f not in GS: bad.append(('orders', f)); continue
    fi = GS[f]
    if c in 'RF':  # NCBIの目を別の資料の目で置き換える（種の分類も変える）
        if c == 'F': G[fi]['oh'] = next((G[i]['ja'] for i in lin[fi] if i in G and G[i]['rank'] == '目'), '未定')
        for x in S + [G[fi]]:
            if fi in lin[x['id']]: x['ord'] = n
        RP = {i for i in lin[fi] if i in G and G[i]['rank'] == '目'}; GONE |= RP
        for x in list(G.values()) + S:
            if fi in lin.get(x['id'], []): lin[x['id']] = [i for i in lin[x['id']] if i not in RP]
    else: G[fi]['od'] = [j, n, c]
    if j[0] == '旧': continue
    if n not in GS and n not in OD:
        OD[n] = -900001 - len(OD); G[OD[n]] = dict(id=OD[n], sci=n, ja=j, rank='目', note='')
    o = OD.get(n) or GS[n]
    for x in list(G.values()) + S:
        L = lin.get(x['id'], [])
        if fi in L and o not in L: k = L.index(fi) + 1; lin[x['id']] = L[:k] + [o] + L[k:]
    lin.setdefault(o, [o] + lin[fi][lin[fi].index(o) + 1:])
for i in GONE:  # 科がなくなった目の節を消す
    if not any(i in lin[x['id']] for x in S): GS.pop(G[i]['sci'], None); del G[i]
for f, n in rows('order_notes.psv'):
    if f in GS: G[GS[f]]['on'] = n
    else: bad.append(('order_notes', f))
# 魚の目の移り変わり: 図鑑で使われてきた目 → NCBIの目 → いまの目
for x in G.values():
    if x['rank'] != '科' or not any(n in GS and GS[n] in lin[x['id']] for n in ('Vertebrata',)): continue
    o = next((G[i]['ja'] for i in lin[x['id']][1:] if i in G and G[i]['rank'] == '目'), '')
    h = [OLD.get(x['sci'], ''), x.pop('oh', o), o]
    if h[0] or h[1] != h[2]: x['oh'] = [y.split('（')[0] for y in h]
    if 'oh' in x and len(set(filter(None, x['oh']))) < 2: del x['oh']
out = list(G.values()) + S
for x in out: x['parent'] = next((i for i in lin[x['id']][1:] if i in G), None)
for x in G.values():
    if not x['note'] and x['ja'] in FN: x['note'] = FN.pop(x['ja'])
    else: FN.pop(x['ja'], None)
if FN: bad += [('科の説明の相手がない', k) for k in FN]
kids = collections.Counter(x['parent'] for x in out)
for x in list(G.values()):  # 種のない科は載せない
    if x['rank'] == '科' and not kids[x['id']]: out.remove(x); del G[x['id']]
P = {x['id']: x for x in out}; J = {x['ja']: x for x in S}
for ja, sci, fam, src in rows('checklist.psv'):  # 学名は目録を優先し、NCBIの学名は別名に回す
    x = J.get(ja)
    if not x: bad.append(('checklist', ja)); continue
    if P[x['parent']]['ja'] != fam: bad.append(('科の不一致', ja, P[x['parent']]['ja'], fam))
    if sci != x['sci']: x['alt'] = [x['sci']] + [a for a in x['alt'] if a != sci]; x['sci'] = sci
    x['checked'] = SRC[src]
    if src == 'OSJ' and len(sci.split()) == 2: x.pop('ssp', None)  # 法令の亜種名で入った鳥を、目録の種名にする
diff = collections.defaultdict(list)
for x in S:
    if not x.get('_f'): continue
    use, fam, cat, mark = FISH[x['_f']]
    if use != x['sci']: x['alt'] = [x['sci']] * (x['sci'].split()[-1][:5] == use.split()[-1][:5]) + [a for a in x['alt'] if a != use]; x['sci'] = use
    if short(P[x['parent']]['ja']) != fam: diff[P[x['parent']]['ja'], fam].append(x['ja'])
    if not mark: x['checked'] = SRC['F']
for x in S:
    if x['ja'] in KSN and 'checked' not in x and not FT & x['_n']:
        use, fam, cat, mark, key = KSN[x['ja']]
        if use != x['sci']: x['alt'] = [x['sci']] * (x['sci'].split()[-1][:4] == use.split()[-1][:4]) + [a for a in x['alt'] if a != use]; x['sci'] = use
        if fam and short(P[x['parent']]['ja']) != fam: diff[P[x['parent']]['ja'], fam].append(x['ja'])
        if key != 'K' and cat: x['alt'] = list(dict.fromkeys(x['alt'] + cat.split('/')))
        if not mark: x['checked'] = SRC[key]
for x in S:  # 目録にない種でも、法令の公式一覧にある学名と一致すれば照合済みとする
    k = x.get('_lawok')
    if k is not None and 'checked' not in x: x['checked'] = LAWS[k]['ref'] + '（学名だけ確認）'
print('科の違い', dict(diff))
# 界・門・綱・目・科・属（学名）。和名は docs/ranks.json に分ける
KING = {'Metazoa': 'Animalia', 'Viridiplantae': 'Plantae', 'Rhodophyta': 'Plantae', 'Fungi': 'Fungi', 'Stramenopiles': 'Chromista', 'Alveolata': 'Chromista', 'Bacteria': 'Bacteria', 'Archaea': 'Archaea', 'Euglenozoa': 'Protozoa', 'Amoebozoa': 'Protozoa'}
PHY = {'Tracheophyta': 'Tracheophyta', 'Marchantiophyta': 'Marchantiophyta', 'Bryophyta': 'Bryophyta', 'Phaeophyceae': 'Ochrophyta', 'Raphidophyceae': 'Ochrophyta'}
CLS = {'Testudines': 'Reptilia', 'Lepidosauria': 'Reptilia', 'Crocodylia': 'Reptilia', 'Actinopterygii': 'Actinopterygii', 'Tricladida': 'Rhabditophora'}
GJ = {x['sci']: short(x['ja']) for x in G.values() if x['rank'] == '科' or 'nameless' not in x}
used, lack = {}, collections.defaultdict(list)
def classify(ids, own):
    L = [y for i in ids if i > 0 for y in [(i, *one_id(i))]]; names = [y[1] for y in L]; r = {y[2]: y[1] for y in L}
    pick = lambda m, k: next((m[n] for n in names if n in m), r.get(k, ''))
    return [pick(KING, 'kingdom'), pick(PHY, 'phylum'), pick(CLS, 'class'), r.get('order', '')]
@lru_cache(None)
def one_id(i): t = taxoniq.Taxon(i); return t.scientific_name, t.rank.name
for x in out:
    n = {'種': 4, '科': 4, '目': 3, '綱': 2}.get(x['rank'])
    if not n: continue
    c = classify(lin[x['id']], x)[:n]
    if 'ord' in x: c[3] = x.pop('ord')
    for s in c:
        if s and s not in used:
            if s in RJ: used[s] = RJ[s]
            elif s in GJ: used[s] = [GJ[s], '']
            else: used[s] = [s, '和名は未確認']; lack[s].append(x['ja'])
    x['cls'] = c + ([P[x['parent']]['sci'], x['sci'].split()[0]] if x['rank'] == '種' else [])
print('和名未確認の階級', len(lack), '科', sum('nameless' in x for x in G.values()))
NOW = {short(x['ja']): x for x in S} | {x['ja']: x for x in S}
for r in rows('mammal_names.psv'):  # 表示のときに変わる哺乳類の和名でも引けるようにする
    x = NOW.get(short(r[1])) or NOW.get(short(r[2]))
    if x: NOW[short(r[1])] = NOW[short(r[2])] = x
for n, a in rows('area.psv'):  # 国内の自然分布（北海道・本州・四国・九州）
    if n in NOW: NOW[n]['ar'] = a
    else: bad.append(('area', n))
ART = {a: (b, c) for a, b, c in rows('articles.psv')}
for a in ART:
    if a not in J: bad.append(('articles', a))
WIKI = collections.defaultdict(set)
PHOTO = {a: b for a, b, _ in rows('photos.psv')}
INAT = {a: b for a, *b in rows('inat.psv')}
PHID = dict(rows('photo_ids.psv'))
for k, n in rows('wiki.psv'): WIKI[k].add(n)
KEEP = {n for l in (R/'data'/'keep.txt').read_text('utf8').splitlines() if l[:1] != '#' for n in l.split()}
for x in S:
    if x['ja'] in ART:
        t, g = ART[x['ja']]
        if t != short(x['ja']): x['wiki'] = t
        if g: x['wiki_group'] = 1
    # クイズに出さない種: 学名の読みをそのまま和名にした種と、国際希少の一覧にあるだけで日本にいない種（keep.txtの代表種は残す）
    if x['src'] == 'law' and not x['jp'] and short(x['ja']) not in KEEP and ('・' in x['ja'] or all(LAWS[l]['name'] == '国際希少野生動植物種' for l in x['law'])): x['rare'] = 1
    # 辞書から機械的に入った海外の種は、代表種（world.psv と keep.txt）と、説明のある種、特定外来生物などを除いてクイズに出さない
    if x['src'] != 'world' and not x['jp'] and not x.get('note') and short(x['ja']) not in KEEP and not any(LAWS[l]['name'] == '特定外来生物' for l in x.get('law', {})): x['rare'] = 1
    # Wikipediaに記事か写真がない種は、写真問題（写真から種名）にだけ使わない
    if x['ja'] in WIKI['記事なし'] or x['ja'] in WIKI['写真なし']: x['np'] = 1
    if x['ja'] in PHOTO:
        x['pic'] = PHOTO.pop(x['ja']) or '-'
        if x['pic'] == '-': x['np'] = 1
        else: x.pop('np', None)
    if x['ja'] in INAT: x['inat'] = INAT.pop(x['ja']); x.pop('np', None)
    if x['ja'] in PHID: x['ph'] = PHID.pop(x['ja']); x.pop('np', None)  # 目で見て選んだ写真。Wikipediaに記事がなくても写真問題に出す
    if x['ja'] in WIKI['記事なし']: x['na'] = 1
    if x['src'] == 'gbif': x['rare'] = x['np'] = 1  # GBIFから足した種は、記事も、目で見て確かめた写真もないので、階層と検索にだけ出す
    # よく知られた普通種。法令の問題で「指定されていない種」に使う（手書きの基本種のうち、国内にいて、レッドリストにも法令の指定にもなく、写真のあるもの）
    if x['src'] == 'hand' and x['jp'] and x.get('note') and not any(k in x for k in ('rl', 'rlp', 'np', 'na', 'rare')) and x['ja'] != 'ヒト' and not any(LAWS[l]['name'] in ('国内希少野生動植物種', '特定外来生物', '特別天然記念物', '天然記念物') for l in x.get('law', {})): x['com'] = 1
if PHID: bad.append(('photo_ids.psv の相手がない', list(PHID)))
miss = KEEP - {short(x['ja']) for x in S}
if miss: bad.append(('keep.txt', sorted(miss)))
TR = []
for q, y, n, why, *ref in rows('traits.psv'):
    y, n = y.split(','), n.split(',')
    for a in y + n:
        if a not in SH and a not in JA: bad.append(('traits', q, a))
    if set(y) & set(n) or len(n) < 3: bad.append(('traits 重複か不足', q))
    TR.append(dict(q=q, yes=y, no=n, why=why, **({'ref': ref} if ref else {})))
ids = [x['id'] for x in out]
if len(ids) != len(set(ids)): bad.append(('dup', [i for i, c in collections.Counter(ids).items() if c > 1]))
if bad or need: print(*bad, sep='\n'); sys.exit('未解決の項目があります')
# 哺乳類の和名を、日本語版Wikipediaで確かめたものに変える（前の和名はかっこ内に、前の学名は別名に残す）
MAM = {(a, b): c for a, b, *c in rows('mammal_names.psv')}; done = set()
MOK = {l for l in (R/'data/mammal_checked.txt').read_text('utf8').splitlines() if l and l[0] != '#'}
for x in S:
    if x['ja'] in MOK and x['cls'][2] == 'Mammalia': x['checked'] = '世界哺乳類標準和名リスト 2021年度版（日本哺乳類学会）'; MOK.discard(x['ja'])
    k = (x['sci'], x['ja'])
    if k not in MAM or k in done: continue
    show, use = MAM[k]; done.add(k); x.setdefault('wiki', short(x['ja'])); x['ja'] = show; x.setdefault('checked', '日本語版Wikipedia（CC BY-SA 4.0）')
    if use: x['alt'] = [x['sci']] + [a for a in x['alt'] if a != use]; x['sci'] = use; x['cls'][5] = use.split()[0]
if set(MAM) - done or MOK: sys.exit(f'mammal_names.psv か mammal_checked.txt の相手がない {set(MAM) - done} {MOK}')
def slim(x):
    x = {k: v for k, v in x.items() if k not in ('_n', '_f', '_lawok', 'src') and not (k in ('alt', 'note', 'jp') and not v and x['rank'] == '種')}
    if 'law' in x: x['law'] = [[k, v] if v else [k] for k, v in sorted(x['law'].items())]
    x.pop('lawsci', None); return x
dump = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))
# 説明がほかの科にも当てはまる科
NV = {l.strip() for l in open(R/'data/unverified.txt', encoding='utf8') if l[0] != '#'}
NW = {a: b for a, b in rows('notes_wiki.psv')}
NSRC = dict(rows('note_src.psv'))
# 魚は、日本産魚類全種目録 ver. 44（2026年12月3日）の和名・学名・科に合わせる。アカネキンチャクダイは、同目録で日本産から削除されたので載せない
S[:] = [x for x in S if x['ja'] != 'アカネキンチャクダイ']; out[:] = [x for x in out if x['ja'] != 'アカネキンチャクダイ']
F44 = {r[0]: r[1:] for r in rows('fish44.psv')}; FM = {x['sci']: x for x in out if x['rank'] == '科'}; P = {x['id']: x for x in out}
ON = {x['sci']: x['id'] for x in out if x['rank'] == '目'}; FISHES = [x for x in S if x['cls'][2] in ('Actinopterygii', 'Chondrichthyes', 'Hyperoartia', 'Myxini')]
goal, FJ, home = {}, {}, collections.defaultdict(set)
for x in FISHES:
    if x['ja'] not in F44: continue
    nj, sci, fj, fam, od, un = F44.pop(x['ja']); goal[x['id']] = fam; home[P[x['parent']]['sci']].add(fam); FJ[fam] = fj or fam + '（和名未確認）'
    if x['cls'][3] != od: bad.append(('目が違う', x['ja'], x['cls'][3], od))
    x['_g'] = x['sci'].split()[0]
    if sci: x['alt'] = [x['sci']] + [a for a in x.get('alt') or [] if a != sci]; x['sci'] = sci; x['cls'][5] = sci.split()[0]
    if un: x['un'] = un
    if nj:
        x.setdefault('wiki', short(x['ja'])); o = x['ja']; x['ja'] = nj if o == 'ノコギリエイ' else f"{nj}（{o.replace('（', '').replace('）', '')}）"
        if o in NW: NW[x['ja']] = NW.pop(o)
        if o in NV: NV.add(x['ja'])
    x['checked'] = '日本産魚類全種目録 ver. 44（本村浩之、2026年12月3日）'
if F44 or bad: sys.exit(f'fish44.psv {list(F44)[:20]} {bad[-20:]}')
GG = {}   # 目録にない海外の種は、同じ属の種と同じ科へ。なければNCBIの科にする
for x in FISHES:
    if x['id'] in goal: GG[x['_g']] = GG[x['cls'][5]] = goal[x['id']]
for x in FISHES:
    if x['id'] not in goal:
        o = P[x['parent']]['sci']; n = x.get('ncbi_family')
        goal[x['id']] = GG.get(x['cls'][5]) or (n if n and o in home and len(home[o]) > 1 else next(iter(home[o])) if len(home[o]) == 1 else o)
was = {x['id']: (P[x['parent']]['sci'], short(P[x['parent']]['ja'])) for x in FISHES}; mem = collections.defaultdict(set)
for x in FISHES: mem[was[x['id']][0]].add(goal[x['id']])
for o, v in mem.items():   # 中身が丸ごと同じ科に移り、その科がまだないときは、科の名前だけを変える
    n = next(iter(v))
    if len(v) == 1 and n != o and n not in FM and not any(n in w for q, w in mem.items() if q != o): FM[n] = FM.pop(o); FM[n]['sci'] = n
NID = -950000
for x in FISHES:
    n, o = goal[x['id']], was[x['id']]
    if n not in FM:
        src = P[x['parent']]; t = one(n); NID -= 1; i = t.tax_id if t and t.tax_id not in P else NID
        FM[n] = P[i] = dict(id=i, sci=n, ja='', rank='科', note='', parent=ON[x['cls'][3]], cls=x['cls'][:4], **({'oh': src['oh']} if 'oh' in src else {})); out.insert(0, FM[n])
        if n not in FJ: FJ[n] = n + '（和名未確認）'
    f = FM[n]; x['parent'] = f['id']; x['cls'][4] = n; x.pop('_g', None)
    if n in FJ and short(f['ja']) != short(FJ[n]): f['ja'] = FJ[n]; f.update({'nameless': 1} if '未確認' in FJ[n] else {}); '未確認' in FJ[n] or f.pop('nameless', None)
    if short(f['ja']) != o[1] and '未確認' not in o[1] and not (n == o[0] and mem[n] == {n}): x['pf'] = o[1]
live = {x['parent'] for x in S}; gone = [x['ja'] for x in out if x['rank'] == '科' and x['id'] not in live]; out[:] = [x for x in out if x['rank'] != '科' or x['id'] in live]
for k in gone:
    if k not in {x['ja'] for x in out}: NW.pop(k, None)
dup = [k for k, c in collections.Counter(x['ja'] for x in out if x['rank'] == '科').items() if c > 1]
if dup: sys.exit(f'同じ名前の科 {dup}')
print('ver. 44 で科が変わった魚', sum('pf' in x for x in S), 'なくなった科', gone)
VG = {w for l in open(R/'data/vague.txt', encoding='utf8') if l[0] != '#' for w in l.split()}
for x in out:
    if x['rank'] == '科' and short(x['ja']) in VG: x['vague'] = 1
    if x['ja'] in NSRC and x.get('note'): x['ns'] = NSRC[x['ja']]
    if x['ja'] in NW: x['note'] = NW.pop(x['ja'])
    elif x.get('note') and x['ja'] in NV: x['note'] = ''  # 確かめていない説明は載せない
if NW: raise SystemExit('notes_wiki.psv に、サイトにない名前がある: ' + '、'.join(NW))
# 記事の有無。na=日本語版Wikipediaに記事がない（記事のある上位の分類群の記事を開く）、wiki=記事名、wt=転送されて開く記事の名前
JW = {n: (w, to) for n, w, to in rows('jawiki.psv')}
for x in out:
    x.pop('na', None); w, to = JW.pop(x['ja'], ('', ''))
    if w == '-': x['na'] = 1
    elif w and w != short(x['ja']): x['wiki'] = w
    elif w: x.pop('wiki', None)
    if to: x['wt'] = to
if JW: raise SystemExit('jawiki.psv に、サイトにない名前がある: ' + '、'.join(JW))
# 水産資源の評価対象（水産研究・教育機構の一覧）
FR = {l.strip() for l in open(R/'data/fra.txt', encoding='utf8') if l[0] != '#' and l.strip()}; fn = collections.defaultdict(list)
for x in out:
    if x['rank'] == '種':
        for k in {x['ja'], *re.split('[（）]', x['ja'])} - {''}: fn[k].append(x)
for n in FR:
    c = [x for x in fn[n] if x['ja'] == n] or [x for x in fn[n] if x['cls'][0] == 'Animalia' and x['cls'][2] != 'Aves']
    if len(c) != 1: raise SystemExit(f'fra.txt の相手が決まらない: {n} {[x["ja"] for x in c]}')
    c[0]['fr'] = 1
# くわしい説明（日本語版Wikipediaの要約）。別ファイルにする
DS = {}; fj = {x['ja']: x for x in out if x['rank'] == '種'}; fs = collections.defaultdict(list)
for x in fj.values(): fs[short(x['ja'])].append(x)
for l in (R/'data/desc.psv').read_text('utf8').splitlines():
    if not l or l[0] == '#': continue
    n, *v = l.split('|'); x = fj.get(n) or (fs[n][0] if len(fs[n]) == 1 else None); d = dict(w.split('=', 1) for w in v)
    if not x: print('desc.psv に、サイトにない名前がある:', n); continue
    if x['id'] in DS or len(d) != len(v) or set(d) - set('分食形成繁識') or not all(d.values()): raise SystemExit('desc.psv の書き方がおかしい: ' + n)
    DS[x['id']] = d
(R/'docs/desc.json').write_text(json.dumps(DS, ensure_ascii=False, indent=0) + '\n', 'utf8')
(R/'docs/taxa.json').write_text('[\n' + ',\n'.join(dump(slim(x)) for x in out) + '\n]\n', 'utf8')
(R/'docs/ranks.json').write_text(json.dumps(used, ensure_ascii=False, indent=0) + '\n', 'utf8')
(R/'docs/laws.json').write_text(json.dumps(LAWS, ensure_ascii=False, indent=0) + '\n', 'utf8')
(R/'docs/traits.json').write_text('[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False) for x in TR) + '\n]\n', 'utf8')
# ○×の問題で使う、まちがいの言葉。説明が変わって元の言葉がなくなった行は、直すまで止める
MB = {}; nn = {x['ja']: x for x in out if x['rank'] in ('種', '科')}
for n, a, b in rows('marubatsu.psv'):
    x = nn.get(n)
    if not x or (x.get('note') or '').count(a) != 1 or a == b: raise SystemExit(f'marubatsu.psv の言葉が説明と合わない: {n}|{a}')
    MB[x['id']] = [a, b]
# 学名の直訳（種小名と属名）
LAT = {'種': {}, '属': {}}
for k, m, n in rows('latin.psv'):
    for w in n.split():
        if w in LAT[k]: sys.exit(f'latin.psv の重複 {w}')
        LAT[k][w] = m
(R/'docs/study.json').write_text(json.dumps(dict(mb=MB, rl=RL, st=list(ST), sim=SIM, com=COM, lat=[LAT['属'], LAT['種']], gen={a: b for a, b, _ in rows('genus.psv')}, gw={a: [b, c] if c else b for a, b, c in rows('jawiki_genus.psv')}), ensure_ascii=False, indent=0) + '\n', 'utf8')
print('ncbi-taxon-db', version('ncbi-taxon-db'), 'groups', len(G), 'species', len(S), 'law', sum('law' in x for x in S), 'jp', sum(x['jp'] for x in S), 'manual', sum('manual' in x for x in S), collections.Counter(x['src'] for x in S))
