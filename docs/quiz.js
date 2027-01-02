/* 出題エンジン。候補をたくさん作り、点数（重み）に比例して1問を選ぶ。
   重みは下の AREA / CAT / MEAN で調整する。根拠はREADMEの「クイズの重み」。 */
(function (g) {
'use strict';
const LV = { 門: 1, 綱: 2, 目: 3, 科: 4, 属: 5 };
// 2級動物部門の出題数の目安（受験者の公開記録）に合わせた、分類群の重み
const AREA = { 哺乳類: 10, 鳥類: 11, '爬虫類・両生類': 10, 魚類: 8.5, 昆虫類: 19, '昆虫以外の節足動物': 8, ほか: 9, 植物: 0 };
// 問題の種類の重み
// 写真は、Wikipediaに接続できるときだけ出す（受験者の記録では100問中10問ほどが写真問題）
const CAT = { 写真: 11, 門: 6, 綱: 6, 目: 14, 科: 28, 属: 10, 学名: 5, 近縁: 6, 生態: 20, 特徴: 10, 記述: 6, 法令: 6, 識別: 14, 生息: 16, 分布: 6, 共通: 34 };
// 形式の選択肢のうち、いくつかの種類をまとめたもの
const GROUP = { 分類問題: ['門', '綱', '目', '科', '属'], 二者択一: ['特徴', '識別', '生息', '分布'] };
// 種の範囲を「おまかせ」にしたときの割合。試験には国内と世界の両方が出るので、国内を中心に世界も混ぜる
const TIER = { 法令種: .25, 国内: .5, 世界: .25 };
// その階級を問う意味があるか（鳥に「何綱？」と聞いても簡単すぎる）
const MEAN = {
  門: { 哺乳類: 0, 鳥類: 0, '爬虫類・両生類': 0, 魚類: 0, 昆虫類: 0, '昆虫以外の節足動物': .5, ほか: 3, 植物: 0 },
  綱: { 哺乳類: 0, 鳥類: 0, '爬虫類・両生類': 1, 魚類: 0, 昆虫類: 0, '昆虫以外の節足動物': 2, ほか: 1.5, 植物: 0 },
  目: { 哺乳類: 1.5, 鳥類: 1.3, '爬虫類・両生類': .1, 魚類: .5, 昆虫類: 1.2, '昆虫以外の節足動物': .5, ほか: 0, 植物: .6 },
  科: { 哺乳類: 1, 鳥類: 1, '爬虫類・両生類': 1, 魚類: 1, 昆虫類: 1, '昆虫以外の節足動物': .6, ほか: .6, 植物: 1 },
  属: { 哺乳類: 1, 鳥類: 1, '爬虫類・両生類': 1.2, 魚類: .6, 昆虫類: .7, '昆虫以外の節足動物': .3, ほか: .3, 植物: .5 } };
// 海の魚は2級動物部門ではほとんど出ないとされる。家畜やヒトも控えめに
const RARE = new Set('マダイ,クロダイ,マサバ,クロマグロ,マアジ,ブリ,マコガレイ,ヒラメ,トラフグ,アカエイ,ドチザメ,ホシザメ,ヒト,チンパンジー,ニワトリ,イエネコ,ウシ,ウマ,グッピー,カイコガ'.split(','));
const memo = f => { const m = new Map(); return x => { let v = m.get(x); if (v === undefined) m.set(x, v = f(x)); return v } };
const kata = s => s.normalize('NFKC').replace(/[ぁ-ゖ]/g, c => String.fromCharCode(c.charCodeAt(0) + 96));
const plain = memo(s => kata(s).normalize('NFD').replace(/[\u3099\u309a]/g, ''));   // 濁点を外す（マガモ→マカモ）
const cut = memo(s => s.replace(/（.*/, '')), short = t => cut(t.ja);
const stem = memo(n => plain(n.replace(/（.*/, '').replace(/[門綱目科]$/, '')));
// 名前だけで仲間だと分かるか（語尾が2文字以上同じ）
const alike = (a, b) => { a = plain(a); b = plain(b); let n = 0; while (n < a.length && n < b.length && a[a.length - 1 - n] === b[b.length - 1 - n]) n++; return n >= 2 };
// 正解の名前だけが目立って似ているか（コキクガシラコウモリとキクガシラコウモリなど）
const tail = (a, b) => { a = plain(a); b = plain(b); let n = 0; while (n < a.length && n < b.length && a[a.length - 1 - n] === b[b.length - 1 - n]) n++; return n };
const giveaway = (b, a, d) => { const n = tail(b, a); return n >= 3 && (n === Math.min(b.length, a.length) || n >= 2 + Math.max(0, ...d.map(x => tail(b, x)))) };
const has = (name, group) => { const s = stem(group), n = plain(name); return s.length > 1 ? n.includes(s) : n.endsWith(s) };
const rnd = a => a[Math.random() * a.length | 0];
const mix = a => { a = [...a]; for (let i = a.length - 1; i > 0; i--) { const j = Math.random() * (i + 1) | 0; [a[i], a[j]] = [a[j], a[i]] } return a };
const pick = (a, w) => { const s = a.map(w), t = s.reduce((x, y) => x + y, 0); if (!(t > 0)) return null; let r = Math.random() * t; for (let i = 0; i < a.length; i++) if ((r -= s[i]) < 0) return a[i]; return a[a.length - 1] };
const take = (a, n, w) => { a = [...a]; const o = []; while (o.length < n && a.length) { const x = pick(a, w); if (!x) break; o.push(x); a.splice(a.indexOf(x), 1) } return o };

g.Quiz = function (T, RN, TR, LAW, STUDY) {
  const { rl: RLS, st: STN, sim: SIM, com: COM, lat: LAT = [{}, {}] } = STUDY || { rl: [], st: [], sim: [], com: [] };
  const M = new Map(T.map(t => [t.id, t])), SP = T.filter(t => t.rank === '種' && !t.rare), J = new Map([...SP].reverse().map(t => [short(t), t]));
  for (const t of SP) J.set(t.ja, t);
  for (const t of SP) for (const m of t.ja.matchAll(/（(.+?)）/g)) if (!J.has(m[1])) J.set(m[1], t);
  const line = t => { const a = []; for (; t; t = M.get(t.parent)) a.unshift(t.id); return a };
  const L = new Map(SP.map(t => [t.id, line(t)])), under = (t, s) => L.get(t.id).some(i => M.get(i).sci === s);
  // 階級ごとの索引。種が多いので、全種を見て回らないようにする
  const IX = [0, 1, 2, 3, 4, 5].map(u => { const m = new Map(); for (const t of SP) { const a = m.get(t.cls[u]); a ? a.push(t) : m.set(t.cls[u], [t]) } return m }), IN = new Map();
  for (const t of SP) for (const i of L.get(t.id)) { const a = IN.get(i); a ? a.push(t) : IN.set(i, [t]) }
  let ok = () => true, wt = () => 1;   // 誤答に使ってよい種と、種の重み（make で決める）
  const some = (a, n) => { if (a.length <= n) return a.filter(ok); const o = new Set(); for (let i = 0; i < n * 3 && o.size < n; i++) { const x = rnd(a); if (ok(x)) o.add(x) } return [...o] };
  const fam = t => M.get(t.parent), k = (t, r) => t.cls[LV[r]];
  const gname = (t, r) => r === '属' ? k(t, r) : r === '科' ? short(fam(t)) : (RN[k(t, r)] || [k(t, r)])[0].replace(/（.*/, '');
  const settled = (t, r) => !!k(t, r) && (r === '科' ? !fam(t).nameless : r === '属' ? !(t.alt || []).some(a => a.split(' ')[0] !== k(t, r)) : !(RN[k(t, r)] || [])[1] && !(r === '目' && (fam(t).oh || fam(t).on)));
  // 科が変わった魚（pf = 前の科）。新旧どちらの分け方でも答えが1つに決まるように、どちらかの科名が重なる種は誤答にしない
  const was = t => t.pf || short(fam(t)), clash = (x, y) => [short(fam(x)), was(x)].some(n => n === short(fam(y)) || n === was(y)), both = t => short(fam(t)) + (t.pf ? `（以前は${t.pf}）` : '');
  const area = new Map(SP.map(t => [t.id, t.cls[0] === 'Plantae' ? '植物' : t.cls[0] !== 'Animalia' ? 'ほか' : k(t, '綱') === 'Mammalia' ? '哺乳類' : k(t, '綱') === 'Aves' ? '鳥類' : ['Reptilia', 'Amphibia'].includes(k(t, '綱')) ? '爬虫類・両生類' :
    under(t, 'Vertebrata') ? '魚類' : k(t, '綱') === 'Insecta' ? '昆虫類' : k(t, '門') === 'Arthropoda' ? '昆虫以外の節足動物' : 'ほか']));
  const VAG = STN.findIndex(n => /まれな鳥/.test(n));
  const sw = t => (RARE.has(short(t)) ? .12 : 1) * (t.st && t.st.includes(VAG) ? .15 : 1) * (t.note ? 1.5 : .8) * (t.ssp ? .4 : 1) * wt(t);
  const opt = (t, r, extra) => ({ i: t.id, r: t.id, t: t.ja, s: r ? gname(t, r) + (r === '属' ? '属' : '') : extra ? extra(t) : short(fam(t)) });
  const up = r => LV[r] - 1, lower = { 門: '綱', 綱: '目', 目: '科' };
  // 同じ上位階級の中から誤答を選ぶ。足りなければ1つずつ範囲を広げる
  const rivals = (b, r, n, w, pool) => { const o = []; for (let u = up(r); u >= 0 && o.length < n; u--) o.push(...take(some(IX[u].get(b.cls[u]) || [], 70).filter(x => !o.includes(x) && settled(x, r) && k(x, r) !== k(b, r) && (r !== '科' || !clash(x, b))), n - o.length, x => w(x) * dist(r, x))); return o };
  // 門・綱では、鳥や獣のような見え透いた誤答を減らし、無脊椎動物や両生・爬虫類どうしで迷わせる
  const dist = (r, x) => { const a = area.get(x.id); return r === '門' ? (a === 'ほか' ? 8 : a === '昆虫以外の節足動物' ? 5 : .03) : r === '綱' ? (a === '鳥類' || a === '哺乳類' || a === '昆虫類' ? .08 : 1) : 1 };
  const score = (h, t) => h ? (t ? .8 : .015) : t ? 3.5 : 1;   // 名前で分かる問題はほぼ出さず、名前にだまされる問題を増やす

  const same = (r, b, pool) => {
    if (!settled(b, r)) return;
    const m = some(IX[LV[r]].get(k(b, r)), 60).filter(x => x !== b && settled(x, r) && (r !== '科' || was(x) === was(b)) && (!lower[r] || k(x, lower[r]) !== k(b, lower[r])));
    if (!m.length) return;
    const g0 = r === '属' ? '' : gname(b, r), a = pick(m, x => sw(x) * (alike(short(x), short(b)) ? .3 : 1));
    const d = rivals(b, r, 3, x => sw(x) * (alike(short(x), short(b)) || (g0 && has(short(x), g0)) ? 6 : 1), SP); if (d.length < 3) return;
    const h = alike(short(a), short(b)) || (g0 && has(short(a), g0) && has(short(b), g0)), t = d.some(x => alike(short(x), short(b)) || (g0 && has(short(x), g0)));
    return { b: b.id, q: `${b.ja}と同じ${r}に属するものはどれ？`, a: a.id, c: [a, ...d].map(x => opt(x, r)), f: b.parent, w: score(h, t) * (giveaway(short(b), short(a), d.map(short)) ? .03 : 1), e: `${short(b)}と${short(a)}は${r === '属' ? k(b, r) + '属' : r === '科' ? both(b) : gname(b, r)}。` };
  };
  const odd = (r, b, pool) => {
    if (!settled(b, r)) return;
    const m = some(IX[LV[r]].get(k(b, r)), 60).filter(x => settled(x, r) && (r !== '科' || was(x) === was(b))); if (m.length < 3) return;
    const g0 = r === '属' ? '' : gname(b, r), three = take(m, 3, x => sw(x) * (g0 && has(short(x), g0) ? .35 : 1));
    if (lower[r] && new Set(three.map(x => k(x, lower[r]))).size < 2) return;
    const [o] = rivals(b, r, 1, x => sw(x) * ((g0 && has(short(x), g0)) || three.some(y => alike(short(x), short(y))) ? 6 : 1), SP); if (!o) return;
    const inG = three.filter(x => g0 && has(short(x), g0)).length, t = (g0 && has(short(o), g0)) || three.some(y => alike(short(o), short(y))), h = !t && (inG >= 2 || (alike(short(three[0]), short(three[1])) && alike(short(three[1]), short(three[2]))));
    return { q: r === '属' ? '1つだけ属が違うものはどれ？' : `${g0}に属さないものはどれ？`, a: o.id, c: [o, ...three].map(x => opt(x, r)), f: o.parent, w: score(h, t), e: `${short(o)}は${r === '属' ? k(o, r) + '属' : r === '科' ? both(o) : gname(o, r)}。ほかの3種は${r === '属' ? k(b, r) + '属' : r === '科' ? both(b) : g0}。` };
  };
  // 学名と属の学名を問うのは、日本に元からいて、説明と写真のある種だけ。外来種と海外の種は、間違いの選択肢にも使わない
  const IAS = new Set((LAW || []).map((l, i) => /特定外来生物/.test(l.name) ? i : -1));
  const IMPORT = new Set('カワラバト,イエネコ,カイウサギ,ワモンゴキブリ,チャバネゴキブリ,トウヨウゴキブリ,コワモンゴキブリ,シナハマグリ,ヨーロッパイエコオロギ,セイヨウシミ,インドハッカ,ハッカチョウ,ジャワハッカ,ブンチョウ,セキセイインコ,コクチョウ,ソウシチョウ,ガビチョウ'.split(','));
  const native = t => !!t.jp && !ALIEN.has(short(t)) && !IMPORT.has(short(t)) && !/外来|移入|持ち込|原産|帰化|放鳥/.test(t.note || '') && !(t.law || []).some(x => IAS.has(x[0]) && !spot(x));
  const named = t => native(t) && !!t.note && !t.np && !t.rare && !(t.st || []).includes(VAG);
  const nw = t => named(t) ? (t.com ? 4 : 1) : 0;
  // 直訳を示せる名前を優先して出す
  const told = (t, i) => Object.hasOwn(LAT[i], t.sci.split(' ')[i]);
  const which = (r, b, pool) => {
    if (!settled(b, r) || (r === '属' && Math.random() > nw(b) / 4 * (told(b, 0) ? 1 : .15))) return;
    const seen = new Map(), n = short(b); for (let u = up(r); u >= 0 && seen.size < 3; u--) { const c = new Map(); for (const x of some(IX[u].get(b.cls[u]) || [], 250)) if (settled(x, r) && k(x, r) !== k(b, r) && !seen.has(k(x, r)) && (r !== '属' || native(x)) && (r !== '科' || ![b, ...seen.values()].some(y => clash(x, y)))) c.set(k(x, r), x); for (const x of take([...c.values()], 3 - seen.size, x => r !== '属' && has(n, gname(x, r)) ? 30 : 1)) seen.set(k(x, r), x) }
    if (r === '科') { const v = [...seen.values()]; if (v.some((x, i) => v.some((y, j) => j < i && clash(x, y)))) return; }
    if (seen.size < 3) return;
    // 科が変わった魚は、半分は前の科名で聞く（古い図鑑の分け方で出ても答えられるように）
    if (r === '科' && b.pf && Math.random() < .5) { const all = [b, ...seen.values()], t = all.slice(1).some(x => has(n, was(x))); return { b: b.id, q: `科が変わった魚の問題。${b.ja}は、以前は何科とされていた？`, a: k(b, r), c: all.map(x => ({ i: k(x, r), r: x.id, t: was(x), s: x.pf ? 'いまは' + short(fam(x)) : '今も同じ科' })), f: b.parent, w: score(has(n, was(b)) && !t, t), e: `${short(b)}は、いまの目録では${short(fam(b))}、以前は${b.pf}。` } }
    const all = [b, ...seen.values()], h = r !== '属' && has(n, gname(b, r)), t = r !== '属' && [...seen.values()].some(x => has(n, gname(x, r)));
    return { b: b.id, q: r === '属' ? `${b.ja}の属（学名）はどれ？` : `${b.ja}は何${r}？`, a: k(b, r), c: all.map(x => ({ i: k(x, r), r: x.id, t: gname(x, r), s: r === '属' ? '例: ' + short(x) : k(x, r) })), f: b.parent, w: score(h && !t, t) * (h && t ? .1 : 1), e: `${short(b)}は${r === '科' ? both(b) : gname(b, r)}${r === '属' ? '属' : ''}（${b.sci}）。` };
  };
  const near = (b, pool) => {
    const lb = L.get(b.id), dep = x => { const l = L.get(x.id); let i = 0; while (l[i] === lb[i]) i++; return i };
    const cs = new Set(); for (let i = 3; i < lb.length - 2; i++) for (const x of some(IN.get(lb[i]) || [], 30)) cs.add(x);
    const c = [...cs].filter(x => x !== b && x.parent !== b.parent && x.cls[0] === b.cls[0]).map(x => [x, dep(x)]).filter(x => x[1] > 3); const a = pick(c, x => (3 ** x[1]) * sw(x[0])); if (!a) return;
    const lo = c.filter(x => x[1] < a[1]), d = take(lo, 3, x => (4 ** x[1]) * sw(x[0]) * (alike(short(x[0]), short(b)) ? 8 : 1)); if (d.length < 3) return;
    const anc = M.get(lb[a[1] - 1]), h = alike(short(a[0]), short(b)), t = d.some(x => alike(short(x[0]), short(b)));
    return { b: b.id, q: `${b.ja}にもっとも近縁なものはどれ？`, a: a[0].id, c: [a[0], ...d.map(x => x[0])].map(x => opt(x, null, y => { const l = L.get(y.id); let i = 0; while (l[i] === lb[i]) i++; return short(M.get(lb[i - 1])) + 'まで共通' })), f: b.parent, w: score(h, t) * (giveaway(short(b), short(a[0]), d.map(x => short(x[0]))) ? .03 : 1) * (area.get(b.id) === 'ほか' ? 2 : 1) * (['Animalia', 'Metazoa', 'Bilateria'].includes(anc.sci) ? 0 : 1), e: `この中では、${short(b)}と${short(a[0])}だけが${short(anc)}に含まれます。` };
  };
  const sci = (b, pool) => {
    if (b.un || (b.alt || []).length || Math.random() > nw(b) / 4 * (told(b, 1) ? 1 : told(b, 0) ? .4 : .05)) return;
    const d = rivals(b, '属', 3, x => (native(x) ? sw(x) * (nw(x) || .05) : 0) * (x.un || (x.alt || []).length ? 0 : 1) * (x.parent === b.parent ? 3 : 1), SP); if (d.length < 3 || new Set(d.map(x => x.sci)).size < 3 || !d.every(native)) return;
    const all = [b, ...d], rev = Math.random() < .35;
    return { q: rev ? `学名が ${b.sci} の生き物はどれ？` : `${b.ja}の学名はどれ？`, a: b.id, c: all.map(x => ({ i: x.id, r: x.id, t: rev ? x.ja : x.sci, s: rev ? x.sci : x.ja, sci: !rev })), f: b.parent, w: area.get(b.id) === 'ほか' ? .3 : 1, e: `${short(b)}の学名は ${b.sci}（${short(fam(b))}）。` };
  };
  const trait = pool => {
    const x = rnd(TR), y = x.yes.map(n => J.get(n)).filter(t => t && pool.has(t.id)); if (!y.length) return;
    const a = rnd(y), d = mix(x.no.map(n => J.get(n)).filter(Boolean)).slice(0, 3), t = d.some(z => alike(short(z), short(a)));
    if (d.length < 3) return;
    return { q: `次のうち、${x.q}はどれ？`, a: a.id, c: [a, ...d].map(z => opt(z)), f: a.parent, w: (t ? 1.5 : 1) * Math.min(1.4, .5 + x.yes.length * .15), e: x.why, ref: x.ref };
  };
  // 特徴の○×。半分は説明のまま、半分は説明の1か所を反対の内容に変えた文（data/marubatsu.psv。全件を読んで選んだもの）を出す。
  // まちがいの文を作れる種と科だけを使うので、出たこと自体は手がかりにならない
  const MB = (STUDY || {}).mb || {}, hasMB = t => !!MB[t.id] || !!MB[t.parent];
  // ○×の問題。ok=文が正しいか
  const tf = (b, q, ok, e, more) => ({ b: b.id, tf: 1, q, a: ok ? 'o' : 'x', c: [{ i: 'o', r: b.id, t: '○ 正しい', s: '' }, { i: 'x', r: b.id, t: '× まちがい', s: '' }], f: b.parent, w: 1, e, ...more });
  const feature = b => {
    const f = MB[b.id] && (!MB[b.parent] || Math.random() < .8) ? b : fam(b), m = MB[f.id]; if (!m || !f.note) return;
    const ok = Math.random() < .5, n = short(f);
    return tf(b, `次の${n}の説明は、○か×か？「${ok ? f.note : f.note.replace(m[0], m[1])}」`, ok, ok ? `${n}の正しい説明です。` : `「${m[1]}」がまちがいで、正しくは「${m[0]}」。正しい説明は「${f.note}」`);
  };
  const write = b => fam(b).nameless ? null : ({ b: b.id, q: `${b.ja}は何科？ 科名を書いてください。`, a: b.parent, c: [], in: 1, f: b.parent, w: has(short(b), short(fam(b))) ? .01 : has(short(b), 'ネズミ科') || [...new Set((IX[3].get(b.cls[3]) || []).map(x => x.parent))].some(i => i !== b.parent && has(short(b), short(M.get(i)))) ? 3 : 1, e: `${short(b)}は${both(b)}（${fam(b).sci}）。${b.pf ? '以前の科名でも正解にします。' : ''}` });

  const photo = b => {
    // np: 使える写真がない種。答えにも選択肢にも使わない。仲間の記事の写真しかない種（wiki_group）は、選んだ写真（ph）があるときだけ答えにする
    if (b.np || b.wiki_group && !b.ph || /酵母|カビ/.test(b.ja)) return;
    const d = [...take(some(IN.get(b.parent), 60).filter(x => x !== b && !x.np), 3, sw)]; if (d.length < 3) d.push(...rivals(b, '科', 3 - d.length, x => x.np ? 0 : sw(x), SP)); if (d.length < 3 || d.some(x => x.np)) return;
    return { q: '写真の生き物はどれ？', a: b.id, c: [b, ...d].map(x => opt(x)), f: b.parent, w: 1, photo: b.id, e: `${short(b)}（${short(fam(b))}）。${b.note || ''}` };
  };
  // 法令。属や科ごと指定されたものがあるので、誤答は「指定された種と同じ属の種」を外して選ぶ
  // 外来種だが特定外来生物ではない種。過去問で「指定されていないもの」の答えになりやすい
  const ALIEN = new Set('ハクビシン,コジュケイ,ホンセイインコ,コブハクチョウ,インドクジャク,クサガメ,タイリクバラタナゴ,ニジマス,ブラウントラウト,カワマス,ソウギョ,ハクレン,コクレン,グッピー,カラドジョウ,タイワンドジョウ,カムルチー,ナイルティラピア,ペヘレイ,アオマツムシ,アメリカシロヒトリ,ホソオチョウ,ブタクサハムシ,イネミズゾウムシ,タイワンタケクマバチ,ムネアカハラビロカマキリ,プラタナスグンバイ,セイヨウミツバチ,スクミリンゴガイ,サカマキガイ,コウロエンカワヒバリガイ,ムラサキイガイ,タイワンシジミ,アフリカマイマイ,チャコウラナメクジ,オカダンゴムシ,チチュウカイミドリガニ,マダラヒメグモ'.split(','));
  const NO = memo(k => { const [i, ar] = k.split('/'); return LI[i].no.filter(x => area.get(x.id) === ar && !(sib[i] || []).some(j => hasL(x, j))) });
  // 種の指定を問うのは、過去問や受験者の記録に例がある区分だけ（根拠はREADME）
  const ASK = new Set(['国内希少野生動植物種', '特定外来生物', '特別天然記念物', '天然記念物']), asked = i => ASK.has((LAW[i] || {}).name), spot = x => /^地域指定|在来の?亜種.*除く$|の在来亜種を除く$/.test(x[1] || ''), lawQ = t => (t.law || []).some(x => asked(x[0]) && !spot(x));   // spot: 場所だけの指定や、在来の亜種を除いた指定（正解にも誤答にも使わない）
  const LI = (LAW || []).map((l, i) => { const m = SP.filter(t => (t.law || []).some(x => x[0] === i && !/一部/.test(x[1] || '') && !spot(x))), gen = new Set(T.filter(t => t.cls && (t.law || []).some(x => x[0] === i)).map(t => t.cls[5])); return { ...l, i, m, no: SP.filter(t => (t.com || (l.name === '特定外来生物' && ALIEN.has(short(t)))) && !gen.has(t.cls[5])) } });
  const hasL = (t, i) => (t.law || []).some(x => x[0] === i), sib = { 4: [5], 5: [4], 1: [2], 2: [1], 0: [6], 6: [0] };
  // 指定種の多い国内希少野生動植物種ばかりにならないよう、区分ごとの割合を先に決める。写真や記事のない種は出しにくくする
  const LSH = { 特定外来生物: 4, 国内希少野生動植物種: 3, 天然記念物: 1.5, 特別天然記念物: 1.5 }, lw = t => sw(t) * (t.np ? .15 : 1), lawsOf = t => t.law.filter(x => asked(x[0]) && !spot(x)).map(x => LAW[x[0]].name);
  const lawWt = (c, a) => { if (!c.n) { c.n = {}; for (const t of a) for (const n of lawsOf(t)) c.n[n] = (c.n[n] || 0) + lw(t) } return t => lw(t) * lawsOf(t).reduce((s, n) => s + LSH[n] / (c.n[n] || 1), 0) };
  const listed = (b, pool) => {
    const own = LI.filter(l => asked(l.i) && l.m.includes(b)); if (!own.length) return; const l = rnd(own), ref = [l.ref, l.url], f = b.parent, ar = area.get(b.id);
    const no = NO(l.i + '/' + ar), why = x => { const n = (x.law.find(y => y[0] === l.i) || [])[1]; return n ? `（${n}）` : '' };
    // 「指定されていないもの」と「指定されているもの」を半々に。指定のない種には、よく知られた普通種（com）を使う。特定外来生物の「いないもの」だけは、指定のない外来種を使う
    if (Math.random() < .5) { const y = take(l.m.filter(x => x !== b && area.get(x.id) === ar && ok(x)), 2, sw), fx = l.name === '特定外来生物', like = no.filter(x => fx && ALIEN.has(short(x))), [z] = take(like.length ? like : no, 1, x => sw(x) * (x.cls[3] === b.cls[3] ? 4 : 1)); if (y.length < 2 || !z) return; y.push(b);
      return { q: `${l.name}に指定されていないものはどれ？`, a: z.id, c: [z, ...y].map(x => opt(x)), f: z.parent, w: 1, ref, e: `${y.map(short).join('、')}は${l.name}に指定されています。` } }
    const d = take(no.filter(x => x.com), 3, sw); if (d.length < 3) return;
    return { q: `次のうち、${l.name}に指定されているものはどれ？`, a: b.id, c: [b, ...d].map(x => opt(x)), f, w: 1, ref, e: `${short(b)}は${l.name}${why(b)}。${l.law}にもとづく区分です。` };
  };
  // 似た種の識別。データは data/similar.psv
  // ○×。×は、比べる相手の識別点をその種のものとして出す。相手の識別点がその種にも当てはまる組は TWIN で外す（67組を全部読んで選んだ）
  const TWIN = new Set('コクチバス>ブルーギル,ヤマメ>ニジマス,ヤマメ>イワナ,コオニヤンマ>ウチワヤンマ,スジエビ>テナガエビ'.split(','));
  const tell = pool => {
    const s = rnd(SIM); if (!s) return; const [id, d] = rnd(s.m), b = M.get(id); if (!pool.has(id) || b.rare) return;
    const ok = Math.random() < .5, n = short(b), [o, od] = ok ? [] : rnd(s.m.filter(x => x[0] !== id && !TWIN.has(short(M.get(x[0])) + '>' + n) && !x[1].includes(n))) || []; if (!ok && !o) return;
    return tf(b, `次の${n}の識別点は、○か×か？「${ok ? d : od}」`, ok, `${ok ? '' : `これは${short(M.get(o))}の識別点です。`}${n}は「${d}」。識別のポイント: ${s.how}。`, { sim: SIM.indexOf(s) });
  };
  // 分布・渡り・レッドリスト
  const RLN = { CR: '絶滅危惧ⅠA類（CR）', EN: '絶滅危惧ⅠB類（EN）', VU: '絶滅危惧Ⅱ類（VU）', NT: '準絶滅危惧（NT）' };
  const FW = new Set('Cyprinidae,Cobitidae,Nemacheilidae,Bagridae,Siluridae,Amblycipitidae,Salmonidae,Osmeridae,Plecoglossidae,Adrianichthyidae,Gasterosteidae,Odontobutidae,Petromyzontidae,Botiidae'.split(',')), region = n => /自然分布|琵琶湖|有明海/.test(n), season = n => /鳥（/.test(n);
  const safe = SP.filter(t => t.jp && t.note && !t.rl && !t.rlp && !t.law && (['哺乳類', '鳥類', '爬虫類・両生類'].includes(area.get(t.id)) || FW.has(t.cls[4])));
  // 地域によって旅鳥とも冬鳥・夏鳥ともされる鳥。渡りの問題で、間違いの選択肢には使わない
  const MIXED = new Set('クロツラヘラサギ,タシギ,ズグロカモメ,コクマルガラス,ムナグロ,トウネン,ツルシギ,メダイチドリ,オオソリハシシギ,オグロシギ,ホウロクシギ,キョウジョシギ,エリマキシギ,オバシギ,ヘラシギ,チュウシャクシギ,トモエガモ,ナベヅル,マナヅル,ノゴマ,ノビタキ,コルリ,マミジロ,エゾムシクイ,メボソムシクイ,コサメビタキ,ハリオアマツバメ,アマツバメ,オオジシギ,アカモズ'.split(','));
  const SAFE = new Set(safe.filter((t, i) => i % 3 === 0));   // レッドリストの×の問題に使う、絶滅危惧種ではない種
  // 区分を文にする
  const SAY = n => /鳥（/.test(n) ? `日本では、${n.replace(')', '）')}である` : /（国内）$/.test(n) ? `国内では、${n.replace('（国内）', '').replace(/に自然分布$/, 'に自然分布する')}` : n.replace(/だけに自然分布$/, 'だけに自然分布する').replace(/固有種$/, '固有種である');
  const LVR = ['NT', 'VU', 'EN', 'CR'];
  const where = b => {
    const ar = area.get(b.id), all = b.st || [], st = all.filter(i => STN[i][0] !== '（'), end = STN.findIndex(x => x[0] === '（'), n = short(b), ok = Math.random() < .5, ask = t => `次の文は、○か×か？「${n}は、${t}。」`;
    if (all.length && !all.includes(VAG) && (!b.rl || Math.random() < .5)) {
      const e = `${n}: ${st.length ? st.map(i => STN[i]).join('、') : '固有種ではない'}。`;
      if (ok) { if (!st.length) return; const m = STN[rnd(st)]; return tf(b, ask(SAY(m)), true, e) }
      // ×は、同じ種類の区分（渡りどうし、分布どうし）の、当てはまらないもの。固有種でない例には「日本固有種である」
      const s1 = st.some(i => season(STN[i])), r1 = st.some(i => region(STN[i])); if (s1 && MIXED.has(n)) return;
      const k = all.includes(end) ? 0 : rnd(STN.map((x, i) => i).filter(i => !all.includes(i) && (s1 && season(STN[i]) || r1 && region(STN[i])))); if (k === undefined) return;
      return tf(b, ask(SAY(STN[k])), false, e);
    }
    const safe1 = !b.rl && SAFE.has(b); if (!b.rl && !safe1) return;
    if (safe1) return tf(b, ask('環境省レッドリストで絶滅危惧種（Ⅰ類・Ⅱ類）とされる'), false, `${n}は、環境省レッドリストの絶滅危惧種ではありません。`);
    const N1 = b.rl === 'CR+EN' ? '絶滅危惧Ⅰ類（CR+EN）' : RLN[b.rl]; if (!N1) return; const R0 = RLS[b.rs], ref = [R0.name, R0.url], e = `${n}は${N1}（${R0.name.replace(/（.*/, '')}）。`;
    if (b.rl === 'CR+EN' || Math.random() < .4) { if (ok === (b.rl === 'NT')) return; return tf(b, ask('環境省レッドリストで絶滅危惧種（Ⅰ類・Ⅱ類）とされる'), ok, e, { ref, w: ok ? .4 : 1 }) }
    const c = ok ? b.rl : rnd(LVR.filter(x => x !== b.rl)); return tf(b, ask(`環境省レッドリストで、${RLN[c]}とされる`), ok, e, { ref, w: .7 });
  };
  // 国内の自然分布（北海道・本州・四国・九州）。南西諸島などの島は問わない
  const RG = { 北: '北海道', 本: '本州', 四: '四国', 九: '九州' }, rs = a => [...a].map(c => RG[c]).join('、') + (a.length === 1 ? 'だけ' : ''), PAT = new Map();
  for (const t of SP) if (t.ar && t.jp) PAT.set(t.ar, (PAT.get(t.ar) || 0) + 1);
  const region4 = b => {
    const n = short(b), ok = Math.random() < .5, full = b.ar === '北本四九', e = `${n}は${rs(b.ar)}。北海道・本州・四国・九州だけについての答えです。ほかの島にもいることがあります。`;
    if (Math.random() < .5) {
      const gap = a => [...'北本四九'].filter(c => a.includes(c) !== b.ar.includes(c)).length, a = ok ? b.ar : pick([...PAT.keys()].filter(a => a !== b.ar), x => Math.sqrt(PAT.get(x)) / gap(x)); if (!a) return;
      return tf(b, `次の文は、○か×か？「北海道・本州・四国・九州のうち、${n}が自然分布するのは、${a === '北本四九' ? '4つ全部' : rs(a)}である。」`, ok, e, { w: full && ok ? .7 : 1.2 });
    }
    const c = rnd([...'北本四九'].filter(x => b.ar.includes(x) === ok)); if (!c || c === '北' && /エゾ|キタ/.test(n)) return;
    return tf(b, `次の文は、○か×か？「${n}は、${RG[c]}に自然分布する。」`, ok, e, { w: full ? .4 : 1.2 });
  };
  // 共通問題は、先に分野を選ぶ。2級動物でも植物、藻類、菌類が出るので、合わせて3分の1ほどにする（割合は受験者の記録からの目安）
  const CG = { 植物: 20, 藻類と原生生物: 8, 菌類: 5, 地質年代とバイオーム: 6, 形態: 13, 生態と進化: 13, 分類の基本: 11, 学名: 10, 標本とタイプ: 10, 法律と保全: 8, 大分類: 10 };
  const general = () => { const l = COM.filter(c => !recent.includes(c.q)), gs = [...new Set((l.length ? l : COM).map(c => c.g))], g = pick(gs, x => CG[x] || 5), c = rnd((l.length ? l : COM).filter(c => c.g === g)); return c && { q: c.q, a: 0, c: mix([c.a, ...c.n].map((t, i) => ({ i, t, s: '' }))), f: null, w: 1, e: c.e, ref: c.ref, k: '共通', g: c.g, ar: '共通問題' } };
  const tier = t => lawQ(t) ? '法令種' : t.jp ? '国内' : '世界', TW = new Map();
  // 「おまかせ」の種の重み: 分類群ごとに、法令種・国内・世界の割合をTIERに近づける
  const tierW = pool => { if (!TW.has(pool)) { const n = {}; for (const t of pool) { const a = area.get(t.id) + tier(t); n[a] = (n[a] || 0) + 1 } TW.set(pool, new Map(pool.map(t => [t.id, TIER[tier(t)] * 200 / n[area.get(t.id) + tier(t)]]))) } return TW.get(pool) };
  // 問いの文が同じでも、法令と分布は答えの種が違えば別の問題とみなす
  const key = (x, cat) => x.q + (x.photo || '') + (cat === '法令' || cat === '分布' || cat === '生息' ? '/' + x.a : '');
  let recent = [], past = [];   // past: 最近出した問題の分類群
  // 分類群の重み。最近出しすぎたものを下げ、少ないものを上げて、偏りや連続をならす
  const areaW = (a, o, cat) => {
    const base = x => o.even ? 1 : AREA[x] || .001, all = [...o.areas].reduce((s, x) => s + base(x), 0) || 1;
    const want = base(a) / all * past.length, got = past.filter(x => x === a).length;
    return base(a) * (MEAN[cat] ? MEAN[cat][a] : 1) * ((want + 1) / (got + 1)) ** 2 * (past[past.length - 1] === a && o.areas.size > 2 ? .35 : 1);
  };
  /* o.pool: 出題範囲の種, o.kind: 'mix'か種類名, o.even: 分類群の重みを使わない */
  // 狭い範囲では問題がすぐ尽きるので、作れないときは「最近出した問題」を忘れ、それでもだめなら種類の制限をゆるめる
  const make = o => { for (const n of [40, 10, 2, 0]) { if (n < 40) { if (recent.length <= n && n) continue; recent = n ? recent.slice(-n) : [] } const q = make1(o); if (q) return q } return make1({ ...o, all: 1 }) };
  const make1 = o => {
    if (o.tiers) { const w = tierW(o.pool); wt = t => w.get(t.id) ?? .02 } else wt = () => 1;
    if (o.from) { const f = o.from; ok = t => f.has(t.id) } else ok = () => true;
    const pool = o.pool.filter(t => !t.rare), ids = new Set(pool.map(t => t.id)); if (!pool.length) return null;
    // 範囲に科が1つしかないときの「何科？」のように、答えがいつも同じになる種類は出さない
    const one = l => pool.every(t => k(t, l) === k(pool[0], l)), dull = o.even && !o.all ? ['門', '綱', '目', '科'].filter(one) : []; if (dull.includes('科')) dull.push('記述', '特徴');
    const gp = GROUP[o.kind], gl = gp && gp.filter(c => !dull.includes(c)), kinds = gp ? (gl.length ? gl : gp) : o.kind && o.kind !== 'mix' ? [o.kind] : Object.keys(CAT).filter(c => (c !== '写真' || o.photo) && (c !== '共通' || o.common) && !dull.includes(c));
    for (let turn = 0; turn < 12; turn++) {
      const cat = pick(kinds, c => kinds.length === 1 ? 1 : CAT[c]); if (!cat) return null;
      if (cat === '共通') { const x = general(); if (!x) return null; recent.push(x.q); if (recent.length > 40) recent.shift(); return x }
      const by = {}; for (const t of pool) if (cat !== '写真' || !t.np) (by[area.get(t.id)] ||= []).push(t); o.areas = new Set(Object.keys(by));
      const cand = [], lawOf = {}, lawW = {};
      for (let i = 0; i < 60; i++) {
        const ar = pick(Object.keys(by), a => areaW(a, o, cat)); if (!ar) break;
        const b = cat === '法令' || cat === '分布' || cat === '生息' || cat === '特徴' ? pick((lawOf[ar] ||= by[ar].filter(cat === '法令' ? lawQ : cat === '生息' ? t => t.ar : cat === '特徴' ? hasMB : t => t.rl || t.st || SAFE.has(t))), cat === '法令' ? lawWt(lawW[ar] ||= {}, lawOf[ar]) : sw) : pick(by[ar], sw); if (!b) continue;
        const x = cat === '生態' ? trait(ids) : cat === '特徴' ? feature(b) : cat === '記述' ? write(b) : cat === '写真' ? photo(b) : cat === '法令' ? listed(b, pool) : cat === '識別' ? tell(ids) : cat === '生息' ? region4(b) : cat === '分布' ? where(b) : cat === '学名' ? sci(b, pool) : cat === '近縁' ? near(b, pool) :
          pick([same, odd, which], f => f === same ? 5 : f === odd ? 3 : cat === '属' ? .8 : cat === '綱' ? 1.2 : 2.5)(cat, b, pool);
        if (x && x.w > 0 && !recent.includes(key(x, cat))) { x.ar = area.get(x.b || x.photo || x.c.find(c => c.i === x.a).r); cand.push(x) }
      }
      // 先に分類群を決め、その中から問題を選ぶ（作りやすい分類群に偏らないように）
      const best = {}; for (const c of cand) best[c.ar] = Math.max(best[c.ar] || 0, c.w);
      const ar = pick(Object.keys(best), a => areaW(a, o, cat) * Math.min(1, best[a])), x = ar && pick(cand.filter(c => c.ar === ar), c => c.w); if (!x || (x.w < .1 && turn < 11)) continue;
      recent.push(key(x, cat)); if (recent.length > 40) recent.shift();
      past.push(x.ar); if (past.length > 20) past.shift(); x.k = cat; if (!x.tf) x.c = mix(x.c); return x;
    }
    return null;
  };
  const norm = v => kata(v.toLowerCase()).replace(/\s/g, '').replace(/科$/, '');
  const judge = (q, v) => { const f = M.get(q.a); return [norm(short(f)), norm(f.sci), norm(M.get(q.b)?.pf || f.sci)].includes(norm(v)) };
  // 前に間違えた問題のうち、今は出していない形のもの
  const old = q => (GROUP.二者択一.includes(q.k) && !q.tf) || (q.k === '学名' && M.has(q.a) && !named(M.get(q.a))) || q.k === '共通' ? !COM.some(c => c.q === q.q) : q.k === '法令' && (/次のどれに指定/.test(q.q) || !LAW.some((l, i) => asked(i) && q.q.includes(l.name)) || /条件付|国際希少/.test(q.q));
  return { make, judge, old, tier, giveaway, areas: Object.keys(AREA).filter(a => a !== '植物'), cats: Object.keys(CAT), groups: GROUP, has, alike, area };
};
})(typeof window === 'undefined' ? globalThis : window);
