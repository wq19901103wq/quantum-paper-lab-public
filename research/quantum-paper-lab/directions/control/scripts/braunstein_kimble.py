"""Braunstein 与 Kimble (1998) 图 2。用光子数基和高斯传态通道独立求解奇猫态。"""
import argparse
import csv
import hashlib
import json
import platform
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import qutip as qt
import scipy
from PIL import Image
from scipy import ndimage, signal
from scipy.spatial import cKDTree

A = 1.5j
EFF = 0.99
CASES = {"quantum": 1.15, "classical": 0.0}
PDF_SHA = "c66b79c153aa6a9531d32749cade4d145dd928b93a1924e0f107835aa31eb39a"


def noise(r, efficiency=EFF):
    """按式 (1)、(5) 和 Bob 的位移增益传播真空涨落，返回 x,p 协方差。"""
    c, s = np.cosh(r), np.sinh(r)
    v1, v2, loss = np.eye(6).reshape(3, 2, 6)
    sign = np.diag([1., -1.])
    pair1 = c * v1 - s * sign @ v2
    pair2 = c * v2 - s * sign @ v1
    # 输入经分束、探测和补偿后的系数为 1，这里只保留附加噪声。
    current = np.sqrt(efficiency / 2) * pair1 + np.sqrt(1 - efficiency) * loss
    output = pair2 + np.sqrt(2 / efficiency) * sign @ current
    return output @ output.T / 4


def cat(cutoff, sign=-1):
    """式 (10) 取相对相位 π，正号只用于对照偶猫态。"""
    return (qt.coherent(cutoff, A) + sign * qt.coherent(cutoff, -A)).unit()


def channel(grid, wigner, covariance):
    """按实际协方差作零延拓线性卷积，保留截断产生的归一化误差。"""
    points = np.stack(np.meshgrid(grid, grid), axis=-1)
    exponent = np.sum((points @ np.linalg.inv(covariance)) * points, axis=-1)
    kernel = np.exp(-exponent / 2) / (2 * np.pi * np.sqrt(np.linalg.det(covariance)))
    return signal.fftconvolve(wigner, kernel, mode="same") * (grid[1] - grid[0]) ** 2


def simulate(cutoff, extent, step):
    """直接计算输入、两种输出和纯态重叠，不使用原图或保真度公式。"""
    grid = np.linspace(-extent, extent, 2 * round(extent / step) + 1)
    fields = {"input": qt.wigner(cat(cutoff), grid, grid, g=2)}
    scores = {}
    for key, r in CASES.items():
        fields[key] = channel(grid, fields["input"], noise(r))
        scores[key] = float(np.pi * step**2 * np.sum(fields["input"] * fields[key]))
    return grid, fields, scores


def width(r, efficiency=EFF):
    """式 (8) 的复位移噪声强度，每个实分量方差为其一半。"""
    return np.exp(-2 * r) + (1 - efficiency) / efficiency


def displacement_fidelity(s, order=64):
    """式 (11) 在两轴用 Gauss–Hermite 积分，直接累加四个相干态矩阵元。"""
    z, weights = np.polynomial.hermite.hermgauss(order)
    d = 1j * np.sqrt(s) * (z[:, None] + 1j * z[None, :])
    chi = sum(i * j * np.exp(-abs(d)**2 / 2 + d * (j * A).conjugate()
                            - d.conj() * i * A + (i*j - 1) * abs(A)**2)
              for i in (-1, 1) for j in (-1, 1))
    chi /= 2 * (1 - np.exp(-2 * abs(A)**2))
    return float(weights @ abs(chi)**2 @ weights / np.pi)


def closed_fidelity(s):
    """式 (12) 在奇猫态上的取值。"""
    t = abs(A)**2
    term = 1 + np.exp(-4*t) - np.exp(-4*s*t/(1+s)) - np.exp(-4*t/(1+s))
    return (1 - term / (2 * (1 - np.exp(-2*t))**2)) / (1+s)


def analytic(x, p, s, sign=-1):
    """对两个相干峰与干涉项分别做式 (8) 的高斯积分。"""
    b, a = 1 + 2*s, A.imag
    peaks = sum(np.exp(-2 * (x*x + (p-y)**2) / b) for y in (-a, a))
    fringes = 2 * np.exp((-2*(x*x + p*p) - 4*a*a*s)/b) * np.cos(4*a*x/b)
    return (peaks + sign * fringes) / (np.pi * b * (1 + sign * np.exp(-2*a*a)))


# 图 2 两个面板的像素坐标。零平面、边长和方向来自外框及刻度。
CENTERS = {"input": 495, "quantum": 1517}
U = np.arange(-360, 361)
V0, SCALE = 573.5, 1174.


