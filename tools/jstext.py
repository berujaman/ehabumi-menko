# -*- coding: utf-8 -*-
"""英語化の準備：index.html の <script> の中の文字列を拾う道具（mark_text.py と extract_text.py が使う）。

JavaScript をざっくり字句に分けて、'...' "..." `...` の文字列の位置を返す。
コメント・正規表現の中は文字列として数えない。`...${ ... }...` の中の文字列も拾う。
"""
import re

JP = re.compile(r'[　-〿぀-ヿ一-鿿＀-￯]')
ID_CHAR = re.compile(r'[\w$]')
REGEX_PREV = set('(,=:[!&|?{};+-*%<>~^')
REGEX_KW = ('return', 'typeof', 'case', 'in', 'of', 'delete', 'void', 'throw', 'new', 'else', 'do', 'yield', 'await')


class Lit:
    def __init__(self, start, end, kind, depth):
        self.start, self.end, self.kind, self.depth = start, end, kind, depth  # end は閉じ記号の次

    def text(self, src):
        return src[self.start:self.end]

    def has_jp(self, src):
        return bool(JP.search(self.text(src)))

    def own_jp(self, src):
        # `...${ }...` は、${ } の中を除いた自分の部分に日本語があるか（中の文には別に印が付く）
        return bool(JP.search(tpl_key(src, self) if self.kind == 'tpl' else self.text(src)))


def script_ranges(src):
    """<script> の中身の (開始, 終了) を返す"""
    out = []
    for m in re.finditer(r'<script>(.*?)</script>', src, re.S):
        out.append((m.start(1), m.end(1)))
    return out


def _prev_sig(src, i, lo):
    j = i - 1
    while j >= lo and src[j] in ' \t\r\n':
        j -= 1
    return j


def _regex_allowed(src, i, lo):
    j = _prev_sig(src, i, lo)
    if j < lo:
        return True
    c = src[j]
    if c in REGEX_PREV:
        return True
    if ID_CHAR.match(c):
        k = j
        while k >= lo and ID_CHAR.match(src[k]):
            k -= 1
        return src[k + 1:j + 1] in REGEX_KW
    return False


def scan(src, lo, hi):
    """lo..hi の JavaScript から文字列の一覧を返す（Lit のリスト）"""
    lits = []
    i = lo
    stack = []  # テンプレートの ${ } の中の { の深さ
    tpl_start = []  # 入れ子のテンプレートの開始位置

    def read_template(i):
        # i は ` の次。` か ${ まで読む。戻り値：(位置, '`' or '${')
        while i < hi:
            c = src[i]
            if c == '\\':
                i += 2
                continue
            if c == '`':
                return i + 1, '`'
            if c == '$' and src[i + 1] == '{':
                return i + 2, '${'
            i += 1
        raise ValueError('テンプレートが閉じていない')

    while i < hi:
        c = src[i]
        if c in ' \t\r\n':
            i += 1
            continue
        if c == '/' and src[i + 1] == '/':
            i = src.index('\n', i) if '\n' in src[i:hi] else hi
            continue
        if c == '/' and src[i + 1] == '*':
            i = src.index('*/', i + 2) + 2
            continue
        if c in '\'"':
            j = i + 1
            while src[j] != c:
                if src[j] == '\\':
                    j += 1
                if src[j] == '\n':
                    raise ValueError(f'文字列が行をまたいでいる：{i}')
                j += 1
            lits.append(Lit(i, j + 1, 'str', len(stack)))
            i = j + 1
            continue
        if c == '`':
            tpl_start.append(i)
            i, how = read_template(i + 1)
            if how == '`':
                lits.append(Lit(tpl_start.pop(), i, 'tpl', len(stack)))
            else:
                stack.append(0)
            continue
        if c == '/' and _regex_allowed(src, i, lo):
            j = i + 1
            cls = False
            while True:
                d = src[j]
                if d == '\\':
                    j += 2
                    continue
                if d == '\n':
                    raise ValueError(f'正規表現が行をまたいでいる：{i}')
                if cls:
                    if d == ']':
                        cls = False
                elif d == '[':
                    cls = True
                elif d == '/':
                    break
                j += 1
            j += 1
            while j < hi and ID_CHAR.match(src[j]):
                j += 1
            i = j
            continue
        if stack:
            if c == '{':
                stack[-1] += 1
            elif c == '}':
                if stack[-1] == 0:
                    stack.pop()
                    i, how = read_template(i + 1)
                    if how == '`':
                        lits.append(Lit(tpl_start.pop(), i, 'tpl', len(stack)))
                    else:
                        stack.append(0)
                    continue
                stack[-1] -= 1
        i += 1
    if stack:
        raise ValueError('テンプレートの ${ が閉じていない')
    return lits


def all_lits(src):
    out = []
    for lo, hi in script_ranges(src):
        out += scan(src, lo, hi)
    return sorted(out, key=lambda l: l.start)


def is_marked(src, lit):
    """すでに TT の印が付いているか"""
    if lit.kind == 'tpl':
        return src[lit.start - 2:lit.start] == 'TT' and not ID_CHAR.match(src[lit.start - 3])
    return src[lit.start - 3:lit.start] == 'TT(' and not ID_CHAR.match(src[lit.start - 4]) and src[lit.end:lit.end + 1] == ')'


def is_object_key(src, lit, lo):
    """{ '名前': 値 } のような、オブジェクトの名前の側か"""
    j = _prev_sig(src, lit.start, lo)
    k = lit.end
    while k < len(src) and src[k] in ' \t\r\n':
        k += 1
    return j >= lo and src[j] in '{,' and src[k] == ':'


def is_tagged(src, lit):
    """すでに別の関数が付いたテンプレート（String.raw`...` など）か"""
    return lit.kind == 'tpl' and (ID_CHAR.match(src[lit.start - 1]) or src[lit.start - 1] in ')]')


def line_of(src, pos):
    return src.count('\n', 0, pos) + 1


def tpl_key(src, lit):
    """`第${n}勝負` → 第{0}勝負（TT が辞書を引く時と同じ形）"""
    body = src[lit.start + 1:lit.end - 1]
    parts, n, i, depth, buf = [], 0, 0, 0, ''
    # ${ } を {0} {1} … に置き換える（中の入れ子も含めて丸ごと）
    out = ''
    while i < len(body):
        if body[i] == '\\':
            out += body[i:i + 2]
            i += 2
            continue
        if body.startswith('${', i):
            d, j = 1, i + 2
            # 中の文字列・テンプレートは scan に任せず、簡単に括弧の深さだけ数える
            while d:
                ch = body[j]
                if ch in '\'"`':
                    q = ch
                    j += 1
                    while body[j] != q:
                        if body[j] == '\\':
                            j += 1
                        elif q == '`' and body.startswith('${', j):
                            dd, j = 1, j + 2
                            while dd:
                                if body[j] == '{':
                                    dd += 1
                                elif body[j] == '}':
                                    dd -= 1
                                j += 1
                            continue
                        j += 1
                elif ch == '{':
                    d += 1
                elif ch == '}':
                    d -= 1
                j += 1
            out += '{%d}' % n
            n += 1
            i = j
            continue
        out += body[i]
        i += 1
    return out
