"""Exact Fock-state split/loss/threshold clicks and polarization-prior inversion.

Duan & Kimble, PRL 90, 253601 (2003), Fig. 2 and page-3 examples.  For k
photons in one polarization, uniformly split into M paths, independently lost
with probability 1-eta and detected by threshold paths, the click count c obeys
the exact recursion below.  A diagonal prior p_k over horizontal photon number
gives P(i,j)=sum_k p_k F_k(i)F_{N-k}(j).  The N-click weight is
q_k=(M)_k(M)_{N-k}eta^N/M^N.  Exact Fractions; summaries only in JSON.
"""

from __future__ import annotations

import argparse
import csv
import json
from fractions import Fraction as F
from math import comb
from pathlib import Path

TOL = F(1, 10**10)
EXAMPLES = [
    (10, 50, "0.70", 0.018, 0.0005, 56, 0.5),
    (5, 10, "0.20", 0.00019, 0.000005, 5400, 50),
]
SMALL = (2, 2, "0.50")


def frac(x):
    return x if isinstance(x, F) else F(str(x))


def falling(m, k):
    if k < 0 or k > m:
        return 0
    out = 1
    for j in range(k):
        out *= m - j
    return out


def binomial_prior(n):
    return [F(comb(n, k), 2**n) for k in range(n + 1)]


def uniform_prior(n):
    # Illustrative p_k=1/(N+1); not an author-stated source condition.
    return [F(1, n + 1)] * (n + 1)


def sector(k, m, eta):
    """Distribution of threshold clicks from k photons in M equal paths."""
    eta = frac(eta)
    if m < 1 or k < 0 or not 0 <= eta <= 1:
        raise ValueError("require m>=1, k>=0, 0<=eta<=1")
    dp = [F(1)]
    for t in range(k):
        nxt = [F(0)] * (min(t + 1, m) + 1)
        for c, pr in enumerate(dp):
            if not pr:
                continue
            nxt[c] += pr * ((1 - eta) + eta * F(c, m))
            if c < m:
                nxt[c + 1] += pr * eta * F(m - c, m)
        dp = nxt
    return dp


def sectors(n, m, eta):
    return [sector(k, m, eta) for k in range(n + 1)]


def q_weights(n, m, eta):
    eta = frac(eta)
    return [eta**n * F(falling(m, k) * falling(m, n - k), m**n) for k in range(n + 1)]


def paper_total(n, m, eta):
    eta = frac(eta)
    return eta**n * F(falling(2 * m, n), (2 * m) ** n)


def joint(n, m, eta, prior, fs=None):
    prior = [frac(x) for x in prior]
    if len(prior) != n + 1 or sum(prior) != 1 or any(x < 0 for x in prior):
        raise ValueError("prior must be a probability vector of length N+1")
    fs = sectors(n, m, eta) if fs is None else fs
    out = [[F(0)] * (n + 1) for _ in range(n + 1)]
    for k, pk in enumerate(prior):
        if not pk:
            continue
        for i, pi in enumerate(fs[k]):
            if not pi:
                continue
            for j, pj in enumerate(fs[n - k]):
                if pj:
                    out[i][j] += pk * pi * pj
    return out


def summarize(n, m, eta, prior, fs=None):
    p = joint(n, m, eta, prior, fs)
    b = binomial_prior(n)
    diag = [p[k][n - k] for k in range(n + 1)]
    total_n = sum(diag)
    en = total_n - diag[0] - diag[-1]
    cond = [x / total_n for x in diag] if total_n else None
    cd = max(abs(cond[k] - b[k]) for k in range(n + 1)) if cond is not None else None
    tc = [
        sum(p[i][c - i] for i in range(max(0, c - n), min(n, c) + 1))
        for c in range(n + 1)
    ]
    norm = sum(sum(row) for row in p)
    sym = max(abs(p[i][j] - p[j][i]) for i in range(n + 1) for j in range(n + 1))
    return {
        "n_click_total": float(total_n),
        "n_click_conditional": None if cond is None else [float(x) for x in cond],
        "conditional_max_delta_binomial": None if cd is None else float(cd),
        "endpoint_sum": float(diag[0] + diag[-1]),
        "en_probability": float(en),
        "mean_trials": None if not en else float(1 / en),
        "total_clicks": [float(x) for x in tc],
        "normalization_error": float(abs(norm - 1)),
        "symmetry_error": float(sym),
    }


