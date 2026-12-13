# -*- coding: utf-8 -*-
"""英語化の準備：index.html の <script> の中の日本語の文字列に TT の印を付ける。

  '次の勝負へ'        → TT('次の勝負へ')
  `第${n}勝負`        → TT`第${n}勝負`

TT は今の言葉（LANG）の辞書を引き、無ければ元の日本語をそのまま返す。
LANG は 'ja' のままなので、ゲームの見た目と動きは変わらない。
何度実行しても、印の付いた所には二重に付けない。新しく文を足した時にもう一度実行すればよい。

使い方：python tools/mark_text.py        （書き換える）
        python tools/mark_text.py --dry  （数えるだけ）
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import jstext as J

P = os.path.join(os.path.dirname(__file__), '..', 'index.html')
src = open(P, encoding='utf-8', newline='').read()
lo = J.script_ranges(src)[0][0]
ins = []  # (位置, 差し込む文字)
skipped = []
n = 0
unmark = 0
for l in J.all_lits(src):
    if J.is_marked(src, l) and not l.own_jp(src):
        # 自分の部分に日本語が無い文（中の ${ } だけが日本語）は印を外す
        unmark += 1
        if l.kind == 'tpl':
            ins.append((l.start - 2, -2))
        else:
            ins.append((l.end, -1)); ins.append((l.start - 3, -3))
        continue
    if not l.own_jp(src) or J.is_marked(src, l):
        continue
    if J.is_object_key(src, l, lo) or J.is_tagged(src, l):
        skipped.append(l)
        continue
    n += 1
    if l.kind == 'tpl':
        ins.append((l.start, 'TT'))
    else:
        ins.append((l.end, ')'))
        ins.append((l.start, 'TT('))
for l in skipped:
    print('印を付けられない所（名前の側など）：', J.line_of(src, l.start), l.text(src)[:40])
print('新しく印を付ける文字列：', n, '／印を外す文字列：', unmark)
if '--dry' in sys.argv:
    sys.exit()
out = src
for pos, s in sorted(ins, key=lambda x: -x[0]):
    out = out[:pos] + s + out[pos:] if isinstance(s, str) else out[:pos] + out[pos - s:]   # 数は、その位置から消す字数（負の数）
# 念のため：付け直した後に、印の無い日本語の文字列が残っていないか（名前の側を除く）
left = [l for l in J.all_lits(out) if l.own_jp(out) and not J.is_marked(out, l)]
assert len(left) == len(skipped), ('印の付け漏れ', len(left))
open(P, 'w', encoding='utf-8', newline='').write(out)
