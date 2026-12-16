"""Continuous-phase lower bound for Fig. 3D of Duan, Wang & Kimble PRA 72, 032333.

Single-active atoms are integrated over a K-node phase grid with RK4.  A
piecewise cubic Hermite interpolant supplies both the integrated loss and an
explicit continuous residual bound; a dissipative energy estimate turns the
grid bound into a bound for every continuous phase.  For N=2 the two
single-active subsets each carry weight 1/4 and the doubly-active loss is
non-negative, so half of the minimum single-active loss is a universal lower
bound.  Only the Python 3 standard library is used.  Run from
directions/control:

    python3 -B scripts/neutral_continuum.py --output replay/neutral-continuum/metrics.json
"""

import argparse
import csv
import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path

import neutral_motion_grid as grid

ROOT = Path(__file__).resolve().parents[1]
QUAD_SOURCE = ROOT / "results/neutral-quadrature-20261216/metrics.json"
QUAD_SHA = "8bca6b34e8cc27e649f0f1fa21eaccc21737272383cfcca33bd216f2fc6dad04"
K = 1024
FINE_DT = 0.1
COARSE_DT = 0.2
MODELS = (("printed", 1.0), ("half", 0.5))
PAD = 1e-9
_WIDTH, _NORM = grid._norm_width()
F2_BOUND = 2.0 / (_WIDTH * _WIDTH) / _NORM


def load_quadrature_source():
    raw = QUAD_SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != QUAD_SHA:
        raise ValueError("quadrature source SHA-256 mismatch")
    data = json.loads(raw)
    if data["selection"] != {"K": 6, "dt": 0.05}:
        raise ValueError("unexpected quadrature selection")
    return data


def hermite_b_integral(b0, A1, A2, A3):
    """Integral over s in [0,1] of (b0 + A1 s + A2 s^2 + A3 s^3)^2."""
    return (
        b0 * b0
        + b0 * A1
        + (A1 * A1 + 2 * b0 * A2) / 3
        + (2 * b0 * A3 + 2 * A1 * A2) / 4
        + (2 * A1 * A3 + A2 * A2) / 5
        + (2 * A2 * A3) / 6
        + (A3 * A3) / 7
    )


