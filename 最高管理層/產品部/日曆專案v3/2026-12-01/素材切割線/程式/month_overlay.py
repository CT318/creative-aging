"""全月五頁預覽＋各頁素材的切割位置（正面看＝左右鏡像，黑線，含公頭與斷點）。

只讀 日曆版面設計/輸出/老印刷/全月預覽/ 的五張 PNG，不修改；疊圖輸出到 全月預覽/切割線疊圖/。
頁面座標：裁切後 220×110 mm，原點＝左上角，x 向右、y 向下。
鏡像：頁面 x = OX + (Wm − 素材 x)，頁面 y = GY − 素材 y（GY＝地面線在頁面上的 y）。
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import make_cutlines as M   # noqa: E402

SRC = HERE.parents[1] / "日曆版面設計" / "輸出" / "老印刷" / "全月預覽"
OUT = SRC / "切割線疊圖"
PW, PH = 220.0, 110.0

# (頁面檔, 素材, OX, GY, 放置理由)
PLACE = [   # 第 2 版（CEO 12-01）：第一～四週紅色色帶拿掉，不再避開；龍山寺上移、迪化街上移右移、捷運上移左移
    ("00_封面", "1 群山", 7.5, 98.0, "左側水彩區：切線外框左緣 6、右緣 135（文字欄從 143.9 開始）；地面線 98，上緣 12.5（不動）"),
    ("01_第一週", "2 101", 101.0, 95.0, "101 塔身（摺線）x 151，對齊水彩裡的 101；地面線 95（不動）"),
    ("02_第二週", "3 龍山寺", 99.4, 91.0, "素材中心 x 155.2＝水彩主體中心；左緣 97.9（文字欄到 96.4）；上移 4 → 地面線 91"),
    ("03_第三週", "4 迪化街", 119.0, 89.4, "上移 4、右移 4：素材中心 x 153，地面線 89.4"),
    ("04_第四週", "5 捷運", 128.0, 91.0, "上移 4、左移 4：出口中心約 x 146（水彩出口中心約 147）；地面線 91"),
]
BAND = []   # 第一～四週的紅色色帶已拿掉（CEO 12-01）


def place(p, OX, GY):
    tp = lambda x, y: (OX + (p["Wm"] - x), GY - y)
    segs = [[tp(x, y) for x, y in s] for s in p["segs"]]
    score = [tp(x, y) for x, y in p["score"].coords]
    xs = [x for s in segs for x, _ in s]; ys = [y for s in segs for _, y in s]
    return segs, score, (min(xs), min(ys), max(xs), max(ys))


def draw(png, segs, score):
    im = Image.open(png).convert("RGB")
    k = im.size[0] / PW
    d = ImageDraw.Draw(im)
    for s in segs:
        d.line([(x * k, y * k) for x, y in s], fill=(0, 0, 0), width=3, joint="curve")
    (x0, y0), (_, y1) = score
    yy = y0
    while yy > y1:
        d.line([(x0 * k, yy * k), (x0 * k, max(yy - 1.5, y1) * k)], fill=(0, 0, 0), width=2)
        yy -= 3.0
    return im


def main():
    pcs, *_ = M.main()
    P = {p["name"]: p for p in pcs}
    OUT.mkdir(exist_ok=True)
    rows, ims = [], []
    for page, name, OX, GY, why in PLACE:
        segs, score, bx = place(P[name], OX, GY)
        im = draw(SRC / f"{page}.png", segs, score)
        im.save(OUT / f"{page}_切割線.png", dpi=(300, 300))
        ims.append((page, im))
        band_hit = page != "00_封面" and any(not (bx[3] <= b0 or bx[1] >= b1) for b0, b1 in BAND)
        rows.append(dict(page=page, name=name, box=bx, GY=GY, fold=OX + P[name]["Wm"] - P[name]["fx"],
                         margin=(bx[0], PW - bx[2], bx[1], PH - bx[3]), band=band_hit, why=why))
    # 五頁總覽：每頁縮成 1/2，直排
    w, h = ims[0][1].size[0] // 2, ims[0][1].size[1] // 2
    gap, lab = 30, 60
    sheet = Image.new("RGB", (w + 2 * gap, len(ims) * (h + lab + gap) + gap), (235, 235, 235))
    dr = ImageDraw.Draw(sheet)
    f = ImageFont.truetype("msjh.ttc", 34)
    y = gap
    for (page, im), r in zip(ims, rows):
        dr.text((gap, y), f"{page}　{r['name']}（黑線＝正面看的切割位置，已鏡像；虛線＝摺線）", fill=(30, 30, 30), font=f)
        sheet.paste(im.resize((w, h), Image.LANCZOS), (gap, y + lab))
        y += h + lab + gap
    sheet.save(OUT / "五頁總覽_切割線.png")
    for r in rows:
        b = r["box"]
        print(r["page"], r["name"], f"x {b[0]:.1f}～{b[2]:.1f} y {b[1]:.1f}～{b[3]:.1f}",
              "邊距 左右上下", tuple(round(v, 1) for v in r["margin"]), "碰色帶" if r["band"] else "")
    return rows


if __name__ == "__main__":
    main()
