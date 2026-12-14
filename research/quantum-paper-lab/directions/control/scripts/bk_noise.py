"""Braunstein--Kimble (1998) 噪声强度与效率的误差界反演与交叉验证。

独立重算奇猫态 (α = 1.5i, φ = π) 经高斯传态通道卷积后的输出 Wigner 函数
与纠缠保真度 F_e，再对正文两项 F_e 与图 2(b) 中心读数的不确定度做误差界
反演：判断是否存在共用效率 η² 的量子与经典分支能同时解释
图 2(b) 中心、量子 F_e 与经典 F_e 三项。

只依赖 Python 标准库。输出确定性的 metrics.json 与 comparison.csv，
写入 --output 所在目录（自动建父目录）。本文件不读取论文目标值来调整分布
或参数；论文值与原图读数只在最后一步进入对照。
"""
import argparse
import cmath
import csv
import json
import math
from pathlib import Path

A2 = 2.25          # |α|²，α = 1.5i
A = 1.5            # α 的虚部
PI = math.pi
ALPHA = 1j * A     # α = i·a
R_Q = 1.15         # 论文量子方案压缩参数
R_C = 0.0          # 论文经典测量制备基线
ETA2_PAPER = 0.99  # 探测量子效率 η²

F_Q_PAPER = 0.6285
F_C_PAPER = 0.2487
CENTER_PAPER_READ = -0.270
F_BOUND = 5e-5                 # 正文 4 位小数的最后一位舍入
CENTER_COMPARISON_BOUND = 0.01  # 原图读数的预定比较容差


def width(r, eta2=ETA2_PAPER):
    """式 (5)–(8)：复位移噪声强度 s̄ = exp(−2r) + (1 − η²)/η²。

    每个实正交分量的附加方差为其一半 s̄/2。η 是振幅效率，η² 才是量子效率。
    """
    return math.exp(-2.0 * r) + (1.0 - eta2) / eta2


def fe_closed(s):
    """式 (12) 闭式：奇猫态在带噪声传态通道下的纠缠保真度 F_e(s)。"""
    t = A2
    term = 1.0 + math.exp(-4.0 * t) - math.exp(-4.0 * t * s / (1.0 + s)) \
        - math.exp(-4.0 * t / (1.0 + s))
    return (1.0 - term / (2.0 * (1.0 - math.exp(-2.0 * t)) ** 2)) / (1.0 + s)


def center(s):
    """式 (8) 高斯卷积后，输出 Wigner 函数在原点的值 W(0, 0; s)。"""
    b = 1.0 + 2.0 * s
    return 2.0 * (math.exp(-2.0 * A2 / b) - math.exp(-4.0 * A2 * s / b)) \
        / (PI * b * (1.0 - math.exp(-2.0 * A2)))


def wigner_input(x, p):
    """奇猫态 |α⟩ − |−α⟩ 的输入 Wigner 函数（真空单轴方差 1/4，g=2 约定）。"""
    peaks = math.exp(-2.0 * (x * x + (p - A) ** 2)) \
        + math.exp(-2.0 * (x * x + (p + A) ** 2))
    fringes = 2.0 * math.exp(-2.0 * (x * x + p * p)) * math.cos(4.0 * A * x)
    return (peaks - fringes) / (PI * (1.0 - math.exp(-2.0 * A2)))


def w_out_analytic(x, p, s):
    """高斯卷积闭式：式 (8) 对奇猫态的直接积分结果。"""
    b = 1.0 + 2.0 * s
    peaks = math.exp(-2.0 * (x * x + (p - A) ** 2) / b) \
        + math.exp(-2.0 * (x * x + (p + A) ** 2) / b)
    fringes = 2.0 * math.exp((-2.0 * (x * x + p * p) - 4.0 * A2 * s) / b) \
        * math.cos(4.0 * A * x / b)
    return (peaks - fringes) / (PI * b * (1.0 - math.exp(-2.0 * A2)))


def gaussian_convolution(extent, step, s):
    """用可分离的一维高斯核逐轴卷积，直接离散化式 (1)/(8) 的线性卷积。

    核 G(x, p) = exp(−(x²+p²)/s)/(πs) 可分离成两个一维核
    g(u) = exp(−u²/s)/√(πs)。对每个轴做一维求和，等效于二维卷积，
    返回网格与卷积后的数组（不解更多闭式、不重新归一化）。
    """
    steps = int(round(extent / step))
    grid = [-extent + i * step for i in range(2 * steps + 1)]
    n = len(grid)
    kmax = int(math.ceil(6.0 * math.sqrt(s / 2.0) / step))
    kern = [math.exp(-(k * step) ** 2 / s) / math.sqrt(PI * s)
            for k in range(kmax + 1)]
    w = [[wigner_input(x, pp) for pp in grid] for x in grid]
    tmp = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            acc = 0.0
            for k in range(-kmax, kmax + 1):
                ii = i - k
                if 0 <= ii < n:
                    acc += w[ii][j] * kern[abs(k)]
            tmp[i][j] = acc * step
    out = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            acc = 0.0
            for k in range(-kmax, kmax + 1):
                jj = j - k
                if 0 <= jj < n:
                    acc += tmp[i][jj] * kern[abs(k)]
            out[i][j] = acc * step
    return grid, out


