"""Joint test of cavity-linewidth conventions for Duan--Kimble Fig. 2.

Run from the control directory:
    python3 -B scripts/cpf_linewidth.py --output replay/cpf-linewidth/metrics.json

Python 3.11 standard library only.  Keeps T,g,gamma at k=1 values while
changing total intensity decay k in c'=-k/2 c-g B-sqrt(k) f, B'=g c-a gamma B.
"""

import argparse
import csv
import hashlib
import json
import math
from functools import lru_cache
from pathlib import Path

from cpf_spectrum import spectrum
from cpf_joint import REFERENCE, TIMES, LAB, PAPER_PE, TOL, reference_values

KS = (1.0, 2.0, 0.5)
OMEGA = 0.2
BOUND_OMEGA = 0.4
COARSE = (4096, 8, 32.0)
FINE = (8192, 16, 64.0)
H_COARSE, H_FINE, TAIL = 0.025, 0.0125, 120.0
BISECT_ITERS = 60
PEAK_T = 240.0


@lru_cache(maxsize=128)
def spectral(T, samples, padding, cutoff):
    return tuple((w, wt) for w, wt in spectrum(T, samples, padding) if abs(w) <= cutoff)


@lru_cache(maxsize=128)
def loss_kernel(k, g, T, samples, padding, cutoff):
    p = k * k / 4
    C, B = 2 * k * g * g, k * g * g
    return tuple(
        (wt, C, w * w + p, B, (g * g - w * w) ** 2 + p * w * w)
        for w, wt in spectral(T, samples, padding, cutoff)
    )


def loss_ps(a, k, g, gamma=1.0, grid=COARSE):
    x = a * gamma
    return math.fsum(
        wt * C * x / (A * x * x + B * x + C0)
        for wt, C, A, B, C0 in loss_kernel(k, g, 120.0, *grid)
    )


def loss_interval(a1, a2, k, g, gamma, grid):
    x1, x2 = a1 * gamma, a2 * gamma
    lo = hi = 0.0
    for wt, C, A, B, C0 in loss_kernel(k, g, 120.0, *grid):
        q1 = A * x1 * x1 + B * x1 + C0
        q2 = A * x2 * x2 + B * x2 + C0
        lo += wt * C * x1 / q2
        hi += wt * C * x2 / q1
    return lo, hi


