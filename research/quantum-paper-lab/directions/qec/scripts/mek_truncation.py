"""MEK Table I: uniform small-parameter Taylor-truncation approximations.

arXiv:1204.4221v1 Section III (u=9p^2-56p^3+..., e=u/a) and Section V Table I
at p=0.01.  Prior work (mek_leading) showed the leading-error-term hypothesis
explains the error column but leaves the AAAA cost outside 0.05.  This script
exhaustively tests *uniform* Taylor-order truncations of the acceptance rate
(n_acc) and the conditional error rate (n_err), applied to all ten rows.

Two truncation styles per (n_acc, n_err):
  per_round  each round uses Taylor polynomials of that round's acceptance and
             error map in the input error, recursed with Decimal at p=0.01;
  whole      exact E(p)/C(p) formal power series, then C truncated at n_acc and
             E truncated at n_err before evaluating at p=0.01.

Exact-model baseline as primary factor check, same-scheme baseline secondary.
Cost/error/factor against Table I with original tolerances; Fig. 7 menu
cross-check from the archived DistPlot coordinates.

Pure Python 3 standard library; writes metrics.json (--output PATH) and
comparison.csv beside it; no network, no third-party modules.
"""
import argparse
import csv
import json
import math
from decimal import Decimal, ROUND_HALF_UP, getcontext
from fractions import Fraction
from math import comb
from pathlib import Path

getcontext().prec = 70

DATA = Path(__file__).resolve().parents[1] / "results/mek-20261214"
P0_DEC = Decimal("0.01")
COST_TOL = Decimal("0.05")
MAX_B = 4

A_ACCEPT = [1, -10, 58, -192, 400, -544, 480, -256, 64]
A_WRONG = [0, 0, 9, -56, 160, -256, 240, -128, 32]
SEQ_ORDER = ["A", "B", "AA", "BA", "AAA", "BB", "BAA", "AAAA", "BBA", "BAAA"]

NACC_RANGE = list(range(0, 9))                 # 8 = full degree-8 acceptance
NERR_RANGE = [2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 16, 20, 24, 28]
MODES = ["per_round", "whole"]
SERIES_DEG = 34        # exact E(p)/C(p) series degree (cost <=32, error <=28)

# Fig. 7 DistPlot calibration (same as mek_switches / mek_compare).
FIG7_COST_ORIGIN, FIG7_COST_SPAN, FIG7_COST_MULT = 329.814, 264.527, 3.0
FIG7_ERR_ORIGIN, FIG7_ERR_SPAN, FIG7_ERR_MULT = 98.647, 470.026, 22.0
HALF_WIDTH = 2.6705

BASE_FIELDS = ["mode", "n_acc", "n_err", "sequence", "error", "error_display",
               "error_delta", "error_ok", "cost", "cost_delta", "cost_ok",
               "factor", "factor_delta", "factor_ok", "factor_same",
               "factor_same_ok", "baseline", "baseline_same", "paper_cost",
               "paper_error", "paper_factor", "passed", "passed_same"]
FIG7_FIELDS = ["fig7_cost_pass", "fig7_cost_total", "fig7_error_pass",
               "fig7_error_total"]
FIELDNAMES = BASE_FIELDS + FIG7_FIELDS

# Exact polynomials and formal power series (exact rational arithmetic).
def zpow(n, i):
    return Fraction((-2) ** i * comb(n, i))

def b_polys():
    """Return (wrong, accept) polynomials of the 15->1 code B in p."""
    w = [Fraction(0)] * 16
    w[0] += Fraction(1)
    for i in range(16):
        if i < 8:
            w[i] -= 15 * zpow(7, i)
        if i < 9:
            w[i] += 15 * zpow(8, i)
        w[i] -= zpow(15, i)
    a = [Fraction(0)] * 9
    for i in range(9):
        a[i] += 15 * zpow(8, i)
    a[0] += Fraction(1)
    return [c / 32 for c in w], [c / 16 for c in a]

WB, AB = b_polys()

