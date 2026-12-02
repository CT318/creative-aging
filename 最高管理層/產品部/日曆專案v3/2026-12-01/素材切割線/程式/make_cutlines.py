"""日曆專案v3 2027/2 台北 五件素材：正式外輪廓切割線（2026-12-01）。

做法（參考 v1 週曆 v6 的零件切線）：
  1. 取 11-30 拼好的素材遮罩（pieces_src.py，複製自 compose_pieces.py），平滑後轉成向量剪影。
  2. 剪影外擴 EXPAND（約 1.5 mm，圓角），再做「閉運算」（先外擴 R 再內縮 R）把細碎凹口、
     尖刺之間的縫包進去，內角自動變成半徑 R 的圓角。外擴與閉運算只會變大，所以圖案一定在切線內。
  3. 底邊固定在地面線 y=0；左右兩側只外擴 spacing.py 允許的量（底座上相鄰素材不相撞）。
  4. 加上公頭 25×7（位置＝摺線到該翼外緣的正中間，與 11-30 一致）。
  5. 摺線處若有凹口，補平，讓摺線整條落在紙面內；綠色壓線兩端離切線約 1 mm。

座標：單位 mm，原點＝素材左下角（11-30 線稿的左緣與地面線），x 向右、y 向上。
輸出：../素材切割線_總覽.pdf（A3 1:1，含淡灰參考）、../素材切割線_切割用.pdf（只有紅綠黑線）、
     ../素材切割線_總覽_預覽.png、../單件SVG/*.svg、../檢查報告.md
"""
import base64
import io
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from shapely.geometry import Polygon, box, LineString, Point
from shapely.ops import unary_union
from skimage import measure

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pieces_v2 as cp           # noqa: E402  （第 2 件 101 已降低兩側高樓）
import spacing                   # noqa: E402
import design                    # noqa: E402

OUT = HERE.parent
K = cp.K
TAB_W, TAB_H = 25.0, 7.0
EXPAND = 1.5          # 剪影外擴
SCORE_GAP = 1.0       # 壓線端點離切線
RED, GREEN, BLACK = (1, 0, 0), (0, 1, 0), (0, 0, 0)

# 每件參數：close＝閉運算半徑（越大越平順、細碎凹凸包得越多）；simp＝外擴前先簡化剪影的容差；
# smooth＝最後沿輪廓做高斯平滑的長度（mm，去掉小波浪）；band＝側邊貼邊幾 mm 內的進出一起填平（預設 1.0）
PARAM = {
    "1 群山":   dict(close=5.0, simp=0.5, smooth=2.0),
    "2 101":    dict(close=1.6, simp=0.25, smooth=0.5),
    "3 龍山寺": dict(close=6.0, simp=0.5, smooth=2.5),
    "4 迪化街": dict(close=3.5, simp=0.35, smooth=1.5, band=1.6),
    "5 捷運":   dict(close=3.0, simp=0.35, smooth=1.5),
}
INFO = {   # 編號、對應頁、V 夾角
    "1 群山": ("1 群山（背景板）", "第1頁", "V 120°"),
    "2 101": ("2 101", "第1週", "V 108°"),
    "3 龍山寺": ("3 龍山寺", "第2週", "V 108°"),
    "4 迪化街": ("4 迪化街", "第3週", "V 108°"),
    "5 捷運": ("5 捷運出口", "第4週", "V 108°"),
}
FILE = {"1 群山": "1_群山", "2 101": "2_101", "3 龍山寺": "3_龍山寺", "4 迪化街": "4_迪化街", "5 捷運": "5_捷運出口"}


def art_polygon(mk):
    """遮罩 → 圖案剪影（向量，mm）。所有面積 > 0.5 mm² 的塊都保留（不丟任何圖案）。"""
    m = ndi.binary_fill_holes(ndi.binary_opening(mk, iterations=2))
    Hp = m.shape[0]
    pad = 6
    f = ndi.gaussian_filter(np.pad(m, pad).astype(float), 2.0)
    polys = []
    for c in measure.find_contours(f, 0.5):
        pts = [((col - pad + 0.5) / K, (Hp - (row - pad + 0.5)) / K) for row, col in c]
        if len(pts) < 4:
            continue
        p = Polygon(pts).buffer(0)
        if p.area > 0.5:
            polys.append(p)
    art = unary_union(polys)
    # 只要外輪廓（洞一律填掉）
    geoms = getattr(art, "geoms", [art])
    return unary_union([Polygon(g.exterior) for g in geoms])


