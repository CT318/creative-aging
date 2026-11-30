"""日曆專案v3 六角底座上視圖＋素材開槽（2026-11-30）。

座標：原點＝六角形中心，x 向右、y 向後（遠離觀者），單位 mm。
六角形邊長 70、尖角朝前後（左右兩側是平邊；日曆座貼左側平邊）。
每件素材的 V 對稱軸都與前後方向（y 軸）平行＝正對正前方。
公頭（插片）：每一翼一個，位於「摺線到該翼外緣」的正中間，寬 25、高 7。
開槽：上視圖為沿翼方向的細長槽，長 25＋間隙，寬＝紙厚＋間隙（暫定）。
素材的落點（apex）是依草模照片估的，CEO 需對實物核對。

輸出 ../素材線稿/底座開槽_上視圖.svg（1:1）、.png、開槽座標.csv
"""
import csv
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "素材線稿"
SIDE = 70.0
INSET = 4.0          # 背景板離邊的距離（牆厚 2＋餘裕）
TAB_W = 25.0
SLOT_LEN = TAB_W + 0.6   # 暫定間隙
SLOT_W = 1.0             # 暫定（紙厚＋間隙，待紙材定）

HEX = [(SIDE * math.cos(math.radians(a)), SIDE * math.sin(math.radians(a)))
       for a in (90, 30, -30, -90, -150, 150)]

# (名稱, apex(x,y), 夾角, 左翼長, 右翼長, 方向) ；方向 +1＝正 V（尖端朝前、兩翼往後），-1＝倒 V
bg_apex_y = SIDE - INSET / math.sin(math.radians(60))
PIECES = [   # 2026-11-30 晚：依 CEO 實寸試排照片（草模照片/試排_實寸素材_1、2）＋新比例素材寬度
    ("1 背景板", (0.0, bg_apex_y - 3.0), 120, 63, 63, -1),
    ("2 第1週 101", (-4.0, 2.0), 108, 50, 50, +1),
    ("3 第2週 龍山寺", (17.0, -22.0), 108, 72.4, 39.1, +1),
    ("4 第3週 迪化街", (-27.0, -40.0), 108, 34.8, 33.1, +1),
    ("5 第4週 捷運", (17.0, -50.0), 108, 31.7, 36.3, +1),
]

# 摺痕：真實的紙摺不出尖角，摺線處是一段小圓弧。
# 以紙中心線的彎折半徑 R 計算：平面上量的翼長 L，在上視圖中「從虛擬尖角量起」的距離
# ＝ L − 弧長/2 ＋ R·tan(φ/2)，φ＝180°−夾角。差值即 fold_ext()。
BEND_R = 0.7   # 紙厚約 0.4＋內側彎曲約 0.5 的估計


def fold_ext(angle):
    phi = math.radians(180 - angle)
    return BEND_R * math.tan(phi / 2) - BEND_R * phi / 2


def wing_dir(angle, side, sense):
    """side=-1 左翼、+1 右翼；回傳單位向量（由 apex 指向翼端）。"""
    h = math.radians(angle / 2)
    return (side * math.sin(h), sense * math.cos(h))


def build():
    rows, geo = [], []
    for name, (ax, ay), ang, lw, rw, sense in PIECES:
        wings = []
        for side, L in ((-1, lw), (+1, rw)):
            dx, dy = wing_dir(ang, side, sense)
            e = fold_ext(ang)
            end = (ax + dx * (L + e), ay + dy * (L + e))
            mid = (ax + dx * (L / 2 + e), ay + dy * (L / 2 + e))
            rot = math.degrees(math.atan2(dy, dx))
            sl = SLOT_OVERRIDE.get((name, side), SLOT_LEN)
            wings.append((end, mid, (dx, dy), sl))
            rows.append([name, "左翼" if side < 0 else "右翼", f"{mid[0]:.1f}", f"{mid[1]:.1f}",
                         f"{rot:.1f}", f"{sl:.1f}", f"{SLOT_W:.1f}", f"{L/2:.1f}"])
        geo.append((name, (ax, ay), wings))
    return rows, geo


