# メンコ用画像フォルダの元画像を、丸いメンコ用に切り抜いて縮め、index.html に埋め込む
# 自宅の背景（メンコ用画像/自宅_和室.webp）も一緒に埋め込む
# 丸く切り抜いた絵柄は確認用に tools/preview/ にも書き出す（遊ぶ時には使わない。配布にも入れない）
# 画像帳で見る元画像（全体）は、面積をそろえて縮め、img/full/<id>.webp に書き出す（index.html には埋め込まず、見る時だけ読む）
# 使い方：python make_images.py   （切り抜く位置は images.json の crop = [中心x, 中心y, 一辺(短い辺に対する割合)]。かるたの札だけ別の位置にする絵は kcrop も書く）
import json, os, io, base64, re
from PIL import Image, ImageFilter, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', '..', 'メンコ用画像')
OUT = os.path.join(HERE, '..', 'img')
PREVIEW = os.path.join(HERE, 'preview')
os.makedirs(PREVIEW, exist_ok=True)
HTML = os.path.join(HERE, '..', 'index.html')
SIZE = 200
FULL_AREA = 480 * 360   # 元画像の面積をこれにそろえる（横長も縦長も、だいたい同じ大きさに見える）
FULL = os.path.join(OUT, 'full')
os.makedirs(FULL, exist_ok=True)
os.makedirs(OUT, exist_ok=True)
# かるたの札（縦長 3:4）用の切り抜き。images.json に kcrop = [中心x, 中心y, 高さ(元の高さに対する割合)] がある絵だけ作る
# 札の左上には字の丸が乗るので、顔がそこに来ないように決める。高さが1より大きいと絵の上下にはみ出し、はみ出た所は絵の端の色をのばしてぼかす
KW, KH = 150, 200
def kcrop(im, cx, cy, s):
    w, h = im.size; vh = s * h; vw = vh * KW / KH
    x0 = cx * w - vw / 2; y0 = cy * h - vh / 2
    if x0 >= 0 and y0 >= 0 and x0 + vw <= w and y0 + vh <= h:
        return im.crop((round(x0), round(y0), round(x0 + vw), round(y0 + vh))).resize((KW, KH), Image.LANCZOS)
    k = KH / vh; sm = im.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS)
    ox, oy = round(-x0 * k), round(-y0 * k); bot = oy + sm.height
    fill = Image.new('RGB', (KW, KH)); fill.paste(sm, (ox, oy))
    if oy > 0: fill.paste(sm.crop((0, 0, sm.width, 6)).resize((sm.width, oy + 10), Image.BILINEAR).filter(ImageFilter.GaussianBlur(14)), (ox, 0))
    if bot < KH: fill.paste(sm.crop((0, sm.height - 6, sm.width, sm.height)).resize((sm.width, KH - bot + 10), Image.BILINEAR).filter(ImageFilter.GaussianBlur(14)), (ox, bot - 10))
    mask = Image.new('L', (KW, KH), 255); d = ImageDraw.Draw(mask)
    if oy > 0: d.rectangle([0, 0, KW, oy - 1], fill=0)
    if bot < KH: d.rectangle([0, bot, KW, KH], fill=0)
    for t in range(10):
        if oy > 0: d.line([0, oy + t, KW, oy + t], fill=int(255 * t / 10))
        if bot < KH: d.line([0, bot - 1 - t, KW, bot - 1 - t], fill=int(255 * t / 10))
    sharp = Image.new('RGB', (KW, KH)); sharp.paste(sm, (ox, oy))
    return Image.composite(sharp, fill, mask)
items = json.load(open(os.path.join(HERE, 'images.json'), encoding='utf-8'))
data = []
for it in items:
    im = Image.open(os.path.join(SRC, it['file'])).convert('RGB'); w, h = im.size
    cx, cy, s = it['crop']; side = s * min(w, h)
    x0 = max(0, min(w - side, cx * w - side / 2)); y0 = max(0, min(h - side, cy * h - side / 2))
    k = (FULL_AREA / (w * h)) ** 0.5
    fw, fh = round(w * k), round(h * k)
    im.resize((fw, fh), Image.LANCZOS).save(os.path.join(FULL, it['id'] + '.webp'), 'WEBP', quality=70, method=6)
    c = im.crop((int(x0), int(y0), int(x0 + side), int(y0 + side))).resize((SIZE, SIZE), Image.LANCZOS)
    c.save(os.path.join(PREVIEW, it['id'] + '.jpg'), quality=82)
    buf = io.BytesIO(); c.save(buf, 'JPEG', quality=82)
    data.append({'id': it['id'], 'name': it['name'], 'rarity': it['rarity'], 'how': it.get('how'), 'full': f'img/full/{it["id"]}.webp', 'fw': fw, 'fh': fh, 'src': 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()})
    if it.get('kcrop'):
        kc = kcrop(im, *it['kcrop']); kc.save(os.path.join(PREVIEW, it['id'] + '_karuta.jpg'), quality=82)
        kb = io.BytesIO(); kc.save(kb, 'JPEG', quality=82); data[-1]['ksrc'] = 'data:image/jpeg;base64,' + base64.b64encode(kb.getvalue()).decode()
js = 'const PHOTO_IMAGES = ' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';'
s = open(HTML, encoding='utf-8', newline='').read()   # 改行（CRLF）をそのまま保つ
s, n = re.subn(r'/\*PHOTO_START\*/.*?/\*PHOTO_END\*/', lambda m: '/*PHOTO_START*/' + js + '/*PHOTO_END*/', s, flags=re.S)
if n != 1: raise SystemExit('index.html に /*PHOTO_START*/ … /*PHOTO_END*/ の目印がありません')
# 自宅の背景も埋め込む
hp = os.path.join(SRC, '自宅_和室.webp')
if os.path.exists(hp):
    hs = 'const HOME_BG = "data:image/webp;base64,' + base64.b64encode(open(hp, 'rb').read()).decode() + '";'
    s, n2 = re.subn(r'/\*HOME_START\*/.*?/\*HOME_END\*/', lambda m: '/*HOME_START*/' + hs + '/*HOME_END*/', s, flags=re.S)
    if n2 != 1: raise SystemExit('index.html に /*HOME_START*/ … /*HOME_END*/ の目印がありません')
open(HTML, 'w', encoding='utf-8', newline='').write(s)
# 埋め込んだ後は python tools/mark_text.py を実行する（絵の名前に TT の印を付け直す）
print(len(data), '枚を埋め込みました。合計', sum(len(d['src']) for d in data) // 1024, 'KB')
