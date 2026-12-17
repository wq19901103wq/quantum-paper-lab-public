"""Replay the two archived Fig. 7 operation sequences and audit outer parking."""

import argparse
import csv
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
RESULTS = BASE / "results"
GRID_RESULT = RESULTS / "atomflow-grid-20261216" / "reference.json"
INNER_RESULT = RESULTS / "atomflow-packets-20261217" / "inner.json"
sys.path.insert(0, str(HERE))
import atomflow_grid as grid


def run_sequence(initial, moves):
    state = grid.occupied(initial)
    initial_count = len(state)
    history = []
    row_removed = [0] * 24
    row_in = [0] * 24
    for index, (flags, steps) in enumerate(moves):
        before = state
        state = grid.apply_move(state, flags, steps)
        lost = before - state
        gained = state - before
        for r, _ in lost:
            row_removed[r] += 1
        for r, _ in gained:
            row_in[r] += 1
        history.append(
            {
                "move": index,
                "flags": flags,
                "source_rows": sorted({r for r, _ in lost}),
                "destination_rows": sorted({r for r, _ in gained}),
                "removed": len(lost) - len(gained) if flags & 1 else 0,
                "count_before": len(before),
                "count_after": len(state),
            }
        )
    if len(state) != initial_count - sum(m["removed"] for m in history):
        raise AssertionError("global atom conservation failed")
    return state, history, row_removed, row_in


def balanced(row, state):
    """Counterfactual final packing only. Preserve the number left by the moves."""
    if not 2 <= row < 22:
        return state
    inner = {(r, c) for r, c in state if 4 <= c < 20}
    n = len(state) - len(inner)
    left = (n + 1) // 2
    return (
        inner
        | {(row, 3 - i) for i in range(left)}
        | {(row, 20 + i) for i in range(n - left)}
    )