def inside_hex(p, margin):
    # 對每條邊算到內側的距離
    for i in range(6):
        (x1, y1), (x2, y2) = HEX[i], HEX[(i + 1) % 6]
        ex, ey = x2 - x1, y2 - y1
        n = (ey, -ex)  # 順時針排列 → 右手法線朝內？用中心判斷方向
        ln = math.hypot(*n)
        d = ((p[0] - x1) * n[0] + (p[1] - y1) * n[1]) / ln
        dc = ((0 - x1) * n[0] + (0 - y1) * n[1]) / ln
        if dc < 0:
            d = -d
        if d < margin:
            return False
    return True


def seg_dist(a, b, c, d, n=200):
    best = 1e9
    for i in range(n + 1):
        t = i / n
        p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        ex, ey = d[0] - c[0], d[1] - c[1]
        L2 = ex * ex + ey * ey
        u = max(0, min(1, ((p[0] - c[0]) * ex + (p[1] - c[1]) * ey) / L2))
        q = (c[0] + ex * u, c[1] + ey * u)
        best = min(best, math.hypot(p[0] - q[0], p[1] - q[1]))
    return best


def check(geo):
    msgs = []
    for i in range(len(geo)):
        for j in range(i + 1, len(geo)):
            n1, a1, w1 = geo[i]
            n2, a2, w2 = geo[j]
            dmin = min(seg_dist(a1, e1, a2, e2) for e1, _, _, _ in w1 for e2, _, _, _ in w2)
            if dmin < 6:
                msgs.append(f"{n1} 與 {n2} 最近距離 {dmin:.1f} mm")
    for name, apex, wings in geo:
        for end, _, _, _ in wings:
            if not inside_hex(end, 2.0):
                msgs.append(f"{name} 翼端 {end[0]:.1f},{end[1]:.1f} 超出底座（牆內 2 mm）")
        if not inside_hex(apex, 2.0):
            msgs.append(f"{name} 摺線點超出底座")
    return msgs


SLOT_OVERRIDE = {}   # 新比例下每翼都夠放 25 寬的公頭


def slot_poly(mid, d, length=SLOT_LEN):
    ux, uy = d
    nx, ny = -uy, ux
    hl, hw = length / 2, SLOT_W / 2
    return [(mid[0] + ux * a + nx * b, mid[1] + uy * a + ny * b)
            for a, b in ((-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw))]


