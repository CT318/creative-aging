# -*- coding: utf-8 -*-
"""把水彩 101 圖處理成「整頁紙色底圖」（226×116 mm 含出血，300 DPI）。

步驟：
1. 去掉水彩畫的天空底色：逐列估計天空顏色，把原圖除以天空色（背景除法），
   天空與畫紙變成純白，只留下顏料（建築、群山）。
2. 左右翻轉，讓 101 在右邊。
3. 以 multiply 疊在紙色上，左側／上緣／下緣用柔和漸層淡出成紙色。
   所以 PDF 裡只有這一張底圖，文字全部是向量疊在上面。
版面參數（mm，裁切線座標）都在下方 PLACE / FADE 區。
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[3] / '日曆專案' / '2026-11-19' / '示範圖' / '第二週_單張_101與高樓群_原尺寸.jpg'
OUT = HERE / 'build' / '底圖_含出血.png'

DPI = 300
BLEED = 3.0
TRIM_W, TRIM_H = 220.0, 110.0
PAPER = np.array([0xF4, 0xEF, 0xE6], float) / 255  # 暖米白紙色

# ---- 版面位置（裁切線座標，mm）----
TIP_Y = 13.5       # 101 塔尖
BASE_Y = 95.0      # 101 底部地面
TOWER_X = 168.0    # 101 中心
# 原圖（翻轉前）比例位置
SRC_TIP, SRC_BASE, SRC_TOWER = 0.083, 0.874, 0.260
# ---- 淡出 ----
FADE_L0, FADE_L1 = 100.0, 126.0   # 左側：x<FADE_L0 全紙色，x>FADE_L1 全圖
FADE_T0, FADE_T1 = 9.5, 12.0     # 上緣：清掉水彩底色的上邊線（塔尖在 13.5 mm，不受影響）
FADE_B0, FADE_B1 = 103.0, 98.0  # 下緣淡出
FADE_R0, FADE_R1 = 212.5, 210.5  # 右緣（第四版恢復右側留白約 11 mm）：最外緣全部淡出
FOG_R0, FOG_R1 = 210.0, 192.0    # 右緣淡色（群山、霧）提早淡出，深色樓保留 → 不會出現直線收邊
SKY_CLEAN = (184.0, 192.0, 47.0, 53.0)  # 右上天空殘色：x>188、y<47 清成紙色（漸層）


def mm2px(v):
    return v * DPI / 25.4


ZOOM_C = (158.5, 56.0)  # 等比放大的中心（水彩可見範圍的中心，裁切線座標 mm）


def main(grain=False, out_name=None, zoom=1.0):
    """grain=True：老印刷版，紙色上加淡淡紙紋（纖維與細微明暗）。
    zoom：以 ZOOM_C 為中心等比放大水彩，淡出位置一起跟著放大（老印刷第四版 1.03；乾淨版維持 1.0）。"""
    fl0, fl1, ft0, ft1, fb0, fb1, fr0, fr1, gr0, gr1 = FADE_L0, FADE_L1, FADE_T0, FADE_T1, FADE_B0, FADE_B1, FADE_R0, FADE_R1, FOG_R0, FOG_R1
    sc = SKY_CLEAN
    im = np.asarray(Image.open(SRC).convert('RGB')).astype(float) / 255
    h, w, _ = im.shape
    # 1) 逐列天空色：取右側天空區（避開建築）每列的 90 百分位
    # 左右兩塊天空各估一條，再沿 x 線性內插（原圖左上角的天空比右邊藍）
    def sky_curve(x0, x1, ymax):
        sky = np.ones((h, 3))
        last = None
        for y in range(h):
            if y < int(h * 0.04):
                continue
            if y <= int(h * ymax):
                last = np.percentile(im[y, int(w * x0):int(w * x1)], 90, axis=0)
            sky[y] = last if last is not None else 1
        k = 41
        pad = np.pad(sky, ((k, k), (0, 0)), mode='edge')
        return np.stack([np.convolve(pad[:, c], np.ones(k) / k, mode='same')[k:-k] for c in range(3)], 1)
    skyL, cL = sky_curve(0.035, 0.20, 0.50), 0.12
    skyR, cR = sky_curve(0.56, 0.97, 0.44), 0.77
    t = np.clip((np.arange(w) / w - cL) / (cR - cL), 0, 1)[None, :, None]
    sky = skyL[:, None, :] * (1 - t) + skyR[:, None, :] * t
    ink = np.clip(im / sky, 0, 1)
    # 去掉殘留紙紋：0.95 以上視為白
    ink = np.clip((ink - 0.0) / 0.95, 0, 1)
    # 2) 翻轉
    ink = ink[:, ::-1]
    src_tower = 1 - SRC_TOWER

    # 3) 縮放到版面
    scale_h = (BASE_Y - TIP_Y) / (SRC_BASE - SRC_TIP)          # 圖高 mm
    scale_w = scale_h * w / h
    top = TIP_Y - SRC_TIP * scale_h
    left = TOWER_X - src_tower * scale_w
    if zoom != 1.0:
        cx, cy = ZOOM_C
        zx = lambda v: cx + (v - cx) * zoom
        zy = lambda v: cy + (v - cy) * zoom
        scale_h, scale_w = scale_h * zoom, scale_w * zoom
        left, top = zx(left), zy(top)
        fl0, fl1, fr0, fr1, gr0, gr1 = map(zx, (fl0, fl1, fr0, fr1, gr0, gr1))
        ft0, ft1, fb0, fb1 = map(zy, (ft0, ft1, fb0, fb1))
        sc = (zx(sc[0]), zx(sc[1]), zy(sc[2]), zy(sc[3]))
    pw, ph = round(mm2px(TRIM_W + 2 * BLEED)), round(mm2px(TRIM_H + 2 * BLEED))
    tw, th = round(mm2px(scale_w)), round(mm2px(scale_h))
    ink_img = Image.fromarray((ink * 255).astype(np.uint8)).resize((tw, th), Image.LANCZOS)
    canvas = Image.new('RGB', (pw, ph), (255, 255, 255))
    canvas.paste(ink_img, (round(mm2px(left + BLEED)), round(mm2px(top + BLEED))))
    ink = np.asarray(canvas).astype(float) / 255

    # 淡出遮罩（裁切線座標）
    xs = (np.arange(pw) + 0.5) * 25.4 / DPI - BLEED
    ys = (np.arange(ph) + 0.5) * 25.4 / DPI - BLEED
    def ramp(v, a, b):
        t = np.clip((v - a) / (b - a), 0, 1)
        return t * t * (3 - 2 * t)
    m = ramp(xs, fl0, fl1)[None, :] * ramp(ys, ft0, ft1)[:, None] * ramp(ys, fb0, fb1)[:, None] * ramp(xs, fr0, fr1)[None, :]
    # 淡色部分（群山、霧）在右緣提早淡出；顏料越深越保留
    dark = 1 - ink.mean(2)
    keep = np.clip((dark - 0.10) / 0.18, 0, 1)
    rf = ramp(xs, gr0, gr1)[None, :]
    m = m * (rf + (1 - rf) * keep)
    cx0, cx1, cy0, cy1 = sc
    m = m * (1 - ramp(xs, cx0, cx1)[None, :] * ramp(ys, cy1, cy0)[:, None])
    ink = 1 - (1 - ink) * m[:, :, None]
    paper = np.broadcast_to(PAPER, ink.shape).copy()
    if grain:
        rng = np.random.default_rng(7)
        g = Image.fromarray((rng.random((ph // 3, pw // 3)) * 255).astype(np.uint8)).resize((pw, ph), Image.BICUBIC)
        low = np.asarray(g.filter(ImageFilter.GaussianBlur(25)), float) / 255 - 0.5
        fine = rng.normal(0, 1, (ph, pw))
        fib = np.asarray(Image.fromarray((rng.random((ph, pw // 6)) * 255).astype(np.uint8)).resize((pw, ph), Image.BILINEAR), float) / 255 - 0.5
        tex = 1 + low * 0.06 + fine * 0.006 + fib * 0.012
        paper = paper * tex[:, :, None]
    out = np.clip(paper * ink, 0, 1)
    dst = (OUT.parent / out_name) if out_name else OUT
    OUT.parent.mkdir(exist_ok=True)
    Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(dst, dpi=(DPI, DPI))
    print('saved', dst, (pw, ph), 'image mm', round(left, 1), round(top, 1), round(scale_w, 1), round(scale_h, 1))


if __name__ == '__main__':
    main()
    main(grain=True, out_name='底圖_老印刷.png', zoom=1.03)  # 老印刷 A 第四版：水彩放大 3%
