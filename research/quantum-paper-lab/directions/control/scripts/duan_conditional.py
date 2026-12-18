"""Duan–Kimble symmetric conditional states, aggregated over click prefixes."""

import argparse
import csv
import json
import math
from itertools import product

import duan_clicks as clicks
from pathlib import Path

TOL = 1e-10
NS = range(2, 11)


def entropy(probabilities):
    return -sum(p * math.log(p) for p in probabilities if p > 0.0)


def check_prefix(n, m):
    """Independent amplitude path, one nonzero Dicke coordinate per record."""
    groups = [[] for _ in range(m + 1)]
    for record in product((0, 1), repeat=m):
        k = record.count(0)
        v = clicks.forward(n, [clicks.channel(0, 0, b) for b in record])
        if sum(z != 0 for z in v) != 1:
            raise ValueError("rotated or empty branch")
        groups[k].append(v)
    total = math.fsum(clicks.norm2(v) for g in groups for v in g)
    for k, states in enumerate(groups):
        weights = [clicks.norm2(v) for v in states]
        mass = math.fsum(weights)
        basis = [int(i == k) for i in range(m + 1)]
        fids = [clicks.fidelity(v, basis) for v in states]
        # Projector mixtures are diagonal in this unrotated calculation.
        eigen = [math.fsum(abs(v[i]) ** 2 for v in states) / mass for i in range(m + 1)]
        yield (
            min(fids),
            max(abs(1 - f) for f in fids),
            sum(x * x for x in eigen),
            entropy(eigen),
            [w / total for w in weights],
            max(abs(1 - clicks.fidelity(states[0], v)) for v in states),
        )


def compute_n(n):
    # Compare the aggregated recursion against every record at each depth.
    distribution = [1.0]
    rows = []
    max_record_deviation = 0.0
    max_fidelity_error = 0.0
    for m in range(n + 1):
        for k, (probability, check) in enumerate(
            zip(distribution, check_prefix(n, m), strict=True)
        ):
            fid, err, purity, ent, weights, order_error = check
            baseline = 1 / ((m + 1) * math.comb(m, k))
            deviation = max(abs(w - baseline) for w in weights)
            max_record_deviation = max(
                max_record_deviation, deviation, abs(math.fsum(weights) - probability)
            )
            max_fidelity_error = max(max_fidelity_error, err, order_error)
            binomial = math.comb(n, k) / (2**n) if m == n else None
            rows.append(
                {
                    "n": n,
                    "m": m,
                    "k_h": k,
                    "records": math.comb(m, k),
                    "paper_binomial_final_only": binomial
                    if binomial is not None
                    else "未定义（仅末步对照）",
                    "model_minus_paper_delta": probability - binomial
                    if binomial is not None
                    else "不适用",
                    "paper_scope": "DUAN_PATHS 条件二项参照；条件不同"
                    if m == n
                    else "未报告逐前缀值",
                    "model_prob_k_given_m": probability,
                    "uniform_reference": 1.0 / (m + 1),
                    "uniform_delta": probability - 1.0 / (m + 1),
                    "dicke_fidelity": fid,
                    "dicke_fidelity_abs_error": err,
                    "max_infidelity_between_orders": order_error,
                    "per_record_probability": probability / math.comb(m, k),
                    "per_record_analytic_baseline": 1.0 / ((m + 1) * math.comb(m, k)),
                    "max_record_probability_deviation_from_baseline": deviation,
                    "order_coarse_purity": purity,
                    "order_coarse_entropy_nats": ent,
                    "unread_polarization_purity": sum(x * x for x in distribution),
                    "unread_polarization_entropy_nats": entropy(distribution),
                }
            )
        if m < n:
            nxt = [0.0] * (m + 2)
            for k, p in enumerate(distribution):
                denom = (n - m) * (m + 2)
                ph = (n - m) * (k + 1) / denom
                pv = (n - m) * (m - k + 1) / denom
                nxt[k + 1] += p * ph
                nxt[k] += p * pv
            distribution = nxt
    return rows, max_record_deviation, max_fidelity_error


def build():
    rows, record_error, fidelity_error = [], 0.0, 0.0
    for n in NS:
        result, re, fe = compute_n(n)
        rows.extend(result)
        record_error = max(record_error, re)
        fidelity_error = max(fidelity_error, fe)
    binomial_error = max(
        abs(
            r["model_minus_paper_delta"]
            - (1 / (r["n"] + 1) - math.comb(r["n"], r["k_h"]) / 2 ** r["n"])
        )
        for r in rows
        if r["m"] == r["n"]
    )
    return {
        "paper": "L.-M. Duan and H. J. Kimble, PRL 90, 253601 (2003), Eqs. (5)-(6)",
        "initial_occupation_symbol": "g",
        "scope": "N=2..10; conditional on one successful photon per step; symmetric uniform lossless model",
        "state_labels": "after m clicks: (N-m,k,m-k) occupations of g,0,1",
        "recursion": "aggregate Dicke basis diagonal probabilities; normalize h/v branches at each prefix",
        "tolerance": TOL,
        "rows": rows,
        "max_record_probability_deviation_from_baseline": record_error,
        "max_dicke_fidelity_absolute_error": fidelity_error,
        "max_final_binomial_delta_formula_error": binomial_error,
        "all_checks_passed": max(record_error, fidelity_error, binomial_error) <= TOL,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    out = parser.parse_args().output
    out.parent.mkdir(parents=True, exist_ok=True)
    data = build()
    out.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with out.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(data["rows"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(data["rows"])


if __name__ == "__main__":
    main()