def invert(n, m, eta):
    """Unique normalized prior giving binomial conditional counts at N clicks."""
    eta = frac(eta)
    b, q = binomial_prior(n), q_weights(n, m, eta)
    if any(x == 0 for x in q):
        raise ValueError("all q_k must be positive (require M>=N and eta>0)")
    psucc = paper_total(n, m, eta)
    target = [psucc * b[k] for k in range(n + 1)]
    raw = [target[k] / q[k] for k in range(n + 1)]
    raw_sum = sum(raw)
    s = F(1, 1) / sum(b[k] / q[k] for k in range(n + 1))
    p = [s * b[k] / q[k] for k in range(n + 1)]
    joint_n = [p[k] * q[k] for k in range(n + 1)]
    total_n = sum(joint_n)
    cond_err = max(abs(joint_n[k] / total_n - b[k]) for k in range(n + 1))
    en = s * (1 - F(2, 2**n))
    orig_en = psucc * (1 - F(2, 2**n))
    return {
        "p_succ_original": float(psucc),
        "p_en_original_binomial": float(orig_en),
        "mean_trials_original_binomial": float(1 / orig_en),
        "required_p_sum": float(raw_sum),
        "required_p_normalized": abs(raw_sum - 1) <= TOL,
        "p_succ_unique": float(s),
        "en_unique": float(en),
        "mean_trials_unique": float(1 / en),
        "success_reduction": float(psucc - s),
        "en_reduction": float(orig_en - en),
        "p_sum_error": float(abs(sum(p) - 1)),
        "conditional_error": float(cond_err),
        "p_prior": [float(x) for x in p],
        "strict_success_reduction": s < psucc,
    }


def paper_cmp(value, target, tol):
    delta = float(value) - target
    return {
        "paper": target,
        "this_run": float(value),
        "delta": delta,
        "tolerance": tol,
        "within_tol": abs(delta) <= tol,
    }