def integrate_single(a, dt, phase, dense=False):
    """RK4 plus Hermite residual bound for one active atom at one phase."""
    if not math.isfinite(dt) or dt <= 0 or not math.isfinite(a) or a < 0.5:
        raise ValueError("need finite dt > 0 and a >= 1/2")
    steps = math.ceil(grid.T / dt)
    h = grid.T / steps
    ih = 1.0 / h
    ih2 = ih * ih
    ih3 = ih2 * ih
    half_t = grid.T / 2
    sin, exp = math.sin, math.exp
    c0 = b0 = 0.0
    t = 0.0
    f0 = exp(-(((t - half_t) / _WIDTH) ** 2)) / _NORM
    g0 = 3.0 + sin(t / 6 + phase)
    d0c = -g0 * b0 - f0
    d0b = g0 * c0 - a * b0
    loss = 0.0
    max_res = 0.0
    dense_max = 0.0
    dense_ratio = 0.0
    for _ in range(steps):
        tm = t + h / 2
        te = t + h
        fm = exp(-(((tm - half_t) / _WIDTH) ** 2)) / _NORM
        gm = 3.0 + sin(tm / 6 + phase)
        fe = exp(-(((te - half_t) / _WIDTH) ** 2)) / _NORM
        ge = 3.0 + sin(te / 6 + phase)
        k1c = -c0 / 2 - g0 * b0 - f0
        k1b = g0 * c0 - a * b0
        c2 = c0 + h * k1c / 2
        b2 = b0 + h * k1b / 2
        k2c = -c2 / 2 - gm * b2 - fm
        k2b = gm * c2 - a * b2
        c3 = c0 + h * k2c / 2
        b3 = b0 + h * k2b / 2
        k3c = -c3 / 2 - gm * b3 - fm
        k3b = gm * c3 - a * b3
        c4 = c0 + h * k3c
        b4 = b0 + h * k3b
        k4c = -c4 / 2 - ge * b4 - fe
        k4b = ge * c4 - a * b4
        c1 = c0 + h * (k1c + 2 * k2c + 2 * k3c + k4c) / 6
        b1 = b0 + h * (k1b + 2 * k2b + 2 * k3b + k4b) / 6
        d1c = -c1 / 2 - ge * b1 - fe
        d1b = ge * c1 - a * b1
        A1c = h * d0c
        A1b = h * d0b
        A2c = 3 * (c1 - c0) - h * (2 * d0c + d1c)
        A2b = 3 * (b1 - b0) - h * (2 * d0b + d1b)
        A3c = 2 * (c0 - c1) + h * (d0c + d1c)
        A3b = 2 * (b0 - b1) + h * (d0b + d1b)
        # Exact integral of the square of the Hermite cubic for b.
        ip = hermite_b_integral(b0, A1b, A2b, A3b)
        loss += 2 * a * h * ip
        # Midpoint defect of p' - F(p), with endpoint defects zero by construction.
        pmc = 0.5 * (c0 + c1) + h * (d0c - d1c) / 8
        pmb = 0.5 * (b0 + b1) + h * (d0b - d1b) / 8
        dpc = 1.5 * (c1 - c0) * ih - 0.25 * (d0c + d1c)
        dpb = 1.5 * (b1 - b0) * ih - 0.25 * (d0b + d1b)
        rc = abs(dpc - (-pmc / 2 - gm * pmb - fm))
        rb = abs(dpb - (gm * pmc - a * pmb))
        # Coefficient L1 bounds on p, p', p'', p''' on the step.
        pc = abs(c0) + abs(A1c) + abs(A2c) + abs(A3c)
        pb = abs(b0) + abs(A1b) + abs(A2b) + abs(A3b)
        pc1 = (abs(A1c) + 2 * abs(A2c) + 3 * abs(A3c)) * ih
        pb1 = (abs(A1b) + 2 * abs(A2b) + 3 * abs(A3b)) * ih
        pc2 = (2 * abs(A2c) + 6 * abs(A3c)) * ih2
        pb2 = (2 * abs(A2b) + 6 * abs(A3b)) * ih2
        pc3 = 6 * abs(A3c) * ih3
        pb3 = 6 * abs(A3b) * ih3
        Mc = pc3 + pc2 / 2 + pb / 36 + pb1 / 3 + 4 * pb2 + F2_BOUND
        Mb = pb3 + pc / 36 + pc1 / 3 + 4 * pc2 + a * pb2
        bc = rc + h * h * Mc / 32
        bb = rb + h * h * Mb / 32
        step_bound = math.hypot(bc, bb)
        if step_bound > max_res:
            max_res = step_bound
        if dense:
            for s in (0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875):
                pc_s = c0 + A1c * s + A2c * s * s + A3c * s * s * s
                pb_s = b0 + A1b * s + A2b * s * s + A3b * s * s * s
                dc_s = (A1c + 2 * A2c * s + 3 * A3c * s * s) * ih
                db_s = (A1b + 2 * A2b * s + 3 * A3b * s * s) * ih
                ts = t + s * h
                fs = exp(-(((ts - half_t) / _WIDTH) ** 2)) / _NORM
                gs = 3.0 + sin(ts / 6 + phase)
                rr = math.hypot(
                    dc_s - (-pc_s / 2 - gs * pb_s - fs), db_s - (gs * pc_s - a * pb_s)
                )
                if rr > dense_max:
                    dense_max = rr
                if step_bound > 0 and rr / step_bound > dense_ratio:
                    dense_ratio = rr / step_bound
        c0, b0 = c1, b1
        d0c, d0b = d1c, d1b
        g0, f0 = ge, fe
        t = te
    R = max_res + PAD
    err_l2 = 2.0 * math.sqrt(grid.T) * R
    pb_norm = math.sqrt(max(loss, 0.0) / (2.0 * a))
    loss_err = 2.0 * a * (2.0 * pb_norm + err_l2) * err_l2
    out = {
        "loss": loss,
        "residual_bound": R,
        "loss_error": loss_err,
        "lower": loss - loss_err,
    }
    if dense:
        out.update(dense_max=dense_max, dense_ratio=dense_ratio)
    return out


