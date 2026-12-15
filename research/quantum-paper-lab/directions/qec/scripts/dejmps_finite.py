"""Finite-pool ten-round DEJMPS/Bennett retention; Python 3.11 stdlib only."""

import argparse
import cmath
import csv
import json
import math
from decimal import Decimal as D, localcontext
from pathlib import Path

from dejmps_stopping import trajectory

ROUNDS = 10
WINDOW = (900.0, 1100.0)
FIG2_TOL = 1 / 147
ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "results/dejmps-20261214/figure2.csv"
A_VALUES = (0.5, 0.501, 0.51, 0.525, 0.55, 0.65, 0.70, 0.75, 0.80, 1.0)
N_EXACT = (1024, 2048)
N_BOUND = (65536, 1 << 20, 1 << 24)
CROSS_A = (0.5, 0.55)
NEG = float("-inf")
COLUMNS = [
    "N",
    "A",
    "method",
    "E_D_lo",
    "E_D_hi",
    "E_B_lo",
    "E_B_hi",
    "R_lo",
    "R_hi",
    "P_D_lo",
    "P_D_hi",
    "P_B_lo",
    "P_B_hi",
    "loss_D",
    "loss_B",
    "window",
]


def protocol_data(a):
    """Return Decimal p_t (acceptance, not p/2) and ten-round yields."""
    with localcontext() as ctx:
        ctx.prec = 80
        out = []
        for deutsch in (True, False):
            ps, prev = [], D(1)
            for _, _, retained in trajectory(D(str(a)), deutsch, ROUNDS):
                ps.append(2 * retained / prev)
                prev = retained
            y = D(1)
            for p in ps:
                y *= p / 2
            out.append((ps, y))
    return out


def log_add(a, b):
    if a == NEG:
        return b
    if b == NEG:
        return a
    if a < b:
        a, b = b, a
    return a + math.log1p(math.exp(b - a))


def normalise_log(values):
    top = max(values)
    if top == NEG:
        raise ArithmeticError("empty distribution")
    total = math.fsum(math.exp(v - top) for v in values if v != NEG)
    shift = top + math.log(total)
    return [v - shift if v != NEG else NEG for v in values]


def log_distribution(n_pairs, probabilities):
    """Exact final distribution in log space; no underflow in rare outcomes."""
    logs = [0.0] + [math.log(i) for i in range(1, n_pairs + 1)]
    dp = [NEG] * (n_pairs + 1)
    dp[n_pairs] = 0.0
    for p in probabilities:
        p = float(p)
        top_m = len(dp) - 1
        half = top_m // 2
        paired = [NEG] * (half + 1)
        for n in range(half + 1):
            a = dp[2 * n]
            b = dp[2 * n + 1] if 2 * n + 1 <= top_m else NEG
            paired[n] = log_add(a, b)
        if p >= 1.0:
            nxt = list(paired)
        else:
            if p <= 0.0:
                raise ArithmeticError("zero acceptance probability")
            lgp, lgq = math.log(p), math.log1p(-p)
            step = lgp - lgq
            nxt = [NEG] * (half + 1)
            for n, lp in enumerate(paired):
                if lp == NEG:
                    continue
                lpm = n * lgq
                nxt[0] = log_add(nxt[0], lp + lpm)
                for k in range(1, n + 1):
                    lpm += logs[n - k + 1] - logs[k] + step
                    nxt[k] = log_add(nxt[k], lp + lpm)
        dp = normalise_log(nxt)
    log_e = log_p = NEG
    for m in range(1, len(dp)):
        if dp[m] != NEG:
            log_e = log_add(log_e, dp[m] + math.log(m))
            log_p = log_add(log_p, dp[m])
    return log_e, log_p, dp[0]


def all_success_log(n_pairs, ps):
    """N=1024: any failed attempt leaves zero survivors after ten floors."""
    with localcontext() as ctx:
        ctx.prec = 80
        n, total = n_pairs, D(0)
        for p in ps:
            n //= 2
            total += D(n) * p.ln()
        return float(total)


def decimal_distribution(n_pairs, ps):
    """Independent direct probability distribution using Decimal."""
    with localcontext() as ctx:
        ctx.prec = 50
        dist = [D(0)] * (n_pairs + 1)
        dist[n_pairs] = D(1)
        for p in ps:
            top_m = len(dist) - 1
            half = top_m // 2
            paired = [
                dist[2 * n] + (dist[2 * n + 1] if 2 * n + 1 <= top_m else 0)
                for n in range(half + 1)
            ]
            nxt = [D(0)] * (half + 1)
            if p == 1:
                nxt = paired
            else:
                q = 1 - p
                ratio = p / q
                for n, mass in enumerate(paired):
                    if not mass:
                        continue
                    term = q**n
                    nxt[0] += mass * term
                    for k in range(n):
                        term = term * (n - k) / (k + 1) * ratio
                        nxt[k + 1] += mass * term
            dist = nxt
        expected = sum(D(m) * mass for m, mass in enumerate(dist))
        positive = sum(mass for m, mass in enumerate(dist) if m)
        return expected, positive


