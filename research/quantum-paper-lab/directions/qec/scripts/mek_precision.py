"""High-precision recomputation of Table I (arXiv:1204.4221v1) and a
pre-specified grid of intermediate-rounding hypotheses.

Continuation of results/mek-20261214/protocol.md.  The published numbers are
read from that run's table1.csv (Git kept); every quantity is recomputed here
independently at Decimal precision with the exact polynomial channels.

Pure Python 3 standard library only (argparse, csv, json, decimal).
"""
import argparse
import csv
import json
from fractions import Fraction
from decimal import Decimal, getcontext, ROUND_HALF_UP, ROUND_HALF_EVEN, ROUND_DOWN, ROUND_CEILING
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "results/mek-20261214"
PREC = 100
getcontext().prec = PREC
P0 = Decimal("0.01")
MIN_P, MAX_P = Decimal("1e-6"), Decimal("0.06")

SEQ_ORDER = ["A", "B", "AA", "BA", "AAA", "BB", "BAA", "AAAA", "BBA", "BAAA"]
# Exact polynomial coefficients in p for the four-qubit code (10 -> 2).
A_ACCEPT = [1, -10, 58, -192, 400, -544, 480, -256, 64]
A_WRONG = [0, 0, 9, -56, 160, -256, 240, -128, 32]
ROUNDINGS = {"half_up": ROUND_HALF_UP, "half_even": ROUND_HALF_EVEN,
             "trunc": ROUND_DOWN, "ceil": ROUND_CEILING}
COST_TOL = Decimal("0.05")
TARGETS = ["accept", "error", "both", "cost", "accept_cost", "error_cost", "all"]
MODES = ["half_up", "half_even", "trunc", "ceil"]
SIG_NS = list(range(1, 18))


def poly(coeffs, x):
    acc = Decimal(0)
    for c in reversed(coeffs):
        acc = acc * x + Decimal(c)
    return acc


def a_step(p):
    """Single A round: return (single-output wrong, accepted) in p."""
    return poly(A_WRONG, p), poly(A_ACCEPT, p)


def b_step(p):
    """Single B round closed form (15 -> 1) used by the prior protocol."""
    z = 1 - 2 * p
    return ((1 - 15*z**7 + 15*z**8 - z**15) / 32, (1 + 15*z**8) / 16)


def round_sig(x, n, mode):
    if x == 0:
        return x
    q = Decimal(1).scaleb(x.adjusted() - n + 1)
    return (x / q).to_integral_value(rounding=ROUNDINGS[mode]) * q


def round_dec(x, d, mode):
    q = Decimal(1).scaleb(-d)
    return (x / q).to_integral_value(rounding=ROUNDINGS[mode]) * q


def display_error(e):
    """One significant figure, round half up (the protocol's display rule)."""
    return round_sig(e, 1, "half_up")


def half_unit(v):
    """Half of the last printed digit of a Decimal like the paper's '3.0'."""
    return Decimal("0.5").scaleb(v.as_tuple().exponent)


def schedule(seq, p, hyp=None):
    """Return (final error, cost) for a sequence, optionally applying hyp.

    hyp is a dict with keys target/mode/n/rounder, where rounder is 'sig'
    (significant digits) or 'dec' (decimal places); None means exact.
    """
    cost = Decimal(1)
    tgt = hyp["target"] if hyp else None
    for letter in seq:
        wrong, acc = a_step(p) if letter == "A" else b_step(p)
        if tgt in ("accept", "both", "accept_cost", "all"):
            fn = round_sig if hyp["rounder"] == "sig" else round_dec
            acc = fn(acc, hyp["n"], hyp["mode"])
        e = wrong / acc
        if tgt in ("error", "both", "error_cost", "all"):
            fn = round_sig if hyp["rounder"] == "sig" else round_dec
            e = fn(e, hyp["n"], hyp["mode"])
        cost *= Decimal(5 if letter == "A" else 15) / acc
        if tgt in ("cost", "accept_cost", "error_cost", "all"):
            fn = round_sig if hyp["rounder"] == "sig" else round_dec
            cost = fn(cost, hyp["n"], hyp["mode"])
        p = e
    return e, cost


def pure_baselines(hyp=None, maxlen=4):
    return [("B" * i,) + schedule("B" * i, P0, hyp) for i in range(1, maxlen + 1)]


def row_factor(seq, hyp, baselines):
    e, cost = schedule(seq, P0, hyp)
    for lab, be, bc in baselines:
        if be <= e:
            return lab, bc / cost
    raise AssertionError(f"no pure-B baseline reaches {seq} error {e}")


