"""Display the two-sided distance rule and the eight fixed inputs from Fig. 4."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt, font_manager
from matplotlib.colors import ListedColormap
import numpy as np

from tacchino_perceptron import OUT


def plot(directory):
    def rows(name):
        with (directory/name).open() as f:
            return list(csv.DictReader(f))
    cases, sweep = rows("fig4.csv"), rows("distance.csv")
    fonts = {f.name for f in font_manager.fontManager.ttflist}
    for font in ("Hiragino Sans GB", "Noto Sans CJK SC", "Microsoft YaHei", "PingFang SC"):
        if font in fonts:
            plt.rcParams["font.family"] = font
            break
    else:
        raise RuntimeError("Install Noto Sans CJK SC to render the Chinese labels")
    ink, teal, gray, amber = "#172e42", "#007C70", "#47607A", "#BD5515"
    fig = plt.figure(figsize=(11.4, 6.35), facecolor="white")
    fig.text(.043,.923,"量子感知机如何识别十字图案与反色", fontsize=20, color=ink, weight="bold")
    fig.text(.045,.863,"固定同一权重，比较全部 65,536 种输入。激活概率超过 0.5 时判为正例。", fontsize=11, color=gray)
    fig.text(.046,.767,"距原图或反色最多两格", fontsize=14, color=ink, weight="bold")
    fig.text(.563,.767,"原图八个样本逐项对照", fontsize=14, color=ink, weight="bold")
    ax = fig.add_axes([.089,.232,.406,.45])
    x = [int(r["distance"]) for r in sweep]
    y = np.array([float(r["pmin"]) for r in sweep])
    ax.axhline(.5, color=amber, linestyle="--", lw=1.3)
    ax.plot(x, y, color=gray, lw=1.6, zorder=2)
    ax.scatter(x,y, c=np.where(y>.5,teal,gray), s=55, edgecolors="white", zorder=3)
    ax.set(ylim=(-.06,1.08), xlim=(-.6,16.6), xticks=range(0,17,2),
           yticks=[0,.25,.5,.75,1], xlabel="与十字权重不同的像素数", ylabel="激活概率")
    ax.text(8,.54,"分类阈值  0.5", ha="center", color=amber, fontsize=10)
    for a,b in [(-.5,2.5),(13.5,16.5)]:
        ax.axvspan(a,b,color="#e1f4f0", zorder=0)
    ax.spines[["right","top","left"]].set_visible(False)
    ax.spines["bottom"].set_color("#bccbd1")
    ax.tick_params(length=0, pad=5, labelsize=9)
    ax.grid(axis="y",color="#e4ebef",zorder=0)
    fig.text(.089,.068,f'两端共 {sum(int(r["positive"]) for r in sweep)} 个正例，最近的负例相差三格。', color=teal, fontsize=11)
    for left, label in zip([.565,.652,.761,.869],["输入","精确概率","论文采样","本次采样"]):
        fig.text(left,.693,label,fontsize=10,color=gray)
    for j,r in enumerate(cases):
        center = .626 - j*.0725
        cell = fig.add_axes([.563,center-.028,.034,.056])
        cell.imshow(np.array(list(r["bits"]),int).reshape(4,4),cmap=ListedColormap(["#ebeff2",ink]),interpolation="nearest")
        cell.axis("off")
        for left,key in zip([.653,.762,.87],["classical","qalg","sampled"]):
            p=float(r[key])
            fig.text(left,center,f"{p:.4f}",va="center",fontsize=11,color=teal if p>.5 else gray)
    fig.text(.563,.068,"每个样本测量 8,192 次。绿色数字表示正例。",fontsize=10,color=teal)
    fig.savefig(directory/"classifier.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", type=Path, default=OUT)
    plot(parser.parse_args().directory)