def hermgauss(order):
    """Gauss–Hermite 求积节点与权重（权重函数 exp(−x²)），Golub–Welsch。

    用 Jacobi 旋转求对称三对角矩阵的特征系统：零对角、次对角 √(k/2)。
    节点为特征值，权重为 √π 乘首个特征分量平方。纯 Python 实现。
    """
    n = order
    a = [[0.0] * n for _ in range(n)]
    v = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for k in range(n - 1):
        t = math.sqrt((k + 1) / 2.0)
        a[k][k + 1] = t
        a[k + 1][k] = t
    for _ in range(200):
        off = 0.0
        for i in range(n):
            for j in range(i + 1, n):
                off += a[i][j] * a[i][j]
        if math.sqrt(off) < 1e-20:
            break
        for p in range(n):
            for q in range(p + 1, n):
                apq = a[p][q]
                if abs(apq) < 1e-300:
                    continue
                theta = 0.5 * math.atan2(2.0 * apq, a[q][q] - a[p][p])
                c = math.cos(theta)
                s = math.sin(theta)
                for k in range(n):
                    akp = a[k][p]
                    akq = a[k][q]
                    a[k][p] = c * akp - s * akq
                    a[k][q] = s * akp + c * akq
                for k in range(n):
                    apk = a[p][k]
                    aqk = a[q][k]
                    a[p][k] = c * apk - s * aqk
                    a[q][k] = s * apk + c * aqk
                for k in range(n):
                    vkp = v[k][p]
                    vkq = v[k][q]
                    v[k][p] = c * vkp - s * vkq
                    v[k][q] = s * vkp + c * vkq
    z = [a[i][i] for i in range(n)]
    w = [math.sqrt(PI) * v[0][i] ** 2 for i in range(n)]
    order_idx = sorted(range(n), key=lambda i: z[i])
    return [z[i] for i in order_idx], [w[i] for i in order_idx]


def fe_displacement(s, order=48):
    """式 (11)：F_e = ∫d²ξ G_{s̄}(ξ) |χ_Win(ξ)|²，用 Gauss–Hermite 求积。"""
    z, w = hermgauss(order)
    total = 0.0
    for i, zi in enumerate(z):
        for j, zj in enumerate(z):
            d = 1j * math.sqrt(s) * (zi + 1j * zj)
            chi = 0.0
            for ii in (-1.0, 1.0):
                for jj in (-1.0, 1.0):
                    expo = -abs(d) ** 2 / 2.0 + d * (jj * ALPHA).conjugate() \
                        - d.conjugate() * (ii * ALPHA) + (ii * jj - 1.0) * A2
                    chi += ii * jj * cmath.exp(expo)
            chi /= 2.0 * (1.0 - math.exp(-2.0 * A2))
            total += w[i] * w[j] * abs(chi) ** 2
    return total / PI


def invert_decreasing(f, target, lo, hi):
    """对递减函数 f 反演 target，返回 s 使 f(s) == target（f(lo)>target>f(hi)）。"""
    if not min(f(lo), f(hi)) <= target <= max(f(lo), f(hi)):
        raise ValueError("target outside inversion interval")
    for _ in range(64):
        mid = 0.5 * (lo + hi)
        if f(mid) > target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def invert_increasing(f, target, lo, hi):
    """对递增函数 f 反演 target，返回 s 使 f(s) == target（f(lo)<target<f(hi)）。"""
    if not min(f(lo), f(hi)) <= target <= max(f(lo), f(hi)):
        raise ValueError("target outside inversion interval")
    for _ in range(64):
        mid = 0.5 * (lo + hi)
        if f(mid) < target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _convolution_check(s_values):
    """可分离高斯卷积对照闭式：返回最大绝对误差、重叠积分与输出积分。"""
    extent, step = 5.0, 0.1
    out = {"extent": extent, "step": step, "grid_points": 0}
    for key, s in s_values.items():
        grid, w = gaussian_convolution(extent, step, s)
        n = len(grid)
        out["grid_points"] = n
        maxerr = 0.0
        overlap = 0.0
        integral = 0.0
        for i, x in enumerate(grid):
            for j, pp in enumerate(grid):
                err = abs(w[i][j] - w_out_analytic(x, pp, s))
                if err > maxerr:
                    maxerr = err
                overlap += wigner_input(x, pp) * w[i][j]
                integral += w[i][j]
        out[key + "_max_abs_error"] = maxerr
        out[key + "_overlap_fe"] = overlap * PI * step * step
        out[key + "_output_integral"] = integral * step * step
    return out


