# 配布版（ネットもサーバーも無しで、index.html をダブルクリックするだけで遊べるもの）を作る。
#   python tools/build_release.py [出力先フォルダ]
# 出力先（省略時は作業場の「エハブミ面子勝負_配布版」）にフォルダと zip を作る。
# 入れるのは遊ぶのに要るものだけ：index.html（絵柄・背景は埋め込み済み）と img/full（画像帳の元画像）。
import os
import re
import shutil
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # エハブミ面子勝負/
WORK = os.path.dirname(os.path.dirname(ROOT))                          # Claude作業場/
NAME = 'エハブミ面子勝負_配布版'
COPY = ['index.html', 'img/full']

README = """エハブミ面子勝負＋かるた～menko+karuta～ 配布版（Ver.{no}　制作日 {ver}）

■ 遊び方
1. この zip を好きな場所に展開（解凍）してください。
2. フォルダの中の index.html をダブルクリックすると、ブラウザでゲームが始まります。
   （Chrome または Edge をおすすめします。インターネットにつながっていなくても遊べます）
3. 最初に「はじめる」を押すと、遊び方が出ます。タイトル画面の「遊び方」でいつでも見られます。

■ 注意
- フォルダの中のファイルは動かしたり消したりしないでください（img/full に画像帳の元の画像が入っています）。
- 遊んだ記録（メンコ・お金・勝ち負け・集めた絵柄）は、そのブラウザの中に保存されます。
  ブラウザが違うと、記録は別々になります。
- 記録の控えを取ったり、別のパソコンやブラウザへ移したりする時は、
  タイトル画面の「記録の控え・引っ越し」で、記録をファイルに書き出して、移した先で読み込んでください。
- 「エハブミさん情報・各種リンク」と「結果をつぶやく」は、インターネットにつながっている時だけ使えます。
- スマホでは zip の中の index.html を開けない場合があります。

制作：町忍侍べるじゃマン（berujaman）
"""


def main():
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(WORK, NAME)
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    ver = re.search(r"const GAME_VERSION = '([^']+)'", html).group(1)
    no = re.search(r"const GAME_VER_NO = '([^']+)'", html).group(1)
    # 画像帳が読む元画像が、全部そろっているか確かめる
    need = sorted(set(re.findall(r'img/full/[A-Za-z0-9_]+\.webp', html)))
    missing = [p for p in need if not os.path.exists(os.path.join(ROOT, p))]
    if missing:
        raise SystemExit('元画像が足りません：' + ', '.join(missing) + '（tools/make_images.py を実行してください）')

    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(out)
    for rel in COPY:
        src, dst = os.path.join(ROOT, rel), os.path.join(out, rel)
        if os.path.isdir(src):
            shutil.copytree(src, dst)
        else:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
    with open(os.path.join(out, 'はじめにお読みください.txt'), 'w', encoding='utf-8-sig', newline='\r\n') as f:
        f.write(README.format(ver=ver, no=no))

    zpath = out + '.zip'
    if os.path.exists(zpath):
        os.remove(zpath)
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
        for base, _, files in os.walk(out):
            for fn in files:
                full = os.path.join(base, fn)
                z.write(full, os.path.join(NAME, os.path.relpath(full, out)))
    size = sum(os.path.getsize(os.path.join(b, f)) for b, _, fs in os.walk(out) for f in fs)
    print(f'Ver.{no}（制作日 {ver}）：{out}（{size // 1024} KB）と {zpath}（{os.path.getsize(zpath) // 1024} KB）を作りました。元画像 {len(need)} 枚')


if __name__ == '__main__':
    main()