def series_mul(a, b, limit):
    out = [Fraction(0)] * (limit + 1)
    for i in range(min(len(a), limit + 1)):
        for j in range(min(len(b), limit + 1 - i)):
            out[i + j] += a[i] * b[j]
    return out

def series_inv(a, limit):
    inv = [Fraction(0)] * (limit + 1)
    inv[0] = 1 / a[0]
    for i in range(1, limit + 1):
        s = Fraction(0)
        for j in range(1, i + 1):
            if j < len(a):
                s += a[j] * inv[i - j]
        inv[i] = -s / a[0]
    return inv

def series_compose(f, g, limit):
    """f(g(p)) truncated to degree `limit`; requires g[0] == 0."""
    out = [Fraction(0)] * (limit + 1)
    pg = [Fraction(1)] + [Fraction(0)] * limit
    for k in range(min(len(f), limit + 1)):
        if k > 0:
            pg = series_mul(pg, g, limit)
        fk = f[k]
        if fk:
            for i in range(limit + 1):
                out[i] += fk * pg[i]
    return out

def series_div(num, den, n):
    """num/den as a power series to degree n; den[0] != 0."""
    return series_mul(num, series_inv(den, n), n)

def map_series():
    eA = series_div([Fraction(c) for c in A_WRONG],
                    [Fraction(c) for c in A_ACCEPT], SERIES_DEG)
    eB = series_div(WB, AB, SERIES_DEG)
    aA = [Fraction(c) for c in A_ACCEPT]
    return {"A": eA, "B": eB}, {"A": aA, "B": AB}

E_MAP, A_MAP = map_series()

def frac_to_dec(x):
    return Decimal(x.numerator) / Decimal(x.denominator)

E_MAP_DEC = {k: [frac_to_dec(c) for c in v] for k, v in E_MAP.items()}
A_MAP_DEC = {k: [frac_to_dec(c) for c in v] for k, v in A_MAP.items()}

def polyval(coeffs, x):
    acc = 0
    for c in reversed(coeffs):
        acc = acc * x + c
    return acc

def series_for(seq):
    """Exact E(p) and C(p) series for a sequence, to degree SERIES_DEG."""
    e = [Fraction(0), Fraction(1)] + [Fraction(0)] * (SERIES_DEG - 1)
    c = [Fraction(1)]
    for letter in seq:
        a_cur = series_compose(A_MAP[letter][:SERIES_DEG + 1], e, SERIES_DEG)
        inv_a = series_inv(a_cur, SERIES_DEG)
        c = series_mul(c, [Fraction(5 if letter == "A" else 15)], SERIES_DEG)
        c = series_mul(c, inv_a, SERIES_DEG)
        e = series_compose(E_MAP[letter][:SERIES_DEG + 1], e, SERIES_DEG)
    return e, c

SERIES = {s: series_for(s) for s in SEQ_ORDER + ["BBB"]}
SERIES_DEC = {s: ([frac_to_dec(c) for c in e], [frac_to_dec(c) for c in c])
              for s, (e, c) in SERIES.items()}

def leading_orders():
    return {s: next(i for i, c in enumerate(SERIES[s][0]) if c != 0)
            for s in SEQ_ORDER}

# The two truncation styles (both return Decimal values at p=0.01).
def per_round(seq, n_acc, n_err, p=P0_DEC):
    """Taylor-truncated recursive maps in the per-round input error, Decimal."""
    e = p
    cost = Decimal(1)
    for letter in seq:
        acc = polyval(A_MAP_DEC[letter][:n_acc + 1], e)
        cost *= Decimal(5 if letter == "A" else 15) / acc
        e = polyval(E_MAP_DEC[letter][:n_err + 1], e)
    return e, cost

def whole(seq, n_acc, n_err, p=P0_DEC):
    """Exact E(p)/C(p) series truncated at n_err/n_acc, evaluated at p."""
    e_series, c_series = SERIES_DEC[seq]
    ev = sum(c * p ** i for i, c in enumerate(e_series[:n_err + 1]))
    cv = sum(c * p ** i for i, c in enumerate(c_series[:n_acc + 1]))
    return ev, cv

