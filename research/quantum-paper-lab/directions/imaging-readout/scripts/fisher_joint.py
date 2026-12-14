#!/usr/bin/env python3
"""Joint diagnostic of the two SN paper fits for arXiv:2409.16856v1 (p. 5, Fig. 5).

The earlier ``fisher_curves.py`` comparison showed, for every dose k = 1..240 e-,
that the local SN occupied variance bounds (crb and "known" variants) are below
the paper variance fit ``V_p(k) = 4.183*k**0.896 + 31.618`` and that the local
Gaussian intersection thresholds are below the paper threshold fit
``T_p(k) = 0.391*k**0.951 + 2.160``.  That left the Fig. 5 gap unexplained.

This script treats the two paper fits as one joint statement of an equal-prior
Gaussian classification model ``N(0, v0)`` (empty) vs ``N(k, V_p)`` (occupied)
whose single threshold is ``t = T_p``, and back-calculates the empty-site
variance ``v0`` that makes ``t`` a density-equality point:

  (1/sqrt(v0)) exp(-t^2/(2 v0)) = (1/sqrt(V_p)) exp(-(t-k)^2/(2 V_p))
  <=>  log(y) + 1/y = log(V_p/t^2) + (t-k)^2/V_p,   y = v0/t^2.

The right-hand side ``C`` determines the case:

  * C  <  1        -> no positive empty variance realises t in this model;
  * C  ~  1        -> double root  v0 = t^2;
  * C  >  1        -> two positive branches  v0_low < t^2 < v0_high.

For every dose and branch the script then checks whether ``t = T_p`` is the
optimal *single* threshold of that model (the candidate that minimises
(FP + FN) / 2 over all density-equality roots and the always-empty /
always-occupied limits), records the other density-equality root, compares the
back-calculated branches point-by-point with the archived SN empty-site CRB and
known variances, and separately evaluates the "replace only the occupied
variance" prediction ``t_pred`` obtained from the archived empty variance plus
the paper occupied variance fit.

None of this changes the threshold, tunes parameters, or asserts that the two
paper fits should be mutually consistent: at doses where no solution exists that
inconsistency is reported as such.  The diagnostic is a Gaussian-classifier
interpretation. A separate comparison uses all visible colored markers of Fig. 5.

Agreed scope
  metrics : back-calculated empty variance branches from the two paper fits,
            optimal-single-threshold check, branch-vs-archived-empty comparison,
            and the replace-occupied-variance prediction, for all 240 doses;
  baseline: paper fits ``V_p`` and ``T_p`` and the archived ``author-fisher-
            refined`` variances (crb + known);
  tolerance: solution cases use |C - 1| <= 1e-12; the optimality check uses a
            relative threshold tolerance 1e-6 (abs 1e-9); otherwise all values
            are reported numerically, not judged reproduced;
  budget  : 240 doses, one deterministic pass, no resampling, no training,
            Python standard library only;
  selection: every dose; each dose contributes its two branches (or the
            no-solution / double-root case).

Usage (run from the direction directory):
  python3 -B scripts/fisher_joint.py --output results/fisher-joint-20261215/metrics.json
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import NormalDist

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_METRICS = ROOT / "results/author-fisher-refined-20261102/metrics.json"

PAPER_VARIANCE_FIT = "4.183*k**0.896 + 31.618"
PAPER_THRESHOLD_FIT = "0.391*k**0.951 + 2.160"

CASE_TOLERANCE = 1e-12           # |C - 1| below this is treated as a double root
OPT_ATOL = 1e-9                  # absolute threshold tolerance for the optimality check
OPT_RTOL = 1e-6                  # relative threshold tolerance for the optimality check


def paper_variance_fit(k: float) -> float:
    return 4.183 * k ** 0.896 + 31.618


def paper_threshold_fit(k: float) -> float:
    return 0.391 * k ** 0.951 + 2.160


def tail_probability(x: float, variance: float) -> float:
    """Q(x/sqrt(v)) = 0.5*erfc(x/sqrt(2v)) for N(0, v)."""
    return 0.5 * math.erfc(x / math.sqrt(2.0 * variance))


def log_tail(x: float) -> float:
    """log Q(x) for a standard normal, underflow-safe for large positive x."""
    if x < 0.0:
        return math.log(max(0.5 * math.erfc(x / math.sqrt(2.0)), 1e-300))
    z = x / math.sqrt(2.0)
    e = math.erfc(z)
    if e > 0.0:
        return math.log(0.5 * e)
    # Asymptotic series for erfc(z), z large: exp(-z^2)/(z sqrt(pi)) * (1 - 1/(2z^2) + 3/(4z^4) - ...)
    z2 = z * z
    series = 1.0 - 0.5 / z2 + 0.75 / z2 ** 2 - 1.875 / z2 ** 3
    if series <= 0.0:
        series = 1.0
    return -z2 - math.log(z) - 0.5 * math.log(math.pi) + math.log(series)


def _logsumexp(a: float, b: float) -> float:
    m = a if a >= b else b
    return m + math.log(math.exp(a - m) + math.exp(b - m))


def _H(y: float) -> float:
    return math.log(y) + 1.0 / y


def _solve_left(c: float) -> float:
    """Solve log(y) + 1/y = c for y in (0, 1]; H strictly decreasing there."""
    hi = 1.0
    lo = 1.0
    while _H(lo) <= c:
        lo *= 0.5
        if lo < 1e-300:
            raise FloatingPointError("low-branch bracket underflow")
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if _H(mid) > c:
            lo = mid
        else:
            hi = mid
        if (hi - lo) <= 2e-15 * abs(mid):
            break
    return 0.5 * (lo + hi)


def _solve_right(c: float) -> float:
    """Solve log(y) + 1/y = c for y in [1, inf); H strictly increasing there."""
    lo = 1.0
    hi = 2.0
    while _H(hi) <= c:
        hi *= 2.0
        if hi > 1e300:
            raise FloatingPointError("high-branch bracket overflow")
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if _H(mid) < c:
            lo = mid
        else:
            hi = mid
        if (hi - lo) <= 2e-15 * max(abs(mid), 1.0):
            break
    return 0.5 * (lo + hi)


def back_calculate_empty_variance(mean: float, occupied_variance: float,
                                  threshold: float) -> dict:
    """Return the empty variances that make *threshold* a density-equality point.

    Cases: ``no_solution`` (no positive v0), ``double_root`` (v0 = t^2),
    ``two_roots`` (v0_low < t^2 < v0_high).  ``branches`` holds the positive
    v0 values in increasing order ([] / [t^2] / [v0_low, v0_high]).
    """
    if mean <= 0 or occupied_variance <= 0 or threshold <= 0:
        raise ValueError("mean, occupied variance and threshold must be positive")
    t2 = threshold * threshold
    r = occupied_variance / t2
    alpha = (threshold - mean) ** 2 / occupied_variance
    c = math.log(r) + alpha
    if c < 1.0 - CASE_TOLERANCE:
        return {"c": c, "status": "no_solution", "branches": []}
    if c <= 1.0 + CASE_TOLERANCE:
        return {"c": c, "status": "double_root", "branches": [t2]}
    y_low = _solve_left(c)
    y_high = _solve_right(c)
    return {"c": c, "status": "two_roots",
            "branches": [y_low * t2, y_high * t2]}


def _density_roots(mean: float, v0: float, v1: float) -> list:
    """Real thresholds where the N(0,v0) and N(mean,v1) densities are equal."""
    a = 1.0 / v0 - 1.0 / v1
    b = 2.0 * mean / v1
    c = -mean * mean / v1 - math.log(v1 / v0)
    scale = max(1.0 / v0, 1.0 / v1)
    if abs(a) < 1e-14 * scale:
        return [-c / b] if abs(b) > 1e-300 else []
    disc = b * b - 4.0 * a * c
    if disc < 0.0:
        return []
    if disc == 0.0:
        return [-b / (2.0 * a)]
    s = math.sqrt(disc)
    if b >= 0.0:
        q = -0.5 * (b + s)
    else:
        q = -0.5 * (b - s)
    if abs(q) > 0.0:
        return [q / a, c / q]
    return [(-b - s) / (2.0 * a), (-b + s) / (2.0 * a)]


def optimal_single_threshold(mean: float, v0: float, v1: float) -> dict:
    """Best single threshold for equal-prior N(0,v0) vs N(mean,v1).

    Candidates are all real density-equality roots plus the always-empty
    (threshold +inf) and always-occupied (threshold -inf) limits.  The
    minimiser of (FP + FN) / 2 is kept; exact double ties are broken by a
    log-space error estimate so that exponentially small tails are handled
    without underflowing to zero.
    """
    roots = _density_roots(mean, v0, v1)
    candidates = []
    # (+inf, always empty) and (-inf, always occupied)
    candidates.append((float("inf"), 0.0, 1.0))
    candidates.append((float("-inf"), 1.0, 0.0))
    seen = set()
    for t in roots:
        if not math.isfinite(t):
            continue
        fp = tail_probability(t, v0)
        fn = tail_probability(mean - t, v1)
        key = round(t, 12)
        if key in seen:
            continue
        seen.add(key)
        candidates.append((t, fp, fn))
    best_t, best_fp, best_fn = candidates[0]
    best_ep = 0.5 * (best_fp + best_fn)
    best_log = math.log(0.5)
    for t, fp, fn in candidates[1:]:
        ep = 0.5 * (fp + fn)
        if t == math.inf or t == -math.inf:
            logep = math.log(0.5)
        else:
            logep = -math.log(2.0) + _logsumexp(
                log_tail(t / math.sqrt(v0)), log_tail((mean - t) / math.sqrt(v1)))
        if (ep, logep) < (best_ep, best_log):
            best_t, best_fp, best_fn, best_ep, best_log = t, fp, fn, ep, logep
    return {"threshold": best_t if math.isfinite(best_t) else None,
            "fp": best_fp, "fn": best_fn, "equal_prior_error": best_ep,
            "roots": roots}


def _paper_single_row(k: float, v0_crb: float, v0_known: float,
                      v1_crb: float, v1_known: float) -> dict:
    """Evaluate the joint diagnostic for one dose."""
    vp = paper_variance_fit(k)
    tp = paper_threshold_fit(k)
    back = back_calculate_empty_variance(k, vp, tp)
    status = back["status"]
    branches = back["branches"]  # increasing order (low, high)
    row = {"dose": k,
           "paper_variance_fit": vp,
           "paper_threshold_fit": tp,
           "v0_crb": v0_crb,
           "v0_known": v0_known,
           "v1_crb": v1_crb,
           "v1_known": v1_known,
           "case": status,
           "c_value": back["c"],
           "v0_low": branches[0] if len(branches) >= 1 else None,
           "v0_high": branches[1] if len(branches) >= 2 else
           (branches[0] if len(branches) == 1 else None)}

    def analyse(v0):
        opt = optimal_single_threshold(k, v0, vp)
        t_opt = opt["threshold"]
        is_opt = bool(t_opt is not None
                      and abs(t_opt - tp) <= OPT_ATOL + OPT_RTOL * abs(tp))
        other = [t for t in opt["roots"] if math.isfinite(t)
                 and abs(t - tp) > OPT_ATOL + OPT_RTOL * abs(tp)]
        return {"t_opt": t_opt, "is_opt": is_opt,
                "second_root": other[0] if other else None}

    if status == "no_solution":
        low = {"t_opt": None, "is_opt": False, "second_root": None}
        high = {"t_opt": None, "is_opt": False, "second_root": None}
    elif status == "double_root":
        low = analyse(branches[0])
        high = dict(low)
    else:
        low = analyse(branches[0])
        high = analyse(branches[1])

    row["t_opt_low"] = low["t_opt"]
    row["is_opt_low"] = 1 if low["is_opt"] else 0
    row["second_root_low"] = low["second_root"]
    row["t_opt_high"] = high["t_opt"]
    row["is_opt_high"] = 1 if high["is_opt"] else 0
    row["second_root_high"] = high["second_root"]

    # Branch-vs-archived empty variance point-by-point comparisons.
    def ratio(v0, archived):
        return v0 / archived if v0 is not None and archived else None

    row["v0_low_over_crb"] = ratio(row["v0_low"], v0_crb)
    row["v0_low_over_known"] = ratio(row["v0_low"], v0_known)
    row["v0_high_over_crb"] = ratio(row["v0_high"], v0_crb)
    row["v0_high_over_known"] = ratio(row["v0_high"], v0_known)

    # "Replace only the occupied variance" prediction.
    pred_crb = optimal_single_threshold(k, v0_crb, vp)
    pred_known = optimal_single_threshold(k, v0_known, vp)
    t_pred_crb = pred_crb["threshold"]
    t_pred_known = pred_known["threshold"]
    t_local_crb = optimal_single_threshold(k, v0_crb, v1_crb)["threshold"]
    t_local_known = optimal_single_threshold(k, v0_known, v1_known)["threshold"]
    row["t_pred_crb"] = t_pred_crb
    row["t_pred_known"] = t_pred_known
    row["t_local_crb"] = t_local_crb
    row["t_local_known"] = t_local_known
    row["diff_t_pred_crb"] = (t_pred_crb - tp) if t_pred_crb is not None else None
    row["rel_t_pred_crb"] = ((t_pred_crb - tp) / tp
                             if t_pred_crb is not None else None)
    row["diff_t_pred_known"] = (t_pred_known - tp) if t_pred_known is not None else None
    row["rel_t_pred_known"] = ((t_pred_known - tp) / tp
                               if t_pred_known is not None else None)
    row["diff_t_pred_crb_local"] = (t_pred_crb - t_local_crb
                                    if t_pred_crb is not None and t_local_crb is not None else None)
    row["diff_t_pred_known_local"] = (t_pred_known - t_local_known
                                      if t_pred_known is not None and t_local_known is not None else None)
    return row


def build(records) -> tuple:
    """Return (rows, summary) for the 240 doses of the SN neighbourhood."""
    by = {(x["neighborhood"], x["occupied"], x["dose_e"]): x for x in records}
    doses = sorted({x["dose_e"] for x in records
                    if x["neighborhood"] == "SN" and x["occupied"] == 1})
    rows = []
    cases = {"no_solution": 0, "double_root": 0, "two_roots": 0}
    opt_count = {"low": 0, "low_not": 0, "high": 0, "high_not": 0}
    no_solution_doses = []
    ratio_stats = {}
    pred_stats = {}

    def track(values, arr):
        for k, v in values:
            if v is None:
                continue
            if arr["max"] is None or v > arr["max"]:
                arr["max"], arr["max_dose"] = v, k
            if arr["min"] is None or v < arr["min"]:
                arr["min"], arr["min_dose"] = v, k

    def unbounded():
        return {"min": None, "min_dose": None, "max": None, "max_dose": None}

    for col in ("v0_low_over_crb", "v0_low_over_known",
                "v0_high_over_crb", "v0_high_over_known"):
        ratio_stats[col] = unbounded()
    for col in ("abs_rel_pred_crb", "abs_rel_pred_known",
                "abs_diff_pred_crb_local", "abs_diff_pred_known_local"):
        pred_stats[col] = unbounded()

    for k in doses:
        empty = by[("SN", 0, k)]
        full = by[("SN", 1, k)]
        row = _paper_single_row(k, empty["crb_variance_e2"],
                                empty["known_other_amplitudes_variance_e2"],
                                full["crb_variance_e2"],
                                full["known_other_amplitudes_variance_e2"])
        rows.append(row)
        cases[row["case"]] += 1
        if row["case"] == "no_solution":
            no_solution_doses.append(k)
        for col in ("v0_low_over_crb", "v0_low_over_known",
                    "v0_high_over_crb", "v0_high_over_known"):
            track([(k, row[col])], ratio_stats[col])
        track([(k, abs(row["rel_t_pred_crb"])) if row["rel_t_pred_crb"] is not None else (k, None)],
              pred_stats["abs_rel_pred_crb"])
        track([(k, abs(row["rel_t_pred_known"])) if row["rel_t_pred_known"] is not None else (k, None)],
              pred_stats["abs_rel_pred_known"])
        track([(k, abs(row["diff_t_pred_crb_local"])) if row["diff_t_pred_crb_local"] is not None else (k, None)],
              pred_stats["abs_diff_pred_crb_local"])
        track([(k, abs(row["diff_t_pred_known_local"])) if row["diff_t_pred_known_local"] is not None else (k, None)],
              pred_stats["abs_diff_pred_known_local"])
        if row["case"] == "two_roots":
            if row["is_opt_low"]:
                opt_count["low"] += 1
            else:
                opt_count["low_not"] += 1
            if row["is_opt_high"]:
                opt_count["high"] += 1
            else:
                opt_count["high_not"] += 1

    summary = {
        "case_counts": cases,
        "no_solution_doses": no_solution_doses,
        "optimal_single_threshold": opt_count,
        "back_calculated_v0_vs_archived_empty": ratio_stats,
        "replace_occupied_variance": pred_stats,
    }
    return rows, summary


# arXiv:2409.16856v1, p. 5, Fig. 5. Poppler SVG path coordinates, in pt.
# The final NN false positive point is below the clipping rectangle.
X_PT = (23.323844, 46.648062, 69.972281, 93.296500, 116.616812, 139.941031, 163.265250, 186.589469)
DEPTH_PT = {
    "NN": {"fp": (30.042969, 50.058594, 72.699219, 97.316406, 123.578125, 151.230469, 180.019531),
           "fn": (20.902344, 39.800781, 61.523437, 85.414062, 111.070312, 138.214844, 166.558594, 195.917969)},
    "SN": {"fp": (27.886719, 43.691406, 60.410156, 77.882812, 95.867187, 114.343750, 133.179687, 152.363281),
           "fn": (19.746094, 35.144531, 51.605469, 68.796875, 86.597656, 104.867187, 123.578125, 142.632812)},
    "AN": {"fp": (26.640625, 40.511719, 54.890625, 69.695312, 84.820312, 100.234375, 115.843750, 131.683594),
           "fn": (19.031250, 32.820312, 47.050781, 61.746094, 76.746094, 92.058594, 107.617187, 123.347656)},
}
DECADE_PT = (197.742187 - 28.25) / 6
HALF_WIDTH_PT = 0.3985 / 2


def figure5(records):
    """Forward estimates use only archived variances and the read-off dose."""
    by = {(r["neighborhood"], r["occupied"], r["dose_e"]): r for r in records}
    rows = []
    inverse = []
    for group, traces in DEPTH_PT.items():
        for i, x in enumerate(X_PT):
            k = 120 * (x + 0.000375) / (194.273062 + 0.000375)
            lo = math.floor(k)
            def interpolate(j, field):
                a = by[group, j, lo][field]
                return a + (k - lo) * (by[group, j, lo + 1][field] - a)

            predictions = {}
            for key, field in (("crb", "crb_variance_e2"), ("known", "known_other_amplitudes_variance_e2")):
                predictions[key] = optimal_single_threshold(k, interpolate(0, field), interpolate(1, field))
            paper = {}
            for kind, series in traces.items():
                if i >= len(series):
                    continue
                p = paper[kind] = 10**(-1 - (series[i] - 28.25) / DECADE_PT)
                row = dict(neighborhood=group, dose=k, rate=kind, paper=p)
                rates = {key: est[kind] for key, est in predictions.items()}
                if group == "SN" and kind == "fn":
                    rates["fit"] = tail_probability(k - paper_threshold_fit(k), paper_variance_fit(k))
                for key, prob in rates.items():
                    dy = DECADE_PT * math.log10(prob / p)
                    row[key] = dict(rate=prob, difference=prob - p, offset_pt=dy,
                                    within_half_width=abs(dy) <= HALF_WIDTH_PT)
                rows.append(row)
            if len(paper) == 2:
                # With equal densities at the threshold the two tail areas
                # determine both sigmas. Do not reuse them for prediction.
                z0, z1 = (-NormalDist().inv_cdf(paper[key]) for key in ("fp", "fn"))
                ratio = math.exp((z0*z0 - z1*z1) / 2)
                sigma0 = k / (z0 + z1 * ratio)
                inverse.append(dict(neighborhood=group, dose=k, threshold=z0*sigma0,
                                    v0=sigma0**2, v1=(sigma0*ratio)**2,
                                    v0_crb=interpolate(0, "crb_variance_e2"),
                                    v1_crb=interpolate(1, "crb_variance_e2")))
    counts = {key: sum(r[key]["within_half_width"] for r in rows if key in r)
              for key in ("crb", "known", "fit")}
    return dict(half_width_pt=HALF_WIDTH_PT, hits=counts, points=rows, inferred=inverse)


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--metrics", type=Path, default=DEFAULT_METRICS,
                        help="input metrics.json (default: "
                             "results/author-fisher-refined-20261102/metrics.json)")
    parser.add_argument("--output", type=Path, required=True,
                        help="output metrics.json path; comparison.csv is written next to it")
    args = parser.parse_args(argv)

    def resolve(p: Path) -> Path:
        return p if p.is_absolute() else ROOT / p

    metrics_path = resolve(args.metrics)
    out_path = resolve(args.output)
    if metrics_path.resolve() == out_path.resolve():
        raise ValueError("output cannot overwrite source metrics")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    input_sha = hashlib.sha256(metrics_path.read_bytes()).hexdigest()
    metrics = json.loads(metrics_path.read_text(encoding="utf8"))
    records = metrics["records"]

    rows, summary = build(records)

    payload = {
        "paper_reproduced": False,
        "paper": "https://arxiv.org/html/2409.16856v1",
        "scope": ("All 240 SN doses of results/author-fisher-refined-20261102/"
                  "metrics.json: back-calculate the equal-prior Gaussian empty "
                  "variance implied by the paper variance fit (occupied) and the "
                  "paper threshold fit, for every dose; check whether the paper "
                  "threshold is the optimal single threshold of each branch; "
                  "compare branches with the archived empty-site crb and known "
                  "variances; separately predict the threshold when only the "
                  "occupied variance is replaced by the paper fit.  Gaussian "
                  "classes are an extra assumption; this does not replace the "
                  "discrete Fig. 5 error curve. The figure5 field separately compares visible FP/FN markers."),
        "input": str(metrics_path.relative_to(ROOT)),
        "input_sha256": input_sha,
        "paper_fits": {"variance_e2": PAPER_VARIANCE_FIT,
                       "threshold_e": PAPER_THRESHOLD_FIT},
        "model": ("equal-prior Gaussian classes N(0, v0) empty and N(k, V_p) "
                  "occupied with single threshold t = T_p; v0 back-calculated "
                  "from log(y) + 1/y = log(V_p/t^2) + (t-k)^2/V_p, y = v0/t^2"),
        "tolerances": {"case_boundary": CASE_TOLERANCE,
                       "optimality_atol": OPT_ATOL, "optimality_rtol": OPT_RTOL},
        "selection": "all 240 doses; branches : no-solution / double-root / two-roots",
        "summary": summary,
        "record_count": len(rows),
        "figure5": figure5(records),
    }
    out_path.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n",
                        encoding="utf8")

    fieldnames = list(rows[0].keys())
    with out_path.with_name("comparison.csv").open("w", newline="",
                                                   encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    print(json.dumps({"paper_reproduced": False,
                      "record_count": len(rows),
        "figure5": figure5(records),
                      "case_counts": summary["case_counts"],
                      "no_solution_doses": summary["no_solution_doses"],
                      "optimal_single_threshold": summary["optimal_single_threshold"],
                      "back_calculated_v0_vs_archived_empty": summary["back_calculated_v0_vs_archived_empty"],
                      "replace_occupied_variance": summary["replace_occupied_variance"]},
                     indent=2, allow_nan=False), flush=True)


if __name__ == "__main__":
    main()