def top_at(poly, x):
    seg = poly.intersection(LineString([(x, -50), (x, 500)]))
    ys = [c[1] for g in getattr(seg, "geoms", [seg]) for c in g.coords] if not seg.is_empty else [0]
    return max(ys)


def smooth_poly(poly, sigma, step=0.2):
    """沿外輪廓等距取樣，對 x、y 做環狀高斯平滑（sigma 單位 mm）。"""
    ring = poly.exterior
    n = max(int(ring.length / step), 50)
    pts = np.array([ring.interpolate(i / n, normalized=True).coords[0] for i in range(n)])
    sg = sigma / (ring.length / n)
    xs = ndi.gaussian_filter1d(pts[:, 0], sg, mode="wrap")
    ys = ndi.gaussian_filter1d(pts[:, 1], sg, mode="wrap")
    return Polygon(np.c_[xs, ys]).buffer(0)


def smooth_keep(s, art, sigma):
    """平滑後若有地方離圖案不到 EXPAND−0.1，就整體再外擴 0.1 重試，保證圖案不被切到。"""
    if sigma <= 0:
        return s
    need = art.buffer(EXPAND - 0.1, quad_segs=16)
    for extra in np.arange(0, 1.01, 0.1):
        out = smooth_poly(s.buffer(extra, quad_segs=24), sigma)
        if out.buffer(1e-6).contains(need.intersection(box(-50, 0.5, 500, 500))):
            return out
    return out


def build_piece(name, cv, mk, Wm, Hm, fx, eL, eR):
    prm = PARAM[name]
    art = art_polygon(mk)
    if name in design.DESIGN:      # 龍山寺、迪化街、捷運：設計師定義的輪廓（直線＋圓弧）
        s = design.design_shape(name).intersection(box(-eL, 0, Wm + eR, 1000))
        s = unary_union([s, box(-eL, 0, Wm + eR, 1.2)])
        return finish(name, s, art, cv, mk, Wm, Hm, fx, eL, eR, None, prm["close"])
    # 先簡化再外擴（去掉像素鋸齒）；簡化會讓外擴少掉最多 simp，所以外擴量補回 simp，保證圖案離切線 ≥ EXPAND
    # 兩側：圖案在左右邊緣是被裁齊的，先把邊緣那一點的高度往外延伸成平台（之後再裁回 -eL／Wm+eR），
    # 這樣側邊是乾淨的直線，和上緣交會成直角再修圓，不會因為外擴、平滑而在側邊產生波動或小鉤。
    # 貼邊 B mm 內的細小進出（柱頭、線腳）一起填平，側邊才會是一條直線；
    # 只填到「從地面往上、貼邊處一直都有圖案」的高度為止，上面若有懸挑（屋簷、頂棚），下方的空處照剪影切。
    B = prm.get("band", 1.0)
    def contig(x0, x1):
        y = 0.3   # 遮罩邊緣經過模糊，最底 0.3 mm 內不算
        while y < 500 and art.intersects(LineString([(x0, y), (x1, y)])):
            y += 0.1
        return max(y - 0.1, 0.0)
    hL, hR = contig(0, B), contig(Wm - B, Wm)
    art_ext = unary_union([art, box(-15, 0, B, hL), box(Wm - B, 0, Wm + 15, hR)])
    s = art_ext.simplify(prm["simp"]).buffer(EXPAND + prm["simp"], quad_segs=24)
    R = prm["close"]
    s = s.buffer(R, quad_segs=24).buffer(-R, quad_segs=24)
    # 摺線處補平：摺線左右 4 mm 內的頂端若比摺線處高，就把摺線處填到兩側較低的那一個高度
    hl = max(top_at(s, x) for x in np.linspace(fx - 4, fx, 9))
    hr = max(top_at(s, x) for x in np.linspace(fx, fx + 4, 9))
    hf = min(hl, hr)
    fold_fill = None
    if top_at(s, fx) < hf - 0.2:
        fold_fill = (top_at(s, fx), hf)
        s = unary_union([s, box(fx - 2.0, 0, fx + 2.0, hf)])
        s = s.buffer(2.0, quad_segs=24).buffer(-2.0, quad_segs=24)
    s = smooth_keep(s, art, prm["smooth"])
    s = s.intersection(box(-eL, 0, Wm + eR, 1000))
    # 上方兩角修圓：先閉後開（半徑 1），去掉側邊與上緣交會處的小鉤；再補回底邊兩角的直角（底邊不能動）
    s = s.buffer(1.0, quad_segs=24).buffer(-1.0, quad_segs=24)
    s = s.buffer(-1.0, quad_segs=24).buffer(1.0, quad_segs=24)
    s = unary_union([s.intersection(box(-eL, 0, Wm + eR, 1000)), box(-eL, 0, Wm + eR, 1.2)])
    return finish(name, s, art, cv, mk, Wm, Hm, fx, eL, eR, fold_fill, R)