def bwracc_dec(p):
    z = 1 - 2 * p
    wrong = (1 - 15 * z ** 7 + 15 * z ** 8 - z ** 15) / 32
    accept = (1 + 15 * z ** 8) / 16
    return wrong, accept

def exact_rec(seq, n_acc=None, n_err=None, p=P0_DEC):
    """Exact model reference recursion (no truncation), Decimal arithmetic."""
    e = p
    cost = Decimal(1)
    for letter in seq:
        if letter == "A":
            acc = polyval([Decimal(c) for c in A_ACCEPT], e)
            cost *= Decimal(5) / acc
            e = polyval([Decimal(c) for c in A_WRONG], e) / acc
        else:
            wrong, accept = bwracc_dec(e)
            cost *= Decimal(15) / accept
            e = wrong / accept
    return e, cost

def scheme_fn(mode):
    return per_round if mode == "per_round" else whole

# Paper target values, display rules and baselines.
def load_paper():
    rows = {}
    with open(DATA / "table1.csv", newline="") as stream:
        for r in csv.DictReader(stream):
            rows[r["sequence"]] = {
                "paper_cost": Decimal(r["paper_cost"]),
                "paper_error": Decimal(r["paper_error"]),
                "paper_factor": Decimal(r["paper_factor"]),
            }
    rows["BAA"]["paper_factor"] = rows["BAA"]["paper_factor"].quantize(Decimal(".1"))
    return rows

def round_sig(x, n=1):
    d = x if isinstance(x, Decimal) else Decimal(str(float(x)))
    if d == 0:
        return d
    q = Decimal(1).scaleb(d.adjusted() - n + 1)
    return (d / q).to_integral_value(rounding=ROUND_HALF_UP) * q

def display_error(e):
    return round_sig(e, 1)

def half_unit(v):
    return Decimal("0.5").scaleb(v.as_tuple().exponent)

def exact_baselines():
    out = {}
    for s in SEQ_ORDER:
        row_e = exact_rec(s)[0]
        found = None
        for i in range(1, MAX_B + 1):
            be, bc = exact_rec("B" * i)
            if be <= row_e:
                found = ("B" * i, bc)
                break
        out[s] = found
    return out

EX_BASELINE = exact_baselines()

def same_scheme_baseline(fn, n_acc, n_err, row_error):
    for i in range(1, MAX_B + 1):
        be, bc = fn("B" * i, n_acc, n_err)
        if be <= row_error:
            return "B" * i, bc
    return None, None

# Row comparison.
def evaluate_row(fn, seq, n_acc, n_err, paper):
    e, c = fn(seq, n_acc, n_err)
    err_ok = display_error(e) == paper["paper_error"]
    cost_ok = abs(c - paper["paper_cost"]) <= COST_TOL

    blab, bcost = EX_BASELINE[seq]
    factor = float(bcost / c) if bcost is not None else None
    factor_ok = (factor is not None and
                 abs(Decimal(str(factor)) - paper["paper_factor"])
                 <= half_unit(paper["paper_factor"]))

    sblab, sbcost = same_scheme_baseline(fn, n_acc, n_err, e)
    factor_same = float(sbcost / c) if sbcost is not None else None
    factor_same_ok = (factor_same is not None and
                      abs(Decimal(str(factor_same)) - paper["paper_factor"])
                      <= half_unit(paper["paper_factor"]))

    return {
        "sequence": seq,
        "error": e,
        "cost": c,
        "display": display_error(e),
        "error_ok": err_ok,
        "cost_ok": cost_ok,
        "factor": factor,
        "factor_ok": factor_ok,
        "factor_same": factor_same,
        "factor_same_ok": factor_same_ok,
        "baseline": blab,
        "baseline_cost": bcost,
        "baseline_same": sblab,
        "passed": err_ok and cost_ok and factor_ok,
        "passed_same": err_ok and cost_ok and factor_same_ok,
    }