def build_metrics():
    examples, ex_checks = [], []
    for n, m, eta, ptext, ptol, ttext, ttol in EXAMPLES:
        fs = sectors(n, m, eta)
        sb = summarize(n, m, eta, binomial_prior(n), fs)
        su = summarize(n, m, eta, uniform_prior(n), fs)
        inv = invert(n, m, eta)
        psucc = float(paper_total(n, m, eta))
        qmean = float(sum(q_weights(n, m, eta)) / (n + 1))
        checks = {
            "binomial_total_equals_formula": abs(sb["n_click_total"] - psucc)
            <= float(TOL),
            "uniform_total_equals_mean_q": abs(su["n_click_total"] - qmean)
            <= float(TOL),
            "binomial_prior_not_binomial_conditional": sb[
                "conditional_max_delta_binomial"
            ]
            > float(TOL),
            "uniform_prior_not_binomial_conditional": su[
                "conditional_max_delta_binomial"
            ]
            > float(TOL),
            "raw_prior_not_normalized": not inv["required_p_normalized"],
            "inversion_prior_normalized": inv["p_sum_error"] <= float(TOL),
            "inversion_conditional_binomial": inv["conditional_error"] <= float(TOL),
            "inversion_success_strictly_lower": inv["strict_success_reduction"],
        }
        ex_checks.append(checks)
        examples.append(
            {
                "n": n,
                "m": m,
                "eta": eta,
                "paper_text": {
                    "p_en": ptext,
                    "p_en_tol": ptol,
                    "mean_trials": ttext,
                    "mean_trials_tol": ttol,
                },
                "priors": {"binomial": sb, "uniform_symmetric_collective_example": su},
                "inversion": inv,
                "paper_comparisons": {
                    "original_formula": {
                        "p_en": paper_cmp(inv["p_en_original_binomial"], ptext, ptol),
                        "mean_trials": paper_cmp(
                            inv["mean_trials_original_binomial"], ttext, ttol
                        ),
                    },
                    "normalised_inversion": {
                        "p_en": paper_cmp(inv["en_unique"], ptext, ptol),
                        "mean_trials": paper_cmp(
                            inv["mean_trials_unique"], ttext, ttol
                        ),
                    },
                },
            }
        )
    n, m, eta = SMALL
    small = {"n": n, "m": m, "eta": eta, "priors": {}}
    for key, prior in (
        ("binomial", binomial_prior(n)),
        ("uniform_symmetric_collective_example", uniform_prior(n)),
    ):
        p = joint(n, m, eta, prior)
        small["priors"][key] = {
            "joint_probabilities": [[float(x) for x in row] for row in p],
            "normalization_error": float(abs(sum(sum(row) for row in p) - 1)),
            "symmetry_error": float(
                max(abs(p[i][j] - p[j][i]) for i in range(n + 1) for j in range(n + 1))
            ),
        }
    checks = {
        "all_full_distributions_normalize": all(
            ex["priors"][p]["normalization_error"] <= float(TOL)
            for ex in examples
            for p in ex["priors"]
        ),
        "all_full_distributions_symmetric": all(
            ex["priors"][p]["symmetry_error"] <= float(TOL)
            for ex in examples
            for p in ex["priors"]
        ),
        "small_joint_normalizes_and_symmetric": all(
            v["normalization_error"] <= float(TOL) and v["symmetry_error"] <= float(TOL)
            for v in small["priors"].values()
        ),
        "example_internal_checks": all(all(c.values()) for c in ex_checks),
        "binomial_prior_conditional_not_binomial": all(
            ex["priors"]["binomial"]["conditional_max_delta_binomial"] > float(TOL)
            for ex in examples
        ),
    }
    return {
        "title": "Duan-Kimble 2003: Fock-state split/loss/threshold clicks and prior inversion",
        "paper": "L.-M. Duan and H. J. Kimble, PRL 90, 253601 (2003), "
        "Fig. 2, Eqs. (5)-(6), page-3 examples; arXiv:quant-ph/0301164v1",
        "scope": "single-input Fock state; uniform 1xM splitting per polarization; "
        "independent loss 1-eta; threshold paths, no dark counts or extra "
        "photons; diagonal polarization-number prior p_k. Both priors are "
        "local illustrative inputs, not author-stated source conditions.",
        "tolerance": float(TOL),
        "examples": examples,
        "small_case": small,
        "checks": checks,
        "paper_reproduced": False,
    }


FIELDS = [
    "section",
    "n",
    "m",
    "eta",
    "prior",
    "item",
    "paper_value",
    "formula_value",
    "this_run",
    "delta",
    "tolerance",
    "within_tol",
    "note",
]


