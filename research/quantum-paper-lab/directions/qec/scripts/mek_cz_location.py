"""Locate the printed Fig. 8b block-3 CZ endpoint pair by exhaustive enumeration."""

import argparse
import csv
import itertools
import json
from pathlib import Path
import mek_identities as m


def restricted(a, basis):
    return m.multiply(a, basis)


def phase_error(a, b):
    overlap = sum(y.conjugate() * x for ar, br in zip(a, b) for x, y in zip(ar, br))
    phase = overlap / abs(overlap) if abs(overlap) else 1 + 0j
    raw = max(abs(x - y) for ar, br in zip(a, b) for x, y in zip(ar, br))
    aligned = max(abs(x - phase * y) for ar, br in zip(a, b) for x, y in zip(ar, br))
    return {
        "max_abs_residual": raw,
        "phase_aligned_max_abs_residual": aligned,
        "phase": [phase.real, phase.imag],
        "equal_up_to_independent_global_phase": aligned <= m.TOL,
    }


def maps(u, code, ancilla_code):
    kp, km = m.kraus(u, 1), m.kraus(u, -1)
    return {
        "U": u,
        "K+": kp,
        "K-": km,
        "code_U": restricted(u, ancilla_code),
        "code_K+": restricted(kp, code),
        "code_K-": restricted(km, code),
    }


def build():
    code = m.code_basis()
    # Both ancilla computational inputs tensor every encoded input.
    ancilla_code = [row + [0j] * 4 for row in code] + [[0j] * 4 + row for row in code]
    ref2 = maps(m.circuit(5, m.B[1]), code, ancilla_code)
    ref4 = maps(m.circuit(5, m.B[3]), code, ancilla_code)
    printed = m.circuit(5, m.B[2])
    rows = []
    # One unchanged circuit, plus nine replacements in each CZ column.
    locations = [i for i, col in enumerate(m.B[2]) if col[0][0] == "Z"]
    if locations != [2, 3]:
        raise ValueError("unexpected printed circuit")
    for col_index in locations:
        original = tuple(sorted(m.B[2][col_index][0][1:]))
        for pair in itertools.combinations(range(5), 2):
            if pair == original and col_index == 2:
                continue
            columns = [[g for g in c] for c in m.B[2]]
            columns[col_index][0] = ("Z", pair[1], pair[0])
            candidate_u = m.circuit(5, columns)
            candidate = maps(candidate_u, code, ancilla_code)
            comparisons = {}
            for key, value in candidate.items():
                comparisons[key] = {
                    "to_block2": phase_error(value, ref2[key]),
                    "to_block4": phase_error(value, ref4[key]),
                }
                comparisons[key]["matches_both"] = all(
                    comparisons[key][side]["phase_aligned_max_abs_residual"] <= m.TOL
                    for side in ("to_block2", "to_block4")
                )
            rows.append(
                {
                    "column": col_index + 1,
                    "pair": list(pair),
                    "is_printed_baseline": pair == original,
                    "comparisons": comparisons,
                }
            )
    repair = [r for r in rows if r["column"] == 4 and r["pair"] == [0, 2]][0]
    printed_maps = maps(printed, code, ancilla_code)
    printed_comparison = {
        key: {
            "to_block2": phase_error(value, ref2[key]),
            "to_block4": phase_error(value, ref4[key]),
        }
        for key, value in printed_maps.items()
    }
    passing = {
        key: [
            [r["column"], *r["pair"]]
            for r in rows
            if r["comparisons"][key]["matches_both"]
        ]
        for key in maps(printed, code, ancilla_code)
    }
    return {
        "source": "Meier, Eastin & Knill, arXiv:1204.4221v1, Fig. 8b",
        "tolerance": m.TOL,
        "selection_rule": "Keep printed gate order and all gates; vary one of two CZ gates at a time. Count the original only once. Passing entries are [column, wire, wire]. Compare separately with printed blocks 2 and 4. Fit one independent global phase per comparison and per map.",
        "distinct_circuits": len(rows),
        "duplicate_baseline_excluded_from_candidate_count": 1,
        "candidate_count_excluding_printed_baseline": len(rows) - 1,
        "printed_pairs": [[3, 2, 4], [4, 0, 3]],
        "printed_comparison": printed_comparison,
        "passing_pairs_against_both_references": passing,
        "known_revision_pair": [0, 2],
        "known_revision": repair,
        "rows": rows,
        "claim_scope": "Circuit identity diagnosis only; changing the printed diagram is not counted as reproducing the paper's printed identity.",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(
            {k: v for k, v in result.items() if k != "rows"},
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    with (args.output.parent / "comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "column",
                "pair",
                "printed_baseline",
                "map",
                "block2_raw",
                "block2_phase_aligned",
                "block2_phase",
                "block4_raw",
                "block4_phase_aligned",
                "block4_phase",
                "matches_both",
            ]
        )
        for row in result["rows"]:
            for key, comps in row["comparisons"].items():
                a, b = comps["to_block2"], comps["to_block4"]
                w.writerow(
                    [
                        row["column"],
                        "-".join(map(str, row["pair"])),
                        row["is_printed_baseline"],
                        key,
                        a["max_abs_residual"],
                        a["phase_aligned_max_abs_residual"],
                        json.dumps(a["phase"]),
                        b["max_abs_residual"],
                        b["phase_aligned_max_abs_residual"],
                        json.dumps(b["phase"]),
                        comps["matches_both"],
                    ]
                )


if __name__ == "__main__":
    main()
