"""雙面印刷檔＋台科大快切機切割檔（A 部分：先用全月預覽 PNG 試作；B 部分換成平面設計師的正式頁面 PDF）。

紙張：A4 橫式 297×210，每張一頁；頁面 220×110 放在正中間（左上角在紙上 (38.5, 50)）。
座標：紙張座標，原點＝紙張左上角，x 向右、y 向下，單位 mm（畫 PDF 時再換成左下原點）。

正面（看得到水彩的那面）：
  印刷：頁面圖（裁切尺寸，無出血）＋左下 L 型對位線（黑）。
  切割（正面朝上）：頁面外框 220×110（紅，長邊 5、短邊 3 個 4.0 mm 斷點，四角完整切開）、素材外輪廓（紅，含公頭、斷點處斷開，左右鏡像）、
        摺線（綠壓線）、左下 L 型對位線（黑，和印刷檔同一條）。
背面（素材線稿）：素材原本（未鏡像）的線稿——圖案外形黑線、內部上色線灰線、摺線淡灰虛線，
  位置與正面切線完全對應；左下也有一條 L 型對位線（背面自己的左下）。
  翻面方式（紙張實體翻轉）：
    長邊翻轉＝以 297 mm 的長邊為軸翻面：背面座標 (X, 210−Y)。背面的線稿看起來是上下顛倒（轉 180°）的。
    短邊翻轉＝以 210 mm 的短邊為軸翻面：背面座標 (297−X, Y)。背面的線稿看起來是正的。
  CEO 指定長邊翻轉為主；短邊翻轉版本一併輸出備用。印表機驅動的「長邊／短邊」名稱和紙張方向有關，
  正式印之前請先用「對位測試」那一份印一張，對著光看正反兩條 L 線與框線是否重合。
另外輸出「背面朝上」的切割檔（備用）：切割幾何照翻轉方式換到背面座標，L 線用背面那條。

輸出：../印刷切割檔/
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
import month_overlay as MO    # noqa: E402

OUT = HERE.parent / "印刷切割檔"
SW, SH = 297.0, 210.0               # A4 橫式
PGW, PGH = 220.0, 110.0
PX, PY = (SW - PGW) / 2, (SH - PGH) / 2   # 頁面左上角在紙上的位置 (38.5, 50)
LW = 0.1                            # 切割線寬 mm
L_INSET = 5.0                       # L 型對位線離紙邊 5 mm（同 v1 台北 v2～v5）
FLIPS = {"長邊翻轉": lambda X, Y: (X, SH - Y), "短邊翻轉": lambda X, Y: (SW - X, Y)}
LINE_GREY = (150, 150, 150)


def l_line():
    """左下 L 型：左邊直線（上→下）接底邊直線（左→右），一筆。紙張座標。"""
    return [(L_INSET, L_INSET), (L_INSET, SH - L_INSET), (SW - L_INSET, SH - L_INSET)]


def page_frame():
    return [(PX, PY), (PX + PGW, PY), (PX + PGW, PY + PGH), (PX, PY + PGH), (PX, PY)]


FRAME_BR = {"long": 5, "short": 3}   # 頁框斷點：長邊 5、短邊 3（各邊均分，斷點在每段中央，四角完整切開）


def frame_segs():
    """頁面外框 220×110 的切線，在斷點（BR_GAP，現為 4.0 mm）處斷開；四角不留斷點，角落兩邊的段合併成 L 型一筆。"""
    from make_cutlines import BR_GAP
    corners = page_frame()[:-1]
    sides = []
    for i in range(4):
        (x0, y0), (x1, y1) = corners[i], corners[(i + 1) % 4]
        L = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        n = FRAME_BR["long"] if L > 150 else FRAME_BR["short"]
        cuts = [L * (k + 0.5) / n for k in range(n)]          # 斷點中心
        bounds = [0.0] + [v for c in cuts for v in (c - BR_GAP / 2, c + BR_GAP / 2)] + [L]
        pt = lambda s: (x0 + (x1 - x0) * s / L, y0 + (y1 - y0) * s / L)
        sides.append([[pt(bounds[2 * k]), pt(bounds[2 * k + 1])] for k in range(n + 1)])
    out = []
    for k in range(4):
        out += sides[k][1:-1]
        out.append(sides[k][-1] + sides[(k + 1) % 4][0][1:])   # 角：上一邊最後一段＋下一邊第一段
    return out


def front_map(p, OX, GY):
    """素材座標 → 正面紙張座標（左右鏡像）。"""
    return lambda x, y: (PX + OX + (p["Wm"] - x), PY + GY - y)


def pdf_path(c, pts, close=False):
    pth = c.beginPath()
    pth.moveTo(pts[0][0] * mm, (SH - pts[0][1]) * mm)
    for x, y in pts[1:]:
        pth.lineTo(x * mm, (SH - y) * mm)
    if close:
        pth.close()
    return pth


def draw_cut(c, frame, segs, score, lline):
    c.setLineWidth(LW * mm); c.setLineJoin(1); c.setLineCap(1)
    c.setStrokeColorRGB(1, 0, 0)
    for s in frame:                                                        # 頁面外框：斷點處斷開、四角完整
        c.drawPath(pdf_path(c, s), stroke=1, fill=0)
    for s in segs:
        c.drawPath(pdf_path(c, s), stroke=1, fill=0)
    c.setStrokeColorRGB(0, 1, 0)
    c.drawPath(pdf_path(c, score), stroke=1, fill=0)
    c.setStrokeColorRGB(0, 0, 0)
    c.drawPath(pdf_path(c, lline), stroke=1, fill=0)


def back_art(p, OX, GY, flip):
    """背面線稿：回傳 (RGBA 影像, 紙張上的左上角 X, Y, 寬, 高)。影像已依翻轉方向旋轉／翻轉。"""
    ln = M.cp.linework(p["cv"], p["mk"], p["fx"])
    rgba = np.zeros(ln.shape[:2] + (4,), np.uint8)
    rgba[ln[..., 0] == 170] = LINE_GREY + (255,)
    rgba[ln[..., 0] == 0] = (0, 0, 0, 255)
    im = Image.fromarray(rgba, "RGBA")
    Hm = ln.shape[0] / M.K; Wm = ln.shape[1] / M.K
    F = front_map(p, OX, GY); B = FLIPS[flip]
    to = lambda x, y: B(*F(x, y))
    (X00, Y00), (X10, _), (_, Y01) = to(0, 0), to(Wm, 0), to(0, Hm)
    if X10 < X00:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)      # 素材 x 增加 → 紙張 X 減少
    if Y01 > Y00:
        im = im.transpose(Image.FLIP_TOP_BOTTOM)      # 素材往上 → 紙張往下
    return im, min(X00, X10), min(Y00, Y01), Wm, Hm


def draw_back_print(c, p, OX, GY, flip):
    im, X, Y, w, h = back_art(p, OX, GY, flip)
    c.drawImage(ImageReader(im), X * mm, (SH - Y - h) * mm, w * mm, h * mm, mask="auto")
    F = front_map(p, OX, GY); B = FLIPS[flip]
    sc = [B(*F(x, y)) for x, y in p["score"].coords]
    c.setStrokeColorRGB(*(v / 255 for v in (190, 190, 190))); c.setLineWidth(0.2 * mm); c.setDash([1.2 * mm, 1.2 * mm])
    c.drawPath(pdf_path(c, sc), stroke=1, fill=0); c.setDash([])
    c.setStrokeColorRGB(0, 0, 0); c.setLineWidth(LW * mm)
    c.drawPath(pdf_path(c, l_line()), stroke=1, fill=0)


def draw_front_print(c, page_png):
    c.drawImage(ImageReader(str(page_png)), PX * mm, (SH - PY - PGH) * mm, PGW * mm, PGH * mm)
    c.setStrokeColorRGB(0, 0, 0); c.setLineWidth(LW * mm)
    c.drawPath(pdf_path(c, l_line()), stroke=1, fill=0)


def geometry(p, OX, GY):
    F = front_map(p, OX, GY)
    segs = [[F(x, y) for x, y in s] for s in p["segs"]]
    score = [F(x, y) for x, y in p["score"].coords]
    return segs, score


def check_cut(frame, segs, score, lline):
    """線段不重疊、不相接：每對線段之間的距離 > 0.5 mm（壓線端點離切線約 1 mm）。"""
    from shapely.geometry import LineString
    geoms = [LineString(f) for f in frame] + [LineString(s) for s in segs] + [LineString(score), LineString(lline)]
    dmin = min(geoms[i].distance(geoms[j]) for i in range(len(geoms)) for j in range(i + 1, len(geoms)))
    inside = all(PX + 4 <= x <= PX + PGW - 4 and PY + 4 <= y <= PY + PGH - 4 for s in segs for x, y in s)
    return dmin, inside


def main(page_src=None):
    """page_src：{頁名: 正面頁面圖檔}；預設用全月預覽 PNG（試作）。B 部分改傳設計師的頁面檔。"""
    pcs, *_ = M.main()
    P = {p["name"]: p for p in pcs}
    OUT.mkdir(exist_ok=True)
    src = page_src or {pg: MO.SRC / f"{pg}.png" for pg, *_ in MO.PLACE}
    size = (SW * mm, SH * mm)
    duplex = {k: RC.Canvas(str(OUT / f"雙面印刷_{k}_10頁.pdf"), pagesize=size) for k in FLIPS}
    cut_front = RC.Canvas(str(OUT / "切割_正面朝上_5張.pdf"), pagesize=size)
    cut_back = {k: RC.Canvas(str(OUT / f"切割_背面朝上_{k}_5張.pdf"), pagesize=size) for k in FLIPS}
    rows = []
    for pg, name, OX, GY, _ in MO.PLACE:
        p = P[name]
        segs, score = geometry(p, OX, GY)
        frame, ll = frame_segs(), l_line()
        dmin, inside = check_cut(frame, segs, score, ll)
        # 單張切割檔（正面朝上）
        for c in (cut_front, RC.Canvas(str(OUT / f"{pg}_切割_正面朝上.pdf"), pagesize=size)):
            draw_cut(c, frame, segs, score, ll); c.showPage()
            if c is not cut_front:
                c.save()
        # 背面朝上（備用）：幾何換到背面座標；L 線用背面自己的那條（背面左下）
        for k, B in FLIPS.items():
            tb = lambda pts: [B(x, y) for x, y in pts]
            draw_cut(cut_back[k], [tb(f) for f in frame], [tb(s) for s in segs], tb(score), ll); cut_back[k].showPage()
        # 雙面印刷（正、背交錯）
        for k in FLIPS:
            draw_front_print(duplex[k], src[pg]); duplex[k].showPage()
            draw_back_print(duplex[k], p, OX, GY, k); duplex[k].showPage()
        xs = [x for s in segs for x, _ in s]; ys = [y for s in segs for _, y in s]
        rows.append(dict(page=pg, name=name, n=len(segs), dmin=dmin, inside=inside,
                         box=(min(xs), min(ys), max(xs), max(ys))))
    cut_front.save()
    for c in list(cut_back.values()) + list(duplex.values()):
        c.save()
    # 對位測試：只有框線與 L 線，正背兩面
    for k, B in FLIPS.items():
        c = RC.Canvas(str(OUT / f"對位測試_{k}.pdf"), pagesize=size)
        c.setLineWidth(0.2 * mm)
        c.drawPath(pdf_path(c, page_frame()[:-1], close=True), stroke=1, fill=0)
        c.drawPath(pdf_path(c, l_line()), stroke=1, fill=0)
        c.drawString((PX + 5) * mm, (SH - PY - 10) * mm, f"FRONT  {k}")
        c.showPage()
        c.drawPath(pdf_path(c, [B(x, y) for x, y in page_frame()[:-1]], close=True), stroke=1, fill=0)
        c.drawPath(pdf_path(c, l_line()), stroke=1, fill=0)
        bx, by = B(PX + 5, PY + 10)
        c.drawString(bx * mm, (SH - by) * mm, f"BACK  {k}")
        c.showPage(); c.save()
    return rows


def preview():
    """自審用：正面印刷＋切割線，疊上「透光看到的背面線稿」（背面線稿換回正面座標，應與切線重合）。"""
    import pymupdf
    OUTP = OUT / "對位檢查"; OUTP.mkdir(exist_ok=True)
    d1 = pymupdf.open(str(OUT / "雙面印刷_長邊翻轉_10頁.pdf"))
    d2 = pymupdf.open(str(OUT / "切割_正面朝上_5張.pdf"))
    for i, (pg, *_r) in enumerate(MO.PLACE):
        front = Image.open(io.BytesIO(d1[2 * i].get_pixmap(dpi=120).tobytes("png"))).convert("RGB")
        back = Image.open(io.BytesIO(d1[2 * i + 1].get_pixmap(dpi=120).tobytes("png"))).convert("RGB")
        back = back.transpose(Image.FLIP_TOP_BOTTOM)          # 長邊翻轉：透光看＝上下翻回來
        cut = Image.open(io.BytesIO(d2[i].get_pixmap(dpi=120).tobytes("png"))).convert("RGB")
        a = np.asarray(front).astype(float) * 0.55 + 255 * 0.45
        bk = np.asarray(back).astype(float)
        a = np.minimum(a, np.where(bk < 200, bk * 0.6 + 40, 255)[..., :3])
        ct = np.asarray(cut)
        red = (ct[..., 0] > 200) & (ct[..., 1] < 80)
        grn = (ct[..., 1] > 200) & (ct[..., 0] < 80)
        a[red] = (255, 0, 0); a[grn] = (0, 200, 0)
        Image.fromarray(a.astype(np.uint8)).save(OUTP / f"{pg}_正面印刷＋背面線稿透光＋切割線.png")


if __name__ == "__main__":
    for r in main():
        print(r)
    preview()
