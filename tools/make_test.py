# テスト版（ボス戦・台の確認用）を作る。index.html は変えずに、写しを「テスト版_ボス確認.html」として作る。
# ・記録の保存先を本番と分ける（ehabumi_menko_TEST）。本番の記録には触れない
# ・画面の左上に「テスト」の箱を出し、ボタンで記録を「エハブミオウガが出ていて、まだ勝っていない」状態にする
# 使い方：python tools/make_test.py （index.html を直したら、もう一度実行して作り直す）
# 配布版（build_release.py）には入らない
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'index.html')
OUT = os.path.join(ROOT, 'テスト版_ボス確認.html')

PANEL = r'''
<!-- ===== テスト版だけの箱（tools/make_test.py が足す。本番の index.html には無い） ===== -->
<style>
#testBox{position:fixed;left:6px;top:6px;z-index:99999;background:rgba(120,0,0,.92);color:#fff;border:2px solid #ffcc80;border-radius:10px;
  padding:6px 8px;font:bold 12px/1.4 sans-serif;max-width:250px;box-shadow:0 3px 10px rgba(0,0,0,.5)}
#testBox b{display:block;font-size:13px;margin-bottom:3px;cursor:pointer}
#testBox.min{padding:3px 7px;opacity:.85}
#testBox.min b{margin:0;font-size:11px}
#testBox button{display:block;width:100%;margin:3px 0;padding:5px 6px;font:bold 12px sans-serif;border-radius:6px;border:1px solid #ffcc80;background:#fff3e0;color:#5d1a00;cursor:pointer;text-align:left}
#testBox small{display:block;font-weight:normal;opacity:.9}
#testBox.min button,#testBox.min small{display:none}
</style>
<div id="testBox"><b id="testHead">テスト版（記録は本番と別）▾</b>
  <small>ボタンを2回押すと、テスト用の記録を作り直して始め直します。</small>
  <button data-t="0">① オウガが出た・まだ挑んでいない<small>最初の勝負は途中で引き返す流れ</small></button>
  <button data-t="1">② 引き返した後・封じるメンコ5枚<small>理不尽を封じて本番の勝負ができる</small></button>
  <button data-t="2">③ 引き返した後・封じるメンコ無し<small>理不尽がよく起こる勝負</small></button>
  <button data-t="3">④ オウガに勝った後（ゲームクリア）<small>ボス戦ですべての台を選べるか見る</small></button>
  <button data-t="9">テスト用の記録を消す</button>
</div>
<script>
(function(){
  const box = document.getElementById('testBox');
  const head = document.getElementById('testHead');
  const label = () => { head.textContent = box.classList.contains('min') ? 'テスト版 ▸（押すと開く）' : 'テスト版（記録は本番と別）▾'; };
  head.onclick = () => { box.classList.toggle('min'); label(); };
  if (STORE.getItem(SAVE_KEY)) box.classList.add('min');   // テスト用の記録を作った後は、遊ぶ邪魔にならないよう畳んでおく
  label();
  function make(kind){
    const d = today(), s = freshSave();
    s.wallet = 50000;
    s.record = { win: 10, lose: 0, draw: 0 }; s.karuta = { win: 10, lose: 0, draw: 0 }; s.sqRecord = { win: 10, lose: 0, draw: 0 };
    s.oppRec = {};
    mobs().forEach(o => { s.oppRec[o.id] = { first: d, last: null, match: [2, 0, 0], karuta: [2, 0, 0], sq: [2, 0, 0], boss: [0, 0, 0] }; });
    const done = BOSS_ORDER.slice(0, kind === 3 ? 4 : 3);
    done.forEach(id => { s.oppRec[id] = { first: d, last: null, match: [0, 0, 0], karuta: [0, 0, 0], sq: [0, 0, 0], boss: [1, 0, 0] }; });
    s.boss = { cleared: Object.fromEntries(done.map(id => [id, d])), told: BOSS_ORDER.slice() };
    s.tablesOpen = done.map(rewardTableOf).filter(Boolean).map(t => t.id);
    if (kind >= 1) s.boss.ogreRetreat = d;
    if (kind === 3){ s.boss.clear = d; s.boss.sealSeen = true; TABLES.forEach(t => { if (!BASE_TABLE_IDS.includes(t.id) && !s.tablesOpen.includes(t.id)) s.tablesOpen.push(t.id); }); }
    if (kind === 1){
      ['ego', 'ego', 'ego', 'oshi_ogre', 'oshi_ogre'].forEach(k => {
        const m = genMenko({ from: TT`テスト版で用意したメンコ（${d}）` }); m.skill = k; m.skill2 = null; s.stock.push(m);
      });
    }
    STORE.setItem(SAVE_KEY, JSON.stringify(s));
    location.reload();
  }
  // 確かめの窓（confirm）は、出ないブラウザ（内蔵ブラウザなど）があるので使わない。同じボタンをもう一度押したら実行する
  let armed = null, armT = 0;
  const btns = [...box.querySelectorAll('button[data-t]')];
  btns.forEach(b => b.dataset.label = b.innerHTML);
  const disarm = () => { armed = null; clearTimeout(armT); btns.forEach(x => { x.innerHTML = x.dataset.label; x.style.background = ''; }); };
  btns.forEach(b => b.onclick = e => {
    e.stopPropagation();
    const t = +b.dataset.t;
    if (armed !== b){
      disarm(); armed = b;
      b.innerHTML = (t === 9 ? 'もう一度押すと、テスト用の記録を消す' : 'もう一度押すと、この状態で始め直す') + '<small>（本番の記録は消えません。5秒で元に戻る）</small>';
      b.style.background = '#ffe082';
      armT = setTimeout(disarm, 5000);
      return;
    }
    disarm();
    if (t === 9){ STORE.removeItem(SAVE_KEY); location.reload(); return; }
    make(t);
  });
})();
</script>
'''


def main():
    s = open(SRC, encoding='utf-8', newline='').read()
    nl = '\r\n' if '\r\n' in s else '\n'
    a = "const SAVE_KEY = 'ehabumi_menko_v1';"
    assert s.count(a) == 1, 'SAVE_KEY が見つからない'
    s = s.replace(a, "const SAVE_KEY = 'ehabumi_menko_TEST';   // テスト版：本番（ehabumi_menko_v1）とは別に保存する")
    # 前の作りの記録を写す処理は、テスト版では動かさない
    b = "(function(){ try { const old = STORE.getItem('menko_proto_v1');"
    assert s.count(b) == 1, '古い記録を写す処理が見つからない'
    s = s.replace(b, "(function(){ return; try { const old = STORE.getItem('menko_proto_v1');")
    t = s.find('<title>'); e = s.find('</title>')
    s = s[:t] + '<title>【テスト版】' + s[t + 7:]
    i = s.rfind('</body>')
    assert i > 0, '</body> が見つからない'
    s = s[:i] + PANEL.replace('\n', nl) + s[i:]
    open(OUT, 'w', encoding='utf-8', newline='').write(s)
    print('作った：', OUT)


if __name__ == '__main__':
    main()
