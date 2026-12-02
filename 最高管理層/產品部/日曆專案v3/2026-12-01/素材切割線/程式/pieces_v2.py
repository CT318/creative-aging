"""2026-12-01 第二版素材圖案：其餘四件同 pieces_src.py；第 2 件（101）把兩側高樓降低，讓 101 突出（CEO 回饋）。

做法：高樓仍取自同一張 Gemini 第 7 輪零件圖、同一個縮放比例（寬度、外觀不變），
只把每棟樓「從屋頂往下取的長度」變短（等於少幾層樓），樓頂造型保留，再站回同一條地面線。
101 本身、寬度 100、地面條、摺線 50 都不動。
"""
import sys
sys.dont_write_bytecode = True
import pieces_src as base          # noqa: E402

K = base.K
linework = base.linework
P = dict(base.P)

# 每棟高樓的新高度（mm，從地面到樓頂）。原本 38～54 mm；101 總高 80、塔身（不含尖塔）約 60。
# 最高 36 ≈ 塔身的 60%、總高的 45%。
# 靠 101 最近的兩棟最高，往外逐棟降低，形成襯托 101 的階梯狀天際線。
NEW_H = {0: 35.0, 2: 29.0, 1: 36.0, 3: 31.0, 4: 26.0}

s = 80 / (318 - 30)
T = [(797, 52, 892), (935, 55, 1005), (1040, 103, 1113), (1148, 53, 1215), (1250, 108, 1313)]
b, bw, _ = base.el((690, 30, 751, 318), s)


def tower(i):
    x0, y0, x1 = T[i]
    y1 = int(round(y0 + NEW_H[i] / s))
    return base.el((x0, y0, x1, y1), s)


items = []
lx = 50 - bw / 2 + 1
for i in (0, 2):
    i2, tw, _ = tower(i); lx -= tw * 0.8; items.append((i2, lx))
rx = 50 + bw / 2 - 1
for i in (1, 3, 4):
    i2, tw, _ = tower(i); items.append((i2, rx)); rx += tw * 0.62
items.append((b, 50 - bw / 2))
P["2 101"] = base.build(100, items, 50)