def extract(pdf):
    """从固定版本的图 2 位图中分离连通网面，按列读取上缘和下缘。"""
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != PDF_SHA:
        raise ValueError("图像标定只适用于指定版本的 PDF")
    with tempfile.TemporaryDirectory() as work:
        subprocess.run(["pdfimages", "-f", "3", "-l", "3", "-png", pdf,
                        Path(work)/"fig"], check=True)
        gray = np.array(Image.open(Path(work)/"fig-000.png").convert("L"))
    edges = {}
    for key, center in CENTERS.items():
        labels, _ = ndimage.label(gray[50:1340, center+U] < 230, np.ones((3, 3)))
        mesh = labels == 1 + np.bincount(labels.ravel())[1:].argmax()
        if not mesh.any(axis=0).all():
            raise ValueError("有列缺少网面")
        edges[key] = np.array([50 + mesh.argmax(0), 1339 - mesh[::-1].argmax(0)])
    return edges


def projection(grid, field):
    """把 x、p、W 的三个轴向量投到图上。对每列用 p 参数化，求可见包络。"""
    p = np.linspace(-2.8, 2.8, 1121)[:, None]
    x = (U + 276/5.6*p) / (470/3)
    coords = (np.array([np.broadcast_to(p, x.shape), x]) - grid[0]) / (grid[1]-grid[0])
    w = ndimage.map_coordinates(field, coords, order=3)
    v = V0 - 69/3*x - 117/5.6*p - SCALE*w
    v[abs(x) > 1.5 + 1e-12] = np.nan
    return np.array([np.nanmin(v, axis=0), np.nanmax(v, axis=0)])


def distances(reference, simulation):
    """逐列到另一条轮廓最近点的距离，分别保留两个方向。"""
    xy = [np.column_stack((U, y)) for y in (reference, simulation)]
    return np.array([cKDTree(xy[1-i]).query(xy[i])[0] for i in (0, 1)])


def segment_max(source, target):
    """补查相邻像素列之间的空隙。计算源点到整条折线的最大距离，不改主判据。"""
    delta = np.diff(target)
    dx = U[:, None] - U[:-1]
    dy = source[:, None] - target[:-1]
    t = np.clip((dx + dy * delta) / (1 + delta**2), 0, 1)
    return np.hypot(dx - t, dy - t*delta).min(axis=1).max()


def outline_stats(reference, simulation, label, writer):
    """保留上下轮廓双向距离，按各自的分位数和最大值判断。"""
    stats = {}
    for side, a, b in zip(("top", "bottom"), reference, simulation):
        d = distances(a, b)
        for i, direction in enumerate(("paper_to_sim", "sim_to_paper")):
            p95, worst = np.percentile(d[i], [95, 100])
            stats[f"{side}_{direction}"] = {
                "p95_px": p95, "max_px": worst, "max_at_offset": int(U[d[i].argmax()]),
                "count_over_12": int((d[i] > 12).sum()),
                "segment_max_px_supplement": segment_max(a, b) if not i else segment_max(b, a),
                "passed": bool(p95 <= 6 and worst <= 12)}
        for u, paper, calc, d1, d2 in zip(U, a, b, *d):
            writer.writerow([label, side, u, paper, calc, calc-paper, d1, d2])
    return stats


