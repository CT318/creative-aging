# -*- coding: utf-8 -*-
"""旬常週曆・第一週：產生 HTML → Chrome headless 輸出 PDF → PyMuPDF 轉預覽 PNG。

執行：python prep_image.py（底圖，只有改圖或位置時才需要）→ python build.py
預設只輸出乾淨版（第一週.pdf）。**乾淨版已凍結（CEO 2026-12-01）**：本檔的版面數值不要再改。
老印刷版改由 build_letterpress.py 產生（輸出在 輸出/老印刷/）；舊的第一版老印刷可用 `python build.py letterpress` 重現。
內容（文字、日期）都在 DATA 區；尺寸一律 mm（裁切線座標，原點＝裁切線左上角）。
"""
from pathlib import Path
import subprocess
import fitz  # PyMuPDF
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FONTS = ROOT / '字體'
BUILD = HERE / 'build'
TTF = BUILD / 'ttf'  # otf2ttf.py 轉出的 TrueType 版中文字型
OUT = ROOT / '輸出'
CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'

TRIM_W, TRIM_H, BLEED = 220.0, 110.0, 3.0

# ---------------- DATA ----------------
MONTH = '二月'
WEEK = '第一週'
WEEKDAYS = ['日', '一', '二', '三', '四', '五', '六']
# (日期, 是否本月, 節日, 是否強調)
DAYS = [('31', False, '', False), ('1', True, '', False), ('2', True, '', False),
        ('3', True, '', False), ('4', True, '立春', False), ('5', True, '除夕', True),
        ('6', True, '春節', True)]
THEME_A, THEME_B = '台北', '101'
INTRO = ['台北101高508公尺，曾是世界最高的大樓。', '外型像一節節往上長的竹子，寓意節節高升。']  # 固定兩行

# ---------------- 色彩 ----------------
PAPER = '#F4EFE6'   # 暖米白紙
INK = '#1E2A3A'     # 近黑的極深藍（12-02：#22343E 印出來像黑；試過靛藍 #2A4F7A，CEO 覺得黑色比較好看，改黑中帶極深藍）
SOFT = '#6E7A80'    # 次要文字
FAINT = '#B7B2A8'   # 上個月日期
ACCENT = '#A2483A'  # 磚紅（取自水彩紅磚樓）

# ---------------- 版面（mm）----------------
X0 = 11.0           # 左側資訊區對齊線
COL = 12.2          # 日期欄寬（七欄等寬，欄內置中）


def css_font(name, file):
    return f"@font-face{{font-family:'{name}';src:url('{file.as_uri()}');}}"


VARIANTS = {
    'clean': dict(name='第一週', bg='底圖_含出血.png', texture=None,
                  cjk={400: 'NotoSerifTC-Regular', 500: 'NotoSerifTC-Medium', 600: 'NotoSerifTC-SemiBold', 900: 'NotoSerifTC-Black'},
                  num=FONTS / 'AbrilFatface-Regular.ttf', extra=''),
    'letterpress': dict(name='第一週_老印刷', bg='底圖_老印刷.png', texture='印刷紋理層.png',
                        cjk={400: 'GenRyuMin2TC-R', 500: 'GenRyuMin2TC-M', 600: 'GenRyuMin2TC-SB', 900: 'GenRyuMin2TC-H'},
                        num=FONTS / 'OldStandard-Bold.ttf',
                        # 套色錯位：紅色那一層整體往右上偏約 0.2 mm（向量）
                        # 註：試過 text-stroke 模擬吃墨，但 Chrome 會把描邊另外輸出成一層 Type3 字，
                        # Affinity 裡會變成重疊兩份文字，所以不用。
                        extra='.red { position:relative; left:0.22mm; top:-0.18mm; }\n'),
}