def _stats(values, a, k):
    losses = [v["loss"] for v in values]
    lowers = [v["lower"] for v in values]
    c = 8.0 * math.sqrt(2.0 * a)
    phase_bound = c * math.pi / k
    grid_min = min(lowers)
    cont_lower = grid_min - phase_bound
    return {
        "integrations": len(values),
        "single_loss_min": min(losses),
        "single_loss_max": max(losses),
        "single_loss_mean": math.fsum(losses) / len(losses),
        "max_residual_bound": max(v["residual_bound"] for v in values),
        "max_loss_error": max(v["loss_error"] for v in values),
        "grid_min_single_lower": grid_min,
        "phase_slope": c,
        "phase_bound": phase_bound,
        "continuous_single_lower": cont_lower,
        "n2_lower": cont_lower / 2.0,
    }


def analytic_bounds(refs, tol):
    """Independent of the ODE grid. See the report for the norm inequalities."""
    if grid.T != 210 or _WIDTH != 42:
        raise ValueError("This certificate requires the original Gaussian.")
    F = Fraction
    z = 84 * sum(F((-2) ** k, math.factorial(k) * (2 * k + 1)) for k in range(8))
    exp6 = sum(F(6**k, math.factorial(k)) for k in range(21))
    end = (1 + (F(5, 42) + F(1, 2)) / 2) / (400 * 7)
    v = F(1, 2) + F(1, 42)
    hp = (F(4, 42**2) + F(1, 84)) / 2 + v / 24
    if not (
        z > 50
        and exp6 > 400
        and end < F(1, 1000)
        and v / 2 < F(262, 1000)
        and hp < F(29, 1000)
        and F(19, 2) + 75 / z < 11 < F(3317, 1000) ** 2
    ):
        raise ArithmeticError("Invalid constants for the loss bound")
    # m active atoms, including all possible phase correlations.
    loss = {
        m: 2 * m * F(999, 3317 * m + 291) ** 2 for m in range(1, max(grid.N_RANGE) + 1)
    }
    comparisons = []
    for n in grid.N_RANGE:
        lower = sum(math.comb(n, m) * loss[m] for m in range(1, n + 1)) / 2**n
        for curve in ("static", "moving"):
            paper = F(str(refs[curve][n]))
            gap = lower - paper - F(str(tol))
            comparisons.append(
                dict(
                    N=n,
                    curve=curve,
                    lower_fraction=str(lower),
                    lower=float(lower),
                    paper=float(paper),
                    gap_to_upper=float(gap),
                    difference_from_paper=float(lower - paper),
                    excluded=gap > 0,
                )
            )
    return dict(
        a=1,
        z_lower=str(z),
        single_only_n2=str(loss[1] / 2),
        active_loss_lower={str(m): str(x) for m, x in loss.items()},
        comparison=comparisons,
    )


