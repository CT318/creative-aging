"""底座上視圖間距檢查：讀 11-30 的 draw_base_slots.py（不改它），把每件左右翼端外擴 e 之後重算相鄰距離。
每翼端從 1.5 mm 開始試，若與相鄰素材距離 < MIN_GAP 或超出牆內緣，就逐步縮小外擴（1.5→1.0→0.5→0）。"""
import importlib.util
import sys
sys.dont_write_bytecode = True   # 不在 11-30 的程式資料夾留下 __pycache__
import itertools
from pathlib import Path

SRC = Path(__file__).resolve().parents[3] / "2026-11-30" / "程式" / "draw_base_slots.py"
spec = importlib.util.spec_from_file_location("bs", SRC)
bs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bs)

MIN_GAP = 3.0          # 外擴後相鄰素材上視圖最近距離下限（mm）
WALL_MARGIN = 2.5      # 翼端離底座外緣至少 2.5（牆厚 2＋0.5 餘裕）
STEPS = (1.5, 1.0, 0.5, 0.0)
KEYS = ["1 群山", "2 101", "3 龍山寺", "4 迪化街", "5 捷運"]


def geometry(ext):
    """ext: {i: (eL, eR)} → [(name, apex, [end_left, end_right])]"""
    out = []
    for i, (name, (ax, ay), ang, lw, rw, sense) in enumerate(bs.PIECES):
        eL, eR = ext.get(i, (0, 0))
        ends = []
        for side, L in ((-1, lw + eL), (+1, rw + eR)):
            dx, dy = bs.wing_dir(ang, side, sense)
            e = bs.fold_ext(ang)
            ends.append((ax + dx * (L + e), ay + dy * (L + e)))
        out.append((name, (ax, ay), ends))
    return out


def pair_dists(geo):
    res = {}
    for i, j in itertools.combinations(range(len(geo)), 2):
        _, a1, e1 = geo[i]
        _, a2, e2 = geo[j]
        res[(i, j)] = min(bs.seg_dist(a1, p, a2, q) for p in e1 for q in e2)
    return res


def wall_ok(geo, i):
    return all(bs.inside_hex(p, WALL_MARGIN) for p in geo[i][2])


def solve():
    base = pair_dists(geometry({}))
    ext = {i: [1.5, 1.5] for i in range(5)}
    # 逐步縮小：找出違規的配對，把兩件中「相關翼端」各縮一級，直到全部合格
    for _ in range(40):
        geo = geometry({k: tuple(v) for k, v in ext.items()})
        d = pair_dists(geo)
        bad = [(k, v) for k, v in d.items() if v < MIN_GAP - 1e-6 and v < base[k] - 1e-6]
        badwall = [i for i in range(5) if not wall_ok(geo, i)]
        if not bad and not badwall:
            break
        changed = False
        for (i, j), _ in bad:
            # 只縮「縮了真的有幫助」的那一個翼端（增益最大者），一次一級
            best = None
            for k in (i, j):
                for side in (0, 1):
                    cur = ext[k][side]
                    if cur == 0:
                        continue
                    trial = {a: list(b) for a, b in ext.items()}
                    trial[k][side] = STEPS[STEPS.index(cur) + 1]
                    gain = pair_dists(geometry({a: tuple(b) for a, b in trial.items()}))[(i, j)] - d[(i, j)]
                    if gain > 1e-6 and (best is None or gain > best[0]):
                        best = (gain, k, side)
            if best:
                _, k, side = best
                ext[k][side] = STEPS[STEPS.index(ext[k][side]) + 1]; changed = True
            break   # 每輪只處理一對，重新計算
        for i in badwall:
            for side in (0, 1):
                if ext[i][side] > 0 and not bs.inside_hex(geo[i][2][side], WALL_MARGIN):
                    ext[i][side] = STEPS[STEPS.index(ext[i][side]) + 1]; changed = True
        if not changed:
            break
    geo = geometry({k: tuple(v) for k, v in ext.items()})
    return {KEYS[i]: tuple(v) for i, v in ext.items()}, base, pair_dists(geo), geo


if __name__ == "__main__":
    ext, base, after, geo = solve()
    for k, v in ext.items():
        print(k, "外擴 左/右", v)
    for (i, j), v in sorted(after.items(), key=lambda t: t[1])[:6]:
        print(KEYS[i], "-", KEYS[j], f"原 {base[(i, j)]:.2f} → {v:.2f}")
    for i in range(5):
        print(KEYS[i], "牆內", wall_ok(geo, i))
