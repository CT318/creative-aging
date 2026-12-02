# -*- coding: utf-8 -*-
"""把 Gemini 上色圖逐件套回我們的正確尺寸（12-03 CEO：每個素材都要確認尺寸）。

1. 檢查：Gemini 圖當成 A4（297×210）等比縮放；逐件找出它畫的素材外框（最大的非白色連通區），
   和我們手剪版的切割外框（含公頭）比較寬、高、位置。
2. 套正：逐件把 Gemini 的那一塊裁下、縮放到我們的外框尺寸、放回我們的位置；
   顏色只留在圖案最外輪廓（art）以內，art 到切割線之間與公頭保持白色；
   最後疊上我們自己的黑色切割外框與摺線虛線（線條位置 100% 正確）。
輸出（../結果/）：上色版_套正確尺寸_A4.png（300 dpi）、上色版_套正確尺寸_A4.pdf（1:1 可列印）、尺寸檢查.md、尺寸檢查_疊圖.png
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = Path(__file__).resolve().parent
CUT = HERE.parents[2] / "2026-12-01" / "素材切割線" / "程式"
sys.path.insert(0, str(CUT))
sys.dont_write_bytecode = True
import make_cutlines as M     # noqa: E402
import cutout_sheet as CS     # noqa: E402

RES = HERE.parent / "結果"
SRC = RES / "第1輪_上色_原尺寸.jpg"
DPI = 300
PX = DPI / 25.4
SW, SH = CS.SW, CS.SH
NAMES = {"1 群山": "1 群山", "2 101": "2 101", "3 龍山寺": "3 龍山寺", "4 迪化街": "4 迪化街", "5 捷運": "5 捷運出口"}


def main():
    pcs, *_ = M.main()
    P = {p["name"]: p for p in pcs}
    pos = CS.layout(P)
    g = Image.open(SRC).convert("RGB")
    gs = g.size[0] / SW                      # Gemini 每 mm 幾 px
    ga = np.asarray(g).astype(int)
    nonwhite = (ga.min(axis=2) < 225)
    out = Image.new("RGB", (round(SW * PX), round(SH * PX)), (255, 255, 255))
    over = g.resize(out.size, Image.LANCZOS).convert("RGBA")
    od = ImageDraw.Draw(over)
    rows = []
    for n, (L0, T0) in pos.items():
        p = P[n]
        bx0, by0, bx1, by1 = p["cut"].bounds
        W, H = bx1 - bx0, by1 - by0
        # 搜尋窗：我們的位置往外 10 mm（上方只多 3 mm，避開標題字）
        x0, x1 = (L0 - 10) * gs, (L0 + W + 10) * gs
        y0, y1 = (T0 - 3) * gs, (T0 + H + 10) * gs
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(g.size[0], int(x1)), min(g.size[1], int(y1))
        win = ndimage.binary_closing(nonwhite[y0:y1, x0:x1], iterations=2)
        lab, k = ndimage.label(win)
        sizes = ndimage.sum(win, lab, range(1, k + 1))
        big = lab == (int(np.argmax(sizes)) + 1)
        ys, xs = np.nonzero(big)
        gx0, gx1 = (x0 + xs.min()) / gs, (x0 + xs.max() + 1) / gs
        gy0, gy1 = (y0 + ys.min()) / gs, (y0 + ys.max() + 1) / gs
        rows.append((NAMES[n], W, H, gx1 - gx0, gy1 - gy0, gx0 - L0, gy0 - T0))
        # 疊圖：紅＝我們的外框位置，藍＝Gemini 畫的外框
        od.rectangle([L0 * PX, T0 * PX, (L0 + W) * PX, (T0 + H) * PX], outline=(220, 30, 30, 255), width=5)
        od.rectangle([gx0 * PX, gy0 * PX, gx1 * PX, gy1 * PX], outline=(30, 80, 220, 255), width=5)
        # 套正：裁 Gemini 那一塊 → 縮放到我們的外框尺寸
        crop = g.crop((round(gx0 * gs), round(gy0 * gs), round(gx1 * gs), round(gy1 * gs)))
        tw, th = round(W * PX), round(H * PX)
        crop = crop.resize((tw, th), Image.LANCZOS)
        # 遮罩：只留 art（圖案最外輪廓）以內
        m = Image.new("L", (tw, th), 0)
        md = ImageDraw.Draw(m)
        to = lambda x, y: ((x - bx0) * PX, (by1 - y) * PX)
        md.polygon([to(x, y) for x, y in p["art"].exterior.coords], fill=255)
        out.paste(crop, (round(L0 * PX), round(T0 * PX)), m)
        # 我們的線：art 外形（灰）、切割外框（黑）、摺線（灰虛線）
        d = ImageDraw.Draw(out)
        tp = lambda x, y: ((L0 + x - bx0) * PX, (T0 + by1 - y) * PX)
        d.line([tp(x, y) for x, y in p["art"].exterior.coords], fill=(130, 130, 130), width=2)
        d.line([tp(x, y) for x, y in p["cut"].exterior.coords], fill=(0, 0, 0), width=4, joint="curve")
        (sx0, sy0), (sx1, sy1) = p["score"].coords
        a, b = np.array(tp(sx0, sy0)), np.array(tp(sx1, sy1))
        L = np.linalg.norm(b - a); u = (b - a) / L; step = 1.2 * PX
        for t in np.arange(0, L, 2 * step):
            d.line([tuple(a + u * t), tuple(a + u * min(t + step, L))], fill=(150, 150, 150), width=3)
    RES.mkdir(exist_ok=True)
    out.save(RES / "上色版_套正確尺寸_A4.png", dpi=(DPI, DPI))
    out.save(RES / "上色版_套正確尺寸_A4.pdf", resolution=DPI)
    over.convert("RGB").resize((over.size[0] // 2, over.size[1] // 2)).save(RES / "尺寸檢查_疊圖.png")
    lines = ["# Gemini 上色圖 第 1 輪：尺寸檢查（12-03）", "",
             "Gemini 圖 %d×%d px，比例和 A4 相同，當成 297×210 mm 等比換算。外框＝切割外輪廓含公頭。" % g.size, "",
             "| 素材 | 正確 寬×高 (mm) | Gemini 寬×高 (mm) | 寬差 | 高差 | 位置偏移 x, y (mm) |", "| --- | --- | --- | --- | --- | --- |"]
    for nm, W, H, gw, gh, dx, dy in rows:
        lines.append(f"| {nm} | {W:.1f}×{H:.1f} | {gw:.1f}×{gh:.1f} | {gw - W:+.1f}（{(gw / W - 1) * 100:+.1f}%） | "
                     f"{gh - H:+.1f}（{(gh / H - 1) * 100:+.1f}%） | {dx:+.1f}, {dy:+.1f} |")
    lines += ["", "疊圖：`尺寸檢查_疊圖.png`（紅框＝正確位置與尺寸，藍框＝Gemini 畫的）。",
              "套正結果：`上色版_套正確尺寸_A4.png／.pdf`——每件依正確外框尺寸縮放、放回正確位置；顏色只留在圖案最外輪廓內，"
              "切割外框與摺線改用我們自己的線（位置完全正確），標題文字不放。"]
    (RES / "尺寸檢查.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
