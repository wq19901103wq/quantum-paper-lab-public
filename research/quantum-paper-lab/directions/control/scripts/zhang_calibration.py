#!/usr/bin/env python3
"""Fig.19: common Fig.10 y-calibration factor; exact (q,c) LP + analytic t bound."""
import argparse
import csv
import json
import math
from pathlib import Path

import zhang_intervals as zi
import zhang_joint as base

ERR = zi.ERR
CLO, CHI = 10 ** (-ERR / 10), 10 ** (ERR / 10)
TOL, C, A0, D0, QMAX = zi.TOL, zi.C, zi.A0, zi.D0, zi.QMAX
BOB_B, BETA = zi.BOB_B, zi.BETA
CSVFIELDS = ["series", "model", "power_mw", "paper", "calculated", "delta",
             "tolerance", "passed"]


def points():
    data, pairs = zi.load_fig10()
    return zi.make_points(data, pairs)


def ncoeff(p, bc):
    """N(t,c)=alpha0+alpha2*t^2+c*(beta0+beta1*t+beta2*t^2)."""
    s0, a0 = p["nominal"]
    aa, hh, mi = C * A0 * A0 / 2, C * bc * bc / 2, C * A0 * bc
    return (-2 * aa, -2 * hh, aa * (s0 + a0), mi * (s0 - a0),
            hh * (s0 + a0))


def eval_n(co, c, t):
    return co[0] + co[1] * t * t + c * (co[2] + co[3] * t + co[4] * t * t)


def one_constraints(ps, bc):
    """a*q+b*c+d >= 0 for c band, 0<=q<=QMAX and all 12 fidelity bands."""
    out = [(0., 1., -CLO), (0., -1., CHI), (1., 0., 0.), (-1., 0., QMAX)]
    for p in ps:
        co = ncoeff(p, bc)
        alpha, beta = co[0] + co[1], co[2] + co[3] + co[4]
        A, B = p["L"] - D0, p["U"] - D0
        out.append((-A, beta, alpha))       # N - A*q >= 0
        out.append((B, -beta, -alpha))      # B*q - N >= 0
    return out


def solve_halfplanes(ineq):
    """Eliminate q then c from linear half-planes; no grid or sampling."""
    lows, highs, clo, chi = [], [], CLO, CHI
    for a, b, d in ineq:
        if a > 1e-15:
            lows.append((-b / a, -d / a))
        elif a < -1e-15:
            highs.append((b / -a, d / -a))
        elif b > 1e-15:
            clo = max(clo, -d / b)
        elif b < -1e-15:
            chi = min(chi, -d / b)
        elif d < 0:
            return dict(feasible=False, c_interval=[clo, chi],
                        gap=chi - clo, reason="constant_violation",
                        witness=None)
    for pl, ql in lows:
        for pu, qu in highs:
            aa, bb = pu - pl, qu - ql
            if aa > 1e-15:
                clo = max(clo, -bb / aa)
            elif aa < -1e-15:
                chi = min(chi, -bb / aa)
            elif bb < 0:
                return dict(feasible=False, c_interval=[clo, chi],
                            gap=chi - clo, reason="parallel_violation",
                            witness=None)
    out = dict(feasible=clo <= chi, c_interval=[clo, chi], gap=chi - clo,
               reason=None if clo <= chi else "c_interval_empty", witness=None)
    if out["feasible"]:
        c = (clo + chi) / 2
        ql = max(pl * c + ql for pl, ql in lows)
        qh = min(pu * c + qu for pu, qu in highs)
        out.update(c=c, q_interval=[ql, qh], q=(ql + qh) / 2)
        out["feasible"] = ql <= qh and qh > 0 and ql <= QMAX
        if not out["feasible"]:
            out["reason"] = "q_interval_empty"
    return out


def witness(ps, c, q, t, bob):
    rows = []
    for p in ps:
        vs, va = c * p["nominal"][0], c * p["nominal"][1]
        f = zi.model_fidelity((vs, va), q, bob, t)
        s, a = 1 + C * (vs - 1) / q, 1 + C * (va - 1) / q
        delta = f - p["paper"]
        rows.append(dict(key=p["key"], series=p["series"], power_mw=p["power"],
                         paper=p["paper"], Vs=vs, Va=va, fidelity=f, delta=delta,
                         within_band=abs(delta) <= TOL + 1e-12,
                         S=s, A=a, SA=s * a,
                         physical=(s > 0 and a > 0 and s * a >= 1)))
    ok = (all(r["within_band"] and r["physical"] for r in rows)
          and CLO <= c <= CHI and 0 < q <= QMAX and 0 < t <= 1)
    return dict(c=c, q=q, t=t, bob=bob, all_verified=ok,
                max_abs_delta=max(abs(r["delta"]) for r in rows),
                min_SA=min(r["SA"] for r in rows), points=rows)


