# -*- coding: utf-8 -*-
"""封面底圖：水彩去天空底色 → 翻轉（可選）→ 等比放到右側 → 淡出 → 疊在有紙紋的紙色上。

和 prep_image.py（第一週）同一套處理，但參數獨立，不影響第一週與乾淨版。
每張候選圖一組設定（IMAGES），輸出 build/封面底圖_<key>.png（226×116 mm，300 DPI）。
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
SRC_DIR = HERE.parents[3] / '日曆專案' / '2026-11-19' / '示範圖'
BUILD = HERE / 'build'
DPI = 300
BLEED = 3.0
TRIM_W, TRIM_H = 220.0, 110.0
PAPER = np.array([0xF4, 0xEF, 0xE6], float) / 255

# 封面圖（暫代：老台北廟＋老街）。之後換 CEO 自己生的圖：改這一行，或執行 python prep_cover.py <圖片路徑>。
# 換圖後要依新圖調整下面 main 的 src_top／src_base／src_right（畫面最上、最下、最右在原圖的比例位置）與 flip、sky 取樣區。
COVER_IMAGE = SRC_DIR / '第三週_單張_老台北_原尺寸.jpg'

# 每張圖的設定。src_* 是原圖比例座標（翻轉前）；版面座標是裁切線 mm。
IMAGES = {
    # 主版：老台北（廟＋紅磚老街），翻轉後廟在右、老街往左（往文字那邊）漸遠
    # 第二版（CEO）：上下留白相同（13 mm）→ 圖等比放大、垂直置中；右側留白約 11 mm
    'main': dict(file=None, flip=True,  # file=None → 用 COVER_IMAGE（或命令列參數）
                 sky_l=(0.035, 0.12, 0.30), sky_r=(0.62, 0.97, 0.44),
                 src_top=0.315, src_base=0.90, src_right=0.965,   # 屋脊尖、畫面最下緣（草叢）、廟的最右（翻轉後）
                 top_y=13.0, base_y=89.0, right_x=209.0,  # 第三版：下緣收到 89 mm，讓出「台北」外框字的位置
                 fade_l=(80.0, 106.0), fade_r=(211.0, 209.0), fog_r=(205.0, 188.0),
                 fade_t=(7.0, 10.0), fade_b=(91.0, 87.5), dark_keep=True),
    # 備案：封面拼貼（廟、老街、101、夜市、長輩與機車）；兩側建築被畫面切齊，所以右緣連深色也淡出
    'alt': dict(file='封面_背景拼貼.jpg', flip=False,
                sky_l=(0.12, 0.40, 0.33), sky_r=(0.55, 0.68, 0.36),
                src_top=0.10, src_base=0.86, src_right=0.975,
                top_y=10.5, base_y=70.5, right_x=214.0,
                fade_l=(96.0, 120.0), fade_r=(212.0, 200.0), fog_r=(212.0, 200.0),
                fade_t=(8.5, 10.0), fade_b=(79.0, 73.5), dark_keep=False),
}


def mm2px(v):
    return v * DPI / 25.4


def ramp(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def make(key, image=None):
    c = IMAGES[key]
    src = Path(image) if image else (SRC_DIR / c['file'] if c['file'] else COVER_IMAGE)
    im = np.asarray(Image.open(src).convert('RGB')).astype(float) / 255
    h, w, _ = im.shape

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
        return np.stack([np.convolve(pad[:, ch], np.ones(k) / k, mode='same')[k:-k] for ch in range(3)], 1)

    (l0, l1, ly), (r0, r1, ry) = c['sky_l'], c['sky_r']
    skyL, skyR = sky_curve(l0, l1, ly), sky_curve(r0, r1, ry)
    cL, cR = (l0 + l1) / 2, (r0 + r1) / 2
    t = np.clip((np.arange(w) / w - cL) / (cR - cL), 0, 1)[None, :, None]
    sky = skyL[:, None, :] * (1 - t) + skyR[:, None, :] * t
    ink = np.clip(im / sky / 0.95, 0, 1)
    src_right = c['src_right']
    if c['flip']:
        ink = ink[:, ::-1]

    scale_h = (c['base_y'] - c['top_y']) / (c['src_base'] - c['src_top'])
    scale_w = scale_h * w / h
    top = c['top_y'] - c['src_top'] * scale_h
    left = c['right_x'] - src_right * scale_w
    pw, ph = round(mm2px(TRIM_W + 2 * BLEED)), round(mm2px(TRIM_H + 2 * BLEED))
    img = Image.fromarray((ink * 255).astype(np.uint8)).resize((round(mm2px(scale_w)), round(mm2px(scale_h))), Image.LANCZOS)
    canvas = Image.new('RGB', (pw, ph), (255, 255, 255))
    canvas.paste(img, (round(mm2px(left + BLEED)), round(mm2px(top + BLEED))))
    ink = np.asarray(canvas).astype(float) / 255

    xs = (np.arange(pw) + 0.5) * 25.4 / DPI - BLEED
    ys = (np.arange(ph) + 0.5) * 25.4 / DPI - BLEED
    m = (ramp(xs, *c['fade_l'])[None, :] * ramp(ys, *c['fade_t'])[:, None]
         * ramp(ys, *c['fade_b'])[:, None] * ramp(xs, *c['fade_r'])[None, :])
    rf = ramp(xs, *c['fog_r'])[None, :]
    if c['dark_keep']:
        dark = 1 - ink.mean(2)
        keep = np.clip((dark - 0.10) / 0.18, 0, 1)
        m = m * (rf + (1 - rf) * keep)
    else:
        m = m * rf
    ink = 1 - (1 - ink) * m[:, :, None]

    # 紙紋（和第一週老印刷底圖同一組參數）
    rng = np.random.default_rng(7)
    g = Image.fromarray((rng.random((ph // 3, pw // 3)) * 255).astype(np.uint8)).resize((pw, ph), Image.BICUBIC)
    low = np.asarray(g.filter(ImageFilter.GaussianBlur(25)), float) / 255 - 0.5
    fine = rng.normal(0, 1, (ph, pw))
    fib = np.asarray(Image.fromarray((rng.random((ph, pw // 6)) * 255).astype(np.uint8)).resize((pw, ph), Image.BILINEAR), float) / 255 - 0.5
    tex = 1 + low * 0.06 + fine * 0.006 + fib * 0.012
    out = np.clip(PAPER * tex[:, :, None] * ink, 0, 1)
    dst = BUILD / f'封面底圖_{key}.png'
    Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(dst, dpi=(DPI, DPI))
    print('saved', dst.name, 'image mm', round(left, 1), round(top, 1), round(scale_w, 1), round(scale_h, 1))


if __name__ == '__main__':
    import sys
    make('main', sys.argv[1] if len(sys.argv) > 1 else None)  # 備案（alt）已停用，要重做時執行 make('alt')
