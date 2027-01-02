// node tests/quiz.mjs  出題エンジンの検査: 正解が1つに決まるか、名前だけで分かる問題が多すぎないか
import fs from 'node:fs'; import assert from 'node:assert'; import '../docs/quiz.js';
const j = f => JSON.parse(fs.readFileSync(new URL('../docs/' + f, import.meta.url)));
const T = j('taxa.json'), RN = j('ranks.json'), TR = j('traits.json'), LAW = j('laws.json'), ST = j('study.json'), Z = Quiz(T, RN, TR, LAW, ST);
const M = new Map(T.map(t => [t.id, t])), LV = { 門: 1, 綱: 2, 目: 3, 科: 4, 属: 5 }, A = T.filter(t => t.cls && t.rank === '種' && t.cls[0] === 'Animalia');
// 特徴の○×: ○は説明のまま、×は1か所だけ違う文
const RG = { 北海道: '北', 本州: '本', 四国: '四', 九州: '九' }, sh = t => t.ja.split('（')[0];
const tfOK = q => {
  const b = M.get(q.b), n = sh(b), s = q.q.match(/「(.*)」$/)[1], yes = q.a === 'o'; assert.deepEqual(q.c.map(c => c.i), ['o', 'x']); assert(!b.rare, q.q);
  if (q.k === '特徴') { const f = [b, M.get(b.parent)].find(t => q.q.startsWith(`次の${sh(t)}の説明は`)), m = ST.mb[f.id]; assert(m, q.q); assert.equal(s, yes ? f.note : f.note.replace(m[0], m[1]), q.q); assert.equal(s === f.note, yes, q.q) }
  else if (q.k === '識別') { const g = ST.sim[q.sim].m, own = g.find(x => x[0] === b.id)[1]; assert(g.some(x => x[1] === s), q.q); assert.equal(s === own, yes, q.q); assert(yes || !s.includes(n), q.q) }
  else if (q.k === '生息') { const a = s.match(/自然分布するのは、(.*)である。$/), one = s.match(/は、(..?.)に自然分布する。$/); if (a) assert.equal((a[1] === '4つ全部' ? '北本四九' : a[1].replace('だけ', '').split('、').map(x => RG[x]).join('')) === b.ar, yes, q.q); else assert.equal(b.ar.includes(RG[one[1]]), yes, q.q) }
  else if (q.k === '分布') { const st = (b.st || []).map(i => ST.st[i]);
    if (/絶滅危惧種（Ⅰ類・Ⅱ類）/.test(s)) assert.equal(!!b.rl && b.rl !== 'NT', yes, q.q);
    else if (/レッドリスト/.test(s)) assert.equal(s.match(/（(CR|EN|VU|NT)）/)[1] === b.rl, yes, q.q);
    else { const key = ['日本固有種', '北海道だけ', '対馬だけ', '南西諸島だけ', '小笠原諸島だけ', '琵琶湖', '有明海', '夏鳥', '冬鳥', '旅鳥'].find(x => s.slice(n.length).includes(x)); assert(key, q.q); assert.equal(st.some(x => x[0] !== '（' && x.includes(key)), yes, q.q) } }
  else assert.fail(q.k); return q.a };
