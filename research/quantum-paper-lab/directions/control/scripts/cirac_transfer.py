"""Cirac 等 (1997) 图 2。由暗态设计脉冲，在两腔完整单激发空间前向传播。"""
import argparse
import csv
import hashlib
import json
import math
import platform
import re
import tarfile
from pathlib import Path

import numpy as np
import scipy
from scipy.integrate import solve_ivp

SQ2, SQ3 = math.sqrt(2), math.sqrt(3)
ARCHIVE_SHA = "490ddda62aecb0deda906849733358693a2fe20386ed97a92093fbc3634caace"
NAMES = ("P1", "P2", "Pa", "g1")
DX, DY = .030, .005


def initial_values(g=1.):
    """比较印刷式 (18) 与式 (13)、(14) 的联立解。g 为 g₁(0)/κ。"""
    printed = math.sqrt(2 / (1 + g*g))
    a = 1 / math.sqrt(2 * (1 + g*g))
    b = -SQ2 * g * a
    return dict(printed_alpha=printed, printed_radicand=1-2*printed**2,
                alpha=a, beta_a=b, norm=2*a*a+b*b, dark=SQ2*g*a+b,
                flipped_beta_dark=SQ2*g*a-b)


def pulse(s):
    """式 (16)、(17) 的实解。正时间取常数，负时间保留过零后的符号。"""
    if s >= 0:
        return 1.
    u = -s
    c, v = math.cos(SQ3*u/2), math.sin(SQ3*u/2)/SQ3
    decay = math.exp(-u/2)
    a1, b = decay*(c-v)/2, -decay*(c+v)/SQ2
    a2 = math.sqrt(1 - a1*a1 - b*b)
    return -(SQ2*b + a1)/a2


def evolution(s, state, magnitude=False, detuning=0.):
    """式 (8) 的四个振幅和出射概率。残余频移只用于诊断。"""
    a1, a2, b1, b2, _ = state
    g1, g2 = pulse(s), pulse(-s)
    if magnitude:
        g1, g2 = abs(g1), abs(g2)
    da1, da2 = -g1*b1, -g2*b2
    if detuning:
        da1 -= 1j*detuning*g1**2*a1
        da2 -= 1j*detuning*g2**2*a2
    return da1, da2, g1*a1-b1, g2*a2-b2-2*b1, 2*abs(b1+b2)**2


def propagate(window, magnitude=False, detuning=0.):
    """在脉冲拼接点分段，返回任意有序时点上的未归一化振幅和泄漏。"""
    y = [1.+0j if detuning else 1., 0., 0., 0., 0.]
    parts = []
    for lo, hi in ((-window, 0.), (0., window)):
        sol = solve_ivp(evolution, (lo, hi), y, args=(magnitude, detuning), method="DOP853",
                        rtol=1e-11, atol=1e-13, max_step=.05, dense_output=True)
        if not sol.success:
            raise RuntimeError(sol.message)
        parts.append(sol.sol)
        y = sol.y[:, -1]

    def sample(times):
        t = np.asarray(times)
        if np.any(np.abs(t) > window) or np.any(np.diff(t) < 0):
            raise ValueError("times must be ordered and inside the integration window")
        k = np.searchsorted(t, 0.)
        return np.hstack([f(x) for f, x in zip(parts, (t[:k], t[k:])) if x.size])
    return sample


def observables(y):
    a1, a2, b1, b2, _ = y
    return np.array([a1, a2, (b2-b1)/SQ2])


def read_plot(path):
    """只读指定源包的矢量坐标。各段按相反顺序存储，接缝坐标有微小舍入差。"""
    if hashlib.sha256(path.read_bytes()).hexdigest() != ARCHIVE_SHA:
        raise ValueError("expected arXiv quant-ph/9611017v1 source")
    with tarfile.open(path, "r:gz") as archive:
        ps = archive.extractfile("distfig2.ps").read().decode("latin1")
    paths = []
    for m in re.finditer(r"(?m)^[\d.]+ [\d.]+ moveto\n(?:[\d.]+ [\d.]+ lineto\n){10,}", ps):
        paths.append(np.array([line.split()[:2] for line in m.group().splitlines()], float))
    if len(paths) != 28:
        raise ValueError("unexpected Fig. 2 paths")
    result = {}
    for i, key in enumerate(NAMES):
        parts = paths[i*7:i*7+7][::-1]
        for left, right in zip(parts, parts[1:]):
            np.testing.assert_allclose(left[-1], right[0], atol=.02, rtol=0)
        x, y = np.vstack([parts[0], *(p[1:] for p in parts[1:])]).T
        if np.any(np.diff(x) <= 0):
            raise ValueError("nonmonotone path")
        if key == "g1":
            result[key] = ((x-2028)/113, (2171-y)/1621)
        else:
            result[key] = ((x-3577)/267.9, (4262-y)/3522)
    return result


