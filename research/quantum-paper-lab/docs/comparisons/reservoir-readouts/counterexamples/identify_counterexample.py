"""从 arXiv 源文件的矢量图里反查图 7 反例点的 (N, τΔ)。

数据：Nakajima et al., PRA 11, 034021 (2019) 的 arXiv 源（src.tar.gz 解出 Fig7.pdf、FigA2.pdf）。
思路：
1. Fig7 右下散点图的坐标轴刻度换算出 24 个 NARMA2 空心方块的精确比值。
2. FigA2 第一行（NARMA2）按 8 个 τΔ 面板、3 种形状（3/4/5 自旋）、黑/红（V=1/V=5）
   提取 NMSE，算出每个 (τΔ, N) 的两个比值：
   x = NMSE(order5, V=1) / NMSE(order1, V=1)   （空间复用）
   y = NMSE(order1, V=5) / NMSE(order1, V=1)   （时间复用）
3. N=3,4 的 16 组与 Fig7 逐点吻合；剩下 8 个 Fig7 点与 8 组 N=5 按 y 一一对应
   （偏差 ≤0.001），由此确定对角线下两个点的参数：都是 5 自旋，τΔ=16 和 32。
   注意：N=5 的 Fig7 横轴与图 A2/图 5 的 V=1 空间复用比都对不上（N=3,4 完全一致），
   原文未解释；定位只依赖两图完全一致的纵轴。

Fig7.pdf 与 FigA2.pdf 从 arXiv 源包取得：
    curl -L https://arxiv.org/e-print/1803.04574v1 -o src.tar.gz && tar xzf src.tar.gz Fig7.pdf FigA2.pdf
运行：python identify_counterexample.py（需要 pymupdf）
"""
import fitz

def load_markers(pdf, shapes_only=True):
    return fitz.open(pdf)[0].get_drawings()

# ---------- Fig7 右下：24 个 NARMA2 空心方块 ----------
page7 = fitz.open("Fig7.pdf")[0]
# 主刻度线标定：x 0→171.26, 1→376.85；y 0→525.14, 1→319.55（pt）
def fig7_xy(cx, cy):
    return (cx - 171.26) / 205.59, (525.14 - cy) / 205.59

fig7_pts = []
for d in page7.get_drawings():
    if d["type"] == "s" and len(d["items"]) == 1 and d["items"][0][0] == "re":
        r = d["items"][0][1]
        cx, cy = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
        if r.width < 10 and d["color"][0] < 0.1 and 165 < cx < 397 and 300 < cy < 525:
            fig7_pts.append(fig7_xy(cx, cy))
fig7_pts.sort()
assert len(fig7_pts) == 24, len(fig7_pts)

# ---------- FigA2 第一行：NARMA2 的 NMSE ----------
pageA = fitz.open("FigA2.pdf")[0]
DEC = 76.97                      # 每十倍频程 76.97 pt（主刻度 y=14.0/91.0/167.95）
PITCH = (747.5 - 61.7) / 8       # 8 个 τΔ 面板等宽
TAUS = [0.5, 1, 2, 3, 4, 8, 16, 32]
NS = {"sq": 3, "ci": 4, "tr": 5}

marks = {t: {n: {"k": [], "r": []} for n in NS.values()} for t in TAUS}
for d in pageA.get_drawings():
    if d["type"] != "f":
        continue
    kinds = [i[0] for i in d["items"]]
    shape = "sq" if kinds == ["re"] else "ci" if kinds == ["c"] * 4 else "tr" if kinds == ["l"] * 3 else None
    if not shape:
        continue
    r = d["rect"]
    cx, cy = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
    if r.width > 8 or not (14 < cy < 168):
        continue
    ti = int((cx - 51.7) // PITCH)
    if 0 <= ti < 8:
        col = "k" if d["fill"][0] < 0.1 else "r" if d["fill"][0] > 0.5 else None
        if col:
            marks[TAUS[ti]][NS[shape]][col].append((cx, cy))

def ratio(p_hi, p_lo):           # 纵轴向下为正：NMSE 比值 = 10^(-Δpt/每十倍程)
    return 10 ** (-(p_hi - p_lo) / DEC)

figA2 = {}                       # (τΔ, N) -> (x 空间比, y 时间比)
for tau in TAUS:
    for n in NS.values():
        blk = sorted(marks[tau][n]["k"])          # V=1，阶数 1..5
        red = sorted(marks[tau][n]["r"])          # V=5，阶数 1..5
        assert len(blk) == 5 and len(red) == 5, (tau, n, len(blk), len(red))
        figA2[(tau, n)] = (ratio(blk[-1][1], blk[0][1]), ratio(red[0][1], blk[0][1]))

# ---------- 匹配 ----------
def dist(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5

matched, left_fig7 = {}, list(fig7_pts)
for key, v in figA2.items():
    if key[1] == 5:
        continue
    best = min(left_fig7, key=lambda p: dist(p, v))
    assert dist(best, v) < 0.015, (key, v, best)
    matched[key] = best
    left_fig7.remove(best)

# 剩下 8 个 Fig7 点 ↔ 8 组 N=5：按 y（时间复用比）单调配对
n5_figA2 = sorted(((k, v) for k, v in figA2.items() if k[1] == 5), key=lambda kv: -kv[1][1])
left_fig7.sort(key=lambda p: -p[1])
print("Fig7 剩余点与 FigA2 N=5 按 y 单调配对（Δy≈0.000）：")
for (key, v), p in zip(n5_figA2, left_fig7):
    print(f"  N=5 τΔ={key[0]:<4} FigA2=({v[0]:.3f},{v[1]:.3f})  Fig7=({p[0]:.3f},{p[1]:.3f})  Δy={v[1]-p[1]:+.3f}")
    matched[key] = p

print("\n对角线下方最远的两个点（时间复用反而更好）：")
for key, p in sorted(matched.items(), key=lambda kv: kv[1][1] - kv[1][0])[:2]:
    print(f"  N=5 τΔ={key[0]}: Fig7 坐标 ≈ ({p[0]:.2f}, {p[1]:.2f})")
