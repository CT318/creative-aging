"""簡化線稿 v1：把水彩壓成幾大塊色塊，只畫色塊之間的分界（主要結構），太小的塊併掉（細節刪除）。
外輪廓黑色、內部淺灰。輸出 線稿測試/簡化線稿_v2_總覽.png。"""
import importlib.util
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
from skimage.morphology import remove_small_objects, skeletonize
here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("cp", here / "compose_pieces.py"); cp = importlib.util.module_from_spec(spec); spec.loader.exec_module(cp)
K = cp.K
MIN_AREA_MM2 = 18      # 小於這個面積的色塊併入鄰居（＝刪掉的細節）
N_COLORS = 7
MIN_LINE_MM = 4        # 短於這個長度的線刪掉

MIN_LINE_MM = 7        # 墨線骨架短於這個長度就刪（磚紋、窗格、屋瓦多半很短）

def simplify(cv, mk):
    mk = ndi.binary_opening(mk, iterations=2)
    g = cv2.cvtColor(cv, cv2.COLOR_RGB2GRAY).astype(float)
    g = cv2.GaussianBlur(g, (0, 0), 1.6)
    lines = (g < cv2.GaussianBlur(g, (0, 0), 7) - 18) & ndi.binary_erosion(mk, iterations=5)
    sk = skeletonize(lines)
    sk = remove_small_objects(sk, max_size=int(MIN_LINE_MM * K), connectivity=2)
    edge = mk & ~ndi.binary_erosion(mk, iterations=3)
    out = np.full(cv.shape, 255, np.uint8)
    out[ndi.binary_dilation(sk)] = (165, 165, 165); out[edge] = 0
    return out

f = ImageFont.truetype("msjh.ttc", 36); gap = 120
items = list(cp.P.items()); hmax = max(v[0].shape[0] for _, v in items)
W = sum(v[0].shape[1] for _, v in items) + gap * (len(items) + 1)
sheet = Image.new("RGB", (W, 2 * hmax + 260), (248, 248, 248)); d = ImageDraw.Draw(sheet); x = gap
for name, (cv, mk, Wm, Hm, fx) in items:
    d.text((x, 10), f"{name}  {Wm:.0f}×{Hm:.0f} mm", fill="black", font=f)
    sheet.paste(Image.fromarray(cv), (x, 70 + hmax - cv.shape[0]))
    sheet.paste(Image.fromarray(simplify(cv, mk)), (x, 140 + 2 * hmax - cv.shape[0]))
    x += cv.shape[1] + gap
sheet.save(here.parent / "線稿測試/簡化線稿_v2_總覽.png"); print("ok")