def vertical_gaps(x, y, target_x, target_y):
    """在每个 x 的 ±DX 内求到目标折线的最小纵差，包含区间端点及内部极值。"""
    lo, hi = x-DX, x+DX
    ends = np.interp([lo, hi], target_x, target_y)
    low, high = ends.min(axis=0), ends.max(axis=0)
    start, stop = np.searchsorted(target_x, lo), np.searchsorted(target_x, hi)
    for j in range(max(stop-start)):
        idx = start+j
        valid = idx < stop
        z = target_y[idx[valid]]
        low[valid] = np.minimum(low[valid], z)
        high[valid] = np.maximum(high[valid], z)
    return np.maximum(0., np.maximum(low-y, y-high))


def compare(reference, times, values, exact):
    """同刻误差与双向线形差分开算，裁剪到原线段覆盖的时间范围。"""
    x, y = reference
    mask = (times > x[0]) & (times < x[-1])
    grid = np.r_[x[0], times[mask], x[-1]]
    model = np.r_[exact[0], values[mask], exact[-1]]
    diff = abs(exact-y)
    forward = vertical_gaps(x, y, grid, model)
    reverse = vertical_gaps(grid, model, x, y)
    j = diff.argmax()
    stats = dict(points=len(x), max_abs=diff[j], mae=diff.mean(),
                 at_max=x[j], paper_at_max=y[j], simulated_at_max=exact[j],
                 delta_at_max=exact[j]-y[j], over_001=int(sum(diff > .01)),
                 paper_to_model=forward.max(), model_to_paper=reverse.max(),
                 model_points=len(grid), shape_passed=bool(max(forward.max(), reverse.max()) <= DY))
    return stats, forward


def half_model(s, detuning):
    """只改式 (17) 的原子频移，再用对称性和归一化补齐。只供事后诊断。"""
    matrix = [[-1j*detuning, 1/SQ2], [-SQ2, -1.]]
    w, v = np.linalg.eig(matrix)
    coeff = np.linalg.solve(v, [.5, -1/SQ2])
    a, b = v @ (np.exp(w[:, None]*abs(s)) * coeff[:, None])
    p, q = abs(a)**2, abs(b)**2
    r = 1 - p - q
    return np.array([np.where(s >= 0, p, r), np.where(s >= 0, r, p), q,
                     np.where(s < 0, abs(a+SQ2*b)/np.sqrt(r), 1.)])


def endpoint(state):
    a, loss = state[1, -1], state[4, -1].real
    return dict(receiver_real=a.real, receiver_imag=a.imag, probability=abs(a)**2,
                leakage=loss, delta_real=a.real-1, amplitude_error=abs(a-1),
                balance_max=abs((abs(state[:4])**2).sum(axis=0)+state[4]-1).max())


def check_transfer(times, model):
    """物理条件在正式窗口检查，另用同一时刻的长窗口结果判断截断误差。"""
    wide = propagate(60.)
    wide_grid = np.arange(-60000, 60001)/1000
    shared = abs(wide_grid) <= 40.
    state = model(wide_grid[shared])
    wide_state = wide(wide_grid)
    short_end, long_end = endpoint(state), endpoint(wide_state)
    a1, a2, b = observables(model(times))
    common = wide_state[:, shared]
    errors = dict(amplitude=short_end["amplitude_error"], leakage=short_end["leakage"],
                  balance=short_end["balance_max"], atom_swap=abs(a1-a2[::-1]).max(),
                  beta_a_symmetry=abs(b-b[::-1]).max(),
                  window=abs(observables(state)**2-observables(common)**2).max())
    return dict(target=1., window40=short_end, window60=long_end, errors=errors,
                tolerance=1e-8, passed=bool(max(errors.values()) <= 1e-8))


