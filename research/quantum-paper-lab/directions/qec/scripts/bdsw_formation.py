"""Offline BDSW formation calculation, standard library only.

Only Bell-diagonal two-qubit states are accepted by bell_formation.
E_F denotes the single-copy convex roof, not a regularized formation cost.
"""
import argparse
import csv
from decimal import Decimal, localcontext
import hashlib
import json
import math
from pathlib import Path

ARCHIVE = Path("results/bdsw-search-20261214/metrics.json")
CLAIM, CLAIM_TOL, FEAS_TOL, OPT_TOL = 0.117, 0.0005, 1e-12, 1e-9


def binary_entropy(p):
    if not 0 <= p <= 1:
        raise ValueError("probability outside [0,1]")
    return -sum(x*math.log2(x) for x in (p, 1-p) if x)


def bell_formation(weights, precision=60):
    """Bell spectrum -> Wootters concurrence -> entropy; Decimal arithmetic."""
    with localcontext() as ctx:
        ctx.prec = precision
        w = [Decimal(str(x)) for x in weights]
        if len(w) != 4 or any(x < 0 for x in w) or sum(w) != 1:
            raise ValueError("four nonnegative Bell weights must sum to one")
        c = max(Decimal(0), 2*max(w)-1)
        z = (1+(1-c*c).sqrt())/2
        h = -sum(x*x.ln()/Decimal(2).ln() for x in (z, 1-z) if x)
        return {"concurrence": str(c), "schmidt_large": str(z), "entropy": str(h)}


def target_density():
    # Computational basis 00,01,10,11; singlet Psi- has weight 5/8.
    return [[0.125, 0, 0, 0], [0, 0.375, -0.25, 0],
            [0, -0.25, 0.375, 0], [0, 0, 0, 0.125]]


def four_states():
    return [[complex(b, a*b)/4, (math.sqrt(5)+a)/4,
             (-math.sqrt(5)+a)/4, complex(-b, a*b)/4]
            for a in (-1, 1) for b in (-1, 1)]


def inspect_ensemble(states):
    """Equal weights; entropy independently from reduced matrix eigenvalues."""
    if len(states) != 4 or any(len(s) != 4 for s in states):
        raise ValueError("expected four length-four states")
    norms = [sum(abs(x)**2 for x in s) for s in states]
    if any(n <= 0 for n in norms):
        raise ValueError("zero state")
    normalized = [[x/math.sqrt(n) for x in s] for s, n in zip(states, norms)]
    entropies, concurrences = [], []
    for a, b, c, d in normalized:
        aa, dd = abs(a)**2+abs(b)**2, abs(c)**2+abs(d)**2
        off = a*c.conjugate()+b*d.conjugate()
        gap = math.sqrt((aa-dd)**2+4*abs(off)**2)
        entropies.append(binary_entropy(min(1., max(0., (1+gap)/2))))
        concurrences.append(2*abs(a*d-b*c))
    rho = [[sum(s[i]*s[j].conjugate() for s in normalized)/4
            for j in range(4)] for i in range(4)]
    mix = max(abs(rho[i][j]-target_density()[i][j])
              for i in range(4) for j in range(4))
    norm_error = max(abs(n-1) for n in norms)
    return {"per_state_entropy": entropies, "average_entropy": sum(entropies)/4,
            "per_state_concurrence": concurrences,
            "normalization_max_diff": norm_error, "mixing_max_diff": mix,
            "feasible": max(norm_error, mix) <= FEAS_TOL,
            "differences_per_state_vs_print": [e-CLAIM for e in entropies],
            "all_states_match_print": all(abs(e-CLAIM) <= CLAIM_TOL for e in entropies)}


def archived_states(run):
    return [[complex(r, i) for r, i in zip(real, imag)]
            for real, imag in zip(run["state_real"], run["state_imag"])]


def evaluate(archive=ARCHIVE):
    raw = Path(archive).read_bytes()
    old = json.loads(raw)["four_states"]
    weights = ["0.625", "0.125", "0.125", "0.125"]
    exact, higher = bell_formation(weights), bell_formation(weights, 80)
    ef = float(exact["entropy"])
    constructed = inspect_ensemble(four_states())
    selected = inspect_ensemble(archived_states(old["best"]))
    audits = [{"start": run["start"], "solver_success": run["solver_success"],
               **inspect_ensemble(archived_states(run))}
              for run in old["runs"] if "state_real" in run]
    rows = [
        {"metric": "minimum_average", "reference": ef,
         "computed": constructed["average_entropy"], "tolerance": OPT_TOL},
        {"metric": "archived_average", "reference": ef,
         "computed": selected["average_entropy"], "tolerance": OPT_TOL},
        {"metric": "printed_average_comparison", "reference": CLAIM,
         "computed": ef, "tolerance": CLAIM_TOL},
        *[{"metric": "archived_state_"+str(i+1), "reference": CLAIM,
           "computed": e, "tolerance": CLAIM_TOL}
          for i, e in enumerate(selected["per_state_entropy"])]]
    for row in rows:
        row["difference"] = row["computed"]-row["reference"]
        row["passed"] = abs(row["difference"]) <= row["tolerance"]
    return {
        "paper_id": "arxiv:quant-ph/9604024v2", "paper_reproduced": False,
        "scope": "single-copy two-qubit E_F; not regularized cost",
        "units": "ebit per prepared pair",
        "protocol": {"claim_abs_tolerance": CLAIM_TOL, "feasibility": FEAS_TOL,
                     "average_abs_tolerance": OPT_TOL, "new_search_starts": 0,
                     "selection": "fixed archived best; report all stored runs",
                     "decimal_precisions": [60, 80]},
        "archive": {"path": Path(archive).as_posix(),
                    "sha256": hashlib.sha256(raw).hexdigest(),
                    "selected_start": old["best"]["start"],
                    "original_budget": {"seed": old["seed"], "n_starts": old["n_starts"],
                                        "max_iter_per_start": old["max_iter_per_start"]}},
        "wootters": {**exact, "precision_80": higher,
                     "precision_difference": str(abs(Decimal(exact["entropy"])-
                                                     Decimal(higher["entropy"]))),
                     "spin_flip_square_root_spectrum": weights,
                     "exact_expression": "h2((4+sqrt(15))/8)"},
        "independent_decomposition": constructed, "archived_best": selected,
        "archive_audit": audits, "comparison": rows,
        "conclusions": {
            "exact_bound_attained": constructed["feasible"] and
                abs(constructed["average_entropy"]-ef) <= OPT_TOL,
            "printed_interval_upper": CLAIM+CLAIM_TOL,
            "minimum_minus_printed_interval_upper": ef-(CLAIM+CLAIM_TOL),
            "all_states_in_printed_interval_possible": ef <= CLAIM+CLAIM_TOL,
            "round_to_three_decimals": format(ef, ".3f"),
            "truncate_to_three_decimals": str(math.floor(ef*1000)/1000),
            "further_average_improvement_beyond_tolerance_possible": False}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    metrics = evaluate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, indent=2, ensure_ascii=False,
                                      allow_nan=False)+"\n", encoding="utf-8")
    with (args.output.parent/"comparison.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["metric", "reference", "computed",
                                              "tolerance", "difference", "passed"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(metrics["comparison"])


if __name__ == "__main__":
    main()
