# -*- coding: utf-8 -*-
"""全月五頁預覽（CEO 新水彩）：封面＋第一～四週，只輸出預覽 PNG 與五頁總覽。
沿用 build_letterpress.py（內頁）與 build_cover.py（封面第五版）的版面，只換底圖與文字。
不覆蓋第一週與封面正式檔。執行：python prep_month.py → python build_month.py
輸出：輸出/老印刷/全月預覽/00_封面.png、01_第一週.png～04_第四週.png、五頁總覽.png
"""
import shutil
from PIL import Image
import build as B
import build_letterpress as LPB
import build_cover as BC

OUT = B.OUT / '老印刷' / '全月預覽'
TMP = B.BUILD / 'month_tmp'

# (日期, 本月, 節日小字, 日期紅, 小字紅)。週日與國定假日日期用紅。農曆／節氣以 lunardate 與太陽黃經計算核對（2027 年）。
WEEKS = {
    'w1': dict(week='第一週', days=[('31', False, '', False), ('1', True, '', False), ('2', True, '', False),
                                  ('3', True, '', False), ('4', True, '立春', False), ('5', True, '除夕', True),
                                  ('6', True, '春節', True)],
               theme=('台北', '101'), intro=['台北101高508公尺，曾是世界最高的大樓。', '外型像一節節往上長的竹子，寓意節節高升。']),
    'w2': dict(week='第二週', days=[('7', True, '初二', True), ('8', True, '初三', True), ('9', True, '', False),
                                  ('10', True, '', False), ('11', True, '', False), ('12', True, '', False),
                                  ('13', True, '', False)],
               theme=('龍山寺', ''), intro=['艋舺龍山寺建於1738年，是台北最古老的廟宇之一。', '屋脊上的龍與燕尾，是匠師一片片拼貼的剪黏。']),
    'w3': dict(week='第三週', days=[('14', True, '', True), ('15', True, '', False), ('16', True, '', False),
                                  ('17', True, '', False), ('18', True, '', False), ('19', True, '雨水', False),
                                  ('20', True, '元宵', False, True)],
               theme=('迪化街', ''), intro=['大稻埕迪化街，百年來是南北貨與茶葉的集散地。', '街屋立面的山牆與拱窗，留著老台北的繁華。']),
    'w4': dict(week='第四週', days=[('21', True, '', True), ('22', True, '', False), ('23', True, '', False),
                                  ('24', True, '', False), ('25', True, '', False), ('26', True, '', False),
                                  ('27', True, '', False)],
               theme=('西門町', ''), intro=['西門町是台灣首個行人徒步區，熱鬧了半個世紀。', '走出捷運西門站，就能看見紅磚八角的西門紅樓。']),
}
FILES = {'cover': '00_封面.png', 'w1': '01_第一週.png', 'w2': '02_第二週.png', 'w3': '03_第三週.png', 'w4': '04_第四週.png'}


# 第四輪：第一～四週上下各一條紅色色帶（老印刷色帶）。內縮在裁切線內，不出血：
# 裁切有 ±0.5～1 mm 誤差，貼邊出血的色帶會被裁得一邊粗一邊細；內縮成「框線」比較穩，也更像老印刷品的邊框。
BAND = dict(on=False, color=B.ACCENT, width=3.5, inset=3.5)  # 試過 2.5／3.5／5 mm 與貼邊出血（見 色帶寬度比較.png），選 3.5 mm 內縮 3.5 mm   # 磚紅 #A2483A（＝強調色，CMYK 建議 C25 M85 Y85 K25）
BAND_TEX = B.BUILD / '月_色帶紋理層.png'
AGING = False   # 12-03：CEO 試印後拿掉做舊（墨色不均、缺墨白點、紅色套色錯位），印出來像印壞；紙色底圖不動


def band_css():
    if not BAND.get('on'):   # 第五輪：CEO 拿掉色帶
        return ''
    w, i = BAND['width'], BAND['inset']
    if not BAND_TEX.exists():
        BC.texture.main(out=BAND_TEX, bands=[], area_x1=223.0,
                        rects=[(-3, 223, i - 1, i + w + 1), (-3, 223, B.TRIM_H - i - w - 1, B.TRIM_H - i + 1)])
    return (f".trim::before, .trim::after {{ content:''; position:absolute; left:0; width:{B.TRIM_W}mm; height:{w}mm; background:{BAND['color']}; }}"
            f".trim::before {{ top:{i}mm; }} .trim::after {{ top:{B.TRIM_H - i - w}mm; }}"
            f"body::after {{ content:''; position:absolute; left:0; top:0; width:{B.TRIM_W + 2 * B.BLEED}mm; height:{B.TRIM_H + 2 * B.BLEED}mm;"
            f" background:url('{BAND_TEX.as_uri()}') 0 0 / 100% 100% no-repeat; }}")


FORMAL = OUT / '正式頁面'   # 第五輪：正式印刷用（每頁一頁、226×116 mm 含 3 mm 出血、文字向量、無任何標記）


