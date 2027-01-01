"""くわしい説明がまだない種を、読む順に docs/tmp_desc.json へ書き出す。read_wiki.html と一緒に一時的に置いて使う（終わったら両方消す）。
   python tools/desc_queue.py [出す数]"""
import json, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
T = json.loads((R/'docs/taxa.json').read_text('utf8')); D = json.loads((R/'docs/desc.json').read_text('utf8'))
V = ['Amphibia', 'Mammalia', 'Reptilia', 'Aves', 'Actinopterygii', 'Insecta']
# 読んだが書かなかった種（記事が属や目の全体の話、飼育の話が中心、種としての記述が少ない、など）
SKIP = set('イヌ（オオカミ） イエネコ カイウサギ（アナウサギ） グッピー トミヨ マドボタル（クロマドボタル） ノミ（ヒトノミ） オオシオカラトンボ モンカゲロウ カミムラカワゲラ クサカゲロウ（ヤマトクサカゲロウ） マボヤ ヒグマ ヒバサンショウウオ シコクトガリネズミ ダイトウオオコウモリ クチバテングコウモリ オキナワオオコウモリ アジアコジネズミ（コジネズミ） イヘヤトカゲモドキ マダラトカゲモドキ クメトカゲモドキ オビトカゲモドキ タイワンスジオ アカガシラカラスバト ハハジマメグロ オーストンオオアカゲラ オリイヤマガラ オガサワラカワラヒワ カオグロガビチョウ ミナミトミヨ エゾトミヨ チワラスボ イシガキヒグラシ ダイトウヒメハルゼミ オキナワマルバネクワガタ オガサワラゼミ モンスズメバチ バイ カワヒバリガイ シオマネキ ナガタニシ コガタカワシンジュガイ オオタニシ ヒト アカノドカルガモ キヅタアメリカムシクイ シベリアアオジ カオグロアメリカムシクイ アメリカイソシギ カエデチョウ ズグロチャキンチョウ クロノビタキ ズアオホオジロ オーストラリアセイタカシギ リュウキュウサンショウクイ ヨーロッパムナグロ オニハダカ ニューギニアウナギ ババガレイ ウツセミカジカ クジャクスズメダイ アンコウ イヌノシタ ムロアジ ナメラハギ ベニボタル クロイワツクツク オオシマゼミ ヤエヤマクマゼミ クギヌキハサミムシ リュウキュウジュウサンホシチビオオキノコムシ イワサキゼミ マンマルコガネ コガタスズメバチ イヌノミ アオオサムシ ハマベハサミムシ ナミヒラタカゲロウ カラスヤンマ フタモンアシナガバチ コマルハナバチ ホソヒラタアブ チビクワガタ フデヒメヒラタアブ エルモンヒラタカゲロウ マダラチビコメツキ ハラジロカツオブシムシ（カツオブシムシ） ホウジャク スジアカクマゼミ キオビホオナガスズメバチ（ホオナガスズメバチ） ツマグロスズメバチ（ツマゲスズメバチ） フタスジモンカゲロウ オオヤマカワゲラ エンマムシ センブリ ヤエヤマニイニイ ミヤコニイニイ クロイワニイニイ クロスズメバチ ガガンボモドキ ゴミムシ キタカタグロミドリカスミカメ チャイロスズメバチ リュウキュウアブラゼミ オキナワヒメハルゼミ イワサキヒメハルゼミ ウシアブ エダナナフシ ナナフシモドキ（ナナフシ）'.split())
def key(t):
    k = t['cls'][2]; ani = t['cls'][0] == 'Animalia'
    return (not t.get('jp'), not ani, not t.get('com'), 'rare' in t, not t.get('law') and not t.get('rl'), V.index(k) if k in V else 9, t['id'])
S = sorted((t for t in T if t['rank'] == '種' and 'na' not in t and str(t['id']) not in D and t['ja'] not in SKIP), key=key)
if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    (R/'docs/tmp_desc.json').write_text(json.dumps([[t['id'], t['ja'], t.get('wt') or t.get('wiki') or t['ja'].split('（')[0]] for t in S[:n]], ensure_ascii=False), 'utf8')
    print('残り', len(S)); print('、'.join(t['ja'] for t in S[:n]))