def finish(name, s, art, cv, mk, Wm, Hm, fx, eL, eR, fold_fill, R):
    """加公頭、整理成單一路徑、算壓線。"""
    tabs = [box(c - TAB_W / 2, -TAB_H, c + TAB_W / 2, 0) for c in (fx / 2, (fx + Wm) / 2)]
    s = unary_union([s] + tabs)
    if s.geom_type != "Polygon":
        s = max(s.geoms, key=lambda g: g.area)
    s = Polygon(s.exterior).simplify(0.02, preserve_topology=True)
    s = Polygon(s.exterior.coords).buffer(0)
    top = top_at(s, fx) - SCORE_GAP
    while s.exterior.distance(Point(fx, top)) < SCORE_GAP - 0.005:   # 頂端若靠近斜邊，再往下縮
        top -= 0.05
    score = LineString([(fx, SCORE_GAP), (fx, top)])
    segs, br, br_note = bridged(s, score, fx, Wm, eL, eR)
    return dict(name=name, cut=s, art=art, score=score, fx=fx, Wm=Wm, Hm=Hm, eL=eL, eR=eR,
                fold_fill=fold_fill, cv=cv, mk=mk, close=R, segs=segs, bridges=br, br_note=br_note)


# ---------------- 留點（斷點） ----------------
# CEO 2026-12-01 規則（第 3 版）：
#   1. 外輪廓（含公頭）當成一條封閉線，沿周長約每 FRAME_SPACING（40 mm，沿用 v5 外框）均勻放一個；
#      直線、弧線都可以放；只避開轉角（斷點邊緣離轉角 ≥ BR_CORNER）與壓線端點，碰到就沿線滑開。
#   2. 每個公頭底邊左右各一個。 3. 公頭兩側旁邊的地面線底邊各一個。
#   4. 斷點寬 BR_GAP＝4.0 mm（12-01 為 5.5；CEO 12-02 試切太牢，縮小 1.5 mm）。
BR_GAP = 4.0
FRAME_SPACING = 40.0
BR_CORNER = 3.0        # 斷點邊緣離轉角至少 3 mm
BR_SCORE_CLEAR = 1.0   # 斷點邊緣離壓線端點至少 1 mm
CORNER_DEG = 25.0      # 前後各 1 mm 方向變化超過這個角度＝轉角


def _corners(ring, L):
    ss = np.arange(0, L, 0.25)
    pts = np.array([ring.interpolate(x % L).coords[0] for x in ss])
    out = []
    for i, x in enumerate(ss):
        a = np.array(ring.interpolate((x - 1) % L).coords[0]); c = np.array(ring.interpolate((x + 1) % L).coords[0])
        v1, v2 = pts[i] - a, c - pts[i]
        n1, n2 = np.linalg.norm(v1), np.linalg.norm(v2)
        if n1 < 1e-6 or n2 < 1e-6:
            continue
        ang = math.degrees(math.acos(max(-1, min(1, v1 @ v2 / n1 / n2))))
        if ang > CORNER_DEG:
            out.append(x)
    return out


