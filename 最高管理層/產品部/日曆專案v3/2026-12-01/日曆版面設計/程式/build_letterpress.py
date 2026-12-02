# -*- coding: utf-8 -*-
"""旬常週曆・第一週「老印刷」第二版（CEO 2026-12-01：從老印刷版繼續，調穩重心）。

輸出到 輸出/老印刷/：
  A 做舊版   第一週_老印刷A_做舊.pdf／_預覽.png／_預覽_標示.png（紙紋底圖＋印刷紋理層＋紅色套色錯位）
  B 原色平塗 第一週_老印刷B_平塗.pdf／…（同版面同字體，無任何做舊）
  （第二版的 B 版與 AB 對照圖已移到 輸出/老印刷/舊版/）
soft proof 由 cmyk_check.py 產生。

共用 build.py 的資料（日期、文字、顏色）與輸出流程，只換版面（LP_CSS）。乾淨版不受影響。
"""
from PIL import Image
import build as B

OUT = B.OUT / '老印刷'
X0, COL = B.X0, B.COL
INK, FAINT, ACCENT, PAPER = B.INK, B.FAINT, B.ACCENT, B.PAPER
# 第四版：灰色改單色 K70（只用 K 一個版印，細字不會套不準）；螢幕色＝Japan Color 2011 的 K70
SOFT = '#7E7F7F'

# ---------------- 老印刷第二版版面（mm／pt）----------------
L = dict(
    month_size=66, month_top=15.3, month_ls=-0.01,        # 二月：放大、字距收緊
    week_size=13, week_weight=600, week_ls=0.18,           # 第一週：加重、與「月」字底對齊
    week_left=47.0, week_top=33.5,
    # 第三版（CEO 選 A）：文武線刪掉上方粗線，只留原本下方 0.4 pt 細線（位置不變 40.95 mm）；二月＋第一週整組下移 1.2 mm
    rule_top=40.95, rule_thin=0.4,
    cols_top=44.4, wd_size=10.5, wd_weight=600, note_size=9, note_weight=600,  # 第四版：星期列與節日小字加大加重
    d_gap=3.0, d_size=27, note_gap=1.6,
    theme_top=75.4, theme_size=15, num_size=16,
    intro_top=83.9, intro_size=9, intro_weight=500,
)


