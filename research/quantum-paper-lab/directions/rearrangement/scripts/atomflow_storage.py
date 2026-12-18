"""Exhaustive test of a shared priority order for AtomFlow Fig. 7 side storage."""

import argparse
import csv
import itertools
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
RESULT = BASE / "results/atomflow-decisions-20261218/metrics.json"
SLOTS = (0, 1, 2, 3, 20, 21, 22, 23)


def prefix_errors(rows, field):
    eligible = [r for r in rows if 0 < len(r[field]) < 8]
    scored = []
    for order in itertools.permutations(SLOTS):
        mismatch = {}
        for row in eligible:
            actual = set(row[field])
            prefix = set(order[: len(actual)])
            mismatch[row["row"]] = len(actual ^ prefix)
        scored.append((sum(mismatch.values()), order, mismatch))
    best = min(s[0] for s in scored)
    winners = [s for s in scored if s[0] == best]
    worst_value = max(s[0] for s in scored)
    worst = next(s for s in scored if s[0] == worst_value)
    witness = winners[0]
    return {
        "eligible_rows": [r["row"] for r in eligible],
        "best_mismatch_cells": best,
        "best_order_count": len(winners),
        "best_order": list(witness[1]),
        "best_row_mismatches": witness[2],
        "worst_mismatch_cells": worst_value,
        "worst_order": list(worst[1]),
        "worst_row_mismatches": worst[2],
        "evaluated_orders": len(scored),
        "exact_common_prefix_exists": best == 0,
    }


def analyze(source):
    rows = source["rows"]
    paper = prefix_errors(rows, "paper")
    author = prefix_errors(rows, "author")
    return {
        "scope": "partial side-storage rows only; full center and full top/bottom rows excluded",
        "side_columns": list(SLOTS),
        "paper": paper,
        "author": author,
        "prior_full_board_difference_cells": source["author"]["board_errors"],
        "prior_full_board_atom_delta": source["author"]["remaining"]
        - source["author"]["paper_remaining"],
        "author_exactly_reproduces_paper": source["author"]["paper_reproduced"],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    data = analyze(json.loads(RESULT.read_text()))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    csv_path = args.output.with_name("comparison.csv")
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            (
                "图层",
                "适用行",
                "行数",
                "遍历次序数",
                "最少差格",
                "最优次序数",
                "最优见证次序",
                "最坏差格",
                "最坏次序",
            )
        )
        for name, label in (("paper", "图7b原图"), ("author", "作者仿真")):
            result = data[name]
            writer.writerow(
                (
                    label,
                    " ".join(map(str, result["eligible_rows"])),
                    len(result["eligible_rows"]),
                    result["evaluated_orders"],
                    result["best_mismatch_cells"],
                    result["best_order_count"],
                    " ".join(map(str, result["best_order"])),
                    result["worst_mismatch_cells"],
                    " ".join(map(str, result["worst_order"])),
                )
            )


if __name__ == "__main__":
    main()
