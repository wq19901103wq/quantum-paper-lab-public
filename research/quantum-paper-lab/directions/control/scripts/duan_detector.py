"""Duan & Kimble (2003), PRL 90 253601: detector recording rules and
occupancy-only acceptance.  Exact Fractions; stdlib only.  Writes metrics.json
and comparison.csv next to --output; default input is located from this script.
"""

from __future__ import annotations

import argparse
import csv
import json
from fractions import Fraction as F
from itertools import product
from math import comb
from pathlib import Path

TOL = F(1, 10**10)
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "results/duan-20261214/metrics.json"
RULES = ("A_threshold", "B_pulse_once", "C_number_resolving", "R_occupancy_accept")
FIELDS = [
    "section",
    "n",
    "m",
    "eta",
    "rule",
    "item",
    "k",
    "paper_value",
    "model_value",
    "delta",
    "tolerance",
    "within_tol",
    "note",
]


def frac(x):
    return x if isinstance(x, F) else F(str(x))


def falling(m, k):
    if k < 0 or k > m:
        return 0
    out = 1
    for j in range(k):
        out *= m - j
    return out


def binom_pmf(n):
    return [F(comb(n, k), 2**n) for k in range(n + 1)]


def rule_values(n, m, eta, rule):
    eta = frac(eta)
    if rule == "A_threshold":
        den = (2 * m) ** n
        joint = [
            eta**n * F(comb(n, k) * falling(m, k) * falling(m, n - k), den)
            for k in range(n + 1)
        ]
        succ = sum(joint)
    elif rule == "B_pulse_once":
        succ = eta**n * F(falling(m, n), m**n)
        joint = [succ * b for b in binom_pmf(n)]
    elif rule == "C_number_resolving":
        succ = eta**n
        joint = [succ * b for b in binom_pmf(n)]
    elif rule == "R_occupancy_accept":
        # Sum weighted labelled assignments by placing 0, 1 or 2 photons
        # in each successive pulse, without using the paper's closed form.
        counts = [F(1)] + [F(0)] * n
        for _ in range(m):
            counts = [
                sum(comb(j, k) * counts[j - k] * g_occ(k) for k in range(min(j, 2) + 1))
                for j in range(n + 1)
            ]
        succ = eta**n * counts[n] / m**n
        joint = [succ * b for b in binom_pmf(n)]
    else:
        raise ValueError(rule)
    return succ, joint


def g_occ(x):
    return F(1) if x <= 1 else (F(1, 2) if x == 2 else F(0))


