"""从 arXiv:2611.18504 两版源包重读图 3a 和图 4，不调用模型。"""

import csv
import hashlib
from pathlib import Path
import re
import sys
import tarfile
import zlib


def figure(archive, name, digest):
    """只处理指定的 Matplotlib 单页图，坐标和路径顺序依赖这些文件。"""
    with tarfile.open(archive) as source:
        pdf = source.extractfile(f"Figures/{name}.pdf").read()
    if hashlib.sha256(pdf).hexdigest() != digest:
        raise ValueError(f"请核对 {name}.pdf 的版本")
    return zlib.decompress(pdf.split(b"stream\n", 1)[1]).decode("latin1").replace("\0", "")


def paths(stream, style):
    """按面板裁剪和线宽选中曲线或矩形，保留路径顶点的原始次序。"""
    for block in stream.split("q "):
        header = block.partition(" m\n")[0]
        if style in header and "re W n" in header:
            yield [(float(x), float(y)) for x, y in re.findall(
                r"(?m)^([\d.]+) ([\d.]+) [ml]$", block.split("\nS\n", 1)[0])]


def trajectories(v2, v1):
    """按图例和面板顺序解读阶梯，数值仅在原图覆盖的范围内有效。"""
    curves = list(paths(v2, "0.9 w"))
    assert len(curves) == 28

    # 从网格线读出纵轴刻度。所有可见非零代价均处于对数区。
    def value(panel, y):
        """按静默数、深度、两项丢弃代价各自的刻度还原读数。"""
        if panel == 0:
            return 0 if y == 95.245127 else round(10 ** ((y - 122.166353) / 12.75216 + 1))
        if panel == 1:
            return round(100 * 2 ** ((y - 128.027442) / 15.303137))
        return 0.0 if y == 22.976835 else round(10 ** ((y - 55.552521) / 20.941513), 2)

    # v1 图 3a 为线性坐标，依次画深度、放弃代价、不可解码代价。
    depth, forfeited, undecodable = paths(v1, "0.8 w")
    assert len(depth) == len(forfeited) == len(undecodable) == 42

    def cost(y):
        """将 v1 右图的线性刻度换成一阶代价。"""
        return round((y - 23.476314) * 12 / (82.793840 - 23.476314), 2)

    yield ("tools", "search", "generation", "silent1", "undecodable", "forfeited", "depth")
    for i in range(7):  # 每面板先橙色 1–4，再蓝色 1–3
        points = [[None] * 4 for _ in range(42)]
        for panel, path in enumerate(curves[i::7]):
            x1 = (35.519318, 153.734318)[panel % 2]
            for x, y in path:
                g = (x - x1) / 1.97771616
                assert 0 <= round(g) < 42 and abs(g - round(g)) < 1e-5
                points[round(g)][panel] = value(panel, y)  # 同横坐标末点是当代值
        previous = None
        for j, (s, d, u, f) in enumerate(points):
            assert all((v is not None) == (s == 0) for v in (d, u, f))
            if s is not None:
                score = (s, u, f, d)
                assert previous is None or score <= previous
                previous = score
            if i == 4:
                d1 = 40 + round((depth[j][1] - 29.625659) * 160 / (78.820417 - 29.625659))
                assert (s, d, u, f) == (0, d1, cost(undecodable[j][1]), cost(forfeited[j][1]))
            yield (int(i >= 4), i % 4 + 1, j + 1, s, u, f, d)


def tiers(stream):
    """从图 4 的分数重算破纪录率，对照柱长。笔记词数的标准差取自误差棒。"""
    labels = re.findall(r"\[ \((\d+/\d+)\) \] TJ", stream)
    means = re.findall(r"\[ \((\d{3})\) \] TJ", stream)[-9:]
    bars = list(paths(stream, "0.65 w"))
    errors = re.findall(r"(?m)^([\d.]+) ([\d.]+) m\n([\d.]+) \2 l\n\nS", stream)[-9:]
    assert len(labels) == len(means) == len(errors) == 9 and len(bars) == 18
    yield ("target", "tier", "records", "programs", "rate_pct", "mean_words", "sd_words_approx")
    for i, label in enumerate(labels):
        n, total = map(int, label.split("/"))
        rate = n * 100 / total
        assert abs(rate - (bars[i][1][0] - 73.2) * 25 / (123.024504 - 73.2)) < 0.01
        scale = 200 / (323.155237 - 272.666406)
        x = bars[i + 9][1][0]
        assert round((x - 272.666406) * scale) == int(means[i])
        left, _, right = map(float, errors[i])
        assert abs((left + right) / 2 - x) < 1e-5
        yield (("H012", "H01", "Steane-RM")[i % 3], ("base", "strong", "elite")[i // 3],
               n, total, f"{rate:.2f}", means[i], round((right - left) * scale / 2))


def note_lengths(archive):
    """按空白分词，重数图 8 三则笔记的正文，保留项目符号。"""
    with tarfile.open(archive) as source:
        tex = source.extractfile("New_arxiv4.tex").read().decode()
    notes = re.findall(r"title=\{\([abc]\) (GPT-.*?), generation (\d+), island 0\}\]\s*"
                       r"### SCRATCHPAD(.*?)\\end\{lstlisting\}", tex, re.S)
    assert len(notes) == 3
    return [(model, int(generation), len(body.split())) for model, generation, body in notes]


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("用法: python3 scripts/lahiri_search_figures.py v1.tar v2.tar 输出目录")
    v1, v2, output = sys.argv[1:]
    old = figure(v1, "storm_trajectory", "bfceeb8e09fd6b7ed685169b12c1c5729c91631a4f074cbfb19bcca6923601f6")
    new = figure(v2, "storm_trajectory_ablation", "69bd593d4adaed0fc3375b16058742521476fdb74c7806bad02cd2211fb48e8a")
    chart = figure(v2, "tiers_small", "0dcb5b3112a55a8495ae4f5cf4699f540d13a4c4bfea0b4ce419a2e362233265")
    tables = {"fig3a": list(trajectories(new, old)), "fig4": list(tiers(chart))}
    for model, generation, words in note_lengths(v2):
        print(f"图 8　{model}　第 {generation} 代　{words} 词")
    directory = Path(output)
    directory.mkdir(parents=True, exist_ok=False)
    for name, rows in tables.items():
        with (directory / f"{name}.csv").open("x", newline="", encoding="utf-8") as dest:
            csv.writer(dest, lineterminator="\n").writerows(rows)