def bridged(s, score, fx, Wm, eL, eR):
    from shapely.ops import substring
    ring = LineString(s.exterior.coords)
    L = ring.length
    corners = _corners(ring, L)
    sc_pts = [Point(c) for c in score.coords]
    half = BR_GAP / 2
    note = []

    def cdist(c):          # 到最近轉角的周長距離
        return min(min(abs(c - k), L - abs(c - k)) for k in corners) if corners else 1e9

    def ok(c, strict=True):
        P = ring.interpolate(c % L)
        if strict and cdist(c) < half + BR_CORNER:
            return False
        return min(P.distance(q) for q in sc_pts) >= half + BR_SCORE_CLEAR

    def at(x, y):          # 底邊上的點 → 周長位置
        return ring.project(Point(x, y))

    # --- 2、3：公頭底邊與公頭兩側的地面線（必放） ---
    must = []
    tabs = sorted((c - TAB_W / 2, c + TAB_W / 2) for c in (fx / 2, (fx + Wm) / 2))
    for x0, x1 in tabs:                                   # 公頭底邊左右各一
        must += [at(x0 + BR_CORNER + half, -TAB_H), at(x1 - BR_CORNER - half, -TAB_H)]
    bounds = [-eL] + [v for t_ in tabs for v in t_] + [Wm + eR]
    gsegs = [(bounds[i], bounds[i + 1]) for i in range(0, len(bounds), 2)]   # 地面線上沒有公頭的幾段
    for i, (g0, g1) in enumerate(gsegs):
        want = []
        if i > 0:
            want.append(g0 + BR_CORNER + half)                # 公頭右側
        if i < len(gsegs) - 1:
            want.append(g1 - BR_CORNER - half)                # 公頭左側
        if g1 - g0 < BR_GAP + 2.0:                           # 比斷點寬＋兩邊各 1 mm 還短：放不下，不放（公頭底邊的兩個斷點仍會固定公頭）
            note.append(f"地面線 {g0:.1f}～{g1:.1f} 只有 {g1 - g0:.1f} mm，放不下 {BR_GAP} mm 斷點，不放")
            continue
        if g1 - g0 < 2 * (BR_GAP + BR_CORNER) or (len(want) == 2 and want[0] > want[1] - BR_GAP - 1):
            want = [(g0 + g1) / 2]                            # 太短：放一個在中間，兩個公頭共用
            note.append(f"地面線 {g0:.1f}～{g1:.1f} 只有 {g1 - g0:.1f} mm，放一個置中斷點")
        for x in want:
            c = at(x, 0)
            if not ok(c, strict=False):                       # 碰到壓線端點：沿底邊往這段的另一側滑
                for d in np.arange(0.25, g1 - g0, 0.25):
                    for sgn in (-1, 1):
                        x2 = x + sgn * d
                        if g0 + half + 1.0 <= x2 <= g1 - half - 1.0 and ok(at(x2, 0), strict=False):
                            note.append(f"地面線斷點 x={x:.1f} 離壓線端點太近，滑到 x={x2:.1f}")
                            x = x2; break
                    else:
                        continue
                    break
                else:
                    note.append(f"地面線斷點 x={x:.1f} 離壓線端點較近（這段太短，滑不開）")
            must.append(at(x, 0))
    must = sorted(set(round(m, 3) for m in must))

    # --- 1：其餘周長均勻補點（約每 40 mm），碰到轉角／壓線端點就沿線滑開 ---
    allp = list(must)
    for i, a in enumerate(must):
        b = must[(i + 1) % len(must)] + (L if i == len(must) - 1 else 0)
        G = b - a
        k = max(0, round(G / FRAME_SPACING) - 1)
        for j in range(1, k + 1):
            tgt = a + G * j / (k + 1)
            for d in np.arange(0, G / (k + 1) / 2, 0.25):
                cand = [c for c in (tgt + d, tgt - d) if ok(c)]
                if cand:
                    allp.append(cand[0] % L); break
    pos = sorted(allp)

    segs = []
    n = len(pos)
    for i, c in enumerate(pos):
        a = c + half
        b = pos[(i + 1) % n] - half + (L if i == n - 1 else 0)
        if b <= L:
            part = list(substring(ring, a, b).coords)
        else:
            part = list(substring(ring, a, L).coords) + list(substring(ring, 0, b - L).coords)[1:]
        segs.append(part)
    return segs, [ring.interpolate(c) for c in pos], note


