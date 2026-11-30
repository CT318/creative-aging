"""第 7 輪零件 → 拼成五件（寬度固定、高度照原圖比例，不拉伸）→ 拼好的水彩＋自動線稿測試。"""
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from skimage.morphology import skeletonize, remove_small_objects
from scipy import ndimage as ndi

here = Path(__file__).resolve().parent.parent
src = np.array(Image.open(here / "Gemini生圖/先前的生圖/結果/第7輪_v8_1.png").convert("RGB"))
K = 10  # px/mm

def fg_mask(a):
    paper = np.median(src[:5, :5].reshape(-1, 3), 0)
    m = np.abs(a.astype(int) - paper).sum(2) > 40
    m = ndi.binary_closing(m, iterations=3); m = ndi.binary_fill_holes(m)
    return remove_small_objects(m, max_size=200)

def el(box, scale):
    """box=(x0,y0,x1,y1) 原圖像素；scale＝mm/px。回傳 (影像, 寬mm, 高mm)。"""
    a = src[box[1]:box[3], box[0]:box[2]]
    w, h = (box[2] - box[0]) * scale, (box[3] - box[1]) * scale
    return cv2.resize(a, (int(w * K), int(h * K)), interpolation=cv2.INTER_AREA), w, h

def build(W, items, fx):
    """items: (影像, x_mm)；全部站在同一條地面線上。"""
    H = max(im.shape[0] for im, _ in items) / K
    cv = np.full((int(H * K), int(W * K), 3), 255, np.uint8); mk = np.zeros(cv.shape[:2], bool)
    for im, x in items:
        m = fg_mask(im); x0 = int(x * K); y0 = cv.shape[0] - im.shape[0]
        x1 = min(cv.shape[1], x0 + im.shape[1]); xs = max(0, -x0)
        sl = (slice(y0, y0 + im.shape[0]), slice(max(0, x0), x1))
        mm = m[:, xs:xs + (x1 - max(0, x0))]
        cv[sl][mm] = im[:, xs:xs + mm.shape[1]][mm]; mk[sl] |= mm
    mk[-int(3 * K):, :] = True   # 底部 3 mm 地面條
    return cv, mk, W, H, fx

P = {}
# 新比例（CEO 2026-11-30 定）：捷運高 45 為基準，越後越高；背景不動；寬度照原圖比例，不拉伸
# 1 群山：126×93（不動），從 A 中段裁出同比例
im, w, h = el((215, 85, 455, 262), 126 / 240); P["1 群山"] = build(126, [(im, 0)], 63)
# 2 101：高 80，101 與高樓同比例，寬 100
s = 80 / (318 - 30)
T = [(797, 52, 892), (935, 55, 1005), (1040, 103, 1113), (1148, 53, 1215), (1250, 108, 1313)]
b, bw, _ = el((690, 30, 751, 318), s)
items = []; lx = 50 - bw / 2 + 1
for t in [T[0], T[2]]:
    i2, tw, _ = el((t[0], t[1], t[2], 245), s); lx -= tw * 0.8; items.append((i2, lx))
rx = 50 + bw / 2 - 1
for t in [T[1], T[3], T[4]]:
    i2, tw, _ = el((t[0], t[1], t[2], 245), s); items.append((i2, rx)); rx += tw * 0.62
items.append((b, 50 - bw / 2)); P["2 101"] = build(100, items, 50)
# 3 龍山寺：三川殿高 56（含左側屋簷），龍廳同比例；摺線在兩殿交界
s3 = 56 / (500 - 268)
a1, w31, _ = el((805, 268, 1105, 500), s3); a2, w32, _ = el((1168, 352, 1330, 500), s3)
P["3 龍山寺"] = build(w31 + w32, [(a1, 0), (a2, w31)], w31)
# 4 迪化街：高約 56，兩棟同比例，縫在摺線
s4 = 56 / (716 - 322)
f1, w1, _ = el((60, 322, 305, 716), s4); f2, w2, _ = el((352, 333, 585, 716), s4)
P["4 迪化街"] = build(w1 + w2, [(f1, 0), (f2, w1)], w1)
# 5 捷運：出口正面高 30（右翼）；左翼＝花台＋捷運指標柱；摺線落在指標柱與出口之間的縫（CEO 2026-11-30）
src3 = np.array(Image.open(here / "Gemini生圖/先前的生圖/結果/第3輪_v4水彩五件一張_保留.png").convert("RGB"))
s5 = 30 / (714 - 522)
g1, gw1, _ = el((648, 522, 880, 714), s5)
pole, pw, _ = el((885, 538, 936, 715), s5)
pl_raw = src3[600:686, 755:918]; pl_h = 12; pl_w = pl_raw.shape[1] * pl_h / pl_raw.shape[0]
planter = cv2.resize(pl_raw, (int(pl_w * K), int(pl_h * K)), interpolation=cv2.INTER_AREA)
left = pl_w + pw + 1
P["5 捷運"] = build(left + gw1, [(planter, 0), (pole, pl_w + 0.5), (g1, left)], left)

def linework(cv, mk, fx):
    mk = ndi.binary_opening(mk, iterations=2)
    g = cv2.GaussianBlur(cv2.cvtColor(cv, cv2.COLOR_RGB2GRAY).astype(float), (0, 0), 1.4)
    lines = (g < cv2.GaussianBlur(g, (0, 0), 6) - 14) & ndi.binary_erosion(mk, iterations=4)
    sk = remove_small_objects(skeletonize(remove_small_objects(lines, max_size=60)), max_size=25, connectivity=2)
    edge = mk & ~ndi.binary_erosion(mk, iterations=3)
    out = np.full(cv.shape, 255, np.uint8); out[ndi.binary_dilation(sk)] = (170, 170, 170); out[edge] = 0
    return out

out_dir = here / "線稿測試"; out_dir.mkdir(exist_ok=True)
f = ImageFont.truetype("msjh.ttc", 36); fs = ImageFont.truetype("msjh.ttc", 26)
hmax = max(v[0].shape[0] for v in P.values()); gap = 120
W = sum(v[0].shape[1] for v in P.values()) + gap * (len(P) + 1)
wc = Image.new("RGB", (W, hmax + 2 * gap), "white")
sheet = Image.new("RGB", (W, 2 * hmax + 260), (248, 248, 248)); d = ImageDraw.Draw(sheet)
x = gap; dims = []
for name, (cv, mk, Wm, Hm, fx) in P.items():
    wc.paste(Image.fromarray(cv), (x, gap + hmax - cv.shape[0]))
    d.text((x, 10), f"{name}  {Wm:.0f}×{Hm:.0f} mm", fill="black", font=f)
    sheet.paste(Image.fromarray(cv), (x, 70 + hmax - cv.shape[0]))
    sheet.paste(Image.fromarray(linework(cv, mk, fx)), (x, 140 + 2 * hmax - cv.shape[0]))
    dims.append(f"{name}: 寬 {Wm:.1f}（摺線距左 {fx:.1f}）× 高 {Hm:.1f} mm（不含公頭）")
    x += cv.shape[1] + gap
wc.save(here / "Gemini生圖/這次_上傳這張圖.png")
sheet.save(out_dir / "線稿測試_總覽.png")
print("\n".join(dims))
