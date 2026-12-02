"""輸出：總覽 PDF（A3 1:1，含淡灰參考）、切割用 PDF（只有紅綠黑）、預覽 PNG、單件 SVG、檢查報告。"""
import base64
import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as RC
from reportlab.lib.utils import ImageReader

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_cutlines as M   # noqa: E402

OUT = M.OUT
PW, PH = 420, 297
LW = 0.1                     # 線寬 mm
GREY_TXT = (0.45, 0.45, 0.45)
# 每件放置：左下角原點（素材 x=0、地面線 y=0）在頁面上的位置（mm，自頁面左下角）
POS = {"1 群山": (20, 160), "2 101": (165, 160), "3 龍山寺": (288, 160),
       "4 迪化街": (20, 45), "5 捷運": (115, 45)}

pdfmetrics.registerFont(TTFont("JH", "C:/Windows/Fonts/msjh.ttc", subfontIndex=0))


def ref_image(p):
    """淡灰參考：內部上色線＋圖案原本的外形（很淡），透明背景。"""
    ln = M.cp.linework(p["cv"], p["mk"], p["fx"])
    rgba = np.zeros(ln.shape[:2] + (4,), np.uint8)
    grey = (ln[..., 0] == 170)
    edge = (ln[..., 0] == 0)
    rgba[grey] = (175, 175, 175, 255)
    rgba[edge] = (215, 215, 215, 255)
    return Image.fromarray(rgba, "RGBA")


def path_of(c, coords, X, Y, close=True):
    pth = c.beginPath()
    pts = list(coords)
    if close and pts[0] == pts[-1]:
        pts = pts[:-1]
    pth.moveTo(X(pts[0][0]), Y(pts[0][1]))
    for x, y in pts[1:]:
        pth.lineTo(X(x), Y(y))
    if close:
        pth.close()
    return pth


def draw_page(pcs, pdf, with_ref):
    c = RC.Canvas(str(pdf), pagesize=(PW * mm, PH * mm))
    c.setLineJoin(1); c.setLineCap(1)
    if with_ref:
        c.setFont("JH", 9); c.setFillColorRGB(*GREY_TXT)
        c.drawString(20 * mm, (PH - 14) * mm, "日曆專案v3　2027 年 2 月台北　素材切割線（A3 橫式 1:1，列印選「實際大小」）　單位 mm")
        c.setFont("JH", 7)
        c.drawString(20 * mm, (PH - 20) * mm, "紅＝切線（每件外框一圈含公頭 25×7，斷點 5.5 mm 處斷開）　綠＝壓線（摺線，兩端離切線 1 mm）　淡灰＝上色線與圖案原外形，僅供參考，不切　左下黑色 L 線＝對位線")
    for p in pcs:
        ox, oy = POS[p["name"]]
        X = lambda x, ox=ox: (ox + x) * mm
        Y = lambda y, oy=oy: (oy + y) * mm
        if with_ref:
            im = ref_image(p)
            w, h = im.size
            c.drawImage(ImageReader(im), X(0), Y(0), w / M.K * mm, h / M.K * mm, mask="auto")
        c.setLineWidth(LW * mm)
        c.setStrokeColorRGB(*M.RED)
        for seg in p["segs"]:      # 外框在留點處斷開，每段一條開放線
            c.drawPath(path_of(c, seg, X, Y, close=False), stroke=1, fill=0)
        c.setStrokeColorRGB(*M.GREEN)
        (x0, y0), (x1, y1) = p["score"].coords
        c.line(X(x0), Y(y0), X(x1), Y(y1))
        if with_ref:
            lab, pg, ang = M.INFO[p["name"]]
            bx0, _, bx1, by1 = p["cut"].bounds
            c.setFillColorRGB(*GREY_TXT); c.setFont("JH", 8.5)
            c.drawString(X(bx0), Y(-TAB_LABEL_DY), f"{lab}｜{pg}｜{ang}")
            c.setFont("JH", 6.5)
            c.drawString(X(bx0), Y(-TAB_LABEL_DY - 4),
                         f"切線外框 {bx1 - bx0:.1f} × {by1:.1f}（+公頭 7）　摺線距原左緣 {p['fx']:.1f}（距切線左緣 {p['fx'] - bx0:.1f}）")
    # 左下 L 型對位線（黑）
    c.setStrokeColorRGB(*M.BLACK); c.setLineWidth(LW * mm)
    pth = c.beginPath(); pth.moveTo(5 * mm, (PH - 5) * mm); pth.lineTo(5 * mm, 5 * mm); pth.lineTo((PW - 5) * mm, 5 * mm)
    c.drawPath(pth, stroke=1, fill=0)
    c.showPage(); c.save()


