"""wiki_check.html の画面写真を読み、data/wiki.psv を作る。使い方: python3 tools/wiki_read.py 画像"""
import json, sys, pathlib
from PIL import Image
R = pathlib.Path(__file__).resolve().parent.parent
T = [t for t in json.loads((R/'docs/taxa.json').read_text('utf8')) if t['rank'] in ('種', '亜種') or t.get('ssp')]
im = Image.open(sys.argv[1]).convert('L'); amb = 0; F = []
for i in range(len(T) * 3):
    x, y = i % 120 * 4 + 1, i // 120 * 4 + 1; v = sum(im.getpixel((x + a, y + b)) for a in (0, 1) for b in (0, 1)) / 4
    amb += 60 < v < 195; F.append(int(v < 128))
G = [F[i:i+3] for i in range(0, len(F), 3)]
print('種', len(T), '記事', sum(g[0] for g in G), '写真', sum(g[1] for g in G), '英語写真', sum(g[2] for g in G), 'あいまい', amb)
O = {k: [t['ja'] for t, g in zip(T, G) if f(g)] for k, f in {'記事なし': lambda g: not g[0], '写真なし': lambda g: not g[1] and not g[2]}.items()}
(R/'data/wiki.psv').write_text('# Wikipediaの調査（2026-12-30）。記事なし=日本語版に記事がない種。写真なし=日本語版にも英語版にも自由に使える写真がない種。tools/wiki_check.html と wiki_read.py で作る\n' + ''.join(f'{k}|{x}\n' for k, v in O.items() for x in v), 'utf8')
