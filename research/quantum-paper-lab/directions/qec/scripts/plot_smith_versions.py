"""Draw the published-rate comparison and signed errors from the archived CSV."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager


def draw(source, destination):
    groups = defaultdict(list)
    with source.open(newline="") as f:
        for row in csv.DictReader(f):
            groups[row["group"]].append(row)
    fonts = {f.name for f in font_manager.fontManager.ttflist}
    font = next((f for f in ("Hiragino Sans GB", "Noto Sans CJK SC", "PingFang SC",
                             "Microsoft YaHei", "Source Han Sans SC") if f in fonts), None)
    if not font:
        raise RuntimeError("Install Noto Sans CJK SC to render Chinese labels.")
    blue, red, green, ink = "#165898", "#B44524", "#027768", "#132F49"
    plt.rcParams.update({"font.family": font, "axes.unicode_minus": False, "font.size": 10,
                         "text.color": ink, "axes.labelcolor": ink, "axes.edgecolor": "#bbcad4",
                         "xtick.color": ink, "ytick.color": ink})
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 4.6), gridspec_kw={"width_ratios": [1.2, 1]})
    fig.subplots_adjust(left=.08, right=.98, top=.78, bottom=.2, wspace=.40)
    for ax in (a, b):
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_axisbelow(True)
    fig.text(.035, .91, "Smith 与 Smolin   /   期刊版的两处差异", size=16, weight="bold")
    a.set_title("图 1   噪声方向决定散列极限后的速率", loc="left", pad=11)
    a.grid(axis="y", color="#e2eaee")
    for k, color, label in [("qx_over_qz_9", blue, "正文方向  qx = 9qz"),
                            ("qz_over_qx_9", red, "图注方向  qz = 9qx")]:
        points = groups["prl_"+k]
        x = [float(r["x"]) for r in points]
        a.plot(x, [float(r["calculated"]) for r in points], color=color, lw=2, label=label)
    a.scatter(x[::16], [float(r["paper"]) for r in points[::16]], s=20, facecolor="white",
              edgecolor=ink, zorder=5, label="原图虚线取点")
    a.set(xlabel="物理错误概率 p", ylabel="每物理比特速率", xlim=(.249,.303), ylim=(-.002,.054))
    a.legend(loc="upper right", frameon=False)
    b.set_title("图 2   三条参考线的偏差", loc="left", pad=11)
    b.axvspan(-2, 2, color="#e6f4f0")
    b.axvline(0, color="#839baa", lw=1)
    for k, dy, color, label in [("exact", .125, red, "未舍入"), ("5dp", -.125, green, "正文精度")]:
        for j, row in enumerate(groups["prl_line_"+k]):
            dx = float(row["delta"]) * 1e6
            b.scatter(dx, 2-j+dy, s=46, color=color, label=label if j == 0 else None)
            b.text(dx+.17, 2-j+dy, f"{dx:+.3f}", va="center", color=color, size=9)
    b.set(yticks=[0,1,2], yticklabels=["5 in 5", "单层 5", "散列"], xlim=(-4.6,3.3),
          ylim=(-.85,2.5), xlabel="仿真减原图（百万分之一）")
    b.legend(loc="lower center", ncol=2, frameon=False)
    fig.text(.08, .038, "左图的圆点每隔 16 个顶点显示一次，统计保留全部 670 个。右图浅绿色为预设容差 ±0.000002。", size=9)
    fig.savefig(destination, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    draw(args.csv, args.image)
