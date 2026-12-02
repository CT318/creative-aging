# -*- coding: utf-8 -*-
"""旬常週曆・封面（老印刷 A 做舊風格，和第一週同一套字體、配色、紙色、紋理）。

第三版（CEO 回饋）：
  左欄（x 11～80 mm）所有內容水平置中：「民國」在上、大「116」＋「年」、細線、「二月」；左下兩行說明（同內頁字體字級，置中）。
  右：水彩（prep_cover.py；上緣 13 mm、下緣 89 mm），「台北」放在水彩下方右側，做成細外框字：
      墨藍描邊＋紙色填色。Chrome 的文字描邊會多輸出一層 Type3 重複文字，所以「台北」改成向量外框路徑（inline SVG，
      由 fontTools 從源流明體 Heavy 取字形），在 Affinity 是一組路徑，不是可編輯文字。
圖片路徑：prep_cover.py 的 COVER_IMAGE，或 `python prep_cover.py <圖片路徑>`。
執行：python prep_cover.py → python build_cover.py。不影響第一週與乾淨版。
"""
from PIL import Image
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
import build as B
import build_letterpress as LPB
import texture

OUT = B.OUT / '老印刷' / '封面'
X0 = B.X0
INK, PAPER = B.INK, B.PAPER
LP = LPB.L

INTRO = ['台北是四面環山的盆地，淡水河從城西流過。', '老街、廟宇與摩天大樓，在這座城市裡並存。']  # 只寫城市事實；暫定，待國文老師定稿

# ---------------- 封面版面（mm／pt，裁切線座標）----------------
C = dict(
    col_x0=X0, col_x1=80.0,                 # 左欄範圍；內容在這個寬度內置中
    # 第四版：全部靠左（左邊界 11 mm）；標題組與兩行說明朝中間收攏，左欄整組垂直置中（字頂約 21.6、說明字底約 88 mm）
    roc_size=12, roc_top=21.2,              # 民國
    year_size=80, year_top=26.6, year_ls=-0.04,  # 116（第五版字距 −0.01 → −0.04em）
    nian_size=14, nian_gap=1.5,             # 年：接在 116 右側，字底對齊；「116＋年」整組置中
    nian_left=55.8, nian_top=43.8,  # 第五版：「6」右緣 53.6 → 「年」與 6 間距約 2.5 mm          # 由實測 116 的字框算出（116 右緣約 63.5、字底 39.6 mm）
    rule_top=52.0, rule_w=60.0,             # 細線
    month_size=30, month_top=55.5,          # 二月
    intro_top=78.1,                         # 兩行說明（字體字級同內頁，位置往上收）
    city_size=56, city_ls=0.14,             # 台北（外框字；第四版以右下角為錨點放大）
    city_right=209.0, city_bottom=87.8,  # 第五版：字底對齊左邊說明最後一行字底（87.9 mm）     # 右對齊水彩右緣，字底＝下緣留白 13 mm
    city_stroke_pt=0.5,                     # 描邊 0.5 pt ≈ 0.18 mm
)
TEXTURE = B.BUILD / '封面印刷紋理層_v2.png'
TEXTURE_RECTS = [(-3, 100, -3, 113)]   # 只蓋左欄；「台北」外框字不加紋理
PT = 25.4 / 72


def city_svg():
    """「台北」轉成向量外框路徑（mm 座標的 inline SVG）。"""
    font = TTFont(B.TTF / f"{LPB.LP['cjk'][900]}.ttf")
    upm = font['head'].unitsPerEm
    gs, cmap, hmtx = font.getGlyphSet(), font.getBestCmap(), font['hmtx']
    size = C['city_size'] * PT                  # em（mm）
    s = size / upm
    ls = C['city_ls'] * size
    paths, x = [], 0.0
    chars = '台北'
    for i, ch in enumerate(chars):
        g = cmap[ord(ch)]
        pen = SVGPathPen(gs)
        gs[g].draw(TransformPen(pen, (s, 0, 0, -s, x, 0)))   # y 向下
        paths.append(pen.getCommands())
        x += hmtx[g][0] * s + (ls if i < len(chars) - 1 else 0)
    # 實際墨的範圍（取字框 ascender/descender 不準，直接用 glyf 外框）
    xs, ys = [], []
    glyf = font['glyf']
    xx = 0.0
    for i, ch in enumerate(chars):
        g = cmap[ord(ch)]
        gl = glyf[g]
        xs += [xx + gl.xMin * s, xx + gl.xMax * s]
        ys += [-gl.yMax * s, -gl.yMin * s]
        xx += hmtx[g][0] * s + (ls if i < len(chars) - 1 else 0)
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    sw = C['city_stroke_pt'] * PT
    pad = sw
    w, h = x1 - x0 + 2 * pad, y1 - y0 + 2 * pad
    left = C['city_right'] - (x1 - x0) - pad
    top = C['city_bottom'] - (y1 - y0) - pad
    d = ' '.join(paths)
    return (f'<svg class="abs" style="left:{left:.3f}mm;top:{top:.3f}mm;width:{w:.3f}mm;height:{h:.3f}mm" '
            f'viewBox="{x0 - pad:.4f} {y0 - pad:.4f} {w:.4f} {h:.4f}" xmlns="http://www.w3.org/2000/svg">'
            # city_solid（全月預覽用）：實心墨藍、放在紋理層下面（一起做舊）；預設＝第五版細外框字
            + (f'<path d="{d}" fill="{INK}"/></svg>' if C.get('city_solid') else
               f'<path d="{d}" fill="{PAPER}" stroke="{INK}" stroke-width="{sw:.4f}" stroke-linejoin="round"/></svg>'))


