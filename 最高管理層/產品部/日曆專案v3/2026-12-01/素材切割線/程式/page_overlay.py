"""第一週頁面＋101 素材切割位置（正面看）的對位預覽。

素材線稿印在日曆頁背面，從正面看是左右鏡像，所以這裡把 101 的切線（含公頭、留點）左右鏡像後，
用黑色線疊在第一週頁面（老印刷 A）上。只讀第一週的預覽圖，不修改任何第一週檔案。

座標：頁面 220×110 mm（裁切後），原點＝頁面左上角，x 向右、y 向下。
鏡像：以素材寬 100 的中線為軸（摺線 x=50 鏡像後仍在 50）。
  頁面 x = OX + (100 − 素材 x)，頁面 y = GY − 素材 y。
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as RC

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import make_cutlines as M   # noqa: E402

PAGE_PNG = HERE.parents[1] / "日曆版面設計" / "輸出" / "老印刷" / "第一週_老印刷A_做舊_預覽.png"
OUT = HERE.parent / "頁面對位"
PW, PH = 220.0, 110.0
OX = 101.0      # 與全月預覽（month_overlay.py）相同：101 塔身 x 151，對齊水彩裡的 101
GY = 95.0       # 地面線在頁面 y=95（由上往下量）；公頭下緣 102，不碰下方紅色色帶


def to_page(x, y):
    return OX + (100.0 - x), GY - y


def main():
    pcs, *_ = M.main()
    p = next(q for q in pcs if q["name"] == "2 101")
    segs = [[to_page(x, y) for x, y in s] for s in p["segs"]]
    score = [to_page(x, y) for x, y in p["score"].coords]
    xs = [x for s in segs for x, _ in s]; ys = [y for s in segs for _, y in s]
    box = (min(xs), min(ys), max(xs), max(ys))
    OUT.mkdir(exist_ok=True)

    # PNG：直接畫在 300 dpi 預覽圖上
    im = Image.open(PAGE_PNG).convert("RGB")
    k = im.size[0] / PW
    d = ImageDraw.Draw(im)
    for s in segs:
        d.line([(x * k, y * k) for x, y in s], fill=(0, 0, 0), width=3, joint="curve")
    (x0, y0), (x1, y1) = score
    yy = y0
    while yy > y1:      # 壓線：黑色虛線（只是標示摺線位置）
        d.line([(x0 * k, yy * k), (x0 * k, max(yy - 1.5, y1) * k)], fill=(0, 0, 0), width=2)
        yy -= 3.0
    im.save(OUT / "第一週_101切割位置_預覽.png", dpi=(300, 300))

    # PDF：頁面預覽圖當底＋向量黑線，1:1
    c = RC.Canvas(str(OUT / "第一週_101切割位置_預覽.pdf"), pagesize=(PW * mm, PH * mm))
    c.drawImage(ImageReader(str(PAGE_PNG)), 0, 0, PW * mm, PH * mm)
    c.setStrokeColorRGB(0, 0, 0); c.setLineWidth(0.25 * mm); c.setLineJoin(1); c.setLineCap(1)
    P = lambda x, y: (x * mm, (PH - y) * mm)
    for s in segs:
        pth = c.beginPath(); pth.moveTo(*P(*s[0]))
        for q in s[1:]:
            pth.lineTo(*P(*q))
        c.drawPath(pth, stroke=1, fill=0)
    c.setDash([1.5 * mm, 1.5 * mm]); c.line(*P(*score[0]), *P(*score[1])); c.setDash([])
    c.showPage(); c.save()

    print(f"切線外框（頁面座標，左上原點）：x {box[0]:.1f}～{box[2]:.1f}，y {box[1]:.1f}～{box[3]:.1f}")
    print(f"離頁緣：左 {box[0]:.1f}、右 {PW - box[2]:.1f}、上 {box[1]:.1f}、下 {PH - box[3]:.1f}")
    print(f"素材左下角（鏡像後，切線外框左下，含公頭）＝({box[0]:.1f}, {box[3]:.1f})；地面線 y={GY}；摺線 x={score[0][0]:.1f}")
    return box


if __name__ == "__main__":
    main()
