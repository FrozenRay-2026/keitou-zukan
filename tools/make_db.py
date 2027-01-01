"""docs/taxa.json → db/keitou.sqlite （標準ライブラリだけで動く）  python tools/make_db.py"""
import json, sqlite3
from pathlib import Path
R = Path(__file__).resolve().parent.parent
def build(path=R/'db/keitou.sqlite'):
    rows = json.loads((R/'docs/taxa.json').read_text('utf8')); parent = {r['id']: r['parent'] for r in rows}
    path = Path(path); path.parent.mkdir(exist_ok=True); path.unlink(missing_ok=True)
    con = sqlite3.connect(path)
    con.executescript('''
    CREATE TABLE taxon(id INTEGER PRIMARY KEY, parent_id INTEGER REFERENCES taxon(id), rank TEXT NOT NULL,
      ja TEXT NOT NULL, sci TEXT NOT NULL, note TEXT NOT NULL, alt TEXT NOT NULL, ncbi_family TEXT, checked TEXT, wiki TEXT, tier TEXT, domestic INTEGER, subspecies INTEGER, en TEXT, pos INTEGER NOT NULL);
    CREATE TABLE law(id INTEGER PRIMARY KEY, name TEXT NOT NULL, act TEXT NOT NULL, source TEXT NOT NULL, url TEXT NOT NULL);
    CREATE TABLE taxon_law(taxon_id INTEGER NOT NULL REFERENCES taxon(id), law_id INTEGER NOT NULL REFERENCES law(id), note TEXT NOT NULL, PRIMARY KEY(taxon_id, law_id));
    CREATE INDEX taxon_parent ON taxon(parent_id, pos);
    CREATE TABLE classification(taxon_id INTEGER PRIMARY KEY REFERENCES taxon(id), kingdom TEXT, phylum TEXT, class TEXT, "order" TEXT, family TEXT, genus TEXT, species TEXT);
    CREATE TABLE rank_name(sci TEXT PRIMARY KEY, ja TEXT NOT NULL, note TEXT NOT NULL);
    CREATE TABLE closure(ancestor INTEGER NOT NULL, descendant INTEGER NOT NULL, depth INTEGER NOT NULL,
      PRIMARY KEY(ancestor, descendant)) WITHOUT ROWID;
    CREATE INDEX closure_desc ON closure(descendant, depth);''')
    con.executemany('INSERT INTO law VALUES(?,?,?,?,?)', [(i, x['name'], x['law'], x['ref'], x['url']) for i, x in enumerate(json.loads((R/'docs/laws.json').read_text('utf8')))])
    for n, r in enumerate(rows):
        con.execute('INSERT INTO taxon VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', (r['id'], r['parent'], r['rank'], r['ja'], r['sci'], r.get('note', ''), '/'.join(r.get('alt', [])), r.get('ncbi_family'), r.get('checked'), r.get('wiki'), *((('法令種' if 'law' in r else '国内' if r.get('jp') else '世界'), r.get('jp', 0), r.get('ssp', 0), r.get('en')) if r['rank'] == '種' else (None,) * 4), n))
        for k, *v in r.get('law', []): con.execute('INSERT INTO taxon_law VALUES(?,?,?)', (r['id'], k, v[0] if v else ''))
        if r['rank'] == '種': con.execute('INSERT INTO classification VALUES(?,?,?,?,?,?,?,?)', (r['id'], *r['cls'], r['sci']))
        a, d = r['id'], 0
        while a is not None: con.execute('INSERT INTO closure VALUES(?,?,?)', (a, r['id'], d)); a, d = parent[a], d + 1
    con.executemany('INSERT INTO rank_name VALUES(?,?,?)', [(k, *v) for k, v in json.loads((R/'docs/ranks.json').read_text('utf8')).items()])
    con.execute('CREATE TABLE about(key TEXT PRIMARY KEY, value TEXT NOT NULL)')
    con.executemany('INSERT INTO about VALUES(?,?)', [('license', 'CC BY-SA 4.0 https://creativecommons.org/licenses/by-sa/4.0/'), ('source', 'https://github.com/FrozenRay-2026/keitou-zukan'),
      ('attribution', 'NCBI Taxonomy / JMdict (EDRDG, https://www.edrdg.org/edrdg/licence.html) / 日本語版Wikipedia の記事の執筆者 / 環境省 / 国土交通省 ほか。一覧は THIRD_PARTY.md')])
    con.commit(); con.close(); return len(rows)
if __name__ == '__main__': print(build(), '件を登録しました')
