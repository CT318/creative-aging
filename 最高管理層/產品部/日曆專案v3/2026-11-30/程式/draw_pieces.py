"""素材線稿總覽（新比例）：用 CEO 偏好的「線稿測試」畫法（從水彩直接描），
加外輪廓、摺線、公頭 25×7，排在 A3 橫式 1:1。輸出 PNG 與 PDF（列印選實際大小）。"""
import importlib.util
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("cp", here / "compose_pieces.py"); cp = importlib.util.module_from_spec(spec); spec.loader.exec_module(cp)
K = cp.K; TAB_W, TAB_H = 25, 7
OUT = here.parent / "素材線稿"
LABEL = {"1 群山": "1 背景板｜第1頁｜V 120°", "2 101": "2 101｜第1週｜V 108°", "3 龍山寺": "3 龍山寺｜第2週｜V 108°",
         "4 迪化街": "4 迪化街｜第3週｜V 108°", "5 捷運": "5 捷運｜第4週｜V 108°"}
pos = {"1 群山": (15, 120), "2 101": (156, 120), "3 龍山寺": (271, 120), "4 迪化街": (15, 255), "5 捷運": (110, 255)}
page = Image.new("RGB", (420 * K, 297 * K), "white"); d = ImageDraw.Draw(page)
fb = ImageFont.truetype("msjhbd.ttc", 44); f = ImageFont.truetype("msjh.ttc", 36)
for name, (cv, mk, Wm, Hm, fx) in cp.P.items():
    ln = cp.linework(cv, mk, fx)                       # 內部淺灰、外輪廓黑
    H, W = ln.shape[:2]
    full = np.full((H + TAB_H * K, W, 3), 255, np.uint8); full[:H] = ln
    m = np.zeros((H + TAB_H * K, W), bool)
    for c in (fx / 2, (fx + Wm) / 2):                  # 公頭：每翼中間
        m[H - 3:, int((c - TAB_W / 2) * K):int((c + TAB_W / 2) * K)] = True
    edge = m & ~ndi.binary_erosion(m, iterations=3); edge[:H] = False
    full[edge] = 0
    xc = int(fx * K)                                    # 摺線（紅虛線）
    col = (ln[:, max(0, xc - 3):xc + 4] < 250).any(2).any(1)
    top = int(np.argmax(col)) if col.any() else 0
    for y in range(top, H, 20):
        seg = full[y:min(y + 10, H), xc - 1:xc + 2]; white = (seg == 255).all(2); seg[white] = (220, 60, 60)
    ox, gy = pos[name]
    page.paste(Image.fromarray(full), (int(ox * K), int(gy * K) - H))
    d.text((int(ox * K), int(gy * K) - H - 60), LABEL[name], fill="black", font=fb)
    d.text((int(ox * K), int(gy * K) + TAB_H * K + 12), f"寬 {Wm:.1f} × 高 {Hm:.1f}（不含公頭），摺線距左 {fx:.1f}", fill="#333", font=f)
d.text((15 * K, 8 * K), "日曆專案v3 素材線稿（新比例）1:1 A3 橫式：黑＝裁切、灰＝上色線、紅虛線＝摺線、底下凸出＝公頭 25×7、單位 mm", fill="black", font=f)
page.save(OUT / "素材線稿_總覽.png", dpi=(K * 25.4, K * 25.4))
page.save(OUT / "素材線稿_總覽_A3實寸.pdf", resolution=K * 25.4)
for old in ("素材線稿_總覽.svg",):
    (OUT / old).unlink(missing_ok=True)
print("ok")
