// node tests/quiz.mjs  出題エンジンの検査: 正解が1つに決まるか、名前だけで分かる問題が多すぎないか
import fs from 'node:fs'; import assert from 'node:assert'; import '../docs/quiz.js';
const j = f => JSON.parse(fs.readFileSync(new URL('../docs/' + f, import.meta.url)));
const T = j('taxa.json'), RN = j('ranks.json'), TR = j('traits.json'), Z = Quiz(T, RN, TR);
const M = new Map(T.map(t => [t.id, t])), LV = { 門: 1, 綱: 2, 目: 3, 科: 4, 属: 5 }, A = T.filter(t => t.cls && t.rank === '種' && t.cls[0] === 'Animalia');
const N = +process.argv[2] || 3000, cnt = {}, ar = {}, sample = {}; let easy = 0, trap = 0, lev = 0;
for (let i = 0; i < N; i++) {
  const q = Z.make({ pool: A, kind: 'mix' }); assert(q); cnt[q.k] = (cnt[q.k] || 0) + 1; ar[Z.area.get(T.find(t => t.parent === q.f).id)] = (ar[Z.area.get(T.find(t => t.parent === q.f).id)] || 0) + 1;
  (sample[q.k] ||= []).push(q.q + ' [' + q.c.map(c => (c.i === q.a ? '◎' : '') + c.t.split('（')[0]).join('/') + ']');
  for (const c of q.c) assert(M.get(c.r)?.rank === '種', q.q); if (q.b) assert(M.get(q.b).rank === '種');
  if (q.in) { assert(Z.judge(q, M.get(q.a).ja)); continue }
  assert.equal(q.c.length, 4); assert.equal(new Set(q.c.map(c => c.i)).size, 4, q.q); assert.equal(new Set(q.c.map(c => c.t)).size, 4, q.q); assert.equal(q.c.filter(c => c.i === q.a).length, 1);
  if (LV[q.k]) { lev++; const g = c => M.get(c.i)?.cls?.[LV[q.k]];
    if (/と同じ/.test(q.q)) { const b = A.find(t => t.ja === q.q.split('と同じ')[0]), v = b.cls[LV[q.k]]; assert.deepEqual(q.c.filter(c => g(c) === v).map(c => c.i), [q.a], q.q);
      const n = b.ja.split('（')[0]; if (Z.giveaway(n, M.get(q.a).ja.split('（')[0], q.c.filter(c => c.i !== q.a).map(c => c.t.split('（')[0])) || Z.alike(n, M.get(q.a).ja.split('（')[0]) && !q.c.some(c => c.i !== q.a && Z.alike(n, c.t.split('（')[0]))) easy++; if (q.c.some(c => c.i !== q.a && Z.alike(n, c.t.split('（')[0]))) trap++ }
    if (/属さない|違うもの/.test(q.q)) { const v = q.c.filter(c => c.i !== q.a).map(g); assert.equal(new Set(v).size, 1); assert.notEqual(g(q.c.find(c => c.i === q.a)), v[0]) } }
}
const pc = o => Object.fromEntries(Object.entries(o).sort((a, b) => b[1] - a[1]).map(([k, v]) => [k, (v / N * 100).toFixed(1) + '%']));
console.log(pc(cnt), pc(ar), '名前だけで分かる', (easy / lev * 100).toFixed(1) + '%', '名前が紛らわしい誤答あり', (trap / lev * 100).toFixed(1) + '%');
assert(easy / lev < .05);
for (const kind of Z.cats) for (const pool of [A.filter(t => t.cls[2] === 'Aves'), A.filter(t => t.cls[1] === 'Mollusca'), T.filter(t => t.rank === '種' && t.cls[0] === 'Plantae')]) for (let i = 0; i < 20; i++) { const q = Z.make({ pool, kind, even: 1 }); if (q && !q.in) assert.equal(q.c.length, 4) }
if (process.argv[3]) for (const k in sample) console.log('\n' + k + '\n' + sample[k].slice(0, +process.argv[3]).join('\n'));
console.log('OK');
