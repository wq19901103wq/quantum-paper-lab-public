#!/usr/bin/env python3
"""Independent comparison of the two paper fits for arXiv:2409.16856v1 (p. 5, Fig. 5 and text before Eq. 10).

Input: ``results/author-fisher-refined-20261102/metrics.json``, produced offline
by ``scripts/atom_fisher.py`` with the public camera configuration (gain = 0.11
e-/ADU, readout sigma = 4 ADU, background = 0.216 e-/px/s).  That file stores,
for every dose k = 1..240 e- and neighbourhood NN/SN/AN, the empty- and
occupied-site amplitude variance lower bounds of two kinds:

  * crb    -> ``crb_variance_e2``                     (25 unknown amplitudes)
  * known  -> ``known_other_amplitudes_variance_e2``  (only the centre unknown)

This script does not rebuild the Fisher matrices.  It starts from those stored
variances and, for every dose, independently:

  1. solves the equal-prior Gaussian intersection N(0, v0) vs N(k, v1) for both
     variance kinds and keeps the threshold minimising (FP + FN) / 2, where
     FP = Q(t / sqrt(v0)) and FN = Phi((t - k) / sqrt(v1));
  2. verifies the CRB-kind result against the ``gaussian_classification`` values
     already stored by the original script (neighbourhoods NN, SN, AN); the two
     calculations must agree to 1e-9 absolute;
  3. compares the SN occupied variance and the SN intersection threshold with
     the two paper fits
        V_paper(k) = 4.183*k**0.896 + 31.618,
        T_paper(k) = 0.391*k**0.951 + 2.160,
     and records how the difference evolves with dose;
  4. evaluates the change in conditional FP/FN when the paper threshold fit, or
     the threshold implied by the paper variance fit, is used instead of the
     local optimum.

The Gaussian classification is an additional modelling assumption; it is NOT a
CR bound that holds for every detector.  ``paper_reproduced`` is false: the
public camera configuration is not confirmed to be the configuration behind the
paper figures.  Only the Python standard library is used, the output is
deterministic, and no network access is made.

Agreed scope of this comparison
  metrics : local SN occupied variance (crb and known) and Gaussian intersection
            threshold, conditional FP/FN, versus the two paper fit curves;
  baseline: the two paper fit formulas and the stored ``gaussian_classification``
            of the input file;
  tolerance: 1e-9 absolute for the original-implementation verification; the
            paper-fit curves are reported as a comparison and are not judged
            reproduced;
  budget  : all 240 doses, one deterministic pass, no resampling, no training;
  selection: every dose is included; the intersection search also considers the
            always-empty / always-occupied limits.

Usage (run from the direction directory):
  python3 scripts/fisher_curves.py --output results/fisher-curves-20261215/metrics.json
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_METRICS = ROOT / "results/author-fisher-refined-20261102/metrics.json"
DEFAULT_RUN = ROOT / "results/author-fisher-refined-20261102/run.json"

PAPER_VARIANCE_FIT = "4.183*k**0.896 + 31.618"
PAPER_THRESHOLD_FIT = "0.391*k**0.951 + 2.160"
VERIFY_TOLERANCE = 1e-9


def paper_variance_fit(k: float) -> float:
    return 4.183 * k ** 0.896 + 31.618


def paper_threshold_fit(k: float) -> float:
    return 0.391 * k ** 0.951 + 2.160


def tail_probability(t: float, variance: float) -> float:
    """Q(t/sqrt(v)) = 0.5*erfc(t/sqrt(2v)) for N(0, v)."""
    return 0.5 * math.erfc(t / math.sqrt(2.0 * variance))


def intersection(mean: float, v0: float, v1: float) -> dict:
    """Equal-prior Gaussian intersection N(0, v0) vs N(mean, v1).

    A finite threshold is a root of the density-equality equation
    (1/sqrt(v0))*exp(-t^2/(2 v0)) = (1/sqrt(v1))*exp(-(t-mean)^2/(2 v1)),
    equivalently the quadratic a*t^2 + b*t + c = 0 with
        a = 1/v0 - 1/v1, b = 2*mean/v1, c = -mean^2/v1 - log(v1/v0).
    The threshold minimising (FP + FN) / 2 is kept; the always-empty and
    always-occupied limits are also candidates, as in the original
    ``atom_fisher.normal_threshold``.  This is an independent stdlib
    reimplementation (quadratic formula instead of numpy roots).
    """
    a = 1.0 / v0 - 1.0 / v1
    b = 2.0 * mean / v1
    c = -mean * mean / v1 - math.log(v1 / v0)
    scale = max(1.0 / v0, 1.0 / v1)
    roots: list[float] = []
    if abs(a) < 1e-14 * scale:
        roots = [-c / b] if b else [0.0]
    else:
        discriminant = b * b - 4.0 * a * c
        if discriminant >= 0.0:
            s = math.sqrt(discriminant)
            roots = [(-b + s) / (2.0 * a), (-b - s) / (2.0 * a)]
    best = None
    for t in roots + [math.inf, -math.inf]:
        if not math.isfinite(t):
            fp = 0.0 if t > 0 else 1.0
            fn = 1.0 if t > 0 else 0.0
        else:
            fp = tail_probability(t, v0)
            fn = tail_probability(mean - t, v1)
        ep = 0.5 * (fp + fn)
        if best is None or ep < best["equal_prior_error"]:
            best = {
                "threshold": float(t) if math.isfinite(t) else None,
                "fp": fp,
                "fn": fn,
                "equal_prior_error": ep,
            }
    return best


def _verify_one(record, neighbours, kind, key):
    """Independent CRB/known intersection vs the stored gaussian_classification."""
    return intersection(record["dose_e"], neighbours[0][key], record[key])


def build(records):
    """Return (verification, paper_field, summary, impact_stat, sn_rows)."""
    by = {(x["neighborhood"], x["occupied"], x["dose_e"]): x for x in records}
    doses = sorted({x["dose_e"] for x in records if x["occupied"] == 1})
    verification = {}
    for nb in ("NN", "SN", "AN"):
        mx = {"threshold": 0.0, "fp": 0.0, "fn": 0.0, "ep": 0.0}
        for k in doses:
            full = by[(nb, 1, k)]
            empty = by[(nb, 0, k)]
            got = intersection(k, empty["crb_variance_e2"], full["crb_variance_e2"])
            stored = full["gaussian_classification"]
            mx["threshold"] = max(mx["threshold"],
                                  abs(got["threshold"] - stored["threshold"]))
            mx["fp"] = max(mx["fp"], abs(got["fp"] - stored["fp"]))
            mx["fn"] = max(mx["fn"], abs(got["fn"] - stored["fn"]))
            mx["ep"] = max(mx["ep"],
                           abs(got["equal_prior_error"] - stored["equal_prior_error"]))
        verification[nb] = mx
    # Paper-fit fields stored in the input must reproduce the formulas.
    mx_paper_field = {"variance": 0.0, "threshold": 0.0}
    for k in doses:
        row = by[("SN", 1, k)]
        mx_paper_field["variance"] = max(
            mx_paper_field["variance"],
            abs(row["paper_sn_fit_variance_e2"] - paper_variance_fit(k)))
        mx_paper_field["threshold"] = max(
            mx_paper_field["threshold"],
            abs(row["paper_sn_fit_threshold_e"] - paper_threshold_fit(k)))

    sn_rows = []
    err = {"variance_crb": [], "variance_known": [], "threshold_crb": [],
           "threshold_known": [], "variance_crb_rel": [], "variance_known_rel": [],
           "threshold_crb_rel": [], "threshold_known_rel": []}
    impact = {"fp": [0.0, None], "fn": [0.0, None], "ep": [0.0, None]}
    for k in doses:
        empty = by[("SN", 0, k)]
        full = by[("SN", 1, k)]
        crb = intersection(k, empty["crb_variance_e2"], full["crb_variance_e2"])
        known = intersection(k, empty["known_other_amplitudes_variance_e2"],
                             full["known_other_amplitudes_variance_e2"])
        stored = full["gaussian_classification"]
        pv, pt = paper_variance_fit(k), paper_threshold_fit(k)
        # Threshold implied by the paper variance fit (occupied) over the local
        # empty CRB variance.
        papervar = intersection(k, empty["crb_variance_e2"], pv)
        # Conditional FP/FN when the paper threshold fit is applied with the
        # local variances (crb and known).
        fp_pt_crb = tail_probability(pt, empty["crb_variance_e2"])
        fn_pt_crb = tail_probability(k - pt, full["crb_variance_e2"])
        fp_pt_known = tail_probability(pt, empty["known_other_amplitudes_variance_e2"])
        fn_pt_known = tail_probability(k - pt, full["known_other_amplitudes_variance_e2"])

        def rel(local, paper):
            return (local - paper) / paper if paper else math.nan

        row = {
            "dose": k,
            "v0_crb": empty["crb_variance_e2"],
            "v1_crb": full["crb_variance_e2"],
            "v0_known": empty["known_other_amplitudes_variance_e2"],
            "v1_known": full["known_other_amplitudes_variance_e2"],
            "paper_variance_fit": pv,
            "paper_threshold_fit": pt,
            "t_crb": crb["threshold"], "fp_crb": crb["fp"], "fn_crb": crb["fn"],
            "ep_crb": crb["equal_prior_error"],
            "t_known": known["threshold"], "fp_known": known["fp"],
            "fn_known": known["fn"], "ep_known": known["equal_prior_error"],
            "stored_t": stored["threshold"], "stored_fp": stored["fp"],
            "stored_fn": stored["fn"], "stored_ep": stored["equal_prior_error"],
            "diff_t_crb_stored": crb["threshold"] - stored["threshold"],
            "diff_fp_crb_stored": crb["fp"] - stored["fp"],
            "diff_fn_crb_stored": crb["fn"] - stored["fn"],
            "diff_v_crb_paper": full["crb_variance_e2"] - pv,
            "rel_v_crb_paper": rel(full["crb_variance_e2"], pv),
            "diff_v_known_paper": full["known_other_amplitudes_variance_e2"] - pv,
            "rel_v_known_paper": rel(full["known_other_amplitudes_variance_e2"], pv),
            "diff_t_crb_paper": crb["threshold"] - pt,
            "rel_t_crb_paper": rel(crb["threshold"], pt),
            "diff_t_known_paper": known["threshold"] - pt,
            "rel_t_known_paper": rel(known["threshold"], pt),
            "t_papervar_crb": papervar["threshold"],
            "fp_papervar_crb": papervar["fp"], "fn_papervar_crb": papervar["fn"],
            "ep_papervar_crb": papervar["equal_prior_error"],
            "fp_paperthr_crb": fp_pt_crb, "fn_paperthr_crb": fn_pt_crb,
            "ep_paperthr_crb": 0.5 * (fp_pt_crb + fn_pt_crb),
            "fp_paperthr_known": fp_pt_known, "fn_paperthr_known": fn_pt_known,
            "ep_paperthr_known": 0.5 * (fp_pt_known + fn_pt_known),
        }
        sn_rows.append(row)
        err["variance_crb"].append(abs(row["diff_v_crb_paper"]))
        err["variance_known"].append(abs(row["diff_v_known_paper"]))
        err["threshold_crb"].append(abs(row["diff_t_crb_paper"]))
        err["threshold_known"].append(abs(row["diff_t_known_paper"]))
        err["variance_crb_rel"].append(abs(row["rel_v_crb_paper"]))
        err["variance_known_rel"].append(abs(row["rel_v_known_paper"]))
        err["threshold_crb_rel"].append(abs(row["rel_t_crb_paper"]))
        err["threshold_known_rel"].append(abs(row["rel_t_known_paper"]))

        def track(arr, local, paper_local):
            delta = abs(local - paper_local)
            if delta > arr[0]:
                arr[0] = delta
                arr[1] = k

        track(impact["fp"], fp_pt_crb, crb["fp"])
        track(impact["fn"], fn_pt_crb, crb["fn"])
        track(impact["ep"], 0.5 * (fp_pt_crb + fn_pt_crb), crb["equal_prior_error"])

    def worst(values):
        i = max(range(len(values)), key=lambda j: values[j])
        j0 = min(range(len(values)), key=lambda j: values[j])
        return {"max": values[i], "max_dose": doses[i],
                "at_first_dose": values[0],
                "min": values[j0], "min_dose": doses[j0]}

    def worst_rel(values):
        i = max(range(len(values)), key=lambda j: values[j])
        return {"max_abs_relative": values[i], "max_abs_relative_dose": doses[i],
                "at_first_dose": values[0]}

    summary = {
        "variance": {
            "sn_occupied_crb_vs_paper_fit": {
                "abs": worst(err["variance_crb"]),
                "relative": worst_rel(err["variance_crb_rel"]),
            },
            "sn_occupied_known_vs_paper_fit": {
                "abs": worst(err["variance_known"]),
                "relative": worst_rel(err["variance_known_rel"]),
            },
        },
        "threshold": {
            "crb_vs_paper_fit": {
                "abs": worst(err["threshold_crb"]),
                "relative": worst_rel(err["threshold_crb_rel"]),
            },
            "known_vs_paper_fit": {
                "abs": worst(err["threshold_known"]),
                "relative": worst_rel(err["threshold_known_rel"]),
            },
        },
    }
    impact_stat = {
        key: {"max_abs_change": arr[0], "max_abs_change_dose": arr[1]}
        for key, arr in impact.items()
    }
    return verification, mx_paper_field, summary, impact_stat, sn_rows


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", type=Path,
                        default=DEFAULT_METRICS,
                        help="input metrics.json (default: results/author-fisher-refined-20261102/metrics.json)")
    parser.add_argument("--output", type=Path, required=True,
                        help="output metrics.json path; comparison.csv is written next to it")
    args = parser.parse_args(argv)

    def resolve(p: Path) -> Path:
        return p if p.is_absolute() else ROOT / p

    metrics_path = resolve(args.metrics)
    run_path = metrics_path.with_name("run.json")
    out_path = resolve(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=False)

    input_sha = hashlib.sha256(metrics_path.read_bytes()).hexdigest()
    metrics = json.loads(metrics_path.read_text(encoding="utf8"))
    run = {}
    if run_path.exists():
        run = json.loads(run_path.read_text(encoding="utf8"))
    records = metrics["records"]

    verification, paper_field, summary, impact_stat, sn_rows = build(records)

    passed = all(
        max(check.values()) <= VERIFY_TOLERANCE
        for check in verification.values()
    )
    if not passed:
        raise RuntimeError("independent intersection disagrees with original")

    payload = {
        "paper_reproduced": False,
        "paper": "https://arxiv.org/html/2409.16856v1",
        "scope": ("All 240 doses of results/author-fisher-refined-20261102/metrics.json: "
                  "independent equal-prior Gaussian intersections from crb and "
                  "known-other-amplitudes variances; SN occupied variance and threshold "
                  "compared with the two paper fits; conditional FP/FN impact recorded. "
                  "Public camera configuration; Gaussian classes are an extra assumption, "
                  "not a CR bound."),
        "input": str(metrics_path.relative_to(ROOT)),
        "input_sha256": input_sha,
        "camera_configuration": run.get("config", {}),
        "paper_fits": {"variance_e2": PAPER_VARIANCE_FIT,
                       "threshold_e": PAPER_THRESHOLD_FIT},
        "verification_vs_original": {
            "criterion": f"max absolute difference <= {VERIFY_TOLERANCE}",
            "passed": passed,
            "by_neighborhood": verification,
        },
        "verification_paper_fit_fields": paper_field,
        "paper_fit_error_summary": summary,
        "conditional_error_impact": impact_stat,
        "record_count": len(sn_rows),
        "records": sn_rows,
    }
    out_path.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n",
                        encoding="utf8")
    with out_path.with_name("comparison.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(sn_rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(sn_rows)

    print(json.dumps({
        "paper_reproduced": False,
        "records": len(sn_rows),
        "verification_passed": passed,
        "max_verification_difference": max(
            max(check.values()) for check in verification.values()),
        "paper_fit_error_summary": summary,
        "conditional_error_impact": impact_stat,
    }, indent=2, allow_nan=False), flush=True)


if __name__ == "__main__":
    main()