def html(v):
    fonts = ''.join([css_font('NSerif', TTF / f'{f}.ttf').replace("}", f"font-weight:{w};}}", 1) for w, f in v['cjk'].items()]
                    + [css_font('Abril', v['num'])])
    cols = []
    for i, (wd, (d, cur, note, red)) in enumerate(zip(WEEKDAYS, DAYS)):
        wd_cls = 'wd red' if i == 0 else 'wd'
        d_cls = 'd' + ('' if cur else ' prev') + (' red' if red else '')
        n_cls = 'note' + (' red' if red else '')
        cols.append(f'<div class="col" style="left:{X0 + i * COL:.2f}mm">'
                    f'<div class="{wd_cls}">{wd}</div><div class="{d_cls}">{d}</div>'
                    f'<div class="{n_cls}">{note}</div></div>')
    bg = (BUILD / v['bg']).as_uri()
    tex = f'<img class="bg" src="{(BUILD / v["texture"]).as_uri()}" alt="">' if v['texture'] else ''
    return f'''<!doctype html><html lang="zh-Hant-TW"><head><meta charset="utf-8"><title>旬常 二月第一週</title>
<style>
{fonts}
@page {{ size:{TRIM_W + 2 * BLEED}mm {TRIM_H + 2 * BLEED}mm; margin:0; }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html,body {{ width:{TRIM_W + 2 * BLEED}mm; height:{TRIM_H + 2 * BLEED}mm; background:{PAPER};
  -webkit-print-color-adjust:exact; print-color-adjust:exact; overflow:hidden; }}
.bg {{ position:absolute; left:0; top:0; width:{TRIM_W + 2 * BLEED}mm; height:{TRIM_H + 2 * BLEED}mm; }}
.trim {{ position:absolute; left:{BLEED}mm; top:{BLEED}mm; width:{TRIM_W}mm; height:{TRIM_H}mm; }}
.abs {{ position:absolute; }}
.month {{ left:{X0 - 1.2}mm; top:13.2mm; font:900 60pt/1 'NSerif'; color:{INK}; letter-spacing:0.02em; }}
.week {{ left:{X0 + 47.5}mm; top:30.4mm; font:500 12pt/1 'NSerif'; color:{INK}; letter-spacing:0.25em; }}
.rule {{ left:{X0}mm; top:40.5mm; width:{COL * 7}mm; height:0; border-top:0.35pt solid {INK}; }}
.col {{ position:absolute; top:44.5mm; width:{COL}mm; text-align:center; }}
.wd {{ font:500 10pt/1 'NSerif'; color:{SOFT}; }}
.d {{ margin-top:3.2mm; font:400 25pt/1 'Abril'; color:{INK}; }}
.note {{ margin-top:2.0mm; height:3mm; font:400 8pt/1 'NSerif'; color:{SOFT}; letter-spacing:0.08em; margin-right:-0.08em; }}
.prev {{ color:{FAINT}; }}
.red {{ color:{ACCENT}; }}
.theme {{ left:{X0}mm; top:75.5mm; font:600 14pt/1 'NSerif'; color:{INK}; letter-spacing:0.08em; }}
.theme .num {{ font:400 15pt/1 'Abril'; letter-spacing:0.02em; margin-left:0.6mm; }}
.intro {{ left:{X0}mm; top:83.6mm; width:66mm; font:400 9pt/1.8 'NSerif'; color:{INK}; white-space:nowrap; }}
{v['extra']}</style></head><body>
<img class="bg" src="{bg}" alt="">
<div class="trim">
  <div class="abs month">{MONTH}</div>
  <div class="abs week">{WEEK}</div>
  <div class="abs rule"></div>
  {''.join(cols)}
  <div class="abs theme">{THEME_A}<span class="num">{THEME_B}</span></div>
  <div class="abs intro">{'<br>'.join(INTRO)}</div>
</div>
{tex}
</body></html>'''


def mmpx(v, dpi=300):
    return round(v * dpi / 25.4)


def render(v, out_dir=None, html_fn=None):
    out_dir = out_dir or OUT
    html_fn = html_fn or html
    page = BUILD / f"{v['name']}.html"
    page.write_text(html_fn(v), encoding='utf-8')
    pdf = out_dir / f"{v['name']}.pdf"
    tmp = BUILD / 'out.pdf'  # Chrome 對非 ASCII 輸出路徑較不穩，先輸出到 build 再複製
    subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-pdf-header-footer',
                    '--run-all-compositor-stages-before-draw', '--virtual-time-budget=10000',
                    f'--print-to-pdf={tmp}', page.as_uri()], check=True, capture_output=True)
    doc = fitz.open(tmp)
    # Chrome 的頁面尺寸會有 0.1 mm 的進位誤差，校正成精確的 226×116 mm（只裁掉出血外緣）
    doc[0].set_mediabox(fitz.Rect(0, 0, (TRIM_W + 2 * BLEED) / 25.4 * 72, (TRIM_H + 2 * BLEED) / 25.4 * 72))
    doc.save(pdf, garbage=3, deflate=True)
    doc.close()
    doc = fitz.open(pdf)
    assert len(doc) == 1, f'PDF 頁數 {len(doc)}'
    p = doc[0]
    print(v['name'], 'PDF 尺寸 mm', round(p.rect.width / 72 * 25.4, 2), round(p.rect.height / 72 * 25.4, 2))
    print('  字型', sorted({(f[2], f[3].split('+')[-1]) for f in p.get_fonts()}))
    full_png = BUILD / 'full.png'
    p.get_pixmap(dpi=300).save(full_png)
    doc.close()
    im = Image.open(full_png).convert('RGB')
    b = mmpx(BLEED)
    im.crop((b, b, b + mmpx(TRIM_W), b + mmpx(TRIM_H))).save(out_dir / f"{v['name']}_預覽.png", dpi=(300, 300))

    # 標示版：含出血，畫出血線（外框）、裁切線
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    W, H = im.size
    d.rectangle([0, 0, W - 1, H - 1], outline=(220, 40, 40, 255), width=6)
    d.rectangle([b, b, b + mmpx(TRIM_W), b + mmpx(TRIM_H)], outline=(30, 30, 30, 255), width=4)
    try:
        f = ImageFont.truetype(str(FONTS / 'NotoSerifTC-Medium.otf'), 34)
    except OSError:
        f = ImageFont.load_default()
    d.text((W - 900, H - 46), '紅＝出血線 226×116　黑＝裁切線 220×110', fill=(200, 40, 40, 255), font=f)
    Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB').save(out_dir / f"{v['name']}_預覽_標示.png", dpi=(300, 300))
    full_png.unlink()
    tmp.unlink()


def main():
    BUILD.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    import otf2ttf
    otf2ttf.main()
    import texture
    texture.main()
    import sys
    for key in (sys.argv[1:] or ['clean']):
        render(VARIANTS[key])
    print('done')


if __name__ == '__main__':
    main()