def load_paper():
    rows = {}
    with open(DATA / "table1.csv", newline="") as stream:
        for r in csv.DictReader(stream):
            rows[r["sequence"]] = dict(
                paper_cost=Decimal(r["paper_cost"]),
                paper_error=Decimal(r["paper_error"]),
                paper_factor=Decimal(r["paper_factor"]))
    return rows


def evaluate(seq, paper, hyp=None):
    baselines = pure_baselines(hyp)
    e, cost = schedule(seq, P0, hyp)
    baseline, factor = row_factor(seq, hyp, baselines)
    err_ok = display_error(e) == paper["paper_error"]
    cost_ok = abs(cost - paper["paper_cost"]) <= COST_TOL
    fac_ok = abs(factor - paper["paper_factor"]) <= half_unit(paper["paper_factor"])
    return dict(sequence=seq, hyp=hyp["label"] if hyp else "exact",
                paper_cost=float(paper["paper_cost"]), cost=float(cost),
                cost_delta=float(cost - paper["paper_cost"]),
                paper_error=float(paper["paper_error"]), error=float(e),
                error_delta=float(e - paper["paper_error"]),
                error_display=float(display_error(e)),
                paper_factor=float(paper["paper_factor"]), factor=float(factor),
                factor_delta=float(factor - paper["paper_factor"]),
                baseline=baseline, err_ok=err_ok, cost_ok=cost_ok,
                factor_ok=fac_ok, passed=err_ok and cost_ok and fac_ok)


def grid_hypotheses():
    hyp = []
    for tgt in TARGETS:
        for mode in MODES:
            for n in SIG_NS:
                hyp.append(dict(target=tgt, mode=mode, n=n, rounder="sig",
                                label=f"{tgt}/{mode}/sig/{n}"))
    for tgt in ("accept", "error", "both"):
        for mode in ("half_up", "trunc"):
            for d in (1, 2, 3, 4, 6):
                hyp.append(dict(target=tgt, mode=mode, n=d, rounder="dec",
                                label=f"{tgt}/{mode}/dec/{d}"))
    return hyp


