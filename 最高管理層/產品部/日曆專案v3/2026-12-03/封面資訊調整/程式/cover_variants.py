# -*- coding: utf-8 -*-
"""封面右欄資訊層級調整（12-03 CEO：台北第一、二月第二、116 年不是重點）。只出預覽比較，不動正式檔。
沿用 2026-12-01/日曆版面設計/程式 的字體、底圖（月_cover_full_right.png）、墨色與 render()。
右欄可用範圍：裁切線 x 143～211 mm（左側 5～140 mm 是群山素材的切割位置）。
輸出：../預覽/封面_A.png、封面_B.png、封面_C.png、封面_現行.png、比較.png
"""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[2] / '2026-12-01' / '日曆版面設計' / '程式'
sys.path.insert(0, str(SRC))
sys.dont_write_bytecode = True
import build as B              # noqa: E402
import build_letterpress as LPB  # noqa: E402
import build_cover as BC        # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

OUT = HERE.parent / '預覽'
INK, RED, PAPER = B.INK, B.ACCENT, B.PAPER
INTRO = BC.INTRO


def page(body, extra_css='', bg='月_cover_full_right.png'):
    fonts = ''.join([B.css_font('NSerif', B.TTF / f'{f}.ttf').replace("}", f"font-weight:{w};}}", 1)
                     for w, f in LPB.LP['cjk'].items()] + [B.css_font('Num', LPB.LP['num'])])
    W, H = B.TRIM_W + 2 * B.BLEED, B.TRIM_H + 2 * B.BLEED
    return f'''<!doctype html><html lang="zh-Hant-TW"><head><meta charset="utf-8"><title>封面</title><style>
{fonts}
@page {{ size:{W}mm {H}mm; margin:0; }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html,body {{ width:{W}mm; height:{H}mm; -webkit-print-color-adjust:exact; print-color-adjust:exact; overflow:hidden; }}
.bg {{ position:absolute; left:0; top:0; width:{W}mm; height:{H}mm; }}
.trim {{ position:absolute; left:{B.BLEED}mm; top:{B.BLEED}mm; width:{B.TRIM_W}mm; height:{B.TRIM_H}mm; }}
.a {{ position:absolute; white-space:nowrap; color:{INK}; line-height:1; }}
.v {{ writing-mode:vertical-rl; }}
.intro {{ font:{LPB.L['intro_weight']} {LPB.L['intro_size']}pt/1.8 'NSerif'; }}
{extra_css}
</style></head><body>
<img class="bg" src="{(B.BUILD / bg).as_uri()}" alt="">
<div class="trim">{body}</div></body></html>'''


intro = f'<div class="a intro" style="left:144mm;top:{{t}}mm;">{"<br>".join(INTRO)}</div>'