TAB_LABEL_DY = 12


def write_svg(p):
    x0, y0, x1, y1 = p["cut"].bounds
    m = 3
    W, H = x1 - x0 + 2 * m, y1 - y0 + 2 * m
    tx = lambda x: x - x0 + m
    ty = lambda y: y1 - y + m
    paths = "\n".join(
        '    <path d="M ' + " L ".join(f"{tx(x):.3f},{ty(y):.3f}" for x, y in seg)
        + f'" fill="none" stroke="#FF0000" stroke-width="{LW}" stroke-linejoin="round"/>' for seg in p["segs"])
    (sx0, sy0), (sx1, sy1) = p["score"].coords
    im = ref_image(p); buf = io.BytesIO(); im.save(buf, "PNG")
    b64 = base64.b64encode(buf.getvalue()).decode()
    iw, ih = im.size[0] / M.K, im.size[1] / M.K
    lab, pg, ang = M.INFO[p["name"]]
    s = f'''<?xml version="1.0" encoding="UTF-8"?>
<!-- 日曆專案v3 {lab}（{pg}，{ang}）切割線，1:1，單位 mm。
     原點說明：11-30 素材線稿的左下角（地面線）在本檔的 ({tx(0):.3f}, {ty(0):.3f})。
     切線在斷點（5.5 mm，共 {len(p["segs"])} 個）處斷開，每段一條開放線。
     「參考_上色線_可刪」圖層只是對位參考，送切前請刪除或隱藏。 -->
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W:.3f}mm" height="{H:.3f}mm" viewBox="0 0 {W:.3f} {H:.3f}">
  <g id="參考_上色線_可刪" opacity="1">
    <image x="{tx(0):.3f}" y="{ty(ih):.3f}" width="{iw:.3f}" height="{ih:.3f}" xlink:href="data:image/png;base64,{b64}"/>
  </g>
  <g id="切線_紅">
{paths}
  </g>
  <g id="壓線_綠">
    <line x1="{tx(sx0):.3f}" y1="{ty(sy0):.3f}" x2="{tx(sx1):.3f}" y2="{ty(sy1):.3f}" stroke="#00FF00" stroke-width="{LW}"/>
  </g>
</svg>
'''
    d_out = OUT / "單件SVG"; d_out.mkdir(exist_ok=True)
    (d_out / f"{M.FILE[p['name']]}_切割線.svg").write_text(s, encoding="utf-8")


def verify_pdf(pdf):
    """讀回 PDF 的向量路徑：顏色只有紅/綠/黑；回傳每條紅線是否封閉（留點版應全部是開放線）。"""
    import pymupdf
    doc = pymupdf.open(str(pdf)); cols = {}; reds = []
    for dr in doc[0].get_drawings():
        col = tuple(round(v, 3) for v in (dr.get("color") or ()))
        cols[col] = cols.get(col, 0) + 1
        if col == (1.0, 0.0, 0.0):
            it = dr["items"]
            reds.append(bool(dr.get("closePath")) or (it[0][1] == it[-1][-1]))
    return cols, reds


def preview(pdf, png):
    import pymupdf
    doc = pymupdf.open(str(pdf))
    pix = doc[0].get_pixmap(dpi=200)
    pix.save(str(png))


def main():
    pcs, ext, base_d, after_d = M.main()
    draw_page(pcs, OUT / "素材切割線_總覽.pdf", True)
    draw_page(pcs, OUT / "素材切割線_切割用.pdf", False)
    preview(OUT / "素材切割線_總覽.pdf", OUT / "素材切割線_總覽_預覽.png")
    for p in pcs:
        write_svg(p)
    return pcs, ext, base_d, after_d


if __name__ == "__main__":
    pcs, ext, base_d, after_d = main()
    for p in pcs:
        print(p["name"], M.checks(p), f"細 {M.min_width(p['cut']):.2f}", f"圖案離切線 {M.art_clearance(p):.2f}")
    print(verify_pdf(OUT / "素材切割線_切割用.pdf"))
    print(verify_pdf(OUT / "素材切割線_總覽.pdf"))
