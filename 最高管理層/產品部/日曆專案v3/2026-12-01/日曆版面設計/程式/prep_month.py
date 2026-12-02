# -*- coding: utf-8 -*-
"""全月預覽用底圖（CEO 新水彩五張）：去天空底色 → 等比縮放到右側 → 四邊淡出（看不到畫框直邊）→ 疊紙紋。

不翻轉（新圖主體已在右側，地標與文字不可鏡像）。
放置規則（內頁一致）：主體下緣 96 mm、右緣 211 mm；圖高以「上緣 13 mm～下緣 96 mm」為上限，
主體左緣不超過 x 100 mm（避開左欄），兩者取較小的縮放。
輸出 build/月_<key>.png（226×116 mm 含出血，300 DPI）。
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1] / '水彩圖'
BUILD = HERE / 'build'
DPI, BLEED, TRIM_W, TRIM_H = 300, 3.0, 220.0, 110.0
PAPER = np.array([0xF4, 0xEF, 0xE6], float) / 255

# src：原圖比例座標。top／base＝主體最上／最下，right＝主體（或畫面）最右，left＝主體左緣（樹等淡出的不算）
# frame＝畫框（x0, x1, y0, y1），淡出用；sky_y＝天空取樣到哪一列（之下沿用）
PAGES = {
    'w1': dict(file='第一週_101與高樓群.jpg', top=0.09, base=0.86, right=0.978, left=0.45, sky_y=0.36,
               frame=(0.024, 0.985, 0.033, 0.964)),
    'w2': dict(file='第二週_龍山寺.jpg', top=0.18, base=0.88, right=0.975, left=0.38, sky_y=0.38,
               frame=(0.023, 0.979, 0.031, 0.923),
               zoom=1.05, dx=2.0, dy=-1.5),   # 第二輪：淡出框不動，框內圖放大 5%、往右上移（以主體中心放大）
    'w3': dict(file='第三週_迪化街.jpg', top=0.17, base=0.86, right=0.94, left=0.42, sky_y=0.38, left_limit=110.0,  # 街屋量體重，縮小一點和其他頁視覺接近
               frame=(0.025, 0.975, 0.033, 0.941),
               zoom=0.93),                    # 第四輪：淡出框不動，框內圖再縮 7%
    'w4': dict(file='第四週_西門捷運出口.jpg', top=0.06, base=0.91, right=0.975, left=0.33, sky_y=0.30,
               frame=(0.024, 0.977, 0.033, 0.96),
               dx=6.5),                       # 第二輪往右 3 mm；第三輪再 +3.5 mm（淡出框不動）
    # 封面（第二輪）：全景放大近滿版，畫面上下右都超出出血線（右側裁到頁外），只有左側淡出讓給文字
    'cover': dict(file='封面_台北盆地全景.jpg', top=0.033, base=0.968, right=0.979, left=0.0, sky_y=0.20,
                  frame=(0.023, 0.979, 0.033, 0.968), cover=True),
}
INNER = dict(top_y=13.0, base_y=96.0, right_x=211.0, left_limit=100.0, fade_l=(98.0, 124.0))
COVER = dict(top_y=-4.0, base_y=114.0, right_x=271.0, fade_l=(66.0, 108.0))  # 畫框四邊都在出血線外；往右推讓 101 落在 x 約 112 mm（不被左側淡出吃掉），右側裁到頁外
EDGE = 6.0     # 畫框內側淡出寬度（mm）


def mm2px(v):
    return v * DPI / 25.4


def ramp(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def make(key):
    c = PAGES[key]
    im = np.asarray(Image.open(SRC / c['file']).convert('RGB')).astype(float) / 255
    h, w, _ = im.shape

    def sky_curve(x0, x1):
        sky = np.ones((h, 3))
        last = None
        for y in range(h):
            if y < int(h * 0.045):
                continue
            if y <= int(h * c['sky_y']):
                last = np.percentile(im[y, int(w * x0):int(w * x1)], 90, axis=0)
            sky[y] = last if last is not None else 1
        k = 41
        pad = np.pad(sky, ((k, k), (0, 0)), mode='edge')
        return np.stack([np.convolve(pad[:, ch], np.ones(k) / k, mode='same')[k:-k] for ch in range(3)], 1)

    skyL, skyR = sky_curve(0.05, 0.45), sky_curve(0.55, 0.95)
    t = np.clip((np.arange(w) / w - 0.25) / 0.5, 0, 1)[None, :, None]
    sky = skyL[:, None, :] * (1 - t) + skyR[:, None, :] * t
    ink = np.clip(im / sky / 0.95, 0, 1)

    L = COVER if c.get('cover') else INNER
    H = (L['base_y'] - L['top_y']) / (c['base'] - c['top'])
    if not c.get('cover'):
        Hw = (L['right_x'] - c.get('left_limit', L['left_limit'])) / (c['right'] - c['left']) * h / w
        H = min(H, Hw)
    W = H * w / h
    top = L['base_y'] - c['base'] * H
    left = L['right_x'] - c['right'] * W
    pw, ph = round(mm2px(TRIM_W + 2 * BLEED)), round(mm2px(TRIM_H + 2 * BLEED))
    img = Image.fromarray((ink * 255).astype(np.uint8)).resize((round(mm2px(W)), round(mm2px(H))), Image.LANCZOS)
    canvas = Image.new('RGB', (pw, ph), (255, 255, 255))
    # 框內圖案微調（淡出框位置不變）：以主體中心放大 zoom，再平移 dx（右）／dy（下）
    zoom, dx, dy = c.get('zoom', 1.0), c.get('dx', 0.0), c.get('dy', 0.0)
    pl, pt, pW, pH = left, top, W, H
    if zoom != 1.0 or dx or dy:
        cx = left + (c['left'] + c['right']) / 2 * W
        cy = top + (c['top'] + c['base']) / 2 * H
        pW, pH = W * zoom, H * zoom
        pl, pt = cx + (left - cx) * zoom + dx, cy + (top - cy) * zoom + dy
        img = Image.fromarray((ink * 255).astype(np.uint8)).resize((round(mm2px(pW)), round(mm2px(pH))), Image.LANCZOS)
    canvas.paste(img, (round(mm2px(pl + BLEED)), round(mm2px(pt + BLEED))))
    ink = np.asarray(canvas).astype(float) / 255

    xs = (np.arange(pw) + 0.5) * 25.4 / DPI - BLEED
    ys = (np.arange(ph) + 0.5) * 25.4 / DPI - BLEED
    fx0, fx1, fy0, fy1 = c['frame']
    X0, X1 = left + fx0 * W, left + fx1 * W
    Y0, Y1 = top + fy0 * H, top + fy1 * H
    if c.get('cover'):   # 封面：只有左側淡出，其餘出血
        m = ramp(xs, *L['fade_l'])[None, :] * np.ones((ph, 1))
    else:
        m = (ramp(xs, *L['fade_l'])[None, :]
             * ramp(xs, X1 - 0.5, X1 - 0.5 - EDGE * 2)[None, :]      # 右側畫框：連深色一起淡出
             * ramp(ys, Y0 + 0.5, Y0 + 0.5 + EDGE)[:, None]          # 上
             * ramp(ys, Y1 - 0.5, Y1 - 0.5 - EDGE)[:, None]          # 下
             * ramp(xs, X0 + 0.5, X0 + 0.5 + EDGE)[None, :]          # 左（保險）
             * ramp(ys, 0.0, 3.0)[:, None] * ramp(ys, TRIM_H, TRIM_H - 3.0)[:, None]
             * ramp(xs, TRIM_W - 3.0, TRIM_W - 6.0)[None, :])
        # 第五輪修正：框內圖縮放／平移後，實際畫框邊也要淡掉（否則縮小時畫框上緣會露在淡出框內，形成色邊）
        AX0, AX1 = pl + fx0 * pW, pl + fx1 * pW
        AY0, AY1 = pt + fy0 * pH, pt + fy1 * pH
        m = (m * ramp(xs, AX1 - 0.5, AX1 - 0.5 - EDGE * 2)[None, :] * ramp(ys, AY0 + 0.5, AY0 + 0.5 + EDGE)[:, None]
             * ramp(ys, AY1 - 0.5, AY1 - 0.5 - EDGE)[:, None] * ramp(xs, AX0 + 0.5, AX0 + 0.5 + EDGE)[None, :])
    if not c.get('cover'):
        # 第五輪修正：主體上方的天空殘色（極淡的藍色水平帶）清乾淨——只清淡色，深色的塔尖、屋脊保留
        sy0 = pt + c['top'] * pH
        dark = 1 - ink.mean(2)
        keep = np.clip((dark - 0.10) / 0.15, 0, 1)
        mt = ramp(ys, sy0 - 1.0, sy0 + 3.0)[:, None]   # 主體頂端以上的淡色全部清掉
        m = m * (mt + (1 - mt) * keep)
    ink = 1 - (1 - ink) * m[:, :, None]

    rng = np.random.default_rng(7)  # 紙紋：和第一週老印刷底圖同一組參數
    g = Image.fromarray((rng.random((ph // 3, pw // 3)) * 255).astype(np.uint8)).resize((pw, ph), Image.BICUBIC)
    low = np.asarray(g.filter(ImageFilter.GaussianBlur(25)), float) / 255 - 0.5
    fine = rng.normal(0, 1, (ph, pw))
    fib = np.asarray(Image.fromarray((rng.random((ph, pw // 6)) * 255).astype(np.uint8)).resize((pw, ph), Image.BILINEAR), float) / 255 - 0.5
    tex = 1 + low * 0.06 + fine * 0.006 + fib * 0.012
    out = np.clip(PAPER * tex[:, :, None] * ink, 0, 1)
    dst = BUILD / f'月_{key}.png'
    Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(dst, dpi=(DPI, DPI))
    sx0, sx1 = pl + c['left'] * pW, min(pl + c['right'] * pW, X1 - 0.5)
    sy0, sy1 = pt + c['top'] * pH, pt + c['base'] * pH
    print(key, 'image mm left', round(left, 1), 'top', round(top, 1), 'W', round(W, 1), 'H', round(H, 1),
          f'主體範圍 x {sx0:.1f}～{sx1:.1f}  y {sy0:.1f}～{sy1:.1f}')


# ---------------- 封面第三輪：真正滿版 ----------------
# 保留原畫的天空（不去底色），畫框四邊都推到出血線外。W 以「寬度剛好蓋滿含出血」決定，下方森林裁掉一些。
FULL = dict(file='封面_台北盆地全景.jpg', frame=(0.023, 0.979, 0.033, 0.968), margin=1.0)


def make_full(out_name, lighten=(), fade_r=None, fade_floor=0.0):
    """lighten：[(x0, x1, y0, y1, 強度 0～1)]，在字後面把畫面往紙色極輕微提亮（邊緣 6 mm 漸變），不加色塊。"""
    c = FULL
    im = np.asarray(Image.open(SRC / c['file']).convert('RGB')).astype(float) / 255
    h, w, _ = im.shape
    ink = np.clip(im / 0.97, 0, 1)
    fx0, fx1, fy0, fy1 = c['frame']
    need_w = TRIM_W + 2 * BLEED + 2 * c['margin']
    W = need_w / (fx1 - fx0)
    H = W * h / w
    left = -BLEED - c['margin'] - fx0 * W
    top = -BLEED - c['margin'] - fy0 * H
    pw, ph = round(mm2px(TRIM_W + 2 * BLEED)), round(mm2px(TRIM_H + 2 * BLEED))
    img = Image.fromarray((ink * 255).astype(np.uint8)).resize((round(mm2px(W)), round(mm2px(H))), Image.LANCZOS)
    canvas = Image.new('RGB', (pw, ph), (255, 255, 255))
    canvas.paste(img, (round(mm2px(left + BLEED)), round(mm2px(top + BLEED))))
    ink = np.asarray(canvas).astype(float) / 255
    xs = (np.arange(pw) + 0.5) * 25.4 / DPI - BLEED
    ys = (np.arange(ph) + 0.5) * 25.4 / DPI - BLEED
    if fade_r:   # 第四輪封面：右半往右淡出成紙色（fade_r＝(開始, 全紙色) mm）
        # 第五輪：fade_floor＝淡出後仍保留的比例（文字後面留很淡的天空色，不突然變白）
        k = fade_floor + (1 - fade_floor) * ramp(xs, fade_r[1], fade_r[0])
        ink = 1 - (1 - ink) * k[None, :, None]
    for x0, x1, y0, y1, k in lighten:
        mx = np.clip(np.minimum(xs - (x0 - 6), (x1 + 6) - xs) / 6, 0, 1)
        my = np.clip(np.minimum(ys - (y0 - 6), (y1 + 6) - ys) / 6, 0, 1)
        mm_ = (ramp(mx, 0, 1)[None, :] * ramp(my, 0, 1)[:, None]) * k
        ink = 1 - (1 - ink) * (1 - mm_[:, :, None])
    rng = np.random.default_rng(7)
    g = Image.fromarray((rng.random((ph // 3, pw // 3)) * 255).astype(np.uint8)).resize((pw, ph), Image.BICUBIC)
    low = np.asarray(g.filter(ImageFilter.GaussianBlur(25)), float) / 255 - 0.5
    fine = rng.normal(0, 1, (ph, pw))
    fib = np.asarray(Image.fromarray((rng.random((ph, pw // 6)) * 255).astype(np.uint8)).resize((pw, ph), Image.BILINEAR), float) / 255 - 0.5
    tex = 1 + low * 0.06 + fine * 0.006 + fib * 0.012
    out = np.clip(PAPER * tex[:, :, None] * ink, 0, 1)
    Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(BUILD / out_name, dpi=(DPI, DPI))
    print(out_name, 'image mm left', round(left, 1), 'top', round(top, 1), 'W', round(W, 1), 'H', round(H, 1),
          '畫面底部（裁掉）', round(top + fy1 * H, 1))


if __name__ == '__main__':
    import sys
    for k in (sys.argv[1:] or PAGES):
        make(k)
