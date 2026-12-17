"""Reduced-state distinguishability of the printed and Fig.18 BDSW codewords."""

import argparse
import csv
import itertools
import json
from pathlib import Path

import bdsw_recovery as recovery

TOL = 1e-12


def reduced(left, right, subset):
    """Trace out all but subset, using leftmost physical qubit as bit 0."""
    keep = tuple(subset)
    drop = tuple(q for q in range(5) if q not in keep)
    d = 1 << len(keep)
    out = [[0j] * d for _ in range(d)]
    for a in range(32):
        ia = sum(
            ((a >> (4 - q)) & 1) << (len(keep) - 1 - j) for j, q in enumerate(keep)
        )
        da = tuple((a >> (4 - q)) & 1 for q in drop)
        for b in range(32):
            if da != tuple((b >> (4 - q)) & 1 for q in drop):
                continue
            ib = sum(
                ((b >> (4 - q)) & 1) << (len(keep) - 1 - j) for j, q in enumerate(keep)
            )
            out[ia][ib] += left[a] * complex(right[b]).conjugate()
    return out


def maxabs(matrix):
    return max((abs(x) for row in matrix for x in row), default=0.0)


def analyze():
    columns = {
        "printed_eq91_92": recovery.paper_vectors(),
        "figure18_actual": recovery.circuit_vectors(),
    }
    results, csv_rows = {}, []
    for name, vectors in columns.items():
        normalized = [[x / 8 for x in v] for v in vectors]
        rows, witnesses = [], {}
        for size in range(1, 6):
            group = []
            for subset in itertools.combinations(range(5), size):
                rho00 = reduced(normalized[0], normalized[0], subset)
                rho11 = reduced(normalized[1], normalized[1], subset)
                rho01 = reduced(normalized[0], normalized[1], subset)
                dd = [
                    [rho00[i][j] - rho11[i][j] for j in range(len(rho00))]
                    for i in range(len(rho00))
                ]
                dnorm, xnorm = maxabs(dd), maxabs(rho01)
                row = {
                    "subset": [q + 1 for q in subset],
                    "diagonal_difference_max": dnorm,
                    "cross_logical_max": xnorm,
                    "distinguishable": max(dnorm, xnorm) > TOL,
                }
                rows.append(row)
                group.append(row)
                csv_rows.append(
                    (
                        name,
                        size,
                        "".join(str(q + 1) for q in subset),
                        dnorm,
                        xnorm,
                        row["distinguishable"],
                    )
                )
            witnesses[str(size)] = next(
                (r for r in group if r["distinguishable"]), None
            )
        minimum = next((s for s in range(1, 6) if witnesses[str(s)] is not None), None)
        results[name] = {
            "subsets": rows,
            "minimum_distinguishable_size": minimum,
            "first_witness_by_size": witnesses,
            "all_subsets_up_to_two_indistinguishable": all(
                not r["distinguishable"] for r in rows if len(r["subset"]) <= 2
            ),
        }
    paper = columns["printed_eq91_92"]
    fig = columns["figure18_actual"]
    diff = max(abs(paper[j][i] - fig[j][i]) / 8 for j in range(2) for i in range(32))
    conditions = {
        key: recovery.correction_conditions(vectors) for key, vectors in columns.items()
    }
    return {
        "source": "Bennett et al., quant-ph/9604024v2, Eqs. (91)-(92), Fig.18; archived transcription reused",
        "tolerance": TOL,
        "inputs": [
            "scripts/bdsw_recovery.py",
            "scripts/bdsw_five.py",
            "scripts/bdsw_codewords.py",
        ],
        "column_order": "Each source preserves its native v0,v1 order; no column swapping.",
        "printed_vs_figure18_max_amplitude_difference": diff,
        "single_error_conditions": conditions,
        "printed_column_match": diff <= TOL,
        "subsystem_results": results,
    }, csv_rows


def run(output):
    metrics, rows = analyze()
    out = Path(output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with out.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            (
                "encoding",
                "subset_size",
                "physical_qubits",
                "diag_difference_max",
                "cross_logical_max",
                "distinguishable",
            )
        )
        w.writerows(rows)
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    run(parser.parse_args().output)