def diagnostics(grid, fields, scores):
    """单独改变相位、损耗、效率定义、噪声宽度或显示纵幅。均不参与判定。"""
    from scipy.optimize import brentq
    r = CASES["quantum"]
    s = width(r)
    x, p = np.meshgrid(grid, grid)
    inferred = brentq(lambda t: analytic(0, 0, t) + .270, 0., .2)
    alt = {"even_cat": {"input_center": analytic(0, 0, 0, 1),
                        "output_center": analytic(0, 0, s, 1)}}
    curves = {}
    for name, t in (("lossless", width(r, 1)), ("amplitude_099", width(r, EFF**2)),
                    ("from_valley_only", inferred)):
        alt[name] = {"s": t, "center": analytic(0, 0, t), "Fe": closed_fidelity(t)}
        curves[name] = projection(grid, analytic(x, p, t))
    # 高斯积分的公共分母 b 同时影响两峰和干涉项。去掉它会破坏归一化。
    b = 1 + 2*s
    scaled = b * fields["quantum"]
    alt["display_only"] = {"factor": b, "center": scaled[len(grid)//2, len(grid)//2],
                           "integral": scaled.sum() * (grid[1]-grid[0])**2,
                           "unnormalized_overlap": b * scores["quantum"]}
    curves["display_only"] = projection(grid, scaled)
    return alt, curves


def plot(dest, grid, fields, ref, sim, display):
    """绘制归一化分布和透视轮廓，把额外的纵幅试验单列。"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.2), layout="constrained")
    for ax, (key, w), title in zip(axes, fields.items(),
                                    ["Odd cat input", "Quantum output", "Classical output"]):
        m = ax.pcolormesh(grid, grid, w, cmap="RdBu_r", vmin=-.64, vmax=.64,
                          shading="nearest", rasterized=True)
        ax.set(xlim=(-2, 2), ylim=(-3, 3), xlabel="x", ylabel="p", aspect="equal",
               title=f"{title}\nW(0, 0) = {w[len(grid)//2, len(grid)//2]:+.5f}")
    fig.colorbar(m, ax=axes, label="W(x, p)", shrink=.8)
    fig.savefig(dest/"wigner.png", dpi=165)
    plt.close(fig)
    fig, axes = plt.subplots(1, 3, figsize=(12, 5), sharey=True, layout="constrained")
    for ax, key, title, model in zip(axes, ("input", "quantum", "quantum"),
                                     ("(a) Input", "(b) Quantum output", "(b) Display test only"),
                                     (sim["input"], sim["quantum"], display)):
        ax.plot(U, ref[key].T, color="#263950", lw=2.8, alpha=.8)
        ax.plot(U, model.T, color="#b83a18", lw=1.6, ls="--")
        ax.axhline(V0, color=".55", lw=.7, ls=":")
        ax.set(xlim=(-365, 365), ylim=(1350, 50), xlabel="Column from center (px)", title=title)
        ax.legend([ax.lines[0], ax.lines[2]], ["Paper", "Simulation" if ax != axes[2]
                   else "Simulation × (1 + 2s)"], loc="lower right", frameon=False, fontsize=9)
    axes[0].set_ylabel("Row from top of Fig. 2 (px)")
    fig.savefig(dest/"outlines.png", dpi=170)
    plt.close(fig)


def run(pdf, output):
    """对照原文保真度和图 2，诊断方案独立保存。"""
    dest = output.parent
    ref = extract(pdf)
    dest.mkdir(parents=True, exist_ok=True)
    _, coarse, first = simulate(24, 6, .05)
    grid, fields, scores = simulate(40, 7, .025)
    x, p = np.meshgrid(grid, grid)
    result = {"paper_sha256": PDF_SHA, "python": platform.python_version(),
              "numpy": np.__version__, "scipy": scipy.__version__, "qutip": qt.__version__,
              "coarse": {"cutoff": 24, "extent": 6, "step": .05, "Fe": first,
                         "centers": {k: w[120, 120] for k,w in coarse.items()}},
              "fine": {"cutoff": 40, "extent": 7, "step": .025},
              "alpha_im": A.imag, "phase": "pi", "eta_squared": EFF,
              "fidelities": {}, "fields": {}, "fig2": {}}
    for k, paper in (("quantum", .6285), ("classical", .2487)):
        r = CASES[k]
        s = width(r)
        val = scores[k]
        integral, exact = displacement_fidelity(s), closed_fidelity(s)
        result["fidelities"][k] = {
            "r": r, "s": s, "noise_cov": noise(r).tolist(), "paper": paper, "sim": val,
            "delta": val-paper, "eq11": integral, "eq12": exact, "fine_minus_coarse": val-first[k],
            "passed": bool(abs(val-paper) <= 5e-5 and abs(val-first[k]) <= 1e-7
                           and max(abs(val-integral), abs(val-exact), abs(integral-exact)) <= 1e-9)}
    mid = len(grid)//2
    for k, w in fields.items():
        norm = w.sum() * .025**2
        err = abs(w - analytic(x, p, width(CASES[k]) if k in CASES else 0)).max()
        result["fields"][k] = {"center": w[mid, mid], "min": w.min(), "max": w.max(),
                               "integral": norm, "max_abs_error": err,
                               "passed": bool(abs(norm-1) <= 1e-7 and err <= 1e-8)}
    np.savetxt(dest/"slices.csv", np.column_stack([grid] + [row for w in fields.values()
               for row in (w[mid, :], w[:, mid])]), delimiter=",", comments="",
               header="coordinate,input_x,input_p,quantum_x,quantum_p,classical_x,classical_p")
    sim = {k: projection(grid, fields[k]) for k in CENTERS}
    alt, curves = diagnostics(grid, fields, scores)
    with (dest/"outlines.csv").open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["case", "edge", "offset_px", "paper_y", "calc_y", "dy",
                         "paper_to_calc_px", "calc_to_paper_px"])
        for k, estimate in (("input", -.636), ("quantum", -.270)):
            diff = fields[k][mid, mid] - estimate
            contour = outline_stats(ref[k], sim[k], k, writer)
            center_ok = bool(abs(diff) <= .01 and fields[k][mid, mid] < 0)
            result["fig2"][k] = {"paper_center_approx": estimate, "center_delta": diff,
                                 "center_passed": center_ok, "edges": contour,
                                 "passed": center_ok and all(v["passed"] for v in contour.values())}
        for k, curve in curves.items():
            alt[k]["edges"] = outline_stats(ref["quantum"], curve, k, writer)
    result["diagnostics_only"] = alt
    result["paper_reproduced"] = all(v["passed"] for part in ("fidelities", "fields", "fig2")
                                      for v in result[part].values())
    result["passed"] = result["paper_reproduced"]
    plot(dest, grid, fields, ref, sim, curves["display_only"])
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print("F_e", scores, "paper_reproduced", result["paper_reproduced"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, default=Path(".upstream/bk98.pdf"))
    parser.add_argument("--output", type=Path, required=True, help="指标 JSON 路径，图表写入同目录")
    args = parser.parse_args()
    run(args.pdf, args.output)
