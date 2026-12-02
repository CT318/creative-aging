"""B 部分：用平面設計師的正式頁面 PDF 產出正式的雙面印刷檔與快切機切割檔。

輸入：日曆版面設計/輸出/老印刷/全月預覽/正式頁面/00_封面.pdf～04_第四週.pdf（226×116，含 3 mm 出血，裁切線左上角在 (3,3)）
輸出：2026-12-01/印刷與切割檔/
  印刷_正面.pdf          5 頁 A4 橫式：日曆正面（含出血）置中＋左下 L 線（黑）。不印切割線。
  印刷_背面.pdf          5 頁 A4 橫式：背面素材線稿，長邊翻轉對位＋背面左下 L 線。
  切割_正面朝上.pdf      5 頁：紅切線（頁面外框含斷點、四角完整＋素材外輪廓含斷點與公頭）、綠壓線、黑 L 線。
  切割_背面朝上.pdf      5 頁：同上換到背面座標（長邊翻轉），L 線用背面那條。備用。
  備用_短邊翻轉/         若印表機的長邊／短邊和預期相反，用這裡的背面印刷檔與背面朝上切割檔。
  對位測試_長邊翻轉.pdf  只有頁框與 L 線的正反兩頁，先用一般紙印一張確認。
  對位預覽.png
幾何與 print_cut.py 相同（紙張座標原點＝左上角）。
"""
import io
import sys
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas as RC
from shapely.geometry import LineString

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import make_cutlines as M     # noqa: E402
import month_overlay as MO    # noqa: E402
import print_cut as PC        # noqa: E402

SRC = MO.SRC / "正式頁面"
OUT = HERE.parents[1] / "印刷與切割檔"
BLEED = 3.0
PT = 72 / 25.4


def front_print(path):
    """用 pymupdf 把設計師的 PDF（向量）原樣放到 A4 上：裁切線對齊頁面位置，出血往外 3 mm。"""
    doc = pymupdf.open()
    for pg, *_ in MO.PLACE:
        page = doc.new_page(width=PC.SW * PT, height=PC.SH * PT)
        src = pymupdf.open(str(SRC / f"{pg}.pdf"))
        r = pymupdf.Rect((PC.PX - BLEED) * PT, (PC.PY - BLEED) * PT,
                         (PC.PX + PC.PGW + BLEED) * PT, (PC.PY + PC.PGH + BLEED) * PT)
        page.show_pdf_page(r, src, 0)
        pts = [pymupdf.Point(x * PT, y * PT) for x, y in PC.l_line()]
        page.draw_polyline(pts, color=(0, 0, 0), width=PC.LW * PT, closePath=False)
    doc.save(str(path), garbage=3, deflate=True)


def back_print(path, flip):
    pcs = {p["name"]: p for p in PIECES}
    c = RC.Canvas(str(path), pagesize=(PC.SW * mm, PC.SH * mm))
    for pg, name, OX, GY, _ in MO.PLACE:
        PC.draw_back_print(c, pcs[name], OX, GY, flip); c.showPage()
    c.save()


def cut_files(path_front, path_back, flip):
    pcs = {p["name"]: p for p in PIECES}
    cf = RC.Canvas(str(path_front), pagesize=(PC.SW * mm, PC.SH * mm)) if path_front else None
    cb = RC.Canvas(str(path_back), pagesize=(PC.SW * mm, PC.SH * mm))
    B = PC.FLIPS[flip]
    rows = []
    for pg, name, OX, GY, _ in MO.PLACE:
        p = pcs[name]
        segs, score = PC.geometry(p, OX, GY)
        frame, ll = PC.frame_segs(), PC.l_line()
        if cf:
            PC.draw_cut(cf, frame, segs, score, ll); cf.showPage()
        tb = lambda pts: [B(x, y) for x, y in pts]
        PC.draw_cut(cb, [tb(f) for f in frame], [tb(s) for s in segs], tb(score), ll); cb.showPage()
        dmin, inside = PC.check_cut(frame, segs, score, ll)
        rows.append(dict(page=pg, name=name, segs=len(segs), dmin=dmin, inside=inside))
    if cf:
        cf.save()
    cb.save()
    return rows


def test_sheet(path, flip):
    B = PC.FLIPS[flip]
    c = RC.Canvas(str(path), pagesize=(PC.SW * mm, PC.SH * mm))
    c.setLineWidth(0.2 * mm)
    c.drawPath(PC.pdf_path(c, PC.page_frame()[:-1], close=True), stroke=1, fill=0)
    c.drawPath(PC.pdf_path(c, PC.l_line()), stroke=1, fill=0)
    c.drawString((PC.PX + 5) * mm, (PC.SH - PC.PY - 10) * mm, "FRONT")
    c.showPage()
    c.drawPath(PC.pdf_path(c, [B(x, y) for x, y in PC.page_frame()[:-1]], close=True), stroke=1, fill=0)
    c.drawPath(PC.pdf_path(c, PC.l_line()), stroke=1, fill=0)
    bx, by = B(PC.PX + 5, PC.PY + 10)
    c.drawString(bx * mm, (PC.SH - by) * mm, "BACK")
    c.showPage(); c.save()


