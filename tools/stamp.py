"""docs/index.html に、読み込むファイルの版の印を書き込む。docs/ を変えたら最後に実行する。 python tools/stamp.py"""
import hashlib, re
from pathlib import Path
D = Path(__file__).resolve().parent.parent/'docs'
def stamp(): return hashlib.sha256(b''.join((D/f).read_bytes() for f in ('quiz.js', 'taxa.json', 'ranks.json', 'traits.json', 'laws.json', 'study.json', 'desc.json'))).hexdigest()[:8]
if __name__ == '__main__':
    p = D/'index.html'; s, n = re.subn(r"\?v=[0-9a-f]{8}", '?v=' + stamp(), p.read_text('utf8')); assert n == 1; p.write_text(s, 'utf8'); print(stamp())