def write(rows, geo):
    with open(OUT / "開槽座標.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["素材", "翼", "槽中心x", "槽中心y", "槽方向角度(度,自x軸)", "槽長", "槽寬", "槽中心距摺線"])
        w.writerows(rows)

    # 版面：A4 直式 1:1，中心放在 (105, 140)；y 往後＝頁面往上
    W, H, CX, CY = 210, 297, 105, 135
    tp = lambda p: (CX + p[0], CY - p[1])
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}" '
         'font-family="Microsoft JhengHei, Noto Sans TC, sans-serif">', f'<rect width="{W}" height="{H}" fill="white"/>',
         '<text x="12" y="14" font-size="5.5" font-weight="bold">日曆專案v3 六角底座上視圖＋開槽（1:1，mm）</text>',
         '<text x="12" y="21" font-size="3.3" fill="#555">邊長 70；黑實線＝底座外緣、灰線＝牆內緣（牆厚 2）；藍線＝素材站立位置；紅塊＝開槽（長 25.6 × 寬 1.0 暫定）</text>',
         '<text x="12" y="26" font-size="3.3" fill="#555">素材位置依草模照片估，請對實物核對後回報修正；每件 V 的對稱軸都朝正前方</text>']
    hexp = " ".join(f"{a:.2f},{b:.2f}" for a, b in map(tp, HEX))
    s.append(f'<polygon points="{hexp}" fill="none" stroke="black" stroke-width="0.4"/>')
    inner = [(x * (SIDE - 2 / math.cos(math.radians(30))) / SIDE, y * (SIDE - 2 / math.cos(math.radians(30))) / SIDE) for x, y in HEX]
    s.append('<polygon points="' + " ".join(f"{a:.2f},{b:.2f}" for a, b in map(tp, inner)) + '" fill="none" stroke="#999" stroke-width="0.25"/>')
    for name, apex, wings in geo:
        a = tp(apex)
        for end, mid, d, sl in wings:
            e = tp(end)
            s.append(f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{e[0]:.2f}" y2="{e[1]:.2f}" stroke="#2a6fd6" stroke-width="0.35"/>')
            sp = " ".join(f"{x:.2f},{y:.2f}" for x, y in map(tp, slot_poly(mid, d, sl)))
            s.append(f'<polygon points="{sp}" fill="#d33" stroke="none"/>')
        s.append(f'<text x="{a[0] + 1.5:.2f}" y="{a[1] + 4:.2f}" font-size="3.2" fill="#2a6fd6">{name}</text>')
    s.append(f'<text x="{CX - 6}" y="{CY + 82}" font-size="4">▼ 正前方</text>')
    s.append(f'<text x="{CX - 84}" y="{CY + 2}" font-size="3.2" fill="#555">← 日曆座</text>')
    y0 = CY + 95
    s.append(f'<text x="12" y="{y0}" font-size="3.4" font-weight="bold">開槽中心座標（原點＝六角中心，x 右、y 後）</text>')
    for i, r in enumerate(rows):
        s.append(f'<text x="12" y="{y0 + 5 + i * 4.3}" font-size="3.1">{r[0]} {r[1]}：({r[2]}, {r[3]})，方向 {r[4]}°，距摺線 {r[7]}</text>')
    s.append("</svg>")
    (OUT / "底座開槽_上視圖.svg").write_text("\n".join(s), encoding="utf-8")

    k = 5
    img = Image.new("RGB", (W * k, (CY + 85) * k), "white")
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype("msjh.ttc", 16)
    fb = ImageFont.truetype("msjhbd.ttc", 24)
    P = lambda p: (tp(p)[0] * k, tp(p)[1] * k)
    d.text((12 * k, 6 * k), "日曆專案v3 六角底座上視圖＋開槽（邊長 70，單位 mm）", font=fb, fill="black")
    d.text((12 * k, 15 * k), "藍＝素材站立位置　紅＝開槽 25.6×1.0（暫定）　灰＝牆內緣（牆厚 2）", font=f, fill="#555")
    d.text((12 * k, 21 * k), "素材位置依草模照片估，請對實物核對；每件 V 的對稱軸朝正前方", font=f, fill="#555")
    d.polygon([P(p) for p in HEX], outline="black", width=3)
    d.polygon([P(p) for p in inner], outline=(150, 150, 150), width=2)
    for name, apex, wings in geo:
        for end, mid, dd, sl in wings:
            d.line([P(apex), P(end)], fill=(42, 111, 214), width=4)
            d.polygon([P(p) for p in slot_poly(mid, dd, sl)], fill=(220, 50, 50))
        ax, ay = P(apex)
        d.text((ax + 8, ay + 6), name, font=f, fill=(42, 111, 214))
    d.text(((CX - 8) * k, (CY + 76) * k), "▼ 正前方", font=fb, fill="black")
    d.text(((CX - 92) * k, (CY - 2) * k), "← 日曆座", font=f, fill="#555")
    img.save(OUT / "底座開槽_上視圖.png")


if __name__ == "__main__":
    rows, geo = build()
    for m in check(geo):
        print("警告:", m)
    write(rows, geo)
    for r in rows:
        print(r)
