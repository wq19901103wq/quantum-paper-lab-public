#!/usr/bin/env python3
"""Choose the lowest logical-plus error rate among ME, UE and UEA."""

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

SCHEMES = ("ME", "UE", "UEA")
INPUTS = {
    "layout_priority": "results/colmenarez-layout-20261218/comparison.csv",
    "preprint": "results/colmenarez-plus-20261215/comparison.csv",
    "journal": "results/colmenarez-mirror-20261215/s4.csv",
    "local": "results/colmenarez-exact-20261217/comparison.csv",
}


def _read(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def _key(row):
    return row["layout"], row["scheme"], int(row["d"]), float(row["p"])


def _tol(q, half_bar, shots):
    return 3 * math.sqrt(half_bar**2 + q * (1 - q) / shots) + 0.002 * q


def analyze(layout_rows, preprint_rows, journal_rows, local_rows):
    original = {"preprint": {}, "journal": {}}
    halfbars, locals_by_key = {}, {}
    p_by_index = {}
    for row in preprint_rows:
        k = _key(row)
        index_key = (row["layout"], row["scheme"], int(row["d"]), int(row["index"]))
        if index_key in p_by_index:
            raise ValueError("duplicate grid point")
        p_by_index[index_key] = float(row["p"])
        if row["figure"]:
            original["preprint"][k] = float(row["figure"])
            halfbars[k] = float(row["half_bar"])

    def check_grid(row, layout):
        index_key = (layout, row["scheme"], int(row["d"]), int(row["index"]))
        p = p_by_index[index_key]
        if row.get("p") and p != float(row["p"]):
            raise ValueError("conflicting p for same index")
        return layout, row["scheme"], int(row["d"]), p

    def merge(table, k, value):
        if k in table and table[k] != value:
            raise ValueError(f"conflicting data {k}")
        table[k] = value

    for row in journal_rows:
        k = check_grid(row, row["layout"])
        if row["journal"]:
            merge(original["journal"], k, float(row["journal"]))
    for row in local_rows:
        k = check_grid(row, row["layout"])
        n = int(row["local_grid_shots"])
        merge(locals_by_key, k, (int(row["local_grid_errors"]) / n, n))
    # Prefer paired values in the requested layout comparison. The raw source
    # tables above supply one-sided groups omitted by that paired comparison.
    version_names = {"preprint_fig5": "preprint", "journal_s4": "journal"}
    for row in layout_rows:
        version = version_names[row["version"]]
        for layout, paper_col, shots_col, errors_col in (
            ("rotated", "paper_rotated", "rotated_shots", "rotated_errors"),
            ("unrotated", "paper_unrotated", "unrotated_shots", "unrotated_errors"),
        ):
            if not row[paper_col] and not row[shots_col]:
                continue
            k = check_grid(row, layout)
            if row[paper_col]:
                merge(original[version], k, float(row[paper_col]))
            if row[shots_col] and row[errors_col]:
                n = int(row[shots_col])
                merge(locals_by_key, k, (int(row[errors_col]) / n, n))

    # Keep even the groups with no markers in any panel.
    groups = {(l, d, p) for (l, s, d, i), p in p_by_index.items()}
    records, incomplete = [], []
    sources = (
        ("preprint_fig5", original["preprint"]),
        ("journal_s4", original["journal"]),
        ("local_fixed_two_batch", locals_by_key),
    )
    for layout, d, p in sorted(groups):
        missing = {
            s: [name for name, src in sources if (layout, s, d, p) not in src]
            for s in SCHEMES
        }
        missing = {s: names for s, names in missing.items() if names}
        if missing:
            incomplete.append(
                {
                    "layout": layout,
                    "d": d,
                    "p": p,
                    "missing_schemes": list(missing),
                    "missing_sources": missing,
                }
            )
            continue
        for version in ("preprint", "journal"):
            paper_rates = {s: original[version][(layout, s, d, p)] for s in SCHEMES}
            local_rates = {s: locals_by_key[(layout, s, d, p)][0] for s in SCHEMES}
            tolerances = {
                s: _tol(
                    paper_rates[s],
                    halfbars[(layout, s, d, p)],
                    locals_by_key[(layout, s, d, p)][1],
                )
                for s in SCHEMES
            }
            paper_min, local_min = min(paper_rates.values()), min(local_rates.values())
            paper_best = [s for s in SCHEMES if paper_rates[s] == paper_min]
            local_best = [s for s in SCHEMES if local_rates[s] == local_min]
            second = sorted(local_rates.values())[1]
            paper_second = sorted(paper_rates.values())[1]
            robust = [
                s
                for s in local_best
                if all(
                    local_rates[s] + tolerances[s] < local_rates[o] - tolerances[o]
                    for o in SCHEMES
                    if o != s
                )
            ]
            row = {
                "version": version,
                "layout": layout,
                "d": d,
                "p": p,
                "paper_best": ";".join(paper_best),
                "local_best": ";".join(local_best),
                "robust_best": ";".join(robust),
                "reversal": not bool(set(paper_best) & set(local_best)),
                "paper_best_rate": paper_min,
                "local_best_rate": local_min,
                "best_rate_difference": local_min - paper_min,
                "paper_second_best_gap": paper_second - paper_min,
                "paper_second_best_scheme": ";".join(
                    s for s in SCHEMES if paper_rates[s] == paper_second
                ),
                "local_second_best_gap": second - local_min,
                "local_second_best_scheme": ";".join(
                    s for s in SCHEMES if local_rates[s] == second
                ),
                "paper_rates": paper_rates,
                "local_rates": local_rates,
                "tolerances": tolerances,
            }
            for s in SCHEMES:
                row[f"paper_{s}"] = paper_rates[s]
                row[f"local_{s}"] = local_rates[s]
                row[f"delta_{s}"] = local_rates[s] - paper_rates[s]
                row[f"tolerance_{s}"] = tolerances[s]
            records.append(row)

    summaries = {}
    for version in ("preprint", "journal"):
        rows = [r for r in records if r["version"] == version]
        chosen = Counter(s for r in rows for s in r["local_best"].split(";"))
        paper_chosen = Counter(s for r in rows for s in r["paper_best"].split(";"))
        reversals = [r for r in rows if r["reversal"]]
        robust_counts = Counter(
            s for r in rows for s in r["robust_best"].split(";") if s
        )
        worst = max(rows, key=lambda r: abs(r["best_rate_difference"]), default=None)
        summaries[version] = {
            "complete_groups": len(rows),
            "local_best_selections_including_ties": dict(chosen),
            "paper_best_selections_including_ties": dict(paper_chosen),
            "reversals": len(reversals),
            "reversal_points": [point(r) for r in reversals],
            "robust_selections": dict(robust_counts),
            "worst_best_rate_difference": point(worst) if worst else None,
        }
    return {
        "scope": "logical-plus three-encoding pointwise best; fixed two batches only",
        "inputs": list(INPUTS.values()),
        "schemes": list(SCHEMES),
        "complete_groups_per_version": {
            v: sum(r["version"] == v for r in records) for v in ("preprint", "journal")
        },
        "incomplete_group_count": len(incomplete),
        "incomplete_groups": incomplete,
        "summaries": summaries,
        "rows": records,
    }


def point(row):
    return {
        k: row[k]
        for k in (
            "version",
            "layout",
            "d",
            "p",
            "paper_best",
            "local_best",
            "paper_best_rate",
            "local_best_rate",
            "best_rate_difference",
        )
    }


def write_csv(path, result):
    fields = [
        "version",
        "layout",
        "d",
        "p",
        "paper_ME",
        "paper_UE",
        "paper_UEA",
        "local_ME",
        "local_UE",
        "local_UEA",
        "delta_ME",
        "delta_UE",
        "delta_UEA",
        "paper_best",
        "paper_best_rate",
        "local_best",
        "local_best_rate",
        "best_rate_difference",
        "paper_second_best_scheme",
        "paper_second_best_gap",
        "local_second_best_scheme",
        "local_second_best_gap",
        "robust_best",
        "reversal",
        "tolerance_ME",
        "tolerance_UE",
        "tolerance_UEA",
    ]
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(
            {field: row[field] for field in fields} for row in result["rows"]
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    args = parser.parse_args()
    result = analyze(*[_read(args.root / path) for path in INPUTS.values()])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    write_csv(args.output.with_name("comparison.csv"), result)


if __name__ == "__main__":
    main()