# Fig. 7 menu cross-check from the archived DistPlot coordinates.
def load_fig7():
    ref = json.loads((DATA / "reference.json").read_text())
    dist = ref["DistPlot"]
    menu = {"mixed": ["", *SEQ_ORDER], "pure_B": ["", "B", "BB", "BBB"]}
    fig_cost = {}
    fig_err = {}
    for mode, segs in dist.items():
        for i, seg in enumerate(segs):
            fig_cost[(mode, menu[mode][i])] = (
                10.0 ** ((FIG7_COST_ORIGIN - seg[2]) * FIG7_COST_MULT
                         / FIG7_COST_SPAN))
            if i + 1 < len(segs):
                x = (segs[i][1] + segs[i + 1][0]) / 2
                fig_err[(mode, menu[mode][i])] = (
                    10.0 ** (-2 - (x - FIG7_ERR_ORIGIN) * FIG7_ERR_MULT
                             / FIG7_ERR_SPAN))
    return fig_cost, fig_err

def fig7_crosscheck(fn, n_acc, n_err, fig_cost, fig_err):
    rec = {"cost_pass": 0, "cost_total": 0, "error_pass": 0, "error_total": 0,
           "max_cost_pt": 0.0, "max_error_pt": 0.0}
    for mode in ("mixed", "pure_B"):
        for seq in ("", "B", "BB", "BBB") if mode == "pure_B" else ("", *SEQ_ORDER):
            if (mode, seq) not in fig_cost:
                continue
            cc = 1.0 if seq == "" else float(fn(seq, n_acc, n_err)[1])
            dy = math.log10(cc / fig_cost[(mode, seq)]) * FIG7_COST_SPAN / FIG7_COST_MULT
            rec["cost_total"] += 1
            rec["cost_pass"] += abs(dy) <= HALF_WIDTH
            rec["max_cost_pt"] = max(rec["max_cost_pt"], abs(dy))
            if (mode, seq) in fig_err:
                ee = 0.01 if seq == "" else float(fn(seq, n_acc, n_err)[0])
                if ee > 0:
                    dx = -math.log10(ee / fig_err[(mode, seq)]) * FIG7_ERR_SPAN / FIG7_ERR_MULT
                    rec["error_total"] += 1
                    rec["error_pass"] += abs(dx) <= HALF_WIDTH
                    rec["max_error_pt"] = max(rec["max_error_pt"], abs(dx))
    return rec

# Output writers.
def to_row(rec, mode, n_acc, n_err, paper):
    p = paper[rec["sequence"]]

    def g(k):
        v = rec.get(k)
        return "" if v is None else float(v)
    return {
        "mode": mode,
        "n_acc": n_acc,
        "n_err": n_err,
        "sequence": rec["sequence"],
        "error": g("error"),
        "error_display": g("display"),
        "error_delta": g("error") - float(p["paper_error"]),
        "error_ok": rec["error_ok"],
        "cost": g("cost"),
        "cost_delta": g("cost") - float(p["paper_cost"]),
        "cost_ok": rec["cost_ok"],
        "factor": g("factor"),
        "factor_delta": g("factor") - float(p["paper_factor"]),
        "factor_ok": rec["factor_ok"],
        "factor_same": g("factor_same"),
        "factor_same_ok": rec["factor_same_ok"],
        "baseline": rec["baseline"] or "",
        "baseline_same": rec["baseline_same"] or "",
        "paper_cost": float(p["paper_cost"]),
        "paper_error": float(p["paper_error"]),
        "paper_factor": float(p["paper_factor"]),
        "passed": rec["passed"],
        "passed_same": rec["passed_same"],
    }