def render_preview(v, html_fn, dst):
    import fitz
    TMP.mkdir(parents=True, exist_ok=True)
    B.render(v, out_dir=TMP, html_fn=html_fn)
    shutil.copyfile(TMP / f"{v['name']}_預覽.png", dst)
    FORMAL.mkdir(parents=True, exist_ok=True)
    pdf = FORMAL / (dst.stem + '.pdf')
    shutil.copyfile(TMP / f"{v['name']}.pdf", pdf)
    doc = fitz.open(pdf)
    doc[0].get_pixmap(dpi=300).save(str(FORMAL / (dst.stem + '.png')))
    doc.close()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    keep = (B.WEEK, B.DAYS, B.THEME_A, B.THEME_B, B.INTRO)
    keep_d, keep_wd = LPB.L['d_size'], LPB.L['wd_size']
    BC.texture.main(out=BC.TEXTURE, bands=[], area_x1=105.0, rects=BC.TEXTURE_RECTS)
    # 封面第三輪：真正滿版（主版 00_封面.png、備案 00_封面_備案.png）
    render_full_covers()
    for k, wk in WEEKS.items():
        B.WEEK, B.DAYS, (B.THEME_A, B.THEME_B), B.INTRO = wk['week'], wk['days'], wk['theme'], wk['intro']
        v = dict(LPB.VARIANTS['A'], name=f'月_{k}', bg=f'月_{k}.png')
        # 第二輪：第二～四週日期 23 → 20.5 pt、星期列 10.5 → 10 pt（橫筆仍約 0.10 mm）；節日小字維持 9 pt（不能再小）
        LPB.L['d_size'], LPB.L['wd_size'] = (23, 10.5) if k == 'w1' else (20.5, 10)
        # 兩位數日期在 12.2 mm 欄寬裡會互撞：全月預覽四張內頁統一改 23 pt、字距 −0.03em（第一週正式檔仍是 27 pt）
        if not AGING:
            v['texture'] = None
            v['extra'] = ''   # 原本只有紅色套色錯位一行
        v['extra'] = v['extra'] + '.d { letter-spacing:-0.03em; }' + band_css()
        render_preview(v, LPB.html, OUT / FILES[k])
    B.WEEK, B.DAYS, B.THEME_A, B.THEME_B, B.INTRO = keep
    LPB.L['d_size'], LPB.L['wd_size'] = keep_d, keep_wd
    shutil.rmtree(TMP, ignore_errors=True)
    ims = [Image.open(OUT / f) for f in FILES.values()]
    w, h = ims[0].size
    sw, sh = w // 2, h // 2
    gap = 30
    sheet = Image.new('RGB', (sw * 2 + gap * 3, sh * 3 + gap * 4), (215, 210, 200))
    pos = [(gap, gap)] + [(gap + (i % 2) * (sw + gap), gap + (1 + i // 2) * (sh + gap)) for i in range(4)]
    for im, p in zip(ims, pos):
        sheet.paste(im.resize((sw, sh), Image.LANCZOS), p)
    alt = OUT / '00_封面_備案.png'   # 第三輪：封面備案放在總覽右上空格
    if alt.exists():
        sheet.paste(Image.open(alt).resize((sw, sh), Image.LANCZOS), (gap * 2 + sw, gap))
    sheet.save(OUT / '五頁總覽.png', dpi=(150, 150))
    print('done')



# ---------------- 封面第三輪：真正滿版（主版＋備案）----------------
# 元素位置（裁切線 mm）。align='l' 以 x 為左緣，'r' 以 x 為右緣。字級維持層級：116 > 台北 > 二月 > 說明。
FULL_LAYOUTS = {
    # 第四輪：封面背面是「群山」素材，鏡像後在封面左側（x 5～140、y 9～104 mm 留給切割線）→ 資訊全部放右欄 x 145～210 mm
    'right': dict(bg='月_cover_full_right.png',
                  roc=(145.0, 11.6, 'l'), year=(145.0, 17.6, 'l', 72), nian_gap=1.6,
                  rule=(145.0, 40.4, 65.0), month=(145.0, 43.2, 'l', 26),
                  city=(145.0, 63.0, 'l', 50), intro=(143.6, 86.5, 'l'),
                  tex=[(138, 223, -3, 113)]),
    # 主版：左上「民國／116 年／細線／二月」，右上「台北」＋兩行說明（都在天空裡，101 尖塔右側留空）
    'main': dict(bg='月_cover_full_main.png',
                 roc=(11.0, 7.4, 'l'), year=(11.0, 13.6, 'l', 72), nian_gap=1.6,
                 rule=(11.0, 36.0, 34.0), month=(11.0, 38.4, 'l', 26),
                 city=(209.0, 8.8, 'r', 50), intro=(209.0, 31.0, 'r'),
                 tex=[(-3, 70, -3, 52), (130, 223, -3, 46)]),
    # 備案：「台北」在左上；「民國／116 年／二月」在右上；兩行說明放右下（字後面極輕微提亮）
    'alt': dict(bg='月_cover_full_alt.png',
                roc=(209.0, 7.4, 'r'), year=(209.0, 13.6, 'r', 72), nian_gap=1.6,
                rule=(175.0, 36.0, 34.0), month=(209.0, 38.4, 'r', 26),
                city=(11.0, 9.6, 'l', 50), intro=(209.0, 90.0, 'r'),
                tex=[(-3, 60, -3, 40), (150, 223, -3, 52), (130, 223, 84, 102)]),
}


def cover_full_html(Lf, tex_path):
    fonts = ''.join([B.css_font('NSerif', B.TTF / f'{f}.ttf').replace("}", f"font-weight:{w};}}", 1)
                     for w, f in LPB.LP['cjk'].items()] + [B.css_font('Num', LPB.LP['num'])])
    W, H = B.TRIM_W + 2 * B.BLEED, B.TRIM_H + 2 * B.BLEED
    INK = B.INK

    def pos(x, y, a):
        return (f'left:{x}mm;' if a == 'l' else f'right:{B.TRIM_W - x}mm;text-align:right;') + f'top:{y}mm;'
    rx, ry, ra = Lf['roc']
    yx, yy, ya, ysz = Lf['year']
    lx, ly, lw = Lf['rule']
    mx, my, ma, msz = Lf['month']
    cx, cy, ca, csz = Lf['city']
    ix, iy, ia = Lf['intro']
    nian = f'<span style="font:600 14pt/1 \'NSerif\';letter-spacing:0;margin-left:{Lf["nian_gap"]}mm">年</span>'
    return f'''<!doctype html><html lang="zh-Hant-TW"><head><meta charset="utf-8"><title>封面 滿版</title>
<style>
{fonts}
@page {{ size:{W}mm {H}mm; margin:0; }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html,body {{ width:{W}mm; height:{H}mm; -webkit-print-color-adjust:exact; print-color-adjust:exact; overflow:hidden; }}
.bg {{ position:absolute; left:0; top:0; width:{W}mm; height:{H}mm; }}
.trim {{ position:absolute; left:{B.BLEED}mm; top:{B.BLEED}mm; width:{B.TRIM_W}mm; height:{B.TRIM_H}mm; }}
.a {{ position:absolute; white-space:nowrap; color:{INK}; }}
</style></head><body>
<img class="bg" src="{(B.BUILD / Lf['bg']).as_uri()}" alt="">
<div class="trim">
  <div class="a" style="{pos(rx, ry, ra)}font:600 12pt/1 'NSerif';letter-spacing:0.5em;{'margin-right:-0.5em;' if ra == 'r' else ''}">民國</div>
  <div class="a" style="{pos(yx, yy, ya)}font:400 {ysz}pt/1 'Num';letter-spacing:-0.04em;margin-left:-2.6mm;">116{nian}</div>
  <div class="a" style="left:{lx}mm;top:{ly}mm;width:{lw}mm;border-top:0.4pt solid {INK};"></div>
  <div class="a" style="{pos(mx, my, ma)}font:900 {msz}pt/1 'NSerif';letter-spacing:0.08em;{'margin-right:-0.08em;' if ma == 'r' else 'margin-left:-0.4mm;'}">二月</div>
  <div class="a" style="{pos(cx, cy, ca)}font:900 {csz}pt/1 'NSerif';letter-spacing:0.12em;{'margin-right:-0.12em;' if ca == 'r' else 'margin-left:-0.6mm;'}">台北</div>
  <div class="a" style="{pos(ix, iy, ia)}font:{LPB.L['intro_weight']} {LPB.L['intro_size']}pt/1.8 'NSerif';">{'<br>'.join(BC.INTRO)}</div>
</div>
{f'<img class="bg" src="{tex_path.as_uri()}" alt="">' if AGING else ''}
</body></html>'''


def render_full_covers():
    import prep_month as P
    out = {}
    P.make_full('月_cover_full_right.png', fade_r=(85.0, 190.0), fade_floor=0.18,
                lighten=[(142, 214, 85, 99, 0.45)])   # 第五輪：85～190 mm 長而柔的淡出，右欄後面留 18% 的淡天空色；說明文字後面再極輕微提亮
    for key, Lf in FULL_LAYOUTS.items():
        if key != 'right':   # 第四輪只做右欄版（主版／備案已停用，留在舊版）
            continue
        tex = B.BUILD / f'月封面紋理層_full_{key}.png'
        if tex.exists():
            tex.unlink()
        BC.texture.main(out=tex, bands=[], area_x1=223.0, rects=Lf['tex'])
        name = '00_封面.png'
        render_preview(dict(name=f'月_cover_full_{key}'), lambda v, Lf=Lf, tex=tex: cover_full_html(Lf, tex), OUT / name)
        out[key] = OUT / name
    return out


if __name__ == '__main__':
    main()