def min_width(poly):
    """估最細部位：用半徑 r 的圓做開運算，若輪廓被吃掉超過角落應有的量，表示有寬度 < 2r 的地方。"""
    last = None
    for r in np.arange(0.3, 4.01, 0.05):
        op = poly.buffer(-r, quad_segs=16).buffer(r, quad_segs=16)
        if op.is_empty or poly.hausdorff_distance(op) > r * 0.42 + 0.05:
            return 2 * r
        last = r
    return 2 * last


def seg_checks(p):
    """留點後的切線：每段是單一開放線、自身不相交、段與段之間不重疊不相接。"""
    segs = [LineString(c) for c in p["segs"]]
    ok_simple = all(g.is_simple for g in segs)
    gaps = [segs[i].distance(segs[j]) for i in range(len(segs)) for j in range(i + 1, len(segs))]
    return dict(段數=len(segs), 每段單一不自交=ok_simple, 段間最近=min(gaps) if gaps else None,
                留點寬=BR_GAP, 總切長=sum(g.length for g in segs))


def checks(p):
    s = p["cut"]
    ring = s.exterior
    pts = list(ring.coords)[:-1]
    segs = [tuple(sorted((pts[i], pts[(i + 1) % len(pts)]))) for i in range(len(pts))]
    r = {}
    r["單一封閉路徑"] = s.geom_type == "Polygon" and ring.is_closed and len(s.interiors) == 0
    r["無自我相交"] = s.is_valid and ring.is_simple
    r["無重複線段"] = len(set(segs)) == len(segs) and all(pts[i] != pts[i + 1] for i in range(len(pts) - 1))
    # 圖案完全在切線內
    r["圖案在切線內"] = s.buffer(1e-6).contains(p["art"].intersection(box(-50, 0, 500, 500)))
    # 公頭：兩個 25×7 矩形完整在輪廓內，且底邊確實在 y=-7
    for c in (p["fx"] / 2, (p["fx"] + p["Wm"]) / 2):
        t = box(c - TAB_W / 2, -TAB_H, c + TAB_W / 2, 0)
        ok = abs(s.intersection(box(-50, -50, 500, 0)).intersection(t.buffer(0.01)).area - TAB_W * TAB_H) < 0.01
        r.setdefault("公頭 25×7 位置不變", True)
        r["公頭 25×7 位置不變"] &= ok
    below = s.intersection(box(-50, -50, 500, 0))
    r["地面線以下只有公頭"] = abs(below.area - 2 * TAB_W * TAB_H) < 0.01
    sc = p["score"]
    r["壓線完全在紙內"] = s.contains(sc)
    r["壓線端點離切線(mm)"] = round(min(s.exterior.distance(Point(c)) for c in sc.coords), 2)
    return r


def art_clearance(p):
    """圖案到切線的最小距離（上方與左右；只有被限制外擴的那一側，貼邊 1.5 mm 內的點不量，另行回報）。"""
    s = p["cut"]
    a = p["art"].intersection(box(0.05, 0.05, p["Wm"] - 0.05, 500))
    ring = a.exterior if a.geom_type == "Polygon" else unary_union([g.exterior for g in a.geoms])
    # 只量上方：取圖案邊界上 y>0.5 且 x 不貼左右邊的點
    pts = [Point(c) for c in (ring.coords if ring.geom_type == "LinearRing" else
                              [q for g in ring.geoms for q in g.coords])
           if c[1] > EXPAND and EXPAND - p["eL"] < c[0] < p["Wm"] - (EXPAND - p["eR"])]
    return min(s.exterior.distance(q) for q in pts[::3])


def main():
    ext, base_d, after_d, _ = spacing.solve()
    pieces = []
    for name, (cv, mk, Wm, Hm, fx) in cp.P.items():
        eL, eR = ext[name]
        pieces.append(build_piece(name, cv, mk, Wm, Hm, fx, eL, eR))
    return pieces, ext, base_d, after_d


if __name__ == "__main__":
    pcs, ext, b, a = main()
    for p in pcs:
        x0, y0, x1, y1 = p["cut"].bounds
        print(p["name"], f"{x1 - x0:.1f}×{y1:.1f}+7", f"len {p['cut'].exterior.length:.0f}", p["fold_fill"])