def bound_expectation(n_pairs, ps):
    """Strict bounds using at most one discarded pair per round."""
    with localcontext() as ctx:
        ctx.prec = 80
        pad = D("1e-55")
        low = high = D(n_pairs)
        for p in ps:
            p_lo = max(D(0), p - pad)
            p_hi = min(D(1), p + pad)
            odd_hi = min(D(1), high)
            low = max(D(0), p_lo / 2 * (low - odd_hi))
            high = p_hi / 2 * high
        return low, high


def exp_float(x):
    if x == NEG or x < -745.0:
        return 0.0
    if x > 709.0:
        return math.inf
    return math.exp(x)


def down(x):
    return max(0.0, math.nextafter(float(x), -math.inf))


def up(x):
    return math.nextafter(float(x), math.inf)


def window_status(lo, hi):
    if hi is not None and hi < WINDOW[0]:
        return "below"
    if lo > WINDOW[1]:
        return "above"
    if lo >= WINDOW[0] and hi is not None and hi <= WINDOW[1]:
        return "inside"
    return "overlap"


def sig(x, digits=10):
    if x is None or not math.isfinite(x) or x == 0:
        return x
    return float(f"{x:.{digits}g}")


def exact_row(n_pairs, a, ps_d, ps_b, yd, yb):
    if n_pairs == 1024:
        le_d = all_success_log(n_pairs, ps_d)
        le_b = all_success_log(n_pairs, ps_b)
        logp_d, logp_b = le_d, le_b
    else:
        le_d, logp_d, _ = log_distribution(n_pairs, [float(p) for p in ps_d])
        le_b, logp_b, _ = log_distribution(n_pairs, [float(p) for p in ps_b])
    e_d, e_b = exp_float(le_d), exp_float(le_b)
    p_d, p_b = exp_float(logp_d), exp_float(logp_b)
    log_r = le_d - le_b
    ratio = exp_float(log_r) if log_r > -745 else 0.0
    inf_d, inf_b = float(D(n_pairs) * yd), float(D(n_pairs) * yb)
    loss_d = max(0.0, inf_d - e_d)
    loss_b = max(0.0, inf_b - e_b)
    row = [
        n_pairs,
        a,
        "exact",
        e_d,
        e_d,
        e_b,
        e_b,
        ratio,
        ratio,
        p_d,
        p_d,
        p_b,
        p_b,
        loss_d,
        loss_b,
        window_status(ratio, ratio),
    ]
    logs = [n_pairs, a, le_d, le_b, logp_d, logp_b]
    return row, logs


def bound_row(n_pairs, a, ps_d, ps_b, yd, yb):
    ld, ud = bound_expectation(n_pairs, ps_d)
    lb, ub = bound_expectation(n_pairs, ps_b)
    r_lo = down(ld / ub) if ub > 0 else 0.0
    r_hi = up(ud / lb) if lb > 0 else None
    max_survivors = n_pairs // 1024
    p_low_d = down(max(D(0), ld / max_survivors))
    p_high_d = min(1.0, up(min(D(1), ud)))
    p_low_b = down(max(D(0), lb / max_survivors))
    p_high_b = min(1.0, up(min(D(1), ub)))
    e_d_lo, e_d_hi = down(ld), up(ud)
    e_b_lo, e_b_hi = down(lb), up(ub)
    loss_d = up(max(D(0), D(n_pairs) * yd - ld))
    loss_b = up(max(D(0), D(n_pairs) * yb - lb))
    row = [
        n_pairs,
        a,
        "bound",
        e_d_lo,
        e_d_hi,
        e_b_lo,
        e_b_hi,
        r_lo,
        r_hi,
        p_low_d,
        p_high_d,
        p_low_b,
        p_high_b,
        loss_d,
        loss_b,
        window_status(r_lo, r_hi),
    ]
    return row


def pgf(n, ps, z):
    """G_next(z) = E[(1-p+p*z)^floor(M/2)], split by parity of M."""
    if not ps:
        return z**n
    p = ps[-1]
    w = cmath.sqrt(1 - p + p * z)
    if abs(w) < 1e-10:
        raise ArithmeticError("singular parity transform")
    plus, minus = (pgf(n, ps[:-1], v) for v in (w, -w))
    return (plus + minus + (plus - minus) / w) / 2


def refine(n, probabilities, invert=False):
    ps = list(map(float, probabilities))
    mean = float(n)
    for j, p in enumerate(ps):
        odd = (1 - pgf(n, ps[:j], -1).real) / 2
        mean = p * (mean - odd) / 2
    positive = 1 - pgf(n, ps, 0).real
    result = dict(expected=mean, positive=positive)
    if invert:
        # Degree <=64. Recover all probabilities by a separate coefficient sum.
        if n >> len(ps) > 64:
            raise ValueError("aliasing")
        grid = [cmath.exp(2j * math.pi * k / 128) for k in range(128)]
        values = [pgf(n, ps, z) for z in grid]
        prob = [
            math.fsum((v / z**m).real for v, z in zip(values, grid)) / 128
            for m in range(1 + (n >> len(ps)))
        ]
        residual = max(
            abs(1 - sum(prob)),
            abs(mean - sum(k * v for k, v in enumerate(prob))),
            abs(positive - sum(prob[1:])),
            max(0, -min(prob)),
        )
        if residual > 1e-8 or not (0 < positive <= mean):
            raise ArithmeticError(f"coefficient check {residual=} {mean=} {positive=}")
        result["max_error"] = residual
    return result