def analyze(data, inner):
    initial = grid.occupied(data["start"])
    paper = grid.occupied(data["paper"])
    goal = {(r + 2, c + 4) for r, c in grid.occupied(data["goal"], 20, 16)}
    center = set((r, c) for r in range(2, 22) for c in range(4, 20))
    outside = {(r, c) for r in range(24) for c in range(24)} - center
    assert paper & center == goal
    results = {}
    for name, moves in (
        ("author", data["moves"]),
        ("inner_priority_local", inner["moves"]),
    ):
        state, history, removed_rows, moved_rows = run_sequence(data["start"], moves)
        if state != grid.occupied(
            data["executed"] if name == "author" else inner["executed"]
        ):
            raise AssertionError(
                "sequence replay disagrees with archived executed grid"
            )
        results[name] = dict(
            state=state,
            history=history,
            removed_rows=removed_rows,
            moved_rows=moved_rows,
        )
    author = results["author"]["state"]
    inner_state = results["inner_priority_local"]["state"]
    row_records = []
    for r in range(24):
        rowcells = {(r, c) for c in range(24)}
        targetrow = rowcells & paper
        for name, state in (("author", author), ("inner_priority_local", inner_state)):
            miss = (paper - state) & rowcells
            extra = (state - paper) & rowcells
            mismatch_center = ((state ^ goal) & center) & rowcells
            mismatch_outer = ((state ^ paper) & outside) & rowcells
            current = state & rowcells
            variant = balanced(r, current)
            assert len(variant) == len(current)
            lost = results[name]["removed_rows"][r]
            gained = results[name]["moved_rows"][r]
            assert len(initial & rowcells) - lost + gained == len(current)
            row_records.append(
                {
                    "sequence": name,
                    "row": r,
                    "initial": len(initial & rowcells),
                    "final": len(state & rowcells),
                    "paper": len(targetrow),
                    "center_final": len(state & center & rowcells),
                    "center_paper": len(paper & center & rowcells),
                    "outer_final": len(state & outside & rowcells),
                    "outer_paper": len(paper & outside & rowcells),
                    "paper_only": len(miss),
                    "run_only": len(extra),
                    "center_cell_diff": len(mismatch_center),
                    "outer_cell_diff": len(mismatch_outer),
                    "net_surplus": max(0, len(extra) - len(miss)),
                    "min_relocations_if_preserving_row": min(len(miss), len(extra)),
                    "balanced_left_diff": len(variant ^ targetrow),
                    "net_departures": lost,
                    "net_arrivals": gained,
                    "min_replacements_for_exact_row": max(len(miss), len(extra)),
                    "paper_only_columns": ";".join(str(c) for _, c in sorted(miss)),
                    "run_only_columns": ";".join(str(c) for _, c in sorted(extra)),
                    "row_count_delta": len(state & rowcells) - len(initial & rowcells),
                }
            )
    coords = sorted(author ^ paper)
    inner_coords = sorted(inner_state ^ paper)
    return {
        "paper": paper,
        "goal": goal,
        "center": center,
        "outside": outside,
        "sequences": results,
        "rows": row_records,
        "author_diff_coords": coords,
        "inner_diff_coords": inner_coords,
        "author_only_paper": len(paper - author),
        "author_only_run": len(author - paper),
        "inner_only_paper": len(paper - inner_state),
        "inner_only_run": len(inner_state - paper),
        "center_author_diff": len((author ^ goal) & center),
        "center_inner_diff": len((inner_state ^ goal) & center),
        "outer_author_diff": len((author ^ paper) & outside),
        "outer_inner_diff": len((inner_state ^ paper) & outside),
        "initial_count": len(initial),
        "paper_count": len(paper),
        "author_count": len(author),
        "inner_count": len(inner_state),
        "author_removed": len(initial) - len(author),
        "inner_removed": len(initial) - len(inner_state),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    data = json.loads(GRID_RESULT.read_text())
    inner = json.loads(INNER_RESULT.read_text())
    report = analyze(data, inner)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "paper_id": "arxiv:2607.11490",
        "figure": "7",
        "protocol": "results/atomflow-edges-20261217/protocol.md",
        "model": "24x24 binary lattice; archived moves; inner priority is local diagnostic",
        "tolerance_cells": 0,
        "paper_mask_source": "state_array_sorted in atomflow-grid-20261216/reference.json; post-hoc only",
        "inputs": {
            "author_sequence": "atomflow-grid-20261216/reference.json",
            "inner_sequence": "atomflow-packets-20261217/inner.json",
        },
        "summary": {
            k: v
            for k, v in report.items()
            if k not in ("paper", "goal", "center", "outside", "sequences", "rows")
        },
        "sequences": {
            name: {
                "actions": len(value["history"]),
                "initial_count": report["initial_count"],
                "final_count": len(value["state"]),
                "removed_total": sum(a["removed"] for a in value["history"]),
                "action_conservation": all(
                    a["count_after"] == a["count_before"] - a["removed"]
                    for a in value["history"]
                ),
            }
            for name, value in report["sequences"].items()
        },
        "balanced_left_cell_diff": sum(
            x["balanced_left_diff"] for x in report["rows"] if x["sequence"] == "author"
        ),
        "rule_diagnostics": {
            "predeclared_candidate_rule": "same continuous capacity rule per row; keep order; split odd remainder with extra atom to left; overflow removed using existing edge-exit action",
            "status": "not identifiable from archived sequences alone: sequences encode selected coordinates, not rejected candidates or parking choice rule",
            "fixed_operation_result": "see per-row records and exact cell delta arrays; no extra row-specific tuning",
            "author_diff_coordinates_row_col": [
                list(p) for p in report["author_diff_coords"]
            ],
            "inner_diff_coordinates_row_col": [
                list(p) for p in report["inner_diff_coords"]
            ],
            "per_row_lower_bounds": [
                {
                    k: v
                    for k, v in rec.items()
                    if k
                    in (
                        "sequence",
                        "row",
                        "paper_only",
                        "run_only",
                        "net_surplus",
                        "min_relocations_if_preserving_row",
                        "min_replacements_for_exact_row",
                    )
                }
                for rec in report["rows"]
            ],
        },
        "paper_reproduced": False,
        "local_variant": True,
        "limits": [
            "no author source code is included",
            "no candidate-list/log data records rejected parking positions",
            "diagnostic is not whole-paper reproduction",
        ],
    }
    args.output.write_text(json.dumps(payload, indent=2) + "\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(report["rows"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(report["rows"])


if __name__ == "__main__":
    main()