def fixed_case(ps, bc, bob):
    h = solve_halfplanes(one_constraints(ps, bc))
    out = dict(t=1., bob=bob,
               method="exact half-plane elimination in (q,c); no grid", **h)
    if h["feasible"]:
        out["witness"] = witness(ps, h["c"], h["q"], 1., bob)
        if not out["witness"]["all_verified"]:
            raise ArithmeticError("half-plane witness fails physical/tolerance check")
    return out


def quad_extreme(c0, c1, c2, fn=max):
    pts = [(0., c0), (1., c0 + c1 + c2)]
    if c2 != 0:
        v = -c1 / (2 * c2)
        if 0 < v < 1:
            pts.append((v, c0 + c1 * v + c2 * v * v))
    return fn(pts, key=lambda z: z[1])


def victor_open(ps):
    """Analytic exclusion for all 0<t<=1 and c in [CLO,CHI]."""
    by = {p["key"]: p for p in ps}
    pt, psq = by["triangle@60"], by["square@60"]
    at, bs = D0 - pt["L"], D0 - psq["U"]
    ct, cs = ncoeff(pt, BETA), ncoeff(psq, BETA)
    u0, u2 = ct[0] / at - cs[0] / bs, ct[1] / at - cs[1] / bs
    v0, v1, v2 = (ct[2] / at - cs[2] / bs, ct[3] / at - cs[3] / bs,
                  ct[4] / at - cs[4] / bs)
    vmax = quad_extreme(v0, v1, v2, max)
    w0, w1, w2 = u0 + CLO * v0, CLO * v1, u2 + CLO * v2
    wmax = quad_extreme(w0, w1, w2, max)
    excluded = vmax[1] < 0 and wmax[1] < 0
    return dict(
        domain="0<t<=1; analytic bound proved on closure [0,1]",
        method="necessary pair inequality + quadratic extrema; no t/c grid",
        feasible=False if excluded else None,
        status="excluded" if excluded else "undecided",
        necessary_inequality="N(triangle@60)/a - N(square@60)/b >= 0",
        lower_point="triangle@60", upper_point="square@60", a=at, b=bs,
        u_coeff=[u0, 0., u2], v_coeff=[v0, v1, v2],
        v_max=vmax[1], v_argmax=vmax[0], c_at_bound=CLO,
        w_coeff=[w0, w1, w2], w_max=wmax[1], w_argmax=wmax[0],
        violation_margin=max(0., -wmax[1]), witness=None)


def calculate():
    jm, rows = base.calculate()
    ps = points()
    fixed = dict(Bob=fixed_case(ps, BOB_B, True),
                 Victor=fixed_case(ps, BETA, False))
    free = victor_open(ps)
    metrics = dict(
        source="https://arxiv.org/pdf/quant-ph/0207076v1",
        doi="10.1103/PhysRevA.67.033802", input_sha256=base.DIGEST,
        tolerance=TOL, fig10_error_db=ERR,
        calibration_factor_interval=[CLO, CHI],
        parameters=dict(C=C, D0=D0, a=A0, bob_b=BOB_B, victor_b=BETA,
                        q_max=QMAX),
        baseline=jm["baseline"],
        fixed_t1=fixed, victor_open_t=free,
        paper_reproduced=False,
        scope=("Fig.19 only; same multiplicative Fig.10 y factor c for both "
               "branches and both series; 12 nonzero points; baseline "
               "acceptance unchanged; infeasibility is a diagnostic, not paper success"),
        limitations=[
            "No raw experimental arrays or confirmed dedicated author code",
            "Only common Fig.10 y error tested; x error, phases and non-unity normalized gains omitted",
            "Common-c infeasibility does not identify a unique physical cause",
            "Original four-baseline pass standard is unchanged and is not replaced by calibration feasibility",
            "No claim that the paper is reproduced"])
    return metrics, rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    metrics, rows = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2,
                                      allow_nan=False) + "\n", encoding="utf-8")
    with args.output.with_name("comparison.csv").open(
            "w", encoding="utf-8", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=CSVFIELDS, extrasaction="ignore",
                           lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    u = metrics["fixed_t1"]
    print(json.dumps({"baseline": [b["passed"] for b in metrics["baseline"]],
                      "bob_feasible": u["Bob"]["feasible"],
                      "bob_gap": u["Bob"]["gap"],
                      "victor_feasible": u["Victor"]["feasible"],
                      "victor_gap": u["Victor"]["gap"],
                      "open_status": metrics["victor_open_t"]["status"],
                      "open_margin": metrics["victor_open_t"]["violation_margin"]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
