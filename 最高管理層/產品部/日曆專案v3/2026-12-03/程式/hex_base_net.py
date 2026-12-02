# -*- coding: utf-8 -*-
"""六角底座紙模展開圖（A4 橫式 1:1）。印出來貼在厚紙上，照線剪、摺。

六角形邊長 70、側牆高 13（與 3D 底座同尺寸）；尖角朝前後、左右是平邊（日曆座貼左側平邊）。
每面牆一端有一片黏貼片（摺 60° 黏在相鄰牆的內側）。
頂面畫出素材開槽位置（座標取自 2026-11-30/素材線稿/開槽座標.csv，原點＝六角中心、y 向後）。
輸出：../印刷與切割檔/4_底座展開圖_A4_1比1.pdf、預覽_底座展開圖.png
"""
import csv
import math
from pathlib import Path

from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "印刷與切割檔"
CSV = HERE.parents[1] / "2026-11-30" / "素材線稿" / "開槽座標.csv"
PW, PH = 297.0, 210.0
SIDE, WALL = 70.0, 13.0
CX, CY = PW / 2, PH / 2 + 2          # 六角中心（紙張座標，原點左上、y 向下）
TAB_D = 5.0                           # 黏貼片深度

pdfmetrics.registerFont(TTFont("TC", r"C:\Windows\Fonts\msjh.ttc", subfontIndex=0))


def P(x, y):
    """底座座標（y 向後）→ reportlab 座標（原點左下）。紙上：後＝上。"""
    return ((CX + x) * mm, (PH - (CY - y)) * mm)


def add(a, b, k=1.0):
    return (a[0] + b[0] * k, a[1] + b[1] * k)


def main():
    OUT.mkdir(exist_ok=True)
    pdf = OUT / "4_底座展開圖_A4_1比1.pdf"
    c = canvas.Canvas(str(pdf), pagesize=(PW * mm, PH * mm))
    hexv = [(SIDE * math.cos(math.radians(a)), SIDE * math.sin(math.radians(a)))
            for a in (90, 30, -30, -90, -150, 150)]   # 順時針
    cut, fold = [], []
    for i in range(6):
        a, b = hexv[i], hexv[(i + 1) % 6]
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        r = math.hypot(mx, my)
        n = (mx / r, my / r)                       # 外法向
        u = ((b[0] - a[0]) / SIDE, (b[1] - a[1]) / SIDE)
        a2, b2 = add(a, n, WALL), add(b, n, WALL)
        fold.append((a, b))                        # 牆與頂面的摺線
        # 黏貼片接在牆的 b 端（短邊 b→b2），往 u 方向伸出（進入相鄰牆之間的 60° 空隙）
        t0, t1 = add(b, n, 0.5), b2
        t2 = add(add(b, n, WALL - 1.0), u, TAB_D)
        t3 = add(add(b, n, 9.0), u, TAB_D)
        fold.append((t0, t1))
        cut += [(a, a2), (a2, b2), (b2, t2), (t2, t3), (t3, t0), (t0, b)]
    # 實線＝剪
    c.setStrokeColorRGB(0, 0, 0); c.setLineWidth(0.6)
    for p, q in cut:
        c.line(*P(*p), *P(*q))
    # 虛線＝摺
    c.setDash(3, 2); c.setLineWidth(0.5); c.setStrokeColorRGB(0.35, 0.35, 0.35)
    for p, q in fold:
        c.line(*P(*p), *P(*q))
    c.setDash()
    # 開槽（細長方形）
    c.setStrokeColorRGB(0.75, 0.15, 0.1); c.setLineWidth(0.35)
    with open(CSV, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            x, y = float(row["槽中心x"]), float(row["槽中心y"])
            ang = math.radians(float(row["槽方向角度(度,自x軸)"]))
            L, W = float(row["槽長"]), float(row["槽寬"])
            u = (math.cos(ang), math.sin(ang)); v = (-u[1], u[0])
            pts = [add(add((x, y), u, s * L / 2), v, t * W / 2) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            p = c.beginPath(); p.moveTo(*P(*pts[0]))
            for q in pts[1:]:
                p.lineTo(*P(*q))
            p.close(); c.drawPath(p, stroke=1, fill=0)
    # 文字：12-03 CEO 指示全部拿掉（標題、說明、前／後、日曆座標示）
    # 比例尺
    c.setStrokeColorRGB(0, 0, 0); c.setLineWidth(0.6); bx, by = 12 * mm, 14 * mm
    c.line(bx, by, bx + 50 * mm, by)
    for k in range(6):
        c.line(bx + k * 10 * mm, by, bx + k * 10 * mm, by + (2.5 if k % 5 else 4) * mm)
    c.showPage(); c.save()
    import pymupdf
    d = pymupdf.open(str(pdf)); d[0].get_pixmap(dpi=110).save(str(OUT / "預覽_底座展開圖.png"))
    print("ok", pdf)


if __name__ == "__main__":
    main()
