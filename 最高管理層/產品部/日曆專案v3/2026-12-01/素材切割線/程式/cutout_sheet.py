"""素材線稿・手剪版（CEO 12-01：這次先不印背面，素材單獨印、手剪、貼在日曆背面）。

A4 橫式 1 張放 5 件，1:1、不鏡像（正向）。每件：
  剪裁外框＝切割外輪廓（含公頭）黑色實線、完整不斷開；內部線稿灰色；摺線淡灰虛線；外框外上方小字標編號與名稱。
純灰階（K only：黑／灰都用 CMYK 的 K）。
輸出：2026-12-01/印刷與切割檔/素材線稿_黑白_A4.pdf、素材線稿_黑白_A4_預覽.png
"""
import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as RC

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import make_cutlines as M     # noqa: E402
import render                 # noqa: E402,F401  （註冊中文字型 JH）

OUT = HERE.parents[1] / "印刷與切割檔"
SW, SH = 297.0, 210.0
MARGIN, GAP, LABEL_H = 8.0, 6.0, 5.0
LABEL = {"1 群山": "1 群山｜封面（背景板）", "2 101": "2 101｜第一週", "3 龍山寺": "3 龍山寺｜第二週",
         "4 迪化街": "4 迪化街｜第三週", "5 捷運": "5 捷運出口｜第四週"}
ROWS = [["1 群山", "2 101"], ["3 龍山寺", "4 迪化街", "5 捷運"]]
K_LINE, K_ART, K_FOLD = 1.0, 0.55, 0.3     # K 濃度：外框、線稿、摺線
NO_TEXT = True   # 12-03 CEO：手剪版不要任何文字（編號、尺寸、說明全拿掉）


def layout(P):
    """回傳 {名稱: (左, 上)}：每件切割外框（含公頭）左上角在紙上的位置（紙張座標，左上原點）。"""
    pos, y = {}, MARGIN
    for row in ROWS:
        ws = [P[n]["cut"].bounds[2] - P[n]["cut"].bounds[0] for n in row]
        hs = [P[n]["cut"].bounds[3] - P[n]["cut"].bounds[1] for n in row]
        x = MARGIN + (SW - 2 * MARGIN - (sum(ws) + GAP * (len(row) - 1))) / 2
        for n, w in zip(row, ws):
            pos[n] = (x, y + LABEL_H)
            x += w + GAP
        y += LABEL_H + max(hs) + GAP
    return pos


def gray_art(p):
    """線稿轉灰階：圖案外形與內部線都用灰（外框另外畫黑線），白底。"""
    ln = M.cp.linework(p["cv"], p["mk"], p["fx"])
    g = np.full(ln.shape[:2], 255, np.uint8)
    g[(ln[..., 0] < 250)] = int(255 * (1 - K_ART))
    return Image.fromarray(g, "L")


def main():
    pcs, *_ = M.main()
    P = {p["name"]: p for p in pcs}
    pos = layout(P)
    path = OUT / "素材線稿_黑白_A4.pdf"
    c = RC.Canvas(str(path), pagesize=(SW * mm, SH * mm))
    boxes = []
    for n, (L0, T0) in pos.items():
        p = P[n]
        bx0, by0, bx1, by1 = p["cut"].bounds
        X = lambda x: (L0 + x - bx0) * mm
        Y = lambda y: (SH - (T0 + by1 - y)) * mm
        im = gray_art(p)
        w, h = im.size[0] / M.K, im.size[1] / M.K
        c.drawImage(ImageReader(im), X(0), Y(0), w * mm, h * mm)          # 線稿（灰）
        c.setStrokeColorCMYK(0, 0, 0, K_FOLD); c.setLineWidth(0.25 * mm); c.setDash([1.2 * mm, 1.2 * mm])
        (sx0, sy0), (sx1, sy1) = p["score"].coords
        c.line(X(sx0), Y(sy0), X(sx1), Y(sy1)); c.setDash([])            # 摺線（淡灰虛線）
        c.setStrokeColorCMYK(0, 0, 0, K_LINE); c.setLineWidth(0.3 * mm); c.setLineJoin(1)
        pts = list(p["cut"].exterior.coords)
        pth = c.beginPath(); pth.moveTo(X(pts[0][0]), Y(pts[0][1]))
        for x, y in pts[1:]:
            pth.lineTo(X(x), Y(y))
        pth.close(); c.drawPath(pth, stroke=1, fill=0)                    # 剪裁外框（黑，完整）
        if not NO_TEXT:
            c.setFillColorCMYK(0, 0, 0, 1); c.setFont("JH", 7.5)
            c.drawString(L0 * mm, (SH - T0 + 1.6) * mm, f"{LABEL[n]}　{bx1 - bx0:.1f}×{by1 - by0:.1f} mm（含公頭）")
        boxes.append((n, L0, T0 - LABEL_H, L0 + bx1 - bx0, T0 + by1 - by0))
    if not NO_TEXT:
      c.setFillColorCMYK(0, 0, 0, 0.8); c.setFont("JH", 7)
      c.drawString(MARGIN * mm, (MARGIN + 1) * mm,
                 "素材線稿（手剪版）1:1　列印：A4 橫式、實際大小 100%、不縮放　黑實線＝沿線剪（含下方公頭）　灰虛線＝摺線　剪下後貼在日曆該頁背面")
    c.showPage(); c.save()
    # 檢查：間距、邊距
    gaps = []
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            dx = max(b[1] - a[3], a[1] - b[3], 0); dy = max(b[2] - a[4], a[2] - b[4], 0)
            gaps.append(max(dx, dy))
    marg = min(min(b[1], b[2], SW - b[3], SH - b[4]) for b in boxes)
    import pymupdf
    d = pymupdf.open(str(path))
    d[0].get_pixmap(dpi=150).save(str(OUT / "素材線稿_黑白_A4_預覽.png"))
    return boxes, min(gaps), marg


if __name__ == "__main__":
    boxes, g, m = main()
    for b in boxes:
        print(b[0], "x %.1f～%.1f y %.1f～%.1f" % (b[1], b[3], b[2], b[4]))
    print("最小件距", round(g, 1), "最小邊距", round(m, 1))