def bisect(target, lo, hi, f):
    for _ in range(BISECT_ITERS):
        mid = (lo + hi) / 2
        if f(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def derivative_margin(k, g, gamma, xmax, grid=COARSE):
    p, U = k * k / 4, OMEGA * OMEGA
    band = tail = 0.0
    for wt, C, A, B, C0 in loss_kernel(k, g, 120.0, *grid):
        u = A - p
        if u <= U:
            num = C0 - A * xmax * xmax
            if num <= 0:
                return -1.0
            q = A * xmax * xmax + B * xmax + C0
            band += wt * C * num / (q * q)
        else:
            tail += wt * C * A * xmax * xmax / (C0 * C0)
    return band - tail


def constraints():
    refs = reference_values()
    rows = []
    for g in range(2, 7):
        c = refs["2c", str(g)]
        rows.append(
            dict(
                name=f"2c{g}", g=float(g), gamma=1.0, lo=c - TOL["2c"], hi=c + TOL["2c"]
            )
        )
    rows.append(
        dict(
            name="Pe",
            g=LAB[0],
            gamma=LAB[1],
            lo=4 * (PAPER_PE - TOL["Pe"]),
            hi=4 * (PAPER_PE + TOL["Pe"]),
        )
    )
    return rows


def exclude_high(k, start, end, cons, grid):
    boxes, a = [], start
    while a < end:
        b = min(end, a * 1.5)
        boxes.append((a, b))
        a = b
    counts = {c["name"]: 0 for c in cons}
    stack, total, sub, unresolved = list(reversed(boxes)), 0, 0, 0
    while stack:
        lo, hi = stack.pop()
        total += 1
        hit = None
        for c in cons:
            il, ih = loss_interval(lo, hi, k, c["g"], c["gamma"], grid)
            if ih < c["lo"] - 1e-12 or il > c["hi"] + 1e-12:
                hit = c["name"]
                break
        if hit:
            counts[hit] += 1
        elif hi - lo < 1e-7:
            unresolved += 1
        else:
            mid = (lo + hi) / 2
            stack.extend(((mid, hi), (lo, mid)))
            sub += 1
    return dict(
        start=start,
        end=end,
        total_boxes=total,
        subdivisions=sub,
        excluded_by=counts,
        unresolved=unresolved,
    )


def loss_analysis(k, grid=COARSE):
    cons = constraints()
    g2 = cons[0]
    xmax = 4.0 / k
    gm = derivative_margin(k, 2.0, 1.0, xmax, grid)
    if gm <= 0 or loss_ps(xmax, k, 2.0, 1.0, grid) <= g2["hi"]:
        raise ArithmeticError("low-a monotonic bracket failed")
    f2 = lambda a: loss_ps(a, k, 2.0, 1.0, grid)
    a_lo = bisect(g2["lo"], 0.0, xmax, f2)
    a_hi = bisect(g2["hi"], 0.0, xmax, f2)
    mono = {}
    for c in cons:
        m = derivative_margin(k, c["g"], c["gamma"], a_hi * c["gamma"], grid)
        if m <= 0:
            raise ArithmeticError(("constraint monotonicity", c["name"]))
        mono[c["name"]] = m
    for a in (a_lo, (a_lo + a_hi) / 2, a_hi):
        for c in cons:
            v = loss_ps(a, k, c["g"], c["gamma"], grid)
            if not c["lo"] - 1e-10 <= v <= c["hi"] + 1e-10:
                raise ArithmeticError(("endpoint outside loss window", c["name"], a, v))
    a_inf = 1000.0 / k
    high = exclude_high(k, xmax, a_inf, cons, grid)
    if high["unresolved"]:
        raise ArithmeticError("unresolved high-a boxes")
    tail_upper = 32.0 / (k * a_inf)
    if tail_upper >= g2["lo"]:
        raise ArithmeticError("analytic tail does not exclude")
    return dict(
        k=k,
        a_lo=a_lo,
        a_hi=a_hi,
        display_a=(a_lo + a_hi) / 2,
        g2_low_monotone_margin=gm,
        min_interval_monotone_margin=min(mono.values()),
        high_exclusion=high,
        tail_upper=tail_upper,
        g2_lower=g2["lo"],
    )


def empty_stats(k, T, grid):
    mass = p0 = s0 = 0.0
    for w, wt in spectral(T, *grid):
        s = 1j * w
        r0 = (s - k / 2) / (s + k / 2)
        mass += wt
        p0 += wt * abs(r0) ** 2
        s0 += wt * r0.real
    return mass, p0, s0 / math.sqrt(p0)


def band_masses(T, grid, omega):
    mass = band = tail = 0.0
    for w, wt in spectral(T, *grid):
        mass += wt
        if abs(w) <= omega:
            band += wt
        else:
            tail += wt
    return mass, band, tail


def fidelity_bounds(k, info, grid):
    refs = reference_values()
    target = refs["2b", "100"]
    _, _, m = empty_stats(k, 100.0, grid)
    if k == 0.5:
        f_hi = ((2 - m + 1.0) / 4) ** 2
        return dict(
            side="upper",
            value=f_hi,
            threshold=target - TOL["2b"],
            refuted=f_hi < target - TOL["2b"],
            m=m,
            n_bound=1.0,
        )
    a_lo, a_hi = info["a_lo"], info["a_hi"]
    g, U = 3.0, BOUND_OMEGA * BOUND_OMEGA
    den = (g * g - U + k * a_lo / 2) ** 2
    num = k * g * g * a_hi + (k * k / 2) * (a_hi * a_hi + U)
    r_min = 1 - num / den
    mass, band, tail = band_masses(100.0, grid, BOUND_OMEGA)
    missing = max(0.0, 1.0 - mass)
    s_lo = r_min * band - tail - missing
    ps_lo = loss_ps(a_lo, k, g, 1.0, grid)
    n_lo = s_lo / math.sqrt(1.0 - ps_lo)
    f_lo = ((2 - m + n_lo) / 4) ** 2
    return dict(
        side="lower",
        value=f_lo,
        threshold=target + TOL["2b"],
        refuted=f_lo > target + TOL["2b"],
        m=m,
        r_min=r_min,
        s_lo=s_lo,
        n_lo=n_lo,
        ps_lo=ps_lo,
    )


def fidelity_row(a, k, T, g=3.0, gamma=1.0, grid=COARSE):
    x, C = a * gamma, 2 * k * g * g
    mass = p0 = s0 = p1 = s1 = cond = loss = resid = 0.0
    for w, wt in spectral(T, *grid):
        s = 1j * w
        d = (s + k / 2) * (s + x) + g * g
        r0 = (s - k / 2) / (s + k / 2)
        r1 = 1 - k * (s + x) / d
        lm = (C * x / abs(d) ** 2) if g else 0.0
        mass += wt
        p0 += wt * abs(r0) ** 2
        s0 += wt * r0.real
        p1 += wt * abs(r1) ** 2
        s1 += wt * r1.real
        cond += wt * abs(-r0 + 2 + r1) ** 2 / 16
        loss += wt * lm
        resid = max(resid, abs(abs(r0) ** 2 - 1), abs(abs(r1) ** 2 + lm - 1))
    m, n = s0 / math.sqrt(p0), s1 / math.sqrt(p1)
    surv = (p0 + p1 + 2 * mass) / 4
    return dict(
        F_branch=((2 - m + n) / 4) ** 2,
        F_cond=cond / surv,
        F_unconditional=cond,
        survival=surv,
        Ps=loss,
        Pe=loss / 4,
        m=m,
        n=n,
        energy_residual=resid,
    )


def rk4(c, b, g, x, k, h, f0, fm, f1):
    sq = math.sqrt(k)

    def rhs(c, b, f):
        return -k * c / 2 - g * b - sq * f, g * c - x * b

    a1, b1 = rhs(c, b, f0)
    a2, b2 = rhs(c + h * a1 / 2, b + h * b1 / 2, fm)
    a3, b3 = rhs(c + h * a2 / 2, b + h * b2 / 2, fm)
    a4, b4 = rhs(c + h * a3, b + h * b3, f1)
    return (
        c + h * (a1 + 2 * a2 + 2 * a3 + a4) / 6,
        b + h * (b1 + 2 * b2 + 2 * b3 + b4) / 6,
    )


def peak(ts, ys, h):
    mags = [abs(y) for y in ys]
    i = max(range(len(mags)), key=mags.__getitem__)
    t = ts[i]
    if (
        0 < i < len(ts) - 1
        and abs(ts[i - 1] - (t - h)) < 1e-9
        and abs(ts[i + 1] - (t + h)) < 1e-9
    ):
        y0, y1, y2 = mags[i - 1], mags[i], mags[i + 1]
        den = y0 - 2 * y1 + y2
        if den < 0:
            t += 0.5 * h * (y0 - y2) / den
    return t, mags[i]


def time_domain(k, a, T, g, gamma=1.0, h=H_FINE, tail=TAIL):
    n, m = int(round(T / h)), int(round(tail / h))
    if abs(n * h - T) + abs(m * h - tail) > 1e-9:
        raise ValueError("grid does not divide intervals")
    sq, x = math.sqrt(k), a * gamma
    raw = [math.exp(-(((i * h - T / 2) / (T / 5)) ** 2)) for i in range(n + 1)]
    norm = math.sqrt(
        h * (0.5 * raw[0] ** 2 + sum(v * v for v in raw[1:n]) + 0.5 * raw[-1] ** 2)
    )
    drive = [v / norm for v in raw]

    def half(t):
        return math.exp(-(((t - T / 2) / (T / 5)) ** 2)) / norm

    c0 = c = b = 0.0
    ein = e0 = e1 = loss = 0.0
    tin, tout, ts = [], [], []
    for i in range(n + 1):
        t, f = i * h, drive[i]
        w = h * (0.5 if i in (0, n) else 1.0)
        r0, r1 = f + sq * c0, f + sq * c
        tin.append(f)
        ts.append(t)
        tout.append(r0)
        ein += w * f * f
        e0 += w * r0 * r0
        e1 += w * r1 * r1
        loss += w * 2 * x * b * b
        if i < n:
            c0, _ = rk4(c0, 0.0, 0.0, x, k, h, f, half(t + h / 2), drive[i + 1])
            c, b = rk4(c, b, g, x, k, h, f, half(t + h / 2), drive[i + 1])
    for j in range(m + 1):
        t = T + j * h
        w = h * (0.5 if j in (0, m) else 1.0)
        r0, r1 = sq * c0, sq * c
        ts.append(t)
        tout.append(r0)
        e0 += w * r0 * r0
        e1 += w * r1 * r1
        loss += w * 2 * x * b * b
        if j < m:
            c0, _ = rk4(c0, 0.0, 0.0, x, k, h, 0, 0, 0)
            c, b = rk4(c, b, g, x, k, h, 0, 0, 0)
    ip, ia = peak([i * h for i in range(n + 1)], tin, h)
    ep, ea = peak(ts, tout, h)
    return dict(
        input_time=ip,
        input_amplitude=ia,
        empty_time=ep,
        empty_amplitude=ea,
        separation=ep - ip,
        energy_residual=max(abs(ein - e0), abs(ein - e1 - loss)),
        final_energy=max(c0 * c0, c * c + b * b),
    )


def unit_invariance():
    base = fidelity_row(0.25, 1.0, 100.0)
    freq = []
    for lam in (2.0, 0.5):
        row = fidelity_row(0.25, lam, 100.0 / lam, g=3.0 * lam, gamma=lam)
        freq.append(
            dict(
                lam=lam,
                dF=abs(row["F_branch"] - base["F_branch"]),
                dPs=abs(row["Ps"] - base["Ps"]),
            )
        )
    p1 = time_domain(1.0, 0.0, PEAK_T, 0.0)
    p2 = time_domain(2.0, 0.0, PEAK_T / 2, 0.0)
    return dict(
        frequency=freq,
        max_frequency_diff=max(max(r["dF"], r["dPs"]) for r in freq),
        time_lambda2_separation_scaled=2 * p2["separation"],
        time_lambda2_diff=abs(2 * p2["separation"] - p1["separation"]),
    )


def fmt(v):
    return f"{v:.10g}" if isinstance(v, float) else str(v)


def run(output):
    refs = reference_values()
    orig = {}
    for r in csv.DictReader(REFERENCE.read_bytes().decode("utf-8").splitlines()):
        if r["figure"] == "2a":
            orig[(r["series"], r["x"])] = float(r["paper"])
    rows, by_k = [], {}
    max_fine = 0.0
    max_peak_step = 0.0
    max_time_resid = 0.0
    max_freq_resid = 0.0
    for k in KS:
        coarse = loss_analysis(k, COARSE)
        fine = loss_analysis(k, FINE)
        loss_diff = max(
            abs(coarse["a_lo"] - fine["a_lo"]), abs(coarse["a_hi"] - fine["a_hi"])
        )
        b_coarse = fidelity_bounds(k, coarse, COARSE)
        b_fine = fidelity_bounds(k, fine, FINE)
        bound_diff = abs(b_coarse["value"] - b_fine["value"])
        if not b_fine["refuted"] or max(loss_diff, bound_diff) > 1e-6:
            raise ArithmeticError(("bound or convergence failed", k))
        a = coarse["display_a"]
        pc = time_domain(k, 0.0, PEAK_T, 0.0, h=H_COARSE)
        pf = time_domain(k, 0.0, PEAK_T, 0.0, h=H_FINE)
        pstep = max(
            abs(pc[q] - pf[q]) for q in ("input_time", "empty_time", "separation")
        )
        if pstep > 1e-3 or pf["energy_residual"] > 1e-7:
            raise ArithmeticError(("time convergence/energy", k, pstep))
        coupled = time_domain(k, a, 120.0, 3.0, h=H_FINE)
        if coupled["energy_residual"] > 1e-7:
            raise ArithmeticError(("coupled time energy", k))
        max_peak_step = max(max_peak_step, pstep)
        max_time_resid = max(
            max_time_resid, pf["energy_residual"], coupled["energy_residual"]
        )
        metrics2b = []
        for T in TIMES:
            rc = fidelity_row(a, k, float(T), grid=COARSE)
            rf = fidelity_row(a, k, float(T), grid=FINE)
            diff = max(
                abs(rc[q] - rf[q])
                for q in ("F_branch", "F_cond", "F_unconditional", "Ps")
            )
            max_fine = max(max_fine, diff)
            max_freq_resid = max(
                max_freq_resid, rc["energy_residual"], rf["energy_residual"]
            )
            paper = refs["2b", str(T)]
            row = dict(
                k=k,
                a=a,
                figure="2b",
                x=T,
                metric="F_branch",
                paper=paper,
                value=rf["F_branch"],
                delta=rf["F_branch"] - paper,
                tolerance=TOL["2b"],
                within=abs(rf["F_branch"] - paper) <= TOL["2b"],
            )
            rows.append(row)
            metrics2b.append(
                dict(
                    T=T,
                    F_branch=rf["F_branch"],
                    delta=row["delta"],
                    within=row["within"],
                    F_cond=rf["F_cond"],
                    F_unconditional=rf["F_unconditional"],
                )
            )
        metrics2c = []
        for g in range(2, 7):
            vc = loss_ps(a, k, float(g), 1.0, COARSE)
            vf = loss_ps(a, k, float(g), 1.0, FINE)
            max_fine = max(max_fine, abs(vc - vf))
            paper = refs["2c", str(g)]
            within = abs(vf - paper) <= TOL["2c"]
            rows.append(
                dict(
                    k=k,
                    a=a,
                    figure="2c",
                    x=g,
                    metric="Ps",
                    paper=paper,
                    value=vf,
                    delta=vf - paper,
                    tolerance=TOL["2c"],
                    within=within,
                )
            )
            metrics2c.append(dict(g=g, Ps=vf, delta=vf - paper, within=within))
        pec = loss_ps(a, k, *LAB, grid=COARSE) / 4
        pef = loss_ps(a, k, *LAB, grid=FINE) / 4
        max_fine = max(max_fine, abs(pec - pef))
        rows.append(
            dict(
                k=k,
                a=a,
                figure="text",
                x="lab",
                metric="Pe",
                paper=PAPER_PE,
                value=pef,
                delta=pef - PAPER_PE,
                tolerance=TOL["Pe"],
                within=abs(pef - PAPER_PE) <= TOL["Pe"],
            )
        )
        paper_in, paper_emp = orig["input", "peak_time"], orig["empty", "peak_time"]
        for x, metric, val, paper in (
            ("input", "peak_time", pf["input_time"], paper_in),
            ("empty", "peak_time", pf["empty_time"], paper_emp),
            ("separation", "peak_separation", pf["separation"], paper_emp - paper_in),
        ):
            rows.append(
                dict(
                    k=k,
                    a=a,
                    figure="2a",
                    x=x,
                    metric=metric,
                    paper=paper,
                    value=val,
                    delta=val - paper,
                    tolerance=2.0,
                    within=abs(val - paper) <= 2.0,
                )
            )
        if max_fine > 1e-6:
            raise ArithmeticError(("spectral convergence", k, max_fine))
        counts = dict(
            peak=sum(r["within"] for r in rows if r["k"] == k and r["figure"] == "2a"),
            F=sum(
                r["within"] for r in rows if r["k"] == k and r["metric"] == "F_branch"
            ),
            Ps=sum(r["within"] for r in rows if r["k"] == k and r["metric"] == "Ps"),
            Pe=sum(r["within"] for r in rows if r["k"] == k and r["metric"] == "Pe"),
        )
        all_ok = counts == dict(peak=3, F=5, Ps=5, Pe=1)
        by_k[str(k)] = dict(
            k=k,
            loss_interval=[fine["a_lo"], fine["a_hi"]],
            display_a=a,
            g2_low_monotone_margin=fine["g2_low_monotone_margin"],
            min_interval_monotone_margin=fine["min_interval_monotone_margin"],
            high_exclusion=fine["high_exclusion"],
            tail_upper=fine["tail_upper"],
            fidelity_bound=b_fine,
            loss_interval_fine_diff=loss_diff,
            fidelity_bound_fine_diff=bound_diff,
            peaks=pf,
            peak_step_diff=pstep,
            time_energy_residual=max(pf["energy_residual"], coupled["energy_residual"]),
            metrics2b=metrics2b,
            metrics2c=metrics2c,
            Pe=pef,
            counts=counts,
            satisfies_all_panels=all_ok,
        )
    inv = unit_invariance()
    if inv["max_frequency_diff"] > 1e-6:
        raise ArithmeticError("unit invariance failed")
    result = dict(
        source="https://arxiv.org/pdf/quant-ph/0309187v1#page=3",
        paper_reproduced=any(v["satisfies_all_panels"] for v in by_k.values()),
        tolerances=TOL,
        peak_tolerance=2.0,
        reference_sha256=hashlib.sha256(REFERENCE.read_bytes()).hexdigest(),
        grids=dict(coarse=COARSE, fine=FINE, h=[H_COARSE, H_FINE], tail=TAIL),
        max_fine_difference=max_fine,
        max_peak_step_difference=max_peak_step,
        max_time_energy_residual=max_time_resid,
        max_frequency_energy_residual=max_freq_resid,
        unit_invariance=inv,
        by_k=by_k,
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
        + "\n",
        encoding="utf-8",
    )
    fields = [
        "k",
        "a",
        "figure",
        "x",
        "metric",
        "paper",
        "value",
        "delta",
        "tolerance",
        "within",
    ]
    with output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({q: fmt(r[q]) for q in fields})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    run(parser.parse_args().output)