VARIANTS = {
    # A 橫排：台北特大 → 二月中 → 民國116年小字靠在二月右下 → 細線 → 說明
    'A': page(f'''
<div class="a" style="left:144.6mm;top:17mm;font:900 80pt/1 'NSerif';letter-spacing:0.1em;">台北</div>
<div class="a" style="left:145mm;top:51.5mm;font:900 34pt/1 'NSerif';letter-spacing:0.12em;">二月</div>
<div class="a" style="right:{B.TRIM_W - 209}mm;top:59.4mm;font:600 10pt/1 'NSerif';letter-spacing:0.15em;">民國 <span style="font:400 11pt/1 'Num';letter-spacing:0">116</span> 年</div>
<div class="a" style="left:145mm;top:67.5mm;width:64mm;border-top:0.4pt solid {INK};"></div>
''' + intro.format(t=72.5)),
    # B 直排：台北直排特大（右）→ 二月直排（左）→ 民國一一六年直排小字 → 說明橫排在下
    'B': page(f'''
<div class="a v" style="left:184mm;top:8mm;font:900 68pt/1 'NSerif';letter-spacing:0.08em;">台北</div>
<div class="a v" style="left:168.5mm;top:9mm;font:900 30pt/1 'NSerif';letter-spacing:0.15em;">二月</div>
<div class="a v" style="left:160.5mm;top:9.5mm;font:600 10pt/1 'NSerif';letter-spacing:0.3em;">民國一一六年</div>
<div class="a" style="left:145mm;top:72mm;width:64mm;border-top:0.4pt solid {INK};"></div>
''' + intro.format(t=77)),
    # C 紅章：台北特大 → 二月放進磚紅色塊（紙色字，像老印刷的套色）→ 民國116年小字 → 說明
    'C': page(f'''
<div class="a" style="left:144.6mm;top:17mm;font:900 80pt/1 'NSerif';letter-spacing:0.1em;">台北</div>
<div class="a" style="left:145mm;top:50.5mm;background:{RED};color:{PAPER};font:900 22pt/1 'NSerif';letter-spacing:0.18em;padding:1.8mm 1.4mm 1.8mm 3mm;">二月</div>
<div class="a" style="left:173mm;top:56.2mm;font:600 10pt/1 'NSerif';letter-spacing:0.15em;">民國 <span style="font:400 11pt/1 'Num';letter-spacing:0">116</span> 年</div>
<div class="a" style="left:145mm;top:67.5mm;width:64mm;border-top:0.4pt solid {INK};"></div>
''' + intro.format(t=72.5)),
    # D（12-03 CEO：喜歡 B 的排法，但內文都橫排，改全橫排；全部和說明的左緣對齊）
    # D1：由上而下 民國116年（小）→ 二月 → 台北（特大），細線＋說明壓在下方，和 B 一樣撐滿整欄
    'D1': page(f'''
<div class="a" style="left:145mm;top:10mm;font:600 10pt/1 'NSerif';letter-spacing:0.15em;">民國 <span style="font:400 11pt/1 'Num';letter-spacing:0">116</span> 年</div>
<div class="a" style="left:144.6mm;top:17mm;font:900 32pt/1 'NSerif';letter-spacing:0.12em;">二月</div>
<div class="a" style="left:143.4mm;top:34.5mm;font:900 84pt/1 'NSerif';letter-spacing:0.08em;">台北</div>
<div class="a" style="left:145mm;top:72mm;width:64mm;border-top:0.4pt solid {INK};"></div>
''' + intro.format(t=77)),
    # D2：台北（特大）在上 → 二月 → 民國116年（小），細線＋說明壓在下方
    'D2': page(f'''
<div class="a" style="left:143.4mm;top:10mm;font:900 84pt/1 'NSerif';letter-spacing:0.08em;">台北</div>
<div class="a" style="left:144.6mm;top:45mm;font:900 32pt/1 'NSerif';letter-spacing:0.12em;">二月</div>
<div class="a" style="left:145mm;top:60mm;font:600 10pt/1 'NSerif';letter-spacing:0.15em;">民國 <span style="font:400 11pt/1 'Num';letter-spacing:0">116</span> 年</div>
<div class="a" style="left:145mm;top:72mm;width:64mm;border-top:0.4pt solid {INK};"></div>
''' + intro.format(t=77)),
    # E（12-03 CEO 更正：現行的「台北＋說明」保留；民國116年與二月改成 B 的直排；兩者拼在一起，直排群靠左對齊台北左緣）
    # E1：照 B 的左右順序（民國在左、二月在右）
    'E1': page(f'''
<div class="a v" style="left:145mm;top:30.5mm;font:600 10pt/1 'NSerif';letter-spacing:0.3em;">民國一一六年</div>
<div class="a v" style="left:152.5mm;top:30mm;font:900 30pt/1 'NSerif';letter-spacing:0.15em;">二月</div>
<div class="a" style="left:144.4mm;top:63mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;">台北</div>
<div class="a intro" style="left:143.6mm;top:86.5mm;">{"<br>".join(INTRO)}</div>
'''),
    # E2：二月靠左對齊台北、民國在二月右邊
    'E2': page(f'''
<div class="a v" style="left:144.6mm;top:30mm;font:900 30pt/1 'NSerif';letter-spacing:0.15em;">二月</div>
<div class="a v" style="left:158mm;top:30.5mm;font:600 10pt/1 'NSerif';letter-spacing:0.3em;">民國一一六年</div>
<div class="a" style="left:144.4mm;top:63mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;">台北</div>
<div class="a intro" style="left:143.6mm;top:86.5mm;">{"<br>".join(INTRO)}</div>
'''),
    # F（12-03 CEO：E1 不錯，但民國116年與二月改橫排、靠左對齊；116 年在上、二月在下；台北＋說明維持現行）
    # F1：民國116年一行小字
    'F1': page(f'''
<div class="a" style="left:145mm;top:42mm;font:600 10pt/1 'NSerif';letter-spacing:0.15em;">民國 <span style="font:400 11pt/1 'Num';letter-spacing:0">116</span> 年</div>
<div class="a" style="left:144.6mm;top:47.6mm;font:900 30pt/1 'NSerif';letter-spacing:0.12em;">二月</div>
<div class="a" style="left:144.4mm;top:63mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;">台北</div>
<div class="a intro" style="left:143.6mm;top:86.5mm;">{"<br>".join(INTRO)}</div>
'''),
    # F2：116 用數字字體放大一點（仍小於二月）
    'F2': page(f'''
<div class="a" style="left:145mm;top:37mm;font:600 10pt/1 'NSerif';letter-spacing:0.15em;white-space:nowrap;">民國 <span style="font:400 22pt/1 'Num';letter-spacing:-0.02em;">116</span> 年</div>
<div class="a" style="left:144.6mm;top:47.6mm;font:900 30pt/1 'NSerif';letter-spacing:0.12em;">二月</div>
<div class="a" style="left:144.4mm;top:63mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;">台北</div>
<div class="a intro" style="left:143.6mm;top:86.5mm;">{"<br>".join(INTRO)}</div>
'''),
    # G（12-03 設計師調整：全橫排；整組往上移進天空、台北拉大成絕對第一層、二月與年份縮成一組附屬資訊）
    # G1 刊頭並排：台北特大，民國116年＋二月疊成小方塊靠在台北右側、底緣對齊；細線＋說明緊接在下，全組落在天空
    'G1': page(f'''
<div class="a" style="left:143.2mm;top:12mm;font:900 66pt/1 'NSerif';letter-spacing:0.06em;">台北</div>
<div class="a" style="left:195.5mm;top:22.6mm;font:600 8pt/1 'NSerif';letter-spacing:0.12em;">民國 <span style="font:400 9pt/1 'Num';letter-spacing:0">116</span> 年</div>
<div class="a" style="left:195mm;top:27.4mm;font:900 18pt/1 'NSerif';letter-spacing:0.08em;color:{RED};">二月</div>
<div class="a" style="left:145mm;top:40.5mm;width:64mm;border-top:0.4pt solid {INK};"></div>
''' + intro.format(t=44)),
    # G2 眉題：二月（磚紅）＋民國116年 縮成一行眉題放在台北上方，台北特大，細線＋說明在下
    'G2': page(f'''
<div class="a" style="left:145mm;top:13mm;font:600 16pt/1 'NSerif';letter-spacing:0.2em;color:{RED};">二月<span style="color:{INK};font:600 8.5pt/1 'NSerif';letter-spacing:0.12em;margin-left:2.5mm;">民國 <span style="font:400 9.5pt/1 'Num';letter-spacing:0">116</span> 年</span></div>
<div class="a" style="left:143mm;top:20.5mm;font:900 88pt/1 'NSerif';letter-spacing:0.06em;">台北</div>
<div class="a" style="left:145mm;top:57mm;width:64mm;border-top:0.4pt solid {INK};"></div>
''' + intro.format(t=60.5)),
    # G3 報頭：台北特大撐滿欄寬 → 粗細雙線 → 二月（左）與民國116年（右）一行日期列 → 說明
    'G3': page(f'''
<div class="a" style="left:143mm;top:10mm;font:900 88pt/1 'NSerif';letter-spacing:0.06em;">台北</div>
<div class="a" style="left:145mm;top:45.5mm;width:64mm;border-top:1.2pt solid {INK};"></div>
<div class="a" style="left:145mm;top:46.6mm;width:64mm;border-top:0.4pt solid {INK};"></div>
<div class="a" style="left:145mm;top:50mm;font:900 20pt/1 'NSerif';letter-spacing:0.15em;">二月</div>
<div class="a" style="right:{B.TRIM_W - 209}mm;top:53.6mm;font:600 8.5pt/1 'NSerif';letter-spacing:0.15em;">民國 <span style="font:400 9.5pt/1 'Num';letter-spacing:0">116</span> 年</div>
''' + intro.format(t=62.5)),
    # H（12-03 CEO：F1 骨架最好；台北與說明完全不動，只調民國116年與二月）
    # H1：二月縮小、改細一級（22pt／600），和年份收成一組，貼近台北
    'H1': page(f'''
<div class="a" style="left:145mm;top:47mm;font:600 10pt/1 'NSerif';letter-spacing:0.15em;">民國 <span style="font:400 11pt/1 'Num';letter-spacing:0">116</span> 年</div>
<div class="a" style="left:144.8mm;top:52.4mm;font:600 22pt/1 'NSerif';letter-spacing:0.2em;">二月</div>
<div class="a" style="left:144.4mm;top:63mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;">台北</div>
<div class="a intro" style="left:143.6mm;top:86.5mm;">{"<br>".join(INTRO)}</div>
'''),
    # H2：二月改磚紅（24pt），用顏色當第二層
    'H2': page(f'''
<div class="a" style="left:145mm;top:46mm;font:600 10pt/1 'NSerif';letter-spacing:0.15em;">民國 <span style="font:400 11pt/1 'Num';letter-spacing:0">116</span> 年</div>
<div class="a" style="left:144.8mm;top:51.6mm;font:900 24pt/1 'NSerif';letter-spacing:0.16em;color:{RED};">二月</div>
<div class="a" style="left:144.4mm;top:63mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;">台北</div>
<div class="a intro" style="left:143.6mm;top:86.5mm;">{"<br>".join(INTRO)}</div>
'''),
    # H3：年份與二月同一行（二月 22pt＋年份小字靠右、底線對齊），下面一條和台北同寬的細線
    'H3': page(f'''
<div class="a" style="left:144.8mm;top:50mm;font:600 22pt/1 'NSerif';letter-spacing:0.2em;">二月</div>
<div class="a" style="left:166mm;top:55.2mm;font:600 9pt/1 'NSerif';letter-spacing:0.12em;">民國 <span style="font:400 10pt/1 'Num';letter-spacing:0">116</span> 年</div>
<div class="a" style="left:145mm;top:60.6mm;width:36mm;border-top:0.4pt solid {INK};"></div>
<div class="a" style="left:144.4mm;top:63mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;">台北</div>
<div class="a intro" style="left:143.6mm;top:86.5mm;">{"<br>".join(INTRO)}</div>
'''),
    # I（12-03 CEO 自己的版本）：F1 為底；台北靠右對齊說明右緣；說明不動。
    # 台北左邊放「二月（橫）＋116年（直，116 縱中橫）」一組，二月左緣對齊說明左緣，116年上下緣對齊二月上下緣；整組底緣對齊台北底緣。
    'I1': page(f'''
<div class="a" style="right:{B.TRIM_W - 207.1}mm;top:63mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;margin-right:-0.12em;">台北</div>
<div class="a" style="left:144.4mm;top:{63 + 50 * 25.4 / 72 - 20 * 25.4 / 72:.2f}mm;font:900 20pt/1 'NSerif';letter-spacing:0.04em;">二月</div>
<div class="a v" style="left:159.9mm;top:{63 + 50 * 25.4 / 72 - 20 * 25.4 / 72:.2f}mm;font:600 10pt/1 'NSerif';"><span style="text-combine-upright:all;font:400 10pt/1 'Num';">116</span>年</div>
<div class="a intro" style="left:143.6mm;top:86.5mm;">{"<br>".join(INTRO)}</div>
'''),
    # I2（12-03 CEO）：I1 再改——右欄上方不要漸淡（保留原本水彩天空），只在文字後面極輕微提亮；
    # 116 改國字「一一六年」直排、放左邊（左緣對齊說明），二月移到它右邊；一一六年上下緣對齊二月。
    'I2': page(f'''
<div class="a" style="right:{B.TRIM_W - 207.1}mm;top:63mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;margin-right:-0.12em;">台北</div>
<div class="a v" style="left:144.4mm;top:{63 + 50 * 25.4 / 72 - 23 * 25.4 / 72:.2f}mm;font:600 7.6pt/1 'NSerif';letter-spacing:0.01em;">一一六</div>
<div class="a" style="left:147.6mm;top:{63 + 50 * 25.4 / 72 - 23 * 25.4 / 72:.2f}mm;font:900 23pt/1 'NSerif';letter-spacing:0.04em;">二月</div>
<div class="a intro" style="left:143.6mm;top:86.5mm;">{"<br>".join(INTRO)}</div>
''', bg='月_cover_I2.png'),
    # I3（12-03 CEO）：一一六與二月一起放大（二月 28pt、一一六 9.33pt，上下緣仍對齊）；
    # 說明字距拉開（0.09em），整組往外撐：左緣 141 mm、右緣 210 mm，台北靠右對齊 210；漸淡跟著往左移一點。
    'I3': page(f'''
<div class="a" style="right:10mm;top:63mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;margin-right:-0.12em;">台北</div>
<div class="a v" style="left:141mm;top:{63 + 50 * 25.4 / 72 - 28 * 25.4 / 72:.2f}mm;font:600 {28 / 3:.2f}pt/1 'NSerif';">一一六</div>
<div class="a" style="left:{141 + 28 / 3 * 25.4 / 72 + 1.2:.2f}mm;top:{63 + 50 * 25.4 / 72 - 28 * 25.4 / 72:.2f}mm;font:900 28pt/1 'NSerif';letter-spacing:0.04em;">二月</div>
<div class="a intro" style="left:141mm;top:86.5mm;letter-spacing:0.09em;">{"<br>".join(INTRO)}</div>
''', bg='月_cover_I3.png'),
    # I4（12-03 CEO）：整組往左（左緣 138；背面群山切割右緣在 135，留 3 mm）；說明字距 0.12em（右緣約 208.7）；
    # 二月 32pt、一一六 10.67pt 改粗一級（600→900）；漸淡再往左。
    'I4': page(f'''
<div class="a" style="right:{B.TRIM_W - 208.7}mm;top:63mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;margin-right:-0.12em;">台北</div>
<div class="a v" style="left:138mm;top:{63 + 50 * 25.4 / 72 - 32 * 25.4 / 72:.2f}mm;font:900 {32 / 3:.2f}pt/1 'NSerif';">一一六</div>
<div class="a" style="left:{138 + 32 / 3 * 25.4 / 72 + 1.2:.2f}mm;top:{63 + 50 * 25.4 / 72 - 32 * 25.4 / 72:.2f}mm;font:900 32pt/1 'NSerif';letter-spacing:0.04em;">二月</div>
<div class="a intro" style="left:138mm;top:86.5mm;letter-spacing:0.12em;">{"<br>".join(INTRO)}</div>
''', bg='月_cover_I4.png'),
    # I5（12-03 CEO）：拿掉直排一一六，改「一一六年」橫排放在二月上方（12pt，粗 900），和二月一起靠左對齊說明左緣 138；
    # 年份上緣約和台北上緣齊；漸淡往左移很多（55→150 mm）、再淡一點（底 0.14），字後面提亮範圍也往左擴。
    'I5': page(f'''
<div class="a" style="right:{B.TRIM_W - 208.7}mm;top:63mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;margin-right:-0.12em;">台北</div>
<div class="a" style="left:138.2mm;top:63.4mm;font:900 12pt/1 'NSerif';letter-spacing:0.18em;">一一六年</div>
<div class="a" style="left:137.6mm;top:{63 + 50 * 25.4 / 72 - 32 * 25.4 / 72:.2f}mm;font:900 32pt/1 'NSerif';letter-spacing:0.04em;">二月</div>
<div class="a intro" style="left:138mm;top:86.5mm;letter-spacing:0.12em;">{"<br>".join(INTRO)}</div>
''', bg='月_cover_I5.png'),
    # I6（12-03 CEO）：回到 I4 的排法（一一六直排＋二月）；漸淡用 I5 的（往左很多、再淡一點）；
    # 說明兩行行尾句號刪掉，字距改 0.18em 讓右緣仍在 208.7（台北右緣對齊）。
    'I6': page(f'''
<div class="a" style="right:{B.TRIM_W - 208.7}mm;top:63mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;margin-right:-0.12em;">台北</div>
<div class="a v" style="left:138mm;top:{63 + 50 * 25.4 / 72 - 32 * 25.4 / 72:.2f}mm;font:900 {32 / 3:.2f}pt/1 'NSerif';">一一六</div>
<div class="a" style="left:{138 + 32 / 3 * 25.4 / 72 + 1.2:.2f}mm;top:{63 + 50 * 25.4 / 72 - 32 * 25.4 / 72:.2f}mm;font:900 32pt/1 'NSerif';letter-spacing:0.04em;">二月</div>
<div class="a intro" style="left:138mm;top:86.5mm;letter-spacing:0.18em;">{"<br>".join(t.rstrip('。') for t in INTRO)}</div>
''', bg='月_cover_I5.png'),
    # I7（12-03 CEO）：整組再往左（左緣 137；群山切割右緣 135，留 2 mm）；說明字級不變、字距 0.24em（右緣約 211，台北右緣對齊）；一一六先不動。
    'I7': page(f'''
<div class="a" style="right:{B.TRIM_W - 211.0}mm;top:63mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;margin-right:-0.12em;">台北</div>
<div class="a v" style="left:137mm;top:{63 + 50 * 25.4 / 72 - 32 * 25.4 / 72:.2f}mm;font:900 {32 / 3:.2f}pt/1 'NSerif';">一一六</div>
<div class="a" style="left:{137 + 32 / 3 * 25.4 / 72 + 1.2:.2f}mm;top:{63 + 50 * 25.4 / 72 - 32 * 25.4 / 72:.2f}mm;font:900 32pt/1 'NSerif';letter-spacing:0.04em;">二月</div>
<div class="a intro" style="left:137mm;top:86.5mm;letter-spacing:0.24em;">{"<br>".join(t.rstrip('。') for t in INTRO)}</div>
''', bg='月_cover_I5.png'),
    # I8（12-03 CEO）：左緣 137 不動（切割限制）；說明字距縮回 0.20em（右緣約 208.8，台北跟著對齊）；
    # 一一六（三字、不加年）改橫排放在二月上方，只靠左對齊。
    'I8': page(f'''
<div class="a" style="right:{B.TRIM_W - 208.8}mm;top:63mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;margin-right:-0.12em;">台北</div>
<div class="a" style="left:137.2mm;top:63.5mm;font:900 12pt/1 'NSerif';letter-spacing:0.2em;">一一六</div>
<div class="a" style="left:136.6mm;top:{63 + 50 * 25.4 / 72 - 32 * 25.4 / 72:.2f}mm;font:900 32pt/1 'NSerif';letter-spacing:0.04em;">二月</div>
<div class="a intro" style="left:137mm;top:86.5mm;letter-spacing:0.20em;">{"<br>".join(t.rstrip('。') for t in INTRO)}</div>
''', bg='月_cover_I5.png'),
    # I9（12-03 CEO）：說明上方加細線；「一一六年」左右撐滿到和二月同寬（左緣、右緣都對齊二月）；
    # 背景不再整片往右淡出，改成只在資訊區後面局部提亮（範圍集中、邊緣羽化拉寬到 22 mm，看不出邊界）。
    'I10': page(f'''
<div class="a" style="right:{B.TRIM_W - 208.8}mm;top:63mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;margin-right:-0.12em;">台北</div>
<div class="a" style="left:136.93mm;top:62.2mm;width:20.92mm;font:900 12pt/1 'NSerif';text-align:justify;text-align-last:justify;">一一六年</div>
<div class="a" style="left:136.6mm;top:{63 + 50 * 25.4 / 72 - 32 * 25.4 / 72:.2f}mm;font:900 32pt/1 'NSerif';letter-spacing:0.04em;">二月</div>
<div class="a" style="left:137mm;top:83.6mm;width:71.8mm;border-top:0.4pt solid {INK};"></div>
<div class="a intro" style="left:137mm;top:86.5mm;letter-spacing:0.20em;">{"<br>".join(t.rstrip('。') for t in INTRO)}</div>
''', bg='月_cover_I10.png'),
    # I11（12-03 CEO）：一一六年往下貼近二月（不再對齊台北頂端），顏色改淡灰（和第一週「31」同色 FAINT）。
    'I11': page(f'''
<div class="a" style="right:{B.TRIM_W - 208.8}mm;top:63mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;margin-right:-0.12em;">台北</div>
<div class="a" style="left:136.93mm;top:64.3mm;width:20.92mm;font:900 12pt/1 'NSerif';text-align:justify;text-align-last:justify;color:{B.FAINT};">一一六年</div>
<div class="a" style="left:136.6mm;top:{63 + 50 * 25.4 / 72 - 32 * 25.4 / 72:.2f}mm;font:900 32pt/1 'NSerif';letter-spacing:0.04em;">二月</div>
<div class="a" style="left:137mm;top:83.6mm;width:71.8mm;border-top:0.4pt solid {INK};"></div>
<div class="a intro" style="left:137mm;top:86.5mm;letter-spacing:0.20em;">{"<br>".join(t.rstrip('。') for t in INTRO)}</div>
''', bg='月_cover_I10.png'),
    # I12：一一六年的灰再深一點點（#9A958C，介於淡灰 #B7B2A8 與墨色之間）
    'I12': page(f'''
<div class="a" style="right:{B.TRIM_W - 208.8}mm;top:63mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;margin-right:-0.12em;">台北</div>
<div class="a" style="left:136.93mm;top:64.3mm;width:20.92mm;font:900 12pt/1 'NSerif';text-align:justify;text-align-last:justify;color:#9A958C;">一一六年</div>
<div class="a" style="left:136.6mm;top:{63 + 50 * 25.4 / 72 - 32 * 25.4 / 72:.2f}mm;font:900 32pt/1 'NSerif';letter-spacing:0.04em;">二月</div>
<div class="a" style="left:137mm;top:83.6mm;width:71.8mm;border-top:0.4pt solid {INK};"></div>
<div class="a intro" style="left:137mm;top:86.5mm;letter-spacing:0.20em;">{"<br>".join(t.rstrip('。') for t in INTRO)}</div>
''', bg='月_cover_I10.png'),
    # I13：背景淡化最淡處再淡一點（中心強度 0.82 → 0.93），文字更清楚
    'I13': page(f'''
<div class="a" style="right:{B.TRIM_W - 208.8}mm;top:63mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;margin-right:-0.12em;">台北</div>
<div class="a" style="left:136.93mm;top:64.3mm;width:20.92mm;font:900 12pt/1 'NSerif';text-align:justify;text-align-last:justify;color:#9A958C;">一一六年</div>
<div class="a" style="left:136.6mm;top:{63 + 50 * 25.4 / 72 - 32 * 25.4 / 72:.2f}mm;font:900 32pt/1 'NSerif';letter-spacing:0.04em;">二月</div>
<div class="a" style="left:137mm;top:83.6mm;width:71.8mm;border-top:0.4pt solid {INK};"></div>
<div class="a intro" style="left:137mm;top:86.5mm;letter-spacing:0.20em;">{"<br>".join(t.rstrip('。') for t in INTRO)}</div>
''', bg='月_cover_I13.png'),
    # I14：淡化強度回到中間（0.87），外框羽化拉很大（左右 48 mm、上下 34 mm），過渡更遠更自然
    'I14': page(f'''
<div class="a" style="right:{B.TRIM_W - 208.8}mm;top:63mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;margin-right:-0.12em;">台北</div>
<div class="a" style="left:136.93mm;top:64.3mm;width:20.92mm;font:900 12pt/1 'NSerif';text-align:justify;text-align-last:justify;color:#9A958C;">一一六年</div>
<div class="a" style="left:136.6mm;top:{63 + 50 * 25.4 / 72 - 32 * 25.4 / 72:.2f}mm;font:900 32pt/1 'NSerif';letter-spacing:0.04em;">二月</div>
<div class="a" style="left:137mm;top:83.6mm;width:71.8mm;border-top:0.4pt solid {INK};"></div>
<div class="a intro" style="left:137mm;top:86.5mm;letter-spacing:0.20em;">{"<br>".join(t.rstrip('。') for t in INTRO)}</div>
''', bg='月_cover_I14.png'),
    # I15：拿掉說明上方的細線，上方三項（一一六年、二月、台北）一起往下 2 mm
    'I15': page(f'''
<div class="a" style="right:{B.TRIM_W - 208.8}mm;top:65mm;font:900 50pt/1 'NSerif';letter-spacing:0.12em;margin-right:-0.12em;">台北</div>
<div class="a" style="left:136.93mm;top:66.3mm;width:20.92mm;font:900 12pt/1 'NSerif';text-align:justify;text-align-last:justify;color:#9A958C;">一一六年</div>
<div class="a" style="left:136.6mm;top:{65 + 50 * 25.4 / 72 - 32 * 25.4 / 72:.2f}mm;font:900 32pt/1 'NSerif';letter-spacing:0.04em;">二月</div>
<div class="a intro" style="left:137mm;top:86.5mm;letter-spacing:0.20em;">{"<br>".join(t.rstrip('。') for t in INTRO)}</div>
''', bg='月_cover_I14.png'),
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = B.BUILD / 'cover_var_tmp'; tmp.mkdir(exist_ok=True)
    import prep_month as PM
    if not (B.BUILD / '月_cover_I2.png').exists():
        # 上方保留原本水彩天空（不漸淡），y 40→62 mm 之間漸變回原本的右側淡出（文字區和現行一樣乾淨）
        import numpy as np
        PM.make_full('_I2_top.png')
        top = np.asarray(Image.open(B.BUILD / '_I2_top.png'), float)
        low = np.asarray(Image.open(B.BUILD / '月_cover_full_right.png'), float)
        ys = (np.arange(top.shape[0]) + 0.5) * 25.4 / 300 - B.BLEED
        t = np.clip((ys - 40) / 22, 0, 1); t = t * t * (3 - 2 * t)
        Image.fromarray((top * (1 - t[:, None, None]) + low * t[:, None, None] + 0.5).astype('uint8')).save(B.BUILD / '月_cover_I2.png', dpi=(300, 300))
    if not (B.BUILD / '月_cover_I3.png').exists():
        import numpy as np
        if not (B.BUILD / '_I2_top.png').exists():
            PM.make_full('_I2_top.png')
        PM.make_full('_I3_low.png', fade_r=(80.0, 185.0), fade_floor=0.18, lighten=[(139, 213, 85, 99, 0.45)])
        top = np.asarray(Image.open(B.BUILD / '_I2_top.png'), float)
        low = np.asarray(Image.open(B.BUILD / '_I3_low.png'), float)
        ys = (np.arange(top.shape[0]) + 0.5) * 25.4 / 300 - B.BLEED
        t = np.clip((ys - 38) / 24, 0, 1); t = t * t * (3 - 2 * t)
        Image.fromarray((top * (1 - t[:, None, None]) + low * t[:, None, None] + 0.5).astype('uint8')).save(B.BUILD / '月_cover_I3.png', dpi=(300, 300))
    if not (B.BUILD / '月_cover_I4.png').exists():
        import numpy as np
        if not (B.BUILD / '_I2_top.png').exists():
            PM.make_full('_I2_top.png')
        PM.make_full('_I4_low.png', fade_r=(72.0, 178.0), fade_floor=0.18, lighten=[(135, 212, 85, 99, 0.45)])
        top = np.asarray(Image.open(B.BUILD / '_I2_top.png'), float)
        low = np.asarray(Image.open(B.BUILD / '_I4_low.png'), float)
        ys = (np.arange(top.shape[0]) + 0.5) * 25.4 / 300 - B.BLEED
        t = np.clip((ys - 36) / 24, 0, 1); t = t * t * (3 - 2 * t)
        Image.fromarray((top * (1 - t[:, None, None]) + low * t[:, None, None] + 0.5).astype('uint8')).save(B.BUILD / '月_cover_I4.png', dpi=(300, 300))
    if not (B.BUILD / '月_cover_I5.png').exists():
        import numpy as np
        if not (B.BUILD / '_I2_top.png').exists():
            PM.make_full('_I2_top.png')
        PM.make_full('_I5_low.png', fade_r=(55.0, 150.0), fade_floor=0.14, lighten=[(126, 212, 62, 100, 0.4)])
        top = np.asarray(Image.open(B.BUILD / '_I2_top.png'), float)
        low = np.asarray(Image.open(B.BUILD / '_I5_low.png'), float)
        ys = (np.arange(top.shape[0]) + 0.5) * 25.4 / 300 - B.BLEED
        t = np.clip((ys - 34) / 24, 0, 1); t = t * t * (3 - 2 * t)
        Image.fromarray((top * (1 - t[:, None, None]) + low * t[:, None, None] + 0.5).astype('uint8')).save(B.BUILD / '月_cover_I5.png', dpi=(300, 300))
    if not (B.BUILD / '月_cover_I10.png').exists():
        import numpy as np
        if not (B.BUILD / '_I2_top.png').exists():
            PM.make_full('_I2_top.png')
        raw = np.asarray(Image.open(B.BUILD / '_I2_top.png'), float)
        h, w, _ = raw.shape
        xs = (np.arange(w) + 0.5) * 25.4 / 300 - B.BLEED
        ys = (np.arange(h) + 0.5) * 25.4 / 300 - B.BLEED
        def soft(v, a, b, f):   # a～b 內為 1，外側 f mm 平滑降到 0
            t = np.clip(np.minimum(v - (a - f), (b + f) - v) / f, 0, 1)
            return t * t * (3 - 2 * t)
        m = soft(xs, 132, 212, 26)[None, :] * soft(ys, 58, 102, 22)[:, None] * 0.82
        paper = np.array([0xF4, 0xEF, 0xE6], float)
        out = raw * (1 - m[..., None]) + paper * m[..., None]
        Image.fromarray((out + 0.5).astype('uint8')).save(B.BUILD / '月_cover_I10.png', dpi=(300, 300))
    if not (B.BUILD / '月_cover_I13.png').exists():
        import numpy as np
        raw = np.asarray(Image.open(B.BUILD / '_I2_top.png'), float)
        h, w, _ = raw.shape
        xs = (np.arange(w) + 0.5) * 25.4 / 300 - B.BLEED
        ys = (np.arange(h) + 0.5) * 25.4 / 300 - B.BLEED
        def soft2(v, a, b, f):
            t = np.clip(np.minimum(v - (a - f), (b + f) - v) / f, 0, 1)
            return t * t * (3 - 2 * t)
        m = soft2(xs, 132, 212, 26)[None, :] * soft2(ys, 58, 102, 22)[:, None] * 0.93
        paper = np.array([0xF4, 0xEF, 0xE6], float)
        Image.fromarray((raw * (1 - m[..., None]) + paper * m[..., None] + 0.5).astype('uint8')).save(B.BUILD / '月_cover_I13.png', dpi=(300, 300))
    if not (B.BUILD / '月_cover_I14.png').exists():
        import numpy as np
        raw = np.asarray(Image.open(B.BUILD / '_I2_top.png'), float)
        h, w, _ = raw.shape
        xs = (np.arange(w) + 0.5) * 25.4 / 300 - B.BLEED
        ys = (np.arange(h) + 0.5) * 25.4 / 300 - B.BLEED
        def soft2(v, a, b, f):
            t = np.clip(np.minimum(v - (a - f), (b + f) - v) / f, 0, 1)
            return t * t * (3 - 2 * t)
        m = soft2(xs, 138, 210, 48)[None, :] * soft2(ys, 63, 100, 34)[:, None] * 0.87
        paper = np.array([0xF4, 0xEF, 0xE6], float)
        Image.fromarray((raw * (1 - m[..., None]) + paper * m[..., None] + 0.5).astype('uint8')).save(B.BUILD / '月_cover_I14.png', dpi=(300, 300))
    only = sys.argv[1:]  # 可只渲染指定 key，例如 python cover_variants.py G1 G2
    for k, html in VARIANTS.items():
        if only and k not in only:
            continue
        B.render(dict(name=f'cover_{k}'), out_dir=tmp, html_fn=lambda v, h=html: h)
        shutil.copyfile(tmp / f'cover_{k}_預覽.png', OUT / f'封面_{k}.png')
    shutil.rmtree(tmp, ignore_errors=True)
    cur = SRC.parent / '輸出' / '老印刷' / '全月預覽' / '00_封面.png'
    shutil.copyfile(cur, OUT / '封面_現行.png')
    names = [('F1（參考）', '封面_F1.png'), ('I2 上方不漸淡＋一一六直排', '封面_I2.png'),
             ('I1（參考）', '封面_I1.png'), ('現行', '封面_現行.png')]
    ims = [Image.open(OUT / f) for _, f in names]
    w, h = ims[0].size; sw, sh = w // 2, h // 2; gap, lab = 30, 70
    sheet = Image.new('RGB', (sw * 2 + gap * 3, (sh + lab) * 2 + gap * 3), (215, 210, 200))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype(r'C:\Windows\Fonts\msjh.ttc', 44)
    for i, ((t, _), im) in enumerate(zip(names, ims)):
        x = gap + (i % 2) * (sw + gap); y = gap + (i // 2) * (sh + lab + gap)
        d.text((x, y + 8), t, fill=(30, 30, 30), font=f)
        sheet.paste(im.resize((sw, sh), Image.LANCZOS), (x, y + lab))
    sheet.save(OUT / '比較_I2.png')
    print('done')


if __name__ == '__main__':
    main()