def load_examples(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [
        (
            e["n"],
            e["m"],
            e["eta"],
            e["reported_en"],
            e["tol_en"],
            e["reported_trials"],
            e["tol_trials"],
        )
        for e in data["examples"]
    ]


def summarize(n, m, eta, rule):
    succ, joint = rule_values(n, m, eta, rule)
    en = sum(joint[1:-1])
    pmf = binom_pmf(n)
    cond = [j / succ for j in joint] if succ else None
    cdiff = max(abs(cond[k] - pmf[k]) for k in range(n + 1)) if cond else None
    return {
        "p_succ": float(succ),
        "p_en": float(en),
        "mean_trials": None if not en else float(1 / en),
        "joint": [float(x) for x in joint],
        "conditional_max_delta_binomial": None if cdiff is None else float(cdiff),
        "conditional_binomial": cdiff is not None and cdiff <= TOL,
    }


def small_case(n, m):
    total = (2 * m) ** n
    counts = {r: [0] * (n + 1) for r in RULES[:3]}
    rweight = [F(0)] * (n + 1)
    det = [0] * (n + 1)
    for seq in product(range(2 * m), repeat=n):
        occ = [[0, 0] for _ in range(m)]
        for x in seq:
            occ[x // 2][x % 2] += 1
        k = sum(1 for x in seq if x % 2 == 0)
        ns = [a + b for a, b in occ]
        if all(a <= 1 and b <= 1 for a, b in occ):
            counts["A_threshold"][k] += 1
        if all(x <= 1 for x in ns):
            counts["B_pulse_once"][k] += 1
        counts["C_number_resolving"][k] += 1
        w = F(1)
        for x in ns:
            w *= g_occ(x)
        rweight[k] += w
        if n == 2 and m == 2 and (all(x <= 1 for x in ns) or ns == [2, 0]):
            det[k] += 1
    rule_match = {}
    for r in RULES[:3]:
        _, joint = rule_values(n, m, 1, r)
        rule_match[r] = all(F(counts[r][k], total) == joint[k] for k in range(n + 1))
    _, rj = rule_values(n, m, 1, "R_occupancy_accept")
    out = {
        "n": n,
        "m": m,
        "eta": "1",
        "brute_rule_joint_match": rule_match,
        "R_occupancy_accept": {
            "joint": [float(x / total) for x in rweight],
            "p_succ": float(sum(rweight) / total),
            "matches_paper_joint": all(
                rweight[k] / total == rj[k] for k in range(n + 1)
            ),
            "integer_necessary_condition": (m**n * sum(rweight) / total).denominator
            == 1,
        },
    }
    if n == 2 and m == 2:
        out["R_deterministic"] = {
            "rule": "accept (1,1),(2,0); reject (0,2)",
            "counts": det,
            "joint": [float(F(x, total)) for x in det],
            "p_succ": float(F(sum(det), total)),
            "p_en": float(F(det[1], total)),
            "matches_R_joint": all(F(det[k], total) == rj[k] for k in range(n + 1)),
        }
    return out


def build_metrics(input_path=DEFAULT_INPUT):
    examples = []
    checks = {
        k: True
        for k in (
            "A_success_equals_paper_formula",
            "A_not_binomial",
            "B_C_preserve_binomial",
            "B_success_below_A",
            "C_success_above_A",
            "R_matches_paper_formula_and_binomial",
        )
    }
    for n, m, eta, text_en, tol_en, text_tr, tol_tr in load_examples(input_path):
        paper_succ = frac(eta) ** n * F(falling(2 * m, n), (2 * m) ** n)
        paper_joint = [paper_succ * b for b in binom_pmf(n)]
        paper_en = sum(paper_joint[1:-1])
        text_en_f, tol_en_f = frac(text_en), frac(tol_en)
        text_tr_f, tol_tr_f = F(str(text_tr)), frac(tol_tr)
        ex = {
            "n": n,
            "m": m,
            "eta": str(eta),
            "paper_text": {
                "p_en": text_en,
                "p_en_tol": tol_en,
                "mean_trials": text_tr,
                "mean_trials_tol": tol_tr,
            },
            "paper_formula": {
                "p_succ": float(paper_succ),
                "p_en": float(paper_en),
                "mean_trials": float(1 / paper_en),
                "joint": [float(x) for x in paper_joint],
            },
            "rules": {},
        }
        for rule in RULES:
            succ, joint = rule_values(n, m, eta, rule)
            en = sum(joint[1:-1])
            trials = 1 / en if en else None
            d = summarize(n, m, eta, rule)
            jdiff = max(abs(joint[k] - paper_joint[k]) for k in range(n + 1))
            d.update(
                {
                    "p_succ_delta_paper_formula": float(succ - paper_succ),
                    "p_succ_within_paper_formula": abs(succ - paper_succ) <= TOL,
                    "p_en_delta_text": float(en - text_en_f),
                    "p_en_within_text_tol": abs(en - text_en_f) <= tol_en_f,
                    "mean_trials_delta_text": None
                    if trials is None
                    else float(trials - text_tr_f),
                    "mean_trials_within_text_tol": trials is not None
                    and abs(trials - text_tr_f) <= tol_tr_f,
                    "joint_max_delta_paper": float(jdiff),
                }
            )
            ex["rules"][rule] = d
            ok = d["conditional_binomial"]
            if rule == "A_threshold":
                checks["A_success_equals_paper_formula"] &= succ == paper_succ
                checks["A_not_binomial"] &= not ok
            if rule in ("B_pulse_once", "C_number_resolving"):
                checks["B_C_preserve_binomial"] &= ok
            if rule == "B_pulse_once":
                checks["B_success_below_A"] &= succ < paper_succ
            if rule == "C_number_resolving":
                checks["C_success_above_A"] &= succ > paper_succ
            if rule == "R_occupancy_accept":
                checks["R_matches_paper_formula_and_binomial"] &= (
                    succ == paper_succ and ok and jdiff <= TOL
                )
        examples.append(ex)
    small = [small_case(2, 1), small_case(2, 2)]
    checks["small_bruteforce_matches"] = all(
        all(s["brute_rule_joint_match"].values())
        and s["R_occupancy_accept"]["matches_paper_joint"]
        for s in small
    )
    checks["small_deterministic_example"] = (
        small[1]["R_deterministic"]["matches_R_joint"]
        and small[1]["R_deterministic"]["p_succ"] == 0.75
        and not small[0]["R_occupancy_accept"]["integer_necessary_condition"]
    )
    return {
        "title": "Duan-Kimble 2003 detector recording rules and occupancy-only acceptance",
        "paper": "L.-M. Duan, H. J. Kimble, PRL 90, 253601 (2003), Fig. 2 and page-3 examples",
        "status_scope": "execution",
        "paper_reproduced": False,
        "tolerance": float(TOL),
        "model": "N photons iid uniform over M pulses and h/v; independent detection eta; no dark counts/extra photons; eta fixed",
        "examples": examples,
        "small_cases": small,
        "checks": checks,
        "limits": "R is added occupancy-only randomized postselection, not the original detector or paper reproduction; small exhaustive checks N<=3,M<=2 at eta=1; larger examples exact formulas.",
    }


def fmt(x):
    if isinstance(x, bool):
        return "true" if x else "false"
    if isinstance(x, float):
        return format(x, ".10g")
    return str(x)


def csv_rows(metrics):
    rows = []
    for ex in metrics["examples"]:
        n, m, eta = ex["n"], ex["m"], ex["eta"]
        p = ex["paper_formula"]
        for rule, d in ex["rules"].items():
            base = dict(n=n, m=m, eta=eta, rule=rule)
            rows.append(
                dict(
                    base,
                    section="success",
                    item="p_succ_vs_paper_formula",
                    k="",
                    paper_value=p["p_succ"],
                    model_value=d["p_succ"],
                    delta=d["p_succ_delta_paper_formula"],
                    tolerance=metrics["tolerance"],
                    within_tol=d["p_succ_within_paper_formula"],
                    note="",
                )
            )
            for key, val, delta, tol, ok, note in [
                (
                    "p_en",
                    d["p_en"],
                    d["p_en_delta_text"],
                    ex["paper_text"]["p_en_tol"],
                    d["p_en_within_text_tol"],
                    "paper text; formula separate",
                ),
                (
                    "mean_trials",
                    d["mean_trials"],
                    d["mean_trials_delta_text"],
                    ex["paper_text"]["mean_trials_tol"],
                    d["mean_trials_within_text_tol"],
                    "1/p_en",
                ),
            ]:
                pv = (
                    ex["paper_text"]["p_en"]
                    if key == "p_en"
                    else ex["paper_text"]["mean_trials"]
                )
                rows.append(
                    dict(
                        base,
                        section="text",
                        item=key,
                        k="",
                        paper_value=pv,
                        model_value=val,
                        delta=delta,
                        tolerance=tol,
                        within_tol=ok,
                        note=note,
                    )
                )
            for k, (bj, j) in enumerate(zip(p["joint"], d["joint"])):
                delta = float(F(str(j)) - F(str(bj)))
                rows.append(
                    dict(
                        base,
                        section="joint",
                        item="P(K=k,accepted)",
                        k=k,
                        paper_value=bj,
                        model_value=j,
                        delta=delta,
                        tolerance=metrics["tolerance"],
                        within_tol=abs(delta) <= metrics["tolerance"],
                        note="",
                    )
                )
    for sc in metrics["small_cases"]:
        base = dict(n=sc["n"], m=sc["m"], eta=sc["eta"])
        r = sc["R_occupancy_accept"]
        rows.append(
            dict(
                base,
                section="small",
                rule="R_occupancy_accept",
                item="p_succ",
                k="",
                paper_value="",
                model_value=r["p_succ"],
                delta="",
                tolerance=0,
                within_tol=r["matches_paper_joint"],
                note="exhaustive",
            )
        )
        if "R_deterministic" in sc:
            d = sc["R_deterministic"]
            rows.append(
                dict(
                    base,
                    section="small",
                    rule="R_deterministic",
                    item="p_succ",
                    k="",
                    paper_value=0.75,
                    model_value=d["p_succ"],
                    delta=d["p_succ"] - 0.75,
                    tolerance=metrics["tolerance"],
                    within_tol=abs(d["p_succ"] - 0.75) <= metrics["tolerance"],
                    note=d["rule"],
                )
            )
    return rows


def write_output(output, metrics):
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        for row in csv_rows(metrics):
            w.writerow({k: fmt(row.get(k, "")) for k in FIELDS})
    output.write_text(
        json.dumps(metrics, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        + "\n",
        encoding="utf-8",
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    args = ap.parse_args()
    write_output(args.output, build_metrics(args.input))
    print("wrote", args.output, "and", args.output.with_name("comparison.csv"))


if __name__ == "__main__":
    main()