def _identify():
    """误差界反演：给各可观测量赋不确定度并反演 s/(η, r)，再做交叉验证。"""
    sq_paper = width(R_Q)
    sc_paper = width(R_C)

    # F_q → s_q 区间（F_e 递减）
    sq = invert_decreasing(fe_closed, F_Q_PAPER, 0.05, 0.2)
    sq_lo = invert_decreasing(fe_closed, F_Q_PAPER + F_BOUND, 0.05, 0.2)
    sq_hi = invert_decreasing(fe_closed, F_Q_PAPER - F_BOUND, 0.05, 0.2)
    # F_c → s_c 区间
    sc = invert_decreasing(fe_closed, F_C_PAPER, 0.8, 1.3)
    sc_lo = invert_decreasing(fe_closed, F_C_PAPER + F_BOUND, 0.8, 1.3)
    sc_hi = invert_decreasing(fe_closed, F_C_PAPER - F_BOUND, 0.8, 1.3)
    # η² = 1 / s_c
    eta2_lo = 1.0 / sc_hi
    eta2_hi = 1.0 / sc_lo
    # r = −0.5 ln(s_q − s_c + 1)
    r_mid = -0.5 * math.log(sq - sc + 1.0)
    arg_lo = sq_lo - sc_hi + 1.0
    arg_hi = sq_hi - sc_lo + 1.0
    r_lo = -0.5 * math.log(arg_hi)
    r_hi = -0.5 * math.log(arg_lo)

    # 中心预言：由 F_q 区间 → s_q 区间 → c(s) 区间
    c_lo = center(sq_lo)   # s 小 → 谷更深 → 更负
    c_hi = center(sq_hi)
    delta_star = max(c_lo - CENTER_PAPER_READ, CENTER_PAPER_READ - c_hi, 0.0)

    # 中心反演：精确值 + 各 Δ 下的 s 区间（c(s) 递增）
    s_cen = invert_increasing(center, CENTER_PAPER_READ, 0.0, 0.2)
    s_phys = math.exp(-2.0 * R_Q)
    center_phys = center(s_phys)
    ranges = {}
    for delta in (0.005, 0.01, 0.02, 0.03, delta_star):
        lo = invert_increasing(center, CENTER_PAPER_READ - delta, 0.0, 0.2)
        hi = invert_increasing(center, CENTER_PAPER_READ + delta, 0.0, 0.2)
        ranges[format(delta, ".5f")] = [lo, hi]

    # 敏感性
    h = 1e-7
    dFds = (fe_closed(sq + h) - fe_closed(sq - h)) / (2.0 * h)
    dcds = (center(sq + h) - center(sq - h)) / (2.0 * h)

    inv = {
        "s_from_F_quantum": {"target": F_Q_PAPER, "value": sq,
                             "lo": sq_lo, "hi": sq_hi, "width": sq_hi - sq_lo,
                             "paper_param": sq_paper,
                             "delta_vs_paper_param": sq - sq_paper},
        "s_from_F_classical": {"target": F_C_PAPER, "value": sc,
                               "lo": sc_lo, "hi": sc_hi, "width": sc_hi - sc_lo,
                               "paper_param": sc_paper,
                               "delta_vs_paper_param": sc - sc_paper},
        "eta_squared_recovered": {"value": 1.0/sc, "lo": eta2_lo, "hi": eta2_hi,
                                  "contains_paper_0.99": eta2_lo <= ETA2_PAPER <= eta2_hi},
        "r_recovered": {"value": r_mid, "lo": r_lo, "hi": r_hi,
                        "contains_paper_1.15": r_lo <= R_Q <= r_hi},
        "center_predicted_from_F_q_interval": {"lo": c_lo, "hi": c_hi,
                                               "observed": CENTER_PAPER_READ,
                                               "observed_to_interval": delta_star},
        "s_from_center_target_minus_0.270": {"value": s_cen,
                                             "fe_at": fe_closed(s_cen),
                                             "physical_lower_bound_s": s_phys,
                                             "center_at_physical_lower_bound": center_phys,
                                             "observed_to_physical_center": center_phys - CENTER_PAPER_READ,
                                             "below_physical_lower_bound": s_cen < s_phys},
        "required_reading_error_delta_star": delta_star,
        "s_center_ranges_by_delta": ranges,
    }
    ident = {
        "dF_ds_at_s_quantum": dFds,
        "dc_ds_at_s_quantum": dcds,
        "s_quantum_width_from_F_bound": sq_hi - sq_lo,
        "center_width_from_F_bound": c_hi - c_lo,
        "s_width_from_center_delta_0.01": ranges["0.01000"][1] - ranges["0.01000"][0],
    }
    return inv, ident