def draw(path, t, curves, ref, differences, alt):
    import matplotlib.pyplot as plt
    from matplotlib.font_manager import fontManager
    fonts = {f.name for f in fontManager.ttflist}
    font = next((f for f in ("PingFang HK", "Heiti TC", "Noto Sans CJK SC", "Microsoft YaHei")
                 if f in fonts), None)

    def label(zh, en):
        return zh if font else en

    plt.rcParams.update({"font.family": ["DejaVu Sans", font] if font else ["DejaVu Sans"],
                         "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.titleweight": "bold", "legend.frameon": False})
    fig, ((pop, detail), (gap, drive)) = plt.subplots(2, 2, figsize=(11, 6.6),
                                                       layout="constrained")
    colors = ["#08668a", "#bd4e19", "#007961"]
    paper = label("原图", "Figure")
    calc = label("完整演化", "Full model")
    for i, k in enumerate(NAMES[:3]):
        x, y = ref[k]
        color = colors[i]
        pop.plot(t, curves[i], color=color, lw=1.9, label=k)
        pop.plot(x, y, "o", markevery=10, ms=3.8, mec=color, mfc="white")
        gap.plot(x, differences[k], color=color, label=k)
    pop.set_title(label("A   占据概率     空心点为原图，实线为完整演化",
                        "A   Populations     Figure (circles) vs full model (lines)"), loc="left")
    pop.legend(ncol=3, loc="lower left", bbox_to_anchor=(0., .52), columnspacing=1.)
    gap.axhline(0, lw=.8, color="#737373")
    gap.set_title(label("C   同一时刻的差值     仿真减原图",
                        "C   At the same time     Model minus figure"), loc="left")
    gap.legend(loc="upper right")
    detail.set_title(label("B   放大发送原子的第一个低谷", "B   First minimum of P1"), loc="left")
    detail.plot(t, curves[0], color=colors[0], lw=2, label=calc)
    detail.plot(t, alt[0], "--", color="#814e97", lw=2,
                label=label("保留频移的半段解", "Half model with shift"))
    detail.plot(*ref["P1"], "o", ms=4, mfc="white", mec="#323440", markevery=3, label=paper)
    detail.set(xlim=(.65, 2.75), ylim=(-.002, .06))
    detail.legend(loc="upper right")
    drive.set_title(label("D   控制脉冲     显示幅值会隐藏反号",
                          "D   Control     Magnitude hides sign changes"), loc="left")
    drive.axhline(0, lw=.8, color="#737373")
    drive.plot(t, curves[3], lw=2, color=colors[0], label=r"$g_1/\kappa$")
    drive.plot(t, abs(curves[3]), "--", lw=1.6, color=colors[1], label=r"$|g_1|/\kappa$")
    drive.plot(t, alt[3], ":", lw=2, color="#814e97",
               label=label("半段解反推幅值", "Half-model magnitude"))
    drive.plot(*ref["g1"], "o", markevery=8, ms=3.6, mfc="white", mec="#323440", label=paper)
    drive.legend(loc="center right")
    for ax in (pop, gap, drive, detail):
        ax.grid(axis="y", color="#d7d9dd", lw=.55)
        ax.set_axisbelow(True)
        ax.set_xlabel(r"$\kappa t$")
        if ax != detail:
            ax.set(xlim=(-10, 10), xticks=range(-10, 11, 2))
    fig.savefig(path, dpi=160)
    plt.close(fig)


def run(source, output):
    ref = read_plot(source)
    t = np.linspace(-10., 10., 20001)
    model = propagate(40.)
    checks = check_transfer(t, model)
    curves = np.vstack((observables(model(t))**2, [pulse(s) for s in t]))
    alt = half_model(t, .5)
    main, shifted, differences = {}, {}, {}
    dest = output.parent
    dest.mkdir(parents=True, exist_ok=True)
    with (dest/"comparison.csv").open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["curve", "kappa_t", "figure", "simulation", "delta",
                         "min_gap_within_dx", "diagnostic_half_shift_0.5"])
        for i, (k, (x, y)) in enumerate(ref.items()):
            exact = observables(model(x))[i]**2 if i < 3 else np.array([pulse(s) for s in x])
            candidate = half_model(x, .5)[i]
            shifted[k] = compare((x, y), t, alt[i], candidate)[0]
            main[k], gaps = compare((x, y), t, curves[i], exact)
            differences[k] = exact-y
            writer.writerows((k, *row) for row in zip(x, y, exact, exact-y, gaps, candidate))
            if k == "g1":
                main["abs_g1"] = compare((x, y), t, abs(curves[i]), abs(exact))[0]
    zero = 2*math.pi/(3*SQ3)
    x, y = ref["P1"]
    valley = (abs(x-zero) <= DX)
    local_min = min(y[valley].min(), *np.interp([zero-DX, zero+DX], x, y))
    full = {key: endpoint(propagate(40., **opts)(np.linspace(-40., 40., 8001)))
            for key, opts in [("magnitude", dict(magnitude=True)), ("shift_0.5", dict(detuning=.5)),
                              ("shift_1", dict(detuning=1.))]}
    passed = checks["passed"] and all(main[k]["shape_passed"] for k in NAMES[:3])
    result = dict(source="quant-ph/9611017v1/distfig2.ps", archive_sha256=ARCHIVE_SHA,
                  python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                  initial=initial_values(), transfer=checks, dx=DX, dy=DY, figure2=main,
                  center=dict(figure=[np.interp(0, *ref[k]) for k in NAMES[:3]],
                              simulation=curves[:3, len(t)//2].tolist()),
                  first_zero_P1=dict(time=zero, simulation=model([zero])[0, 0]**2,
                                     figure=np.interp(zero, x, y), figure_min_within_dx=local_min),
                  diagnostics_only=dict(half_shift_05=shifted, full=full),
                  paper_reproduced=passed, passed=passed)
    draw(dest/"comparison.png", t, curves, ref, differences, alt)
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print("transfer", checks["passed"], "Fig. 2", {k:v["shape_passed"] for k,v in main.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(".upstream/quant-ph-9611017v1.tar.gz"))
    parser.add_argument("--output", type=Path, required=True, help="指标 JSON 路径，图表写入同目录")
    args = parser.parse_args()
    run(args.source, args.output)