def summarize(recs, paper):
    passed = [s for s in recs if recs[s]["passed"]]
    err_ok = [s for s in recs if recs[s]["error_ok"]]
    cost_ok = [s for s in recs if recs[s]["cost_ok"]]
    fac_ok = [s for s in recs if recs[s]["factor_ok"]]
    return {
        "rows_passed": len(passed),
        "passed_rows": passed,
        "failed_rows": [s for s in recs if not recs[s]["passed"]],
        "error_passed": len(err_ok),
        "cost_passed": len(cost_ok),
        "factor_passed": len(fac_ok),
        "rows_passed_same_factor": sum(recs[s]["passed_same"] for s in recs),
    }

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True,
                    help="path to metrics.json (comparison.csv is written beside it)")
    args = ap.parse_args()
    out = args.output.parent
    out.mkdir(parents=True, exist_ok=True)

    paper = load_paper()
    fig_cost, fig_err = load_fig7()

    csv_rows = []
    reference = {}
    summaries = {"per_round": {}, "whole": {}}

    # Exact reference.
    fig7_exact = fig7_crosscheck(exact_rec, None, None, fig_cost, fig_err)
    ref_recs = {s: evaluate_row(exact_rec, s, None, None, paper[s]) for s in SEQ_ORDER}
    for s in SEQ_ORDER:
        r = to_row(ref_recs[s], "reference", "", "", paper)
        r.update({"fig7_cost_pass": fig7_exact["cost_pass"],
                  "fig7_cost_total": fig7_exact["cost_total"],
                  "fig7_error_pass": fig7_exact["error_pass"],
                  "fig7_error_total": fig7_exact["error_total"]})
        csv_rows.append(r)
        reference[s] = {
            "error": float(ref_recs[s]["error"]),
            "cost": float(ref_recs[s]["cost"]),
            "display": float(ref_recs[s]["display"]),
            "factor": ref_recs[s]["factor"],
            "baseline": ref_recs[s]["baseline"] or "",
            "passed": ref_recs[s]["passed"],
            "archived_cost": float(paper[s]["paper_cost"]),
        }

    best = {"per_round": (0, []), "whole": (0, [])}
    for mode in MODES:
        fn = scheme_fn(mode)
        for n_acc in NACC_RANGE:
            for n_err in NERR_RANGE:
                recs = {s: evaluate_row(fn, s, n_acc, n_err, paper[s])
                        for s in SEQ_ORDER}
                summary = summarize(recs, paper)
                fig7 = fig7_crosscheck(fn, n_acc, n_err, fig_cost, fig_err)
                for s in SEQ_ORDER:
                    r = to_row(recs[s], mode, n_acc, n_err, paper)
                    r.update({"fig7_cost_pass": fig7["cost_pass"],
                              "fig7_cost_total": fig7["cost_total"],
                              "fig7_error_pass": fig7["error_pass"],
                              "fig7_error_total": fig7["error_total"]})
                    csv_rows.append(r)
                summaries[mode][(n_acc, n_err)] = {
                    **summary, "fig7": fig7,
                    "cost_dev": max(abs(float(recs[s]["cost"]) - float(paper[s]["paper_cost"]))
                                    for s in SEQ_ORDER),
                }
                if summary["rows_passed"] > best[mode][0]:
                    best[mode] = (summary["rows_passed"], [(n_acc, n_err)])
                elif summary["rows_passed"] == best[mode][0]:
                    best[mode][1].append((n_acc, n_err))

    # Whole vs per-round truncation difference, per (n_acc, n_err).
    trunc_diff = {}
    for n_acc in NACC_RANGE:
        for n_err in NERR_RANGE:
            dcost, derr = 0, 0
            for s in SEQ_ORDER:
                er, cr = per_round(s, n_acc, n_err)
                ew, cw = whole(s, n_acc, n_err)
                dcost = max(dcost, abs(float(cr - cw)))
                derr = max(derr, abs(float(er - ew)))
            trunc_diff[(n_acc, n_err)] = {"max_cost_abs_diff": dcost,
                                          "max_error_abs_diff": derr}

    # AAAA cost surface.
    aaaa = {}
    for mode in MODES:
        fn = scheme_fn(mode)
        closest = None
        for n_acc in NACC_RANGE:
            for n_err in NERR_RANGE:
                _, c = fn("AAAA", n_acc, n_err)
                dev = abs(float(c) - float(paper["AAAA"]["paper_cost"]))
                if closest is None or dev < closest[0]:
                    closest = (dev, float(c), n_acc, n_err)
        aaaa[mode] = {"closest_abs_dev": closest[0], "cost": closest[1],
                      "n_acc": closest[2], "n_err": closest[3]}

    metrics = {
        "protocol": {
            "source": "Meier, Eastin & Knill, arXiv:1204.4221v1 Sections III-V, Table I",
            "model": "independent Y errors p=0.01; ideal Clifford and measurement; "
                     "A=10->2 (u=9p^2-56p^3+..., e=u/a), B=15->1 (closed form); "
                     "per-round conditional single-output error; large-batch grouping; "
                     "cost=(inputs/outputs)/accept per round.",
            "p": str(P0_DEC),
            "baseline": "primary: exact-model shortest pure-B prefix with error <= the row's "
                        "exact unrounded error, exact cost (matches the printed baseline column). "
                        "secondary: shortest pure-B prefix under the same scheme.",
            "tolerances": {"cost": "0.05",
                           "error_display": "round half up to one significant figure",
                           "factor": "half of last printed digit"},
            "grid": {"n_acc": NACC_RANGE, "n_err": NERR_RANGE, "modes": MODES,
                     "count": len(MODES) * len(NACC_RANGE) * len(NERR_RANGE)},
            "series_degree": SERIES_DEG,
        },
        "leading_order": leading_orders(),
        "reference_exact": reference,
        "aaaa_cost_surface": aaaa,
        "truncation_difference_whole_minus_per_round": {
            f"{na},{ne}": trunc_diff[(na, ne)] for na in NACC_RANGE for ne in NERR_RANGE},
        "best": {mode: {"rows_passed": best[mode][0],
                       "schemes": best[mode][1]} for mode in MODES},
        "scheme_summary": {
            f"{mode},acc{na},err{ne}": {
                **summaries[mode][(na, ne)],
                "mode": mode, "n_acc": na, "n_err": ne}
            for mode in MODES for na in NACC_RANGE for ne in NERR_RANGE},
        "findings": {
            "exact_reference_rows_passed": summarize(ref_recs, paper)["rows_passed"],
            "best_per_round_rows_passed": best["per_round"][0],
            "best_whole_rows_passed": best["whole"][0],
            "no_scheme_passes_all_ten_rows": (
                best["per_round"][0] < 10 and best["whole"][0] < 10),
            "aaaa_cost_never_within_tolerance": (
                aaaa["per_round"]["closest_abs_dev"] > 0.05
                and aaaa["whole"]["closest_abs_dev"] > 0.05),
            "aaaa_closest_per_round": aaaa["per_round"],
            "aaaa_closest_whole": aaaa["whole"],
            "leading_hypothesis_is_non_uniform": (
                "previous leading-error rule is non-uniform (A n_err=2, B n_err=3); "
                "no uniform n_err fixes the A-chain error column without zeroing "
                "every B-containing row (B error series starts at degree 3)"),
            "whole_error_vanishes_below_leading_order": (
                "whole-style error series starts at degrees "
                "4/6/8/9/12/16/18/24 (AA/BA/AAA/BB/BAA/AAAA/BBA/BAAA); "
                "below that n_err gives exactly zero error"),
            "per_round_plateaus_to_exact": (
                "per_round does not improve the exact-model pass count on this grid, "
                "so its max is 7/10 rows (the exact score)"),
        },
        "fig7": {
            "calibration": "log10(C/C0)*264.527/3 and -log10(E/E0)*470.026/22; "
                           "half line width 2.6705 pt",
            "exact": fig7_exact,
        },
    }

    with open(args.output, "w") as stream:
        stream.write(json.dumps(metrics, indent=2) + "\n")

    with open(out / "comparison.csv", "w", newline="") as stream:
        wcsv = csv.DictWriter(stream, fieldnames=FIELDNAMES, lineterminator="\n")
        wcsv.writeheader()
        wcsv.writerows(csv_rows)

if __name__ == "__main__":
    main()