def html(v):
    fonts = ''.join([B.css_font('NSerif', B.TTF / f'{f}.ttf').replace("}", f"font-weight:{w};}}", 1)
                     for w, f in v['cjk'].items()] + [B.css_font('Abril', v['num'])])
    cols = []
    for i, (wd, (d, cur, note, red, *rest)) in enumerate(zip(B.WEEKDAYS, B.DAYS)):  # 第 5 欄（選填）＝節日小字是否紅色
        wd_cls = 'wd red' if i == 0 else 'wd'
        d_cls = 'd' + ('' if cur else ' prev') + (' red' if red else '')
        n_cls = 'note' + (' red' if (rest[0] if rest else red) else '')
        cols.append(f'<div class="col" style="left:{X0 + i * COL:.2f}mm">'
                    f'<div class="{wd_cls}">{wd}</div><div class="{d_cls}">{d}</div>'
                    f'<div class="{n_cls}">{note}</div></div>')
    bg = (B.BUILD / v['bg']).as_uri()
    tex = f'<img class="bg" src="{(B.BUILD / v["texture"]).as_uri()}" alt="">' if v['texture'] else ''
    W, H = B.TRIM_W + 2 * B.BLEED, B.TRIM_H + 2 * B.BLEED
    return f'''<!doctype html><html lang="zh-Hant-TW"><head><meta charset="utf-8"><title>旬常 二月第一週 老印刷</title>
<style>
{fonts}
@page {{ size:{W}mm {H}mm; margin:0; }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html,body {{ width:{W}mm; height:{H}mm; background:{PAPER};
  -webkit-print-color-adjust:exact; print-color-adjust:exact; overflow:hidden; }}
.bg {{ position:absolute; left:0; top:0; width:{W}mm; height:{H}mm; }}
.trim {{ position:absolute; left:{B.BLEED}mm; top:{B.BLEED}mm; width:{B.TRIM_W}mm; height:{B.TRIM_H}mm; }}
.abs {{ position:absolute; }}
.month {{ left:{X0 - 1.0}mm; top:{L['month_top']}mm; font:900 {L['month_size']}pt/1 'NSerif'; color:{INK}; letter-spacing:{L['month_ls']}em; }}
.week {{ left:{X0 + L['week_left']}mm; top:{L['week_top']}mm; font:{L['week_weight']} {L['week_size']}pt/1 'NSerif'; color:{INK}; letter-spacing:{L['week_ls']}em; }}
.rule {{ left:{X0}mm; top:{L['rule_top']}mm; width:{COL * 7}mm; height:0; border-top:{L['rule_thin']}pt solid {INK}; }}
.col {{ position:absolute; top:{L['cols_top']}mm; width:{COL}mm; text-align:center; }}
.wd {{ font:{L['wd_weight']} {L['wd_size']}pt/1 'NSerif'; color:{SOFT}; }}
.d {{ margin-top:{L['d_gap']}mm; font:400 {L['d_size']}pt/1 'Abril'; color:{INK}; }}
.note {{ margin-top:{L['note_gap']}mm; height:3.4mm; font:{L['note_weight']} {L['note_size']}pt/1 'NSerif'; color:{SOFT}; letter-spacing:0.08em; margin-right:-0.08em; }}
.prev {{ color:{FAINT}; }}
.red {{ color:{ACCENT}; }}
.theme {{ left:{X0}mm; top:{L['theme_top']}mm; font:600 {L['theme_size']}pt/1 'NSerif'; color:{INK}; letter-spacing:0.06em; }}
.theme .num {{ font:400 {L['num_size']}pt/1 'Abril'; letter-spacing:0.02em; margin-left:0.6mm; }}
.intro {{ left:{X0}mm; top:{L['intro_top']}mm; font:{L['intro_weight']} {L['intro_size']}pt/1.8 'NSerif'; color:{INK}; white-space:nowrap; }}
{v['extra']}</style></head><body>
<img class="bg" src="{bg}" alt="">
<div class="trim">
  <div class="abs month">{B.MONTH}</div>
  <div class="abs week">{B.WEEK}</div>
  <div class="abs rule"></div>
  {''.join(cols)}
  <div class="abs theme">{B.THEME_A}<span class="num">{B.THEME_B}</span></div>
  <div class="abs intro">{'<br>'.join(B.INTRO)}</div>
</div>
{tex}
</body></html>'''


LP = dict(cjk={400: 'GenRyuMin2TC-R', 500: 'GenRyuMin2TC-M', 600: 'GenRyuMin2TC-SB', 900: 'GenRyuMin2TC-H'},
          num=B.FONTS / 'OldStandard-Bold.ttf')
VARIANTS = {
    'A': dict(LP, name='第一週_老印刷A_做舊', bg='底圖_老印刷.png', texture='印刷紋理層.png',
              # 套色錯位：紅色那一層整體往右上偏約 0.2 mm（向量）
              extra='.red { position:relative; left:0.22mm; top:-0.18mm; }\n'),
    'B': dict(LP, name='第一週_老印刷B_平塗', bg='底圖_含出血.png', texture=None, extra=''),
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import otf2ttf, texture
    otf2ttf.main()
    texture.main()
    import sys
    keys = sys.argv[1:] or ['A']  # 第三版起只更新 A；B 平塗版停在第二版（舊版/）
    for v in (VARIANTS[k] for k in keys):
        B.render(v, out_dir=OUT, html_fn=html)
    print('done')


if __name__ == '__main__':
    main()
