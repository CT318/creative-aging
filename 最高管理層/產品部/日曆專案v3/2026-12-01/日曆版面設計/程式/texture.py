# -*- coding: utf-8 -*-
"""老印刷版的「印刷紋理層」：一張透明 PNG（226×116 mm，600 DPI），疊在文字上方。

內容全部是「紙色」的半透明點，只有落在墨上才看得到：
- 墨色不均：1～3 mm 大小的淡淡斑塊（墨上得比較薄的地方）
- 缺墨白點：稀疏的極小白點（鉛字面沒吃到墨）
- 細紙紋：逐點細微雜訊（墨壓進紙纖維）
只蓋左側資訊區（x < 102 mm，邊緣漸淡），不影響水彩。在 Affinity 可整層關掉或調透明度。
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
OUT = HERE / 'build' / '印刷紋理層.png'
DPI = 600
BLEED, TRIM_W, TRIM_H = 3.0, 220.0, 110.0
PAPER = (0xF4, 0xEF, 0xE6)
AREA_X1 = 102.0  # 紋理範圍右界（裁切線座標 mm）

# 強度（0～1 的透明度）
MOTTLE = 0.20    # 墨色不均
SPECK = 0.85     # 缺墨白點
SPECK_RATE = 0.0012
GRAIN = 0.10     # 細紙紋
# 第四版：小字所在的橫帶（裁切線座標 mm）減弱紋理，避免白點把 0.1 mm 的細橫筆吃斷：
# 星期列、節日小字、介紹文。帶內不放白點，墨斑與細紋只留一半。
SMALL_TEXT_BANDS = [(43.6, 48.4), (61.2, 65.9), (84.2, 94.5)]
BAND_KEEP = 0.5


def main(out=None, bands=None, area_x1=None, rects=None):
    """預設參數＝第一週。封面用 out／bands／area_x1／rects 另外產生一張（rects：只在這些矩形內有紋理，裁切線座標 mm，邊緣 2 mm 漸淡）。"""
    out = out or OUT
    bands = SMALL_TEXT_BANDS if bands is None else bands
    area_x1 = AREA_X1 if area_x1 is None else area_x1
    if out.exists():
        return
    pw = round((TRIM_W + 2 * BLEED) * DPI / 25.4)
    ph = round((TRIM_H + 2 * BLEED) * DPI / 25.4)
    xw = min(pw, round((area_x1 + BLEED + 4) * DPI / 25.4))  # 只算左側，省記憶體
    rng = np.random.default_rng(1927)

    def blur_noise(scale_px):
        small = rng.random((max(2, ph // scale_px), max(2, xw // scale_px)))
        im = Image.fromarray((small * 255).astype(np.uint8)).resize((xw, ph), Image.BICUBIC)
        a = np.asarray(im.filter(ImageFilter.GaussianBlur(scale_px / 3)), float) / 255
        return (a - a.min()) / (a.max() - a.min() + 1e-9)

    mottle = np.clip((blur_noise(40) * 0.6 + blur_noise(12) * 0.4 - 0.45) / 0.55, 0, 1) * MOTTLE
    speck = (rng.random((ph, xw)) < SPECK_RATE).astype(float)
    speck = np.asarray(Image.fromarray((speck * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
                       .filter(ImageFilter.GaussianBlur(0.8)), float) / 255 * SPECK
    grain = np.clip(rng.normal(0.5, 0.25, (ph, xw)), 0, 1) * GRAIN
    ys = (np.arange(ph) + 0.5) * 25.4 / DPI - BLEED
    band = np.zeros(ph)
    for y0, y1 in bands:
        band = np.maximum(band, np.clip(np.minimum(ys - (y0 - 0.6), (y1 + 0.6) - ys) / 0.6, 0, 1))
    band = band[:, None]
    speck = speck * (1 - band)
    mottle = mottle * (1 - band * (1 - BAND_KEEP))
    grain = grain * (1 - band * (1 - BAND_KEEP))
    alpha = 1 - (1 - mottle) * (1 - speck) * (1 - grain)

    xs = (np.arange(xw) + 0.5) * 25.4 / DPI - BLEED
    edge = np.clip((area_x1 - xs) / 4.0, 0, 1)[None, :]
    alpha = alpha * edge
    if rects:
        rm = np.zeros((ph, xw))
        for x0, x1, y0, y1 in rects:
            fx = np.clip(np.minimum(xs - (x0 - 2), (x1 + 2) - xs) / 2, 0, 1)[None, :]
            fy = np.clip(np.minimum(ys - (y0 - 2), (y1 + 2) - ys) / 2, 0, 1)[:, None]
            rm = np.maximum(rm, fx * fy)
        alpha = alpha * rm

    rgba = np.zeros((ph, pw, 4), np.uint8)
    rgba[:, :, 0], rgba[:, :, 1], rgba[:, :, 2] = PAPER
    rgba[:, :xw, 3] = (alpha * 255).astype(np.uint8)
    out.parent.mkdir(exist_ok=True)
    Image.fromarray(rgba, 'RGBA').save(out, dpi=(DPI, DPI), optimize=True)
    print('saved', out.name, (pw, ph))


if __name__ == '__main__':
    main()
