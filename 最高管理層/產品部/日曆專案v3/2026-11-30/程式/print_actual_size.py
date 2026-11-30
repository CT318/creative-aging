"""新比例五件：A3 橫式 1:1 實寸列印檔（水彩＋黑外輪廓＋紅虛線摺線＋公頭 25×7），給 CEO 實際裁切試排。"""
import importlib.util
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("cp", here / "compose_pieces.py"); cp = importlib.util.module_from_spec(spec); spec.loader.exec_module(cp)
K = cp.K; TAB_W, TAB_H = 25, 7
A3 = (420 * K, 297 * K)
page = Image.new("RGB", A3, "white"); d = ImageDraw.Draw(page)
f = ImageFont.truetype("msjh.ttc", 40)
pos = {"1 群山": (15, 110), "2 101": (156, 110), "3 龍山寺": (271, 110), "4 迪化街": (15, 255), "5 捷運": (103, 255)}
for name, (cv, mk, Wm, Hm, fx) in cp.P.items():
    ox, gy = pos[name]  # 左緣 mm、地面線 mm
    x0, y0 = int(ox * K), int(gy * K) - cv.shape[0]
    mk2 = ndi.binary_opening(mk, iterations=2)
    # 公頭：每翼中間
    for c in (fx / 2, (fx + Wm) / 2):
        mk2 = np.vstack([mk2, np.zeros((TAB_H * K, mk2.shape[1]), bool)]) if mk2.shape[0] == cv.shape[0] else mk2
        mk2[cv.shape[0]:cv.shape[0] + TAB_H * K, int((c - TAB_W / 2) * K):int((c + TAB_W / 2) * K)] = True
    img = np.full((mk2.shape[0], mk2.shape[1], 3), 255, np.uint8); img[:cv.shape[0]] = cv
    img[~mk2] = 255
    edge = mk2 & ~ndi.binary_erosion(mk2, iterations=3); img[edge] = 0
    for yy in range(0, cv.shape[0], 20):
        seg = slice(yy, min(yy + 10, cv.shape[0]))
        col = int(fx * K); img[seg, col - 1:col + 2][mk2[seg, col - 1:col + 2] & ~edge[seg, col - 1:col + 2]] = (220, 40, 40)
    page.paste(Image.fromarray(img), (x0, y0))
    d.text((x0, gy * K + TAB_H * K + 15), f"{name}  {Wm:.0f}×{Hm:.0f} mm（不含公頭）", fill="black", font=f)
d.text((15 * K, 8 * K), "日曆專案v3 新比例 1:1 實寸（A3 橫式，列印請選「實際大小／100%」）黑線＝裁切、紅虛線＝摺線、底下凸出＝公頭 25×7", fill="black", font=f)
out = here.parent / "線稿測試" / "實寸列印_新比例_A3.png"
page.save(out, dpi=(K * 25.4, K * 25.4)); print(out.name)