const N = +process.argv[2] || 3000, tc = {}, cnt = {}, ar = {}, sample = {}; const t0 = Date.now(); let easy = 0, trap = 0, lev = 0;
for (let i = 0; i < N; i++) {
  const q = Z.make({ pool: A, kind: 'mix', tiers: 1, common: 1 }); assert(q); if (typeof q.a === 'number' && M.get(q.a)?.rank === '種') { const t = Z.tier(M.get(q.a)); tc[t] = (tc[t] || 0) + 1 } cnt[q.k] = (cnt[q.k] || 0) + 1; ar[q.ar] = (ar[q.ar] || 0) + 1;
  (sample[q.k] ||= []).push(q.q + ' [' + q.c.map(c => (c.i === q.a ? '◎' : '') + c.t.split('（')[0]).join('/') + ']');
  if (q.k === '共通') { assert.equal(q.c.length, 4); const o = ST.com.find(c => c.q === q.q); assert.equal(q.c.find(c => c.i === q.a).t, o.a); continue }
  if (q.tf) { tfOK(q); continue }
  for (const c of q.c) assert(M.get(c.r)?.rank === '種', q.q); if (q.b) assert(M.get(q.b).rank === '種');
  assert(!/に指定されているものはどれ/.test(q.q) || q.c.every(c => c.i === q.a || M.get(c.i).com), q.q); assert(q.k !== '写真' || !q.c.some(c => M.get(c.i)?.np), q.q); assert(!q.c.some(c => c.i === c.r && M.get(c.i)?.rare), q.q); assert(!Z.old(q), q.q);
  if (q.k === '法令') { const l = LAW.map((x, i) => [x.name, i]).filter(x => q.q.includes(x[0])).sort((a, b) => b[0].length - a[0].length)[0]?.[1], has = c => (M.get(c.i)?.law || []).some(x => x[0] === l);
    assert(!q.c.some(c => (M.get(c.i)?.law || []).some(x => x[0] === l && /^地域指定/.test(x[1] || ''))), q.q);
    if (/ものはどれ/.test(q.q)) { const neg = /いないもの/.test(q.q); assert.deepEqual(q.c.filter(c => has(c) !== neg).map(c => c.i), [q.a], q.q) } else { const b = M.get(q.b); assert.deepEqual(q.c.filter(c => b.law.some(x => 'L' + x[0] === c.i)).map(c => c.i), [q.a], q.q) } }
  if (q.in) { assert(Z.judge(q, M.get(q.a).ja)); continue }
  assert.equal(q.c.length, 4); assert.equal(new Set(q.c.map(c => c.i)).size, 4, q.q); assert.equal(new Set(q.c.map(c => c.t)).size, 4, q.q); assert.equal(q.c.filter(c => c.i === q.a).length, 1);
  if (LV[q.k]) { lev++; const g = c => M.get(c.i)?.cls?.[LV[q.k]];
    if (/と同じ/.test(q.q)) { const b = A.find(t => t.ja === q.q.split('と同じ')[0]), v = b.cls[LV[q.k]]; assert.deepEqual(q.c.filter(c => g(c) === v).map(c => c.i), [q.a], q.q);
      const n = b.ja.split('（')[0]; if (Z.giveaway(n, M.get(q.a).ja.split('（')[0], q.c.filter(c => c.i !== q.a).map(c => c.t.split('（')[0])) || Z.alike(n, M.get(q.a).ja.split('（')[0]) && !q.c.some(c => c.i !== q.a && Z.alike(n, c.t.split('（')[0]))) easy++; if (q.c.some(c => c.i !== q.a && Z.alike(n, c.t.split('（')[0]))) trap++ }
    if (/属さない|違うもの/.test(q.q)) { const v = q.c.filter(c => c.i !== q.a).map(g); assert.equal(new Set(v).size, 1); assert.notEqual(g(q.c.find(c => c.i === q.a)), v[0]) } }
}
const pc = o => Object.fromEntries(Object.entries(o).sort((a, b) => b[1] - a[1]).map(([k, v]) => [k, (v / N * 100).toFixed(1) + '%']));
console.log(pc(cnt), pc(ar), tc, (Date.now() - t0) / N + 'ms/問', '名前だけで分かる', (easy / lev * 100).toFixed(1) + '%', '名前が紛らわしい誤答あり', (trap / lev * 100).toFixed(1) + '%');
assert(easy / lev < .05);
for (const kind of Z.cats) for (const pool of [A.filter(t => t.cls[2] === 'Aves'), A.filter(t => t.cls[1] === 'Mollusca'), T.filter(t => t.rank === '種' && t.cls[0] === 'Plantae')]) for (let i = 0; i < 20; i++) { const q = Z.make({ pool, kind, even: 1 }); if (q && !q.in) assert.equal(q.c.length, q.tf ? 2 : 4) }
// 科が変わった魚も出す。新旧どちらの科名で考えても、正解は1つ
{ const sh = t => t.ja.split('（')[0], nw = t => sh(M.get(t.parent)), od = t => t.pf || nw(t), P = A.filter(t => t.pf); let np = 0, ol = 0;
  for (let i = 0; i < 4000; i++) { const q = Z.make({ pool: i % 2 ? P : A, kind: '科', tiers: 1 }); if (!q) continue;
    const b = M.get(q.b) || M.get(q.a), X = q.c.map(c => [c.i === q.a, M.get(c.r)]);
    if (q.in) { if (b.pf) { np++; assert(Z.judge(q, b.pf) && Z.judge(q, nw(b)), q.q) } continue }
    if (/何科/.test(q.q)) { if (b.pf) np++; if (/以前は何科/.test(q.q)) { ol++; assert.equal(q.c.find(c => c.i === q.a).t, b.pf) } for (const [ok, x] of X) if (!ok) assert(![nw(x), od(x)].some(n => n === nw(b) || n === od(b)), q.q + sh(x)) }
    else if (/と同じ科/.test(q.q)) { if (b.pf) np++; for (const [ok, x] of X) ok ? assert(nw(x) === nw(b) && od(x) === od(b), q.q) : assert(![nw(x), od(x)].some(n => n === nw(b) || n === od(b)), q.q + sh(x)) }
    else if (/属さない/.test(q.q)) { const o = X.find(x => x[0])[1]; for (const [ok, x] of X) if (!ok) assert(![nw(x), od(x)].some(n => n === nw(o) || n === od(o)), q.q) } }
  assert(np > 500 && ol > 50, np + ' ' + ol); console.log('科が変わった魚の問題', np, 'うち前の科名', ol) }
// 二者択一は、○と×がほぼ半々。まとめた形式からは、その種類だけが出る
for (const kind of Z.groups.二者択一) { const n = { o: 0, x: 0 }, seen = new Set(); for (let i = 0; i < 2000; i++) { const q = Z.make({ pool: A, kind, tiers: 1 }); assert(q?.tf, kind); n[tfOK(q)]++; seen.add(q.b) } assert(Math.abs(n.o - n.x) < 400 && seen.size > 150, kind + JSON.stringify(n) + seen.size); console.log(kind + 'の○×', n, '種', seen.size) }
for (const [g, l] of Object.entries(Z.groups)) { const s = new Set(); for (let i = 0; i < 400; i++) s.add(Z.make({ pool: A, kind: g, tiers: 1 }).k); assert.deepEqual([...s].sort(), [...l].sort()) }
assert(Z.old({ k: '特徴', q: '最もよく当てはまるものはどれ？「」', a: 1 }));
if (process.argv[3]) for (const k in sample) console.log('\n' + k + '\n' + sample[k].slice(0, +process.argv[3]).join('\n'));
console.log('OK');