def verify(path_cut, n_expected):
    """讀回切割檔：顏色只有紅／綠／黑；黑線＝L 線且每頁位置相同；紅線不相交不相接；頁面外框 220×110。"""
    d = pymupdf.open(str(path_cut))
    res = []
    for i, page in enumerate(d):
        cols, reds, ls = {}, [], []
        for dr in page.get_drawings():
            col = tuple(round(v, 3) for v in (dr.get("color") or ()))
            cols[col] = cols.get(col, 0) + 1
            pts = []
            for it in dr["items"]:
                if it[0] == "l":
                    pts += [it[1], it[2]]
                elif it[0] == "re":
                    r = it[1]; pts += [r.tl, r.tr, r.br, r.bl, r.tl]
            pts = [(p.x / PT, p.y / PT) for p in pts]
            if col == (1.0, 0.0, 0.0):
                reds.append(LineString(pts))
            if col == (0.0, 0.0, 0.0):
                ls.append(pts)
        dmin = min(reds[a].distance(reds[b]) for a in range(len(reds)) for b in range(a + 1, len(reds)))
        from shapely.ops import unary_union
        fb = unary_union(reds).bounds            # 頁框在最外圈，紅線整體外框＝頁框
        res.append(dict(page=i + 1, colors=sorted(cols), red=len(reds), red_min_gap=round(dmin, 2),
                        frame=(round(fb[2] - fb[0], 2), round(fb[3] - fb[1], 2)),
                        lline=[(round(x, 2), round(y, 2)) for x, y in (ls[0][0], ls[0][-1])] if ls else None))
    return res


def overview(path):
    """對位預覽：每張一列——①正面印刷＋切割線 ②背面印刷（長邊翻轉，背面看）③背面透光看（翻回正面座標）＋切割線。"""
    dpi = 80
    fp = pymupdf.open(str(OUT / "印刷_正面.pdf")); bp = pymupdf.open(str(OUT / "印刷_背面.pdf"))
    cp_ = pymupdf.open(str(OUT / "切割_正面朝上.pdf"))
    R = lambda d, i: Image.open(io.BytesIO(d[i].get_pixmap(dpi=dpi).tobytes("png"))).convert("RGB")
    tiles = []
    k = dpi / 25.4
    pcs = {p["name"]: p for p in PIECES}

    def lines(im, pg_i):
        _, name, OX, GY, _w = MO.PLACE[pg_i]
        segs, score = PC.geometry(pcs[name], OX, GY)
        d = ImageDraw.Draw(im)
        for fs in PC.frame_segs():
            d.line([(x * k, y * k) for x, y in fs], fill=(255, 0, 0), width=2)
        for s in segs:
            d.line([(x * k, y * k) for x, y in s], fill=(255, 0, 0), width=2)
        d.line([(x * k, y * k) for x, y in score], fill=(0, 170, 0), width=2)
        return im

    for i in range(len(MO.PLACE)):
        f, b = R(fp, i), R(bp, i)
        bt = np.asarray(b.transpose(Image.FLIP_TOP_BOTTOM)).astype(float)   # 長邊翻轉：透光看＝上下翻回
        c3 = np.where((bt.mean(2) < 235)[..., None], bt, 255.0).astype(np.uint8)
        tiles.append((MO.PLACE[i][0], lines(f, i), b, lines(Image.fromarray(c3), i)))
    w, h = tiles[0][1].size
    lab, gap = 34, 14
    sheet = Image.new("RGB", (3 * w + 4 * gap, len(tiles) * (h + lab + gap) + lab + gap), (225, 225, 225))
    d = ImageDraw.Draw(sheet); f1 = ImageFont.truetype("msjh.ttc", 22)
    heads = ["① 正面印刷＋切割線（紅＝切線、綠＝壓線）", "② 背面印刷（長邊翻轉，從背面看）", "③ 背面透光看（翻回正面方向）＋切割線：黑灰線稿應落在紅線內"]
    for j, t in enumerate(heads):
        d.text((gap + j * (w + gap), 8), t, fill=(20, 20, 20), font=f1)
    y = lab + gap
    for name, a, b, c3 in tiles:
        d.text((gap, y), name, fill=(20, 20, 20), font=f1)
        for j, im in enumerate((a, b, c3)):
            sheet.paste(im, (gap + j * (w + gap), y + lab - 6))
        y += h + lab + gap
    sheet.save(path)


def main():
    global PIECES
    PIECES, *_ = M.main()
    OUT.mkdir(exist_ok=True)
    (OUT / "備用_短邊翻轉").mkdir(exist_ok=True)
    front_print(OUT / "印刷_正面.pdf")
    back_print(OUT / "印刷_背面.pdf", "長邊翻轉")
    back_print(OUT / "備用_短邊翻轉" / "印刷_背面_短邊翻轉.pdf", "短邊翻轉")
    rows = cut_files(OUT / "切割_正面朝上.pdf", OUT / "切割_背面朝上.pdf", "長邊翻轉")
    cut_files(None, OUT / "備用_短邊翻轉" / "切割_背面朝上_短邊翻轉.pdf", "短邊翻轉")
    test_sheet(OUT / "對位測試_長邊翻轉.pdf", "長邊翻轉")
    test_sheet(OUT / "備用_短邊翻轉" / "對位測試_短邊翻轉.pdf", "短邊翻轉")
    overview(OUT / "對位預覽.png")
    v1 = verify(OUT / "切割_正面朝上.pdf", 5)
    v2 = verify(OUT / "切割_背面朝上.pdf", 5)
    fp = pymupdf.open(str(OUT / "印刷_正面.pdf")); bp = pymupdf.open(str(OUT / "印刷_背面.pdf"))
    sizes = {k: [(round(p.rect.width / PT, 1), round(p.rect.height / PT, 1)) for p in d] for k, d in
             (("印刷_正面", fp), ("印刷_背面", bp))}
    return rows, v1, v2, sizes


if __name__ == "__main__":
    rows, v1, v2, sizes = main()
    for r in rows: print(r)
    for r in v1: print("正面朝上", r)
    for r in v2: print("背面朝上", r)
    print(sizes)