def inv_monotone(f, target):
    """Invert a strictly increasing f on [MIN_P, MAX_P]."""
    if f(MIN_P) > target:
        return MIN_P
    if f(MAX_P) < target:
        return MAX_P
    lo, hi = MIN_P, MAX_P
    for _ in range(220):
        mid = (lo + hi) / 2
        if f(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def row_intervals(seq, paper):
    """p-intervals permitted by one row's reported cost and error (exact model).

    cost in [C-0.05, C+0.05]; error displayed as one significant figure, under
    the round-half-up convention and (alternatively) the truncation convention.
    """
    def cost(p):
        return schedule(seq, p)[1]

    def error(p):
        return schedule(seq, p)[0]

    c_lo = inv_monotone(cost, paper["paper_cost"] - COST_TOL)
    c_hi = inv_monotone(cost, paper["paper_cost"] + COST_TOL)
    u = Decimal(1).scaleb(paper["paper_error"].as_tuple().exponent)
    # At a power of ten the previous one-digit value is 0.9 E.
    half = u / 2
    lower = u / 20 if paper["paper_error"] == u else half
    out = {"sequence": seq, "cost_lo": float(c_lo), "cost_hi": float(c_hi)}
    for name, lo_e, hi_e in (("half_up", paper["paper_error"] - lower, paper["paper_error"] + half),
                             ("trunc", paper["paper_error"], paper["paper_error"] + u)):
        e_lo = inv_monotone(error, lo_e)
        e_hi = inv_monotone(error, hi_e)
        lo = max(c_lo, e_lo)
        hi = min(c_hi, e_hi)
        out[name] = {"err_lo_p": float(e_lo), "err_hi_p": float(e_hi),
                     "row_lo": float(lo), "row_hi": float(hi),
                     "nonempty": lo < hi, "p01_in": c_lo <= P0 <= c_hi and e_lo <= P0 < e_hi}
    return out


def monotone_ok(seq):
    """Sample cost and error on a grid as a numerical sanity check."""
    last = None
    for i in range(0, 101):
        p = MIN_P + (MAX_P - MIN_P) * (Decimal(i) / 100)
        e, c = schedule(seq, p)
        if last is not None and (e <= last[0] or c <= last[1]):
            return False, i
        last = (e, c)
    return True, 101


def common_p(paper):
    rows = [row_intervals(s, paper[s]) for s in SEQ_ORDER]
    out = {"rows": rows}
    for name in ("half_up", "trunc"):
        lo = max(r[name]["row_lo"] for r in rows)
        hi = min(r[name]["row_hi"] for r in rows)
        out[name + "_intersection"] = [float(lo), float(hi)]
        out[name + "_nonempty"] = lo < hi
        out["p01_in_" + name] = lo <= P0 <= hi
    return out


def separators():
    """Rational witnesses for the monotone AA and B rows. See report for proof."""
    def step_a(p):
        z = 1 - 2*p
        d = 1 + 2*z**6 + z**8
        return Fraction(1, 2) - 2*z**5/d, 20/d

    p = Fraction(99, 10000)
    e, c = step_a(p)
    e, cost = step_a(e)
    cost *= c
    # Below p the AA cost is too low, above p its displayed error is too high.
    assert cost < Fraction("27.85") and e > Fraction("0.0000075")
    q = Fraction(101, 10000)
    z = 1 - 2*q
    acc = (1 + 15*z**8)/16
    error = (1 - 15*z**7 + 15*z**8 - z**15)/(32*acc)
    assert 15/acc > Fraction("17.45") and error < Fraction("0.00004")
    return {"AA_half_up": dict(p=float(p), cost=float(cost), error=float(e)),
            "B_trunc": dict(p=float(q), cost=float(15/acc), error=float(error))}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True, help="path to metrics.json")
    args = ap.parse_args()
    root = args.output.parent
    root.mkdir(parents=True, exist_ok=True)

    paper = load_paper()

    rows = [evaluate(s, paper[s]) for s in SEQ_ORDER]
    with (root / "comparison.csv").open("w", newline="") as stream:
        fieldnames = ["sequence", "hyp", "paper_cost", "cost", "cost_delta",
                      "paper_error", "error", "error_delta", "error_display",
                      "paper_factor", "factor", "factor_delta", "baseline",
                      "err_ok", "cost_ok", "factor_ok", "passed"]
        w = csv.DictWriter(stream, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    grid = []
    for hy in grid_hypotheses():
        hits = [s for s in SEQ_ORDER if evaluate(s, paper[s], hy)["passed"]]
        grid.append(dict(label=hy["label"], passed=hits, count=len(hits)))
    best = sorted(grid, key=lambda g: (-g["count"], g["label"]))
    max_count = best[0]["count"]

    metrics = {
        "protocol": {
            "model": "A=10->2 four-qubit code, B=15->1; exact polynomial "
                     "channels; per-round conditional single-output error; "
                     "large-batch grouping; cost=(inputs/outputs)/accept per "
                     "round (5/accept for A, 15/accept for B).",
            "p": str(P0),
            "tolerances": {"cost": str(COST_TOL),
                           "error_display": "round half up to one significant figure",
                           "factor": "half of last printed digit"},
            "baseline": "shortest pure-B prefix with error <= row error, under the same hypothesis",
            "selection": "Table I fixed 10 rows, arXiv 1204.4221v1",
            "monotone_domain": [str(MIN_P), str(MAX_P)]},
        "reference": {"passed": sum(r["passed"] for r in rows),
                      "failed": [s for s, r in zip(SEQ_ORDER, rows) if not r["passed"]]},
        "grid": {
            "max_hits": max_count,
            "best": best[:12],
            "total": len(grid),
            "perfect": [g["label"] for g in grid if g["count"] == 10][:50],
            "all": grid,
        },
        "monotone_sample_101": {s: monotone_ok(s)[0] for s in SEQ_ORDER},
        "common_p": common_p(paper),
        "rational_separators": separators(),
        "findings": findings(grid),
    }
    args.output.write_text(json.dumps(metrics, indent=2) + "\n")


def findings(grid):
    """Condense the grid scan into the statements used by the report."""
    f = {}
    for row in SEQ_ORDER:
        labs = [e["label"] for e in grid if row in e["passed"]]
        f[row + "_fixable"] = len(labs)
        f[row + "_rules"] = labs[:8]
    pairs = 0
    trios = 0
    for e in grid:
        if all(x in e["passed"] for x in ("AA", "AAA", "AAAA")):
            trios += 1
        if sum(x in e["passed"] for x in ("AA", "AAA", "AAAA")) >= 2:
            pairs += 1
    f["fixes_two_of_three"] = pairs
    f["fixes_all_three"] = trios
    f["max_hits"] = max(e["count"] for e in grid)
    f["max_hits_labels"] = [e["label"] for e in grid
                            if e["count"] == f["max_hits"]]
    return f


if __name__ == "__main__":
    main()