def evaluate(k=K, dt=FINE_DT, coarse_dt=COARSE_DT, models=MODELS):
    if k < 1 or not math.isfinite(dt) or dt <= 0:
        raise ValueError("invalid grid or step")
    refs, tol = grid.load_references()
    baseline32 = grid.cited_motion_mean()
    source = load_quadrature_source()
    paper = {str(n): refs["moving"][n] for n in grid.N_RANGE}
    paper_n2 = refs["moving"][2]
    upper = paper_n2 + tol
    k6 = {}
    for name in ("printed", "half"):
        vals = source["models"][name]["value"]
        k6[name] = {str(n): vals[str(n)] for n in grid.N_RANGE}
    result = {
        "scope": "Fig.3D N=2 phase grid and N=2..5 analytic bounds under NEUTRAL model",
        "assumption": "independent activity 1/2 per atom; arbitrary joint phase law",
        "T": grid.T,
        "reference": paper,
        "tolerance": tol,
        "paper_upper_n2": upper,
        "baseline": {
            "k6_discrete": k6,
            "k6_n2_difference_from_paper": {
                name: k6[name]["2"] - paper_n2 for name in k6
            },
            "archived_32_mean": {
                name: {str(n): baseline32[name][n] for n in grid.N_RANGE}
                for name in ("printed", "half")
            },
        },
        "selection": {
            "K": k,
            "dt": dt,
            "model": "printed",
            "criterion": "N=2 continuous lower > paper tolerance upper",
            "tolerance_unchanged": True,
        },
        "method": {
            "phase_inequality": "|L(phi)-L(psi)| <= 8*sqrt(2a)*|phi-psi|",
            "energy_integral_bound": "integral E dt <= 4",
            "hermite_residual": "midpoint defect + h^2 M2/32; L2 error <= 2*sqrt(T)*R",
            "padding": PAD,
        },
        "inputs": {
            "curves.csv": "results/neutral-gates-20261214/curves.csv",
            "motion.csv": "results/neutral-gates-20261214/motion.csv",
            "quadrature_metrics": "results/neutral-quadrature-20261216/metrics.json",
            "quadrature_sha256": QUAD_SHA,
            "curves_sha256": grid.CURVES_SHA,
            "motion_sha256": grid.MOTION_SHA,
        },
        "analytic_printed": analytic_bounds(refs, tol),
        "models": {},
    }
    for name, a in models:
        phases = [2.0 * math.pi * i / k for i in range(k)]
        fine_vals = [integrate_single(a, dt, ph) for ph in phases]
        fine = _stats(fine_vals, a, k)
        fine.update(dt=dt, K=k)
        fine["difference_from_paper"] = fine["n2_lower"] - paper_n2
        fine["gap_to_upper"] = fine["n2_lower"] - upper
        fine["excluded"] = fine["n2_lower"] > upper
        ent = {
            "a": a,
            "role": "main" if name == "printed" else "diagnostic",
            "steps": {"fine": fine},
        }
        if coarse_dt is not None:
            coarse_vals = [integrate_single(a, coarse_dt, ph) for ph in phases]
            coarse = _stats(coarse_vals, a, k)
            coarse.update(dt=coarse_dt, K=k)
            coarse["difference_from_paper"] = coarse["n2_lower"] - paper_n2
            coarse["gap_to_upper"] = coarse["n2_lower"] - upper
            coarse["excluded"] = coarse["n2_lower"] > upper
            ent["steps"]["coarse"] = coarse
            ent["step_halving"] = {
                "coarse_dt": coarse_dt,
                "fine_dt": dt,
                "max_single_loss_change": max(
                    abs(x["loss"] - y["loss"]) for x, y in zip(fine_vals, coarse_vals)
                ),
                "max_n2_lower_change": abs(fine["n2_lower"] - coarse["n2_lower"]),
            }
        grids = {}
        for kk in (k // 4, k // 2, k):
            if kk >= 1 and k % kk == 0:
                step = k // kk
                sub = fine_vals[::step]
                c = 8.0 * math.sqrt(2.0 * a)
                cont = min(v["lower"] for v in sub) - c * math.pi / kk
                grids[str(kk)] = cont / 2.0
        ent["n2_lower_by_grid"] = grids
        result["models"][name] = ent
    if "printed" in result["models"]:
        result["selected_excluded"] = result["models"]["printed"]["steps"]["fine"][
            "excluded"
        ]
    return result


def run(output):
    result = evaluate()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    paper_n2 = result["reference"]["2"]
    with (output.parent / "comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            [
                "model",
                "a",
                "K",
                "dt",
                "N",
                "paper",
                "paper_upper",
                "tolerance",
                "k6_discrete_n2",
                "grid_min_single_lower",
                "phase_bound",
                "continuous_single_lower",
                "n2_lower",
                "difference_from_paper",
                "gap_to_upper",
                "excluded",
                "role",
                "max_loss_error",
                "max_residual_bound",
            ]
        )
        for name in ("printed", "half"):
            if name not in result["models"]:
                continue
            ent = result["models"][name]
            for label in ("coarse", "fine"):
                if label not in ent["steps"]:
                    continue
                s = ent["steps"][label]
                writer.writerow(
                    [
                        name,
                        ent["a"],
                        s["K"],
                        s["dt"],
                        2,
                        paper_n2,
                        result["paper_upper_n2"],
                        result["tolerance"],
                        result["baseline"]["k6_discrete"][name]["2"],
                        s["grid_min_single_lower"],
                        s["phase_bound"],
                        s["continuous_single_lower"],
                        s["n2_lower"],
                        s["difference_from_paper"],
                        s["gap_to_upper"],
                        s["excluded"],
                        ent["role"],
                        s["max_loss_error"],
                        s["max_residual_bound"],
                    ]
                )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