def build_metrics():
    """重算论文条件下的量，执行反演与交叉验证，返回 metrics 字典。"""
    sq_paper = width(R_Q)
    sc_paper = width(R_C)
    fq = fe_closed(sq_paper)
    fc = fe_closed(sc_paper)
    ctr = center(sq_paper)
    fq11 = fe_displacement(sq_paper)
    fc11 = fe_displacement(sc_paper)

    conv = _convolution_check({"quantum": sq_paper, "classical": sc_paper})

    inv, ident = _identify()

    fq_within = abs(fq - F_Q_PAPER) <= F_BOUND
    fc_within = abs(fc - F_C_PAPER) <= F_BOUND
    ctr_within = abs(ctr - CENTER_PAPER_READ) <= CENTER_COMPARISON_BOUND

    metrics = {
        "task": "图 2(b) 中心与正文两项 F_e 的共同探测效率反演与交叉验证",
        "source": {
            "paper": "S. L. Braunstein and H. J. Kimble, Teleportation of "
                     "Continuous Quantum Variables, Phys. Rev. Lett. 80, "
                     "869-872 (1998).",
            "equations": "式 (5)-(8) s̄=exp(-2r)+(1-η²)/η²; 式 (11) 位移积分; "
                         "式 (12) F_e 闭式; 图 2(b) 中心读数 W(0,0)。",
            "paper_values_from": "保真度 0.6285/0.2487 出自 p.872 式 (12) 下方; "
                                 "中心约 −0.270 由 p.871 图 2 刻度估读。",
            "conventions": "α=x+ip，真空每个实分量方差 1/4；η 为振幅效率，"
                           "η² 为探测量子效率；原图估计不当作精确值。",
        },
        "paper": {
            "alpha_im": A, "phase": "pi", "a_squared": A2,
            "r_quantum": R_Q, "r_classical": R_C, "eta_squared": ETA2_PAPER,
            "F_quantum": F_Q_PAPER, "F_classical": F_C_PAPER,
            "f_bound_half_last_digit": F_BOUND,
            "fig2b_center_approx": CENTER_PAPER_READ,
            "center_comparison_bound": CENTER_COMPARISON_BOUND,
        },
        "parameters": {
            "s_quantum_paper": sq_paper,
            "s_classical_paper": sc_paper,
            "s_source": "由式 (5)-(8) 代入 r=1.15 / r=0 与 η²=0.99 计算。",
        },
        "recomputed": {
            "F_quantum": {"paper": F_Q_PAPER, "this": fq, "delta": fq - F_Q_PAPER,
                          "eq12": fq, "eq11_gh48": fq11,
                          "convolution_overlap": conv["quantum_overlap_fe"],
                          "within_f_bound": fq_within},
            "F_classical": {"paper": F_C_PAPER, "this": fc, "delta": fc - F_C_PAPER,
                            "eq12": fc, "eq11_gh48": fc11,
                            "convolution_overlap": conv["classical_overlap_fe"],
                            "within_f_bound": fc_within},
            "fig2b_center": {"paper_read": CENTER_PAPER_READ, "this": ctr,
                             "delta": ctr - CENTER_PAPER_READ,
                             "bound": CENTER_COMPARISON_BOUND,
                             "within": ctr_within},
            "convolution_check": conv,
        },
        "inversion": inv,
        "identifiability": ident,
        "cross_validation_summary": {
            "two_fidelities_same_eta": fq_within and fc_within,
            "fig2b_center_same_noise": (
                inv["required_reading_error_delta_star"] <= CENTER_COMPARISON_BOUND),
            "paper_reproduced": False,
        },
        "deterministic": True,
    }
    return metrics


def run(output):
    m = build_metrics()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(m, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    rec, inv = m["recomputed"], m["inversion"]
    with output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["quantity", "reference", "estimate", "delta", "lo", "hi", "within"])
        for label in ("F_quantum", "F_classical", "fig2b_center"):
            row = rec[label]
            ref = row.get("paper", row.get("paper_read"))
            tol = row.get("bound", F_BOUND)
            writer.writerow([label, ref, row["this"], row["delta"], ref-tol, ref+tol,
                             row.get("within_f_bound", row.get("within"))])
        for label, ref in (("s_from_F_quantum", width(R_Q)),
                           ("s_from_F_classical", width(R_C)),
                           ("eta_squared_recovered", ETA2_PAPER), ("r_recovered", R_Q)):
            row = inv[label]
            writer.writerow([label, ref, row["value"], row["value"]-ref, row["lo"], row["hi"],
                             row["lo"] <= ref <= row["hi"]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True,
                        help="metrics.json 路径，comparison.csv 写入同目录，自动建父目录")
    args = parser.parse_args()
    run(args.output)