def csv_rows(m):
    rows = []
    for ex in m["examples"]:
        base = {"n": ex["n"], "m": ex["m"], "eta": ex["eta"]}
        inv, pc = ex["inversion"], ex["paper_comparisons"]
        for method in ("original_formula", "normalised_inversion"):
            for metric in ("p_en", "mean_trials"):
                c = pc[method][metric]
                formula = (
                    inv["p_en_original_binomial"]
                    if metric == "p_en"
                    else inv["mean_trials_original_binomial"]
                )
                rows.append(
                    dict(
                        base,
                        section="paper_text",
                        prior=method,
                        item=metric,
                        paper_value=c["paper"],
                        formula_value=formula,
                        this_run=c["this_run"],
                        delta=c["delta"],
                        tolerance=c["tolerance"],
                        within_tol=c["within_tol"],
                        note="",
                    )
                )
        rows += [
            dict(
                base,
                section="inversion",
                prior="normalised_inversion",
                item="required_p_sum",
                paper_value="",
                formula_value=1.0,
                this_run=inv["required_p_sum"],
                delta=inv["required_p_sum"] - 1.0,
                tolerance=float(TOL),
                within_tol=inv["required_p_normalized"],
                note="sum of target_joint/q_k before normalization",
            ),
            dict(
                base,
                section="inversion",
                prior="normalised_inversion",
                item="p_succ_unique",
                paper_value="",
                formula_value=inv["p_succ_original"],
                this_run=inv["p_succ_unique"],
                delta=inv["p_succ_unique"] - inv["p_succ_original"],
                tolerance=float(TOL),
                within_tol=abs(inv["p_succ_unique"] - inv["p_succ_original"])
                <= float(TOL),
                note="strictly lower for N>=2, M>=N",
            ),
            dict(
                base,
                section="inversion",
                prior="normalised_inversion",
                item="conditional_error",
                paper_value="",
                formula_value=0.0,
                this_run=inv["conditional_error"],
                delta=inv["conditional_error"],
                tolerance=float(TOL),
                within_tol=inv["conditional_error"] <= float(TOL),
                note="max |conditional - binomial|",
            ),
        ]
        for key, label in (
            ("binomial", "binomial"),
            ("uniform_symmetric_collective_example", "uniform"),
        ):
            s = ex["priors"][key]
            formula = inv["p_succ_original"] if key == "binomial" else ""
            delta = (
                s["n_click_total"] - inv["p_succ_original"] if key == "binomial" else ""
            )
            rows += [
                dict(
                    base,
                    section="prior",
                    prior=label,
                    item="n_click_total",
                    paper_value="",
                    formula_value=formula,
                    this_run=s["n_click_total"],
                    delta=delta,
                    tolerance=float(TOL) if key == "binomial" else "",
                    within_tol=(abs(delta) <= float(TOL) if key == "binomial" else ""),
                    note="",
                ),
                dict(
                    base,
                    section="prior",
                    prior=label,
                    item="conditional_max_delta_binomial",
                    paper_value="",
                    formula_value=0.0,
                    this_run=s["conditional_max_delta_binomial"],
                    delta=s["conditional_max_delta_binomial"],
                    tolerance=float(TOL),
                    within_tol=s["conditional_max_delta_binomial"] <= float(TOL),
                    note="",
                ),
                dict(
                    base,
                    section="prior",
                    prior=label,
                    item="en_probability_n_clicks",
                    paper_value="",
                    formula_value="",
                    this_run=s["en_probability"],
                    delta="",
                    tolerance="",
                    within_tol="",
                    note="excludes k=0 and k=N in the N-click sector",
                ),
                dict(
                    base,
                    section="prior",
                    prior=label,
                    item="mean_trials_n_clicks",
                    paper_value="",
                    formula_value="",
                    this_run=s["mean_trials"],
                    delta="",
                    tolerance="",
                    within_tol="",
                    note="1/en_probability_n_clicks",
                ),
            ]
    sc = m["small_case"]
    for key, s in sc["priors"].items():
        rows.append(
            dict(
                n=sc["n"],
                m=sc["m"],
                eta=sc["eta"],
                section="small_case",
                prior="uniform" if key.startswith("uniform") else key,
                item="normalization_error",
                paper_value="",
                formula_value=0.0,
                this_run=s["normalization_error"],
                delta=s["normalization_error"],
                tolerance=float(TOL),
                within_tol=s["normalization_error"] <= float(TOL),
                note="full 0..N joint matrix in metrics.json",
            )
        )
    return rows


def write_output(output, metrics):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(metrics, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        + "\n",
        encoding="utf-8",
    )
    with output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows({k: r.get(k, "") for k in FIELDS} for r in csv_rows(metrics))
    print("wrote", output, "and", output.with_name("comparison.csv"))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    write_output(args.output, build_metrics())


if __name__ == "__main__":
    main()