def html(v):
    fonts = ''.join([B.css_font('NSerif', B.TTF / f'{f}.ttf').replace("}", f"font-weight:{w};}}", 1)
                     for w, f in LPB.LP['cjk'].items()] + [B.css_font('Num', LPB.LP['num'])])
    W, H = B.TRIM_W + 2 * B.BLEED, B.TRIM_H + 2 * B.BLEED
    cx0, cw = C['col_x0'], C['col_x1'] - C['col_x0']
    return f'''<!doctype html><html lang="zh-Hant-TW"><head><meta charset="utf-8"><title>旬常 封面 民國116年二月</title>
<style>
{fonts}
@page {{ size:{W}mm {H}mm; margin:0; }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html,body {{ width:{W}mm; height:{H}mm; background:{PAPER};
  -webkit-print-color-adjust:exact; print-color-adjust:exact; overflow:hidden; }}
.bg {{ position:absolute; left:0; top:0; width:{W}mm; height:{H}mm; }}
.trim {{ position:absolute; left:{B.BLEED}mm; top:{B.BLEED}mm; width:{B.TRIM_W}mm; height:{B.TRIM_H}mm; }}
.abs {{ position:absolute; }}
.ctr {{ position:absolute; left:{cx0}mm; white-space:nowrap; color:{INK}; }}  /* 第四版：靠左 */
.roc {{ top:{C['roc_top']}mm; font:600 {C['roc_size']}pt/1 'NSerif'; letter-spacing:0.5em; }}
.year {{ top:{C['year_top']}mm; margin-left:-2.9mm; font:400 {C['year_size']}pt/1 'Num'; letter-spacing:{C['year_ls']}em; }}
.nian {{ left:{C['nian_left']}mm; top:{C['nian_top']}mm; font:600 {C['nian_size']}pt/1 'NSerif'; color:{INK}; }}
.rule {{ left:{cx0}mm; top:{C['rule_top']}mm; width:{C['rule_w']}mm; height:0; border-top:{LP['rule_thin']}pt solid {INK}; }}
.month {{ top:{C['month_top']}mm; margin-left:-0.4mm; font:900 {C['month_size']}pt/1 'NSerif'; letter-spacing:0.08em; }}
.intro {{ top:{C['intro_top']}mm; font:{LP['intro_weight']} {LP['intro_size']}pt/1.8 'NSerif'; }}
</style></head><body>
<img class="bg" src="{(B.BUILD / v['bg']).as_uri()}" alt="">
<div class="trim">
  <div class="ctr roc">民國</div>
  <div class="ctr year">116</div>
  <div class="abs nian">年</div>
  <div class="abs rule"></div>
  <div class="ctr month">二月</div>
  <div class="ctr intro">{'<br>'.join(INTRO)}</div>
</div>
{'<div class="trim">' + city_svg() + '</div>' if C.get('city_solid') else ''}
<img class="bg" src="{C.get('texture', TEXTURE).as_uri()}" alt="">
{'' if C.get('city_solid') else '<div class="trim">' + city_svg() + '</div>'}
</body></html>'''


VARIANTS = {'main': dict(name='封面_老印刷A_做舊', bg='封面底圖_main.png')}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    texture.main(out=TEXTURE, bands=[], area_x1=105.0, rects=TEXTURE_RECTS)
    for v in VARIANTS.values():
        B.render(v, out_dir=OUT, html_fn=html)
    for suffix in ['_預覽.png', '_預覽_標示.png']:
        src = OUT / f'封面_老印刷A_做舊{suffix}'
        (OUT / f'封面{suffix}').write_bytes(src.read_bytes())
        src.unlink()
    a = Image.open(OUT / '封面_預覽.png')
    w1 = Image.open(B.OUT / '老印刷' / '第一週_老印刷A_做舊_預覽.png')
    gap = 40
    c = Image.new('RGB', (a.width, a.height * 2 + gap), (255, 255, 255))
    c.paste(a, (0, 0))
    c.paste(w1, (0, a.height + gap))
    c.save(OUT / '封面與第一週_並排.png', dpi=(300, 300))
    print('done')


if __name__ == '__main__':
    main()