def figure_check(cache):
    with REFERENCE.open() as stream:
        archive = list(csv.DictReader(stream))
    max_paper = max_archive = 0.0
    grid = []
    for item in archive:
        a = float(item["initial"])
        info = cache.setdefault(a, protocol_data(a))
        yd, yb = info[0][1], info[1][1]
        plotted = float(D(1024) * yd)
        max_paper = max(max_paper, abs(plotted - float(item["paper"])))
        max_archive = max(max_archive, abs(plotted - float(item["simulation"])))
        grid.append([a, float(yd), float(yb), float(yd / yb)])
    if max_paper > FIG2_TOL or max_archive > 1e-12:
        raise ArithmeticError("ten-round infinite-pool limit mismatch")
    return dict(
        points=len(archive),
        tolerance=FIG2_TOL,
        max_abs_diff_fig2=max_paper,
        max_abs_diff_archive=max_archive,
        grid=grid,
    )


def crosscheck(cache):
    max_log_e = max_log_p = 0.0
    for n_pairs in N_EXACT:
        for a in CROSS_A:
            info = cache.setdefault(a, protocol_data(a))
            for ps, _ in info:
                dec_e, dec_p = decimal_distribution(n_pairs, ps)
                le, lp, _ = log_distribution(n_pairs, [float(p) for p in ps])
                ref_le = math.log(float(dec_e)) if dec_e else NEG
                ref_lp = math.log(float(dec_p)) if dec_p else NEG
                max_log_e = max(max_log_e, abs(le - ref_le))
                max_log_p = max(max_log_p, abs(lp - ref_lp))
                if n_pairs == 1024:
                    aq = all_success_log(1024, ps)
                    max_log_e = max(max_log_e, abs(aq - le))
                    max_log_p = max(max_log_p, abs(aq - lp))
    if max_log_e > 1e-9 or max_log_p > 1e-9:
        raise ArithmeticError("independent distribution cross-check failed")
    return dict(
        points=len(N_EXACT) * len(CROSS_A) * 2,
        tolerance=1e-9,
        max_abs_log_expected=max_log_e,
        max_abs_log_prob=max_log_p,
    )


def run(output):
    cache, rows, logs = {}, [], []
    for a in A_VALUES:
        info = cache.setdefault(a, protocol_data(a))
        ps_d, yd = info[0]
        ps_b, yb = info[1]
        for n_pairs in N_EXACT:
            row, item = exact_row(n_pairs, a, ps_d, ps_b, yd, yb)
            rows.append(row)
            logs.append(item)
        for n_pairs in N_BOUND:
            rows.append(bound_row(n_pairs, a, ps_d, ps_b, yd, yb))
    # Strict A=1 identities.
    for row in rows:
        if row[1] == 1.0 and row[0] in N_EXACT:
            expected = row[0] // 1024
            if abs(row[3] - expected) > 1e-9 or abs(row[5] - expected) > 1e-9:
                raise ArithmeticError("perfect-pair identity failed")
    limit = figure_check(cache)
    check = crosscheck(cache)
    compact_rows = [
        [sig(v) if isinstance(v, float) else v for v in row] for row in rows
    ]
    compact_logs = [
        [sig(v) if isinstance(v, float) else v for v in item] for item in logs
    ]
    unresolved = []
    for n, a, method, *fields in rows:
        if method == "bound" and fields[-1] == "overlap":
            d, b = (refine(n, ps, True) for ps, _ in cache[a])
            ratio = d["expected"] / b["expected"]
            unresolved.append(
                dict(
                    N=n,
                    A=a,
                    deutsch=d,
                    bennett=b,
                    ratio=ratio,
                    window=window_status(ratio, ratio),
                )
            )
    metrics = dict(
        parity_refinement=unresolved,
        rounds=ROUNDS,
        window=list(WINDOW),
        A_values=list(A_VALUES),
        N_exact=list(N_EXACT),
        N_bound=list(N_BOUND),
        columns=COLUMNS,
        log_columns=["N", "A", "logE_D", "logE_B", "logP_D", "logP_B"],
        infinite_limit=limit,
        log_rows=compact_logs,
        rows=compact_rows,
        crosscheck=check,
        paper_reproduced=False,
        limitation=(
            "Finite pools are a local diagnostic, not a claim about the "
            "authors' protocol. Large-N bound is interval-valued; null "
            "R_hi means the lower expectation bound is zero."
        ),
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(metrics, separators=(",", ":"), allow_nan=False) + "\n"
    )
    with output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(COLUMNS)
        for row in rows:
            writer.writerow(
                [
                    "" if v is None else (f"{v:.9g}" if isinstance(v, float) else v)
                    for v in row
                ]
            )
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
