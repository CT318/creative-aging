# -*- coding: utf-8 -*-
"""量細字的最細筆畫寬度（mm）：以 4800 DPI 點陣化字形，骨架上的距離變換×2＝筆畫寬。
報告：一、二、三的橫筆中段厚度，以及每組字的最細筆畫（骨架寬度的第 3 百分位，排除筆畫末端）。"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt
from skimage.morphology import skeletonize

HERE = Path(__file__).resolve().parent
TTF = HERE / 'build' / 'ttf'
FONTS = HERE.parent / '字體'
DPI = 4800
PX = 25.4 / DPI


def glyph(fontfile, pt, text):
    f = ImageFont.truetype(str(fontfile), round(pt / 72 * DPI))
    l, t, r, b = f.getbbox(text)
    im = Image.new('L', (r - l + 40, b - t + 40), 0)
    ImageDraw.Draw(im).text((20 - l, 20 - t), text, font=f, fill=255)
    return np.asarray(im) > 127


def min_stroke(mask):
    dt = distance_transform_edt(mask)
    sk = skeletonize(mask)
    w = dt[sk] * 2
    w = w[w > np.percentile(w, 1)]  # 去掉骨架端點的極小值
    return np.percentile(w, 3) * PX


def hstroke(mask):
    """橫筆：每一欄的連續墨段長度，取字中段的中位數。"""
    h, w = mask.shape
    runs = []
    for x in range(int(w * 0.35), int(w * 0.65)):
        col = mask[:, x].astype(int)
        d = np.diff(np.r_[0, col, 0])
        st, en = np.where(d == 1)[0], np.where(d == -1)[0]
        runs += list(en - st)
    return np.median(runs) * PX, np.min(runs) * PX


def report(label, fontfile, pt, chars):
    ws = [min_stroke(glyph(fontfile, pt, c)) for c in chars]
    print(f'{label}（{pt} pt）最細筆畫：' + '、'.join(f'{c} {w:.3f}' for c, w in zip(chars, ws)) + f'　→ 最小 {min(ws):.3f} mm')


if __name__ == '__main__':
    # 用法：python stroke_check.py 星期字重 星期字級 節日字重 節日字級（預設＝老印刷第四版 SB 10.5／SB 9）
    a = sys.argv[1:] or ['SB', '10.5', 'SB', '9']
    wd, wsz, nt, nsz = a[0], float(a[1]), a[2], float(a[3])
    for c in '一二三':
        med, mn = hstroke(glyph(TTF / f'GenRyuMin2TC-{wd}.ttf', wsz, c))
        print(f'星期「{c}」（{wsz} pt）橫筆厚 {med:.3f} mm（最薄處 {mn:.3f}）')
    report(f'星期列 GenRyuMin {wd}', TTF / f'GenRyuMin2TC-{wd}.ttf', wsz, '日一二三四五六')
    report(f'節日小字 GenRyuMin {nt}', TTF / f'GenRyuMin2TC-{nt}.ttf', nsz, '立春除夕節')
    report('日期 Old Standard Bold', FONTS / 'OldStandard-Bold.ttf', 27, '3112456')
    for c in '立春除夕節':
        med, mn = hstroke(glyph(TTF / f'GenRyuMin2TC-{nt}.ttf', nsz, c))
        print(f'節日「{c}」（{nsz} pt）中段筆畫厚 {med:.3f} mm')
