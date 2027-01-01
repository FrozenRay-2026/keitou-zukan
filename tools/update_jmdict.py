"""data/jmdict.psv を、JMdictの新しい版に合わせる。EDRDGの利用条件が定期的な更新を求めているので、月に1回を目安に動かす。
使い方: python3 tools/update_jmdict.py   （npm が要る。JMdictを毎月取り込んでいる npm の @johnmorrisdotca/jisho から読む）
和名が辞書に残っているかと、英名が辞書の訳と同じかを調べ、英名が変わっていれば書き直す。和名が辞書から消えた行は知らせるだけで、消さない。"""
import collections, datetime, pathlib, re, subprocess, tarfile, tempfile
R = pathlib.Path(__file__).resolve().parent.parent; P = R/'data/jmdict.psv'
key = lambda n: re.sub('[ぁ-ゖ]', lambda m: chr(ord(m[0]) + 96), n.replace('・', ''))  # ひらがなとカタカナを同じに見る
with tempfile.TemporaryDirectory() as d:
    f = subprocess.run(['npm', 'pack', '@johnmorrisdotca/jisho'], cwd=d, capture_output=True, text=True, check=True).stdout.split()[-1]
    E = collections.defaultdict(list)
    with tarfile.open(pathlib.Path(d)/f) as z:
        for m in z:
            if not re.search(r'/data/words/x?e[0-9a-z]*\.data\.js$', m.name): continue
            for w in re.findall(r'^\s+"(.*)",?$', z.extractfile(m).read().decode('utf8'), re.M):
                c = w.replace('\\"', '"').split('\\t')
                if len(c) < 4: continue
                gl = [g.strip() for s in c[3:] for g in s.split('¦')[2:] if g.strip()]
                for n in {re.sub(r'[~!].*', '', x) for x in (c[1] + '|' + c[2]).split('|')} - {''}: E[key(n)].append(gl)
if len(E) < 100000: raise SystemExit(f'辞書を読めていません（{len(E)}語）')
base = lambda g: re.sub(r'\s*\([^()]*\)', '', g).strip().lower()
out, gone, chg, ng = [], [], [], 0
for l in P.read_text('utf8').splitlines():
    if not l.strip() or l[0] == '#': out.append(l); continue
    ja, sci, en, alt = (l.split('|') + [''] * 4)[:4]; G = [g for n in [ja, *alt.split(',')] if n for g in E.get(key(n), [])]
    if not G: gone.append(ja); out.append(l); continue
    if not any(base(en) == base(g) for e in G for g in e):
        new = next((re.sub(r'\s*\([^()]*\)', '', e[0]).strip() for e in G if any(sci in g for g in e)), None)
        if new and new != sci and not sci.startswith(new): chg.append((ja, en, new)); l = '|'.join([ja, sci, new, alt])
        else: ng += 1
    out.append(l)
out = [l for l in out if not l.startswith('# 最後に確かめた日')]; out.insert(1, f'# 最後に確かめた日: {datetime.date.today()}（{f}）')
P.write_text('\n'.join(out) + '\n', 'utf8')
print('英名を直した', len(chg), chg[:20]); print('訳が一致せず、そのままにした', ng); print('辞書に見つからない和名', len(gone), gone[:40])
