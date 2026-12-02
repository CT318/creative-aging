# -*- coding: utf-8 -*-
"""CMYK 色域檢查＋soft proof（模擬 CMYK 印出來的樣子）。

ICC：色彩/ICC/JapanColor2011Coated.icc（台灣常用的日本銅版印刷條件，主要依據）
     色彩/ICC/Coated_Fogra39L_VIGC_300.icc（歐規銅版 FOGRA39，對照用）
     兩者皆取自 color.org 的 ICC 註冊檔（可免費使用）。
方法：sRGB →（相對比色）→ CMYK → sRGB 來回轉換，在 Lab 空間算色差 ΔE76（舊公式，比較保守）。
     ΔE < 2 幾乎看不出差異；2～5 看得出但很接近；> 5 代表超出色域，印出來會變。
輸出：輸出/老印刷/softproof_*.png 與文字報告（印在終端機）。
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageCms

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ICC = ROOT / '色彩' / 'ICC'
OUT = ROOT / '輸出' / '老印刷'
PROFILES = {'Japan Color 2011 Coated': ICC / 'JapanColor2011Coated.icc',
            'FOGRA39 (Coated)': ICC / 'Coated_Fogra39L_VIGC_300.icc'}

COLORS = {
    '紙色底 PAPER': '#F4EFE6',
    '墨藍 INK': '#22343E',
    '灰 SOFT（舊，四色）': '#6E7A80',
    '灰 K70（老印刷第四版，單色 K）': '#7E7F7F',
    '淡灰 FAINT（31）': '#B7B2A8',
    '磚紅 ACCENT': '#A2483A',
}


def hex2rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def srgb_to_lab(rgb):
    c = np.asarray(rgb, float) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 216 / 24389, np.cbrt(xyz), (24389 / 27 * xyz + 16) / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def transforms(icc):
    srgb = ImageCms.createProfile('sRGB')
    cmyk = ImageCms.getOpenProfile(str(icc))
    to = ImageCms.buildTransform(srgb, cmyk, 'RGB', 'CMYK', renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC)
    back = ImageCms.buildTransform(cmyk, srgb, 'CMYK', 'RGB', renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC)
    return to, back


def watercolor_samples():
    """從底圖抓水彩的代表色（各類像素的中位數）。"""
    a = np.asarray(Image.open(HERE / 'build' / '底圖_含出血.png').convert('RGB')).reshape(-1, 3).astype(int)
    r, g, b = a[:, 0], a[:, 1], a[:, 2]
    lum = a.mean(1)
    groups = {
        '水彩 深墨綠（最深的樓）': lum < 80,
        '水彩 磚紅樓': (r - b > 50) & (r < 200) & (r - g > 35),
        '水彩 粉紅點綴': (r > 200) & (r - g > 30) & (b > 150),
        '水彩 青綠玻璃': (g - r > 12) & (lum > 120) & (lum < 190),
        '水彩 灰藍群山': (b - r > 10) & (lum > 200) & (lum < 228),
    }
    out = {}
    for k, m in groups.items():
        if m.sum() > 200:
            med = np.median(a[m], 0).astype(int)
            out[k] = '#%02X%02X%02X' % tuple(med)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    colors = dict(COLORS, **watercolor_samples())
    for pname, icc in PROFILES.items():
        to, back = transforms(icc)
        print(f'\n== {pname} ==')
        print('| 顏色 | sRGB | 建議 CMYK（%） | 印出來約 | ΔE76 |')
        for k, h in colors.items():
            px = Image.new('RGB', (1, 1), hex2rgb(h))
            c = ImageCms.applyTransform(px, to)
            rt = ImageCms.applyTransform(c, back).getpixel((0, 0))
            cm = [round(v / 255 * 100) for v in c.getpixel((0, 0))]
            de = float(np.linalg.norm(srgb_to_lab(hex2rgb(h)) - srgb_to_lab(rt)))
            print(f'| {k} | {h} | C{cm[0]} M{cm[1]} Y{cm[2]} K{cm[3]} | #%02X%02X%02X | {de:.1f} |' % rt)
        # 整張圖的色域統計（以 A 版預覽為準，含水彩）
        for name in ['第一週_老印刷A_做舊']:  # 第三版起只有 A
            src = Image.open(OUT / f'{name}_預覽.png').convert('RGB')
            proof = ImageCms.applyTransform(ImageCms.applyTransform(src, to), back)
            if pname.startswith('Japan'):
                proof.save(OUT / f'{name}_softproof_JapanColor2011.png', dpi=(300, 300))
            if name.endswith('做舊'):
                s = np.asarray(src.resize((1100, 550))).reshape(-1, 3)
                p = np.asarray(proof.resize((1100, 550))).reshape(-1, 3)
                de = np.linalg.norm(srgb_to_lab(s) - srgb_to_lab(p), axis=1)
                print(f'整張（A 版）：ΔE 平均 {de.mean():.2f}，ΔE>3 佔 {np.mean(de > 3) * 100:.2f}%，ΔE>5 佔 {np.mean(de > 5) * 100:.2f}%，最大 {de.max():.1f}')
    # 原圖與 soft proof 並排
    for name in ['第一週_老印刷A_做舊']:
        a = Image.open(OUT / f'{name}_預覽.png').convert('RGB')
        b = Image.open(OUT / f'{name}_softproof_JapanColor2011.png').convert('RGB')
        c = Image.new('RGB', (a.width, a.height * 2 + 40), (255, 255, 255))
        c.paste(a, (0, 0))
        c.paste(b, (0, a.height + 40))
        c.save(OUT / '第一週_老印刷A_螢幕vs印刷模擬.png', dpi=(300, 300))


if __name__ == '__main__':
    main()
