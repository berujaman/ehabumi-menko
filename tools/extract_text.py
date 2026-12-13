# -*- coding: utf-8 -*-
"""英語化の準備：ゲームの中の日本語の文を、1つの表（TSV）に書き出す。

  python tools/extract_text.py
  → メンコ企画/英語化準備/文の一覧.tsv（Excel やスプレッドシートで開ける）

列：番号／種類／日本語（辞書の見出し）／英語（空欄）／出てくる行
  種類  HTML …… HTML に直接書いてある文（ボタンの名前など）
        文   …… TT('…') の文
        差込 …… TT`…${x}…` の文。{0} {1} の所に数や名前が入る。英語でも {0} を残して並べ替えてよい
同じ文が何か所かにある時は1行にまとめる。英語の列を埋めた表から、あとで I18N.en を作る想定。
"""
import sys, os, re, csv
from html.parser import HTMLParser
sys.path.insert(0, os.path.dirname(__file__))
import jstext as J

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, '..', 'index.html')
OUT_DIR = os.path.normpath(os.path.join(HERE, '..', '..', '英語化準備'))
src = open(P, encoding='utf-8', newline='').read()
rows = {}  # 見出し → [種類, 行のリスト]


def add(key, kind, line):
    if kind == 'HTML':   # HTML の文は前後の空白を除いて引く（applyLangToPage と同じ）。TT の文は空白も含めてそのまま
        key = key.strip()
    if not key or not J.JP.search(key):
        return
    r = rows.setdefault(key, [kind, []])
    if line not in r[1]:
        r[1].append(line)


# HTML に直接書いてある文（<script> と <style> の外）
class H(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.skip += 1
        for k, v in attrs:
            if k in ('title', 'aria-label') and v:
                add(v, 'HTML', self.getpos()[0])

    def handle_endtag(self, tag):
        if tag in ('script', 'style'):
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            add(data, 'HTML', self.getpos()[0])


H().feed(src.replace('\r\n', '\n'))

def cook(t):
    # JavaScript の \n \' \u3042 などを、実際の文字に直す（TT が受け取る形と同じにする）
    return re.sub(r'\\(u\{[0-9a-fA-F]+\}|u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|.)', lambda m: {
        'n': '\n', 't': '\t', 'r': '\r', '0': '\0'}.get(m.group(1), chr(int(m.group(1).strip('u{}x'), 16)) if m.group(1)[0] in 'ux' and len(m.group(1)) > 1 else m.group(1)), t, flags=re.S)


# TT の印の付いた文
unmarked = []
for l in J.all_lits(src):
    if not l.own_jp(src):
        continue
    line = J.line_of(src, l.start)
    if not J.is_marked(src, l):
        unmarked.append((line, l.text(src)[:40]))
        continue
    if l.kind == 'tpl':
        key = cook(J.tpl_key(src, l).replace('\r\n', '\n'))   # `...` の中の改行は JavaScript では \n だけになる
        add(key, '差込' if '{0}' in key else '文', line)
    else:
        add(cook(l.text(src)[1:-1]), '文', line)

os.makedirs(OUT_DIR, exist_ok=True)
out = os.path.join(OUT_DIR, '文の一覧.tsv')
order = {'HTML': 0, '文': 1, '差込': 2}
items = sorted(rows.items(), key=lambda kv: (min(kv[1][1]), order[kv[1][0]]))
with open(out, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f, delimiter='\t', lineterminator='\r\n')
    w.writerow(['番号', '種類', '日本語（辞書の見出し）', '英語', '出てくる行'])
    for i, (k, (kind, lines)) in enumerate(items, 1):
        w.writerow([i, kind, k.replace('\n', '\\n'), '', ' '.join(map(str, lines))])
print('書き出した文：', len(items), '→', out)
print('  内訳：', {k: sum(1 for v in rows.values() if v[0] == k) for k in order})
if unmarked:
    print('印が付いていない日本語の文字列：', len(unmarked))
    for u in unmarked[:10]:
        print('  ', *u)
