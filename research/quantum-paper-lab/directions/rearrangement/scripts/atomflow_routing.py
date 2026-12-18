"""Trace labeled atoms through the archived AtomFlow Fig. 7 actions."""

import argparse
import csv
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(HERE))
import atomflow_grid as grid

REFERENCE = BASE / "results/atomflow-grid-20261216/reference.json"
INNER = BASE / "results/atomflow-packets-20261217/inner.json"


def trace(data, moves):
    state = {i: p for i, p in enumerate(sorted(grid.occupied(data["start"])), 1)}
    initial = len(state)
    records = []
    stages = [dict((r, sum(p[0] == r for p in state.values())) for r in range(24))]
    for action, (flags, steps) in enumerate(moves, 1):
        source, dest = [], []
        from itertools import product

        for a, b in zip(product(*steps[0]), product(*steps[-1])):
            source.append(a)
            dest.append(b)
        pairs = dict(zip(source, dest))
        updated = {}
        for atom, loc in list(state.items()):
            selected = loc in pairs
            target = pairs.get(loc, loc)
            oob = selected and not (0 <= target[0] < 24 and 0 <= target[1] < 24)
            records.append(
                {
                    "sequence": "author",
                    "atom": atom,
                    "action": action,
                    "flags": flags,
                    "source_rows": ";".join(map(str, sorted({p[0] for p in source}))),
                    "source_columns": ";".join(
                        map(str, sorted({p[1] for p in source}))
                    ),
                    "destination_rows": ";".join(
                        map(str, sorted({p[0] for p in dest}))
                    ),
                    "destination_columns": ";".join(
                        map(str, sorted({p[1] for p in dest}))
                    ),
                    "row_before": loc[0],
                    "column_before": loc[1],
                    "selected": int(selected),
                    "row_after": "" if oob else target[0],
                    "column_after": "" if oob else target[1],
                    "out_of_bounds": int(oob),
                }
            )
            if not oob:
                updated[atom] = target
        if len(set(updated.values())) != len(updated):
            raise ValueError("two atoms on a single site")
        state = updated
        stages.append({r: sum(p[0] == r for p in state.values()) for r in range(24)})
    if len(state) != initial - sum(
        r["out_of_bounds"] for r in records if r["selected"]
    ):
        raise AssertionError("atom loss does not match action trace")
    return state, records, stages


def analyze(data, inner):
    paper = grid.occupied(data["paper"])
    target = {(r + 2, c + 4) for r, c in grid.occupied(data["goal"], 20, 16)}
    center = {(r, c) for r in range(2, 22) for c in range(4, 20)}
    output, records = {}, []
    for name, seq in (
        ("author_88131be", data),
        ("inner_priority_local", dict(data, **inner)),
    ):
        state, trace_rows, stages = trace(data, seq["moves"])
        if set(state.values()) != grid.occupied(seq["executed"]):
            raise AssertionError(
                f"identity trace disagrees with saved execution: {name}"
            )
        output[name] = (state, stages)
        for row in trace_rows:
            row["sequence"] = name
            records.append(row)
    summaries, row_table = {}, []
    for name, (atoms, stages) in output.items():
        occupied = set(atoms.values())
        miss, extra = paper - occupied, occupied - paper
        rows = []
        for r in range(24):
            pc = len({p for p in paper if p[0] == r})
            rc = len({p for p in occupied if p[0] == r})
            m = len({p for p in miss if p[0] == r})
            e = len({p for p in extra if p[0] == r})
            first = (
                next(
                    (
                        i
                        for i in range(1, len(stages))
                        if stages[i][r] > pc
                        and all(stages[j][r] > pc for j in range(i, len(stages)))
                    ),
                    None,
                )
                if rc > pc
                else None
            )
            rows.append(
                dict(
                    sequence=name,
                    row=r,
                    result=rc,
                    paper=pc,
                    paper_only=m,
                    run_only=e,
                    surplus=max(0, rc - pc),
                    minimum_deletions_to_match_row_total=max(0, rc - pc),
                    first_permanent_surplus_action=first,
                    row_counts_by_stage=";".join(map(str, (s[r] for s in stages))),
                )
            )
            row_table.append(rows[-1])
        summaries[name] = dict(
            actions=len(stages) - 1,
            initial=sum(stages[0].values()),
            final=len(occupied),
            removed=sum(stages[0].values()) - len(occupied),
            center_diff=len((occupied ^ target) & center),
            paper_only=len(miss),
            run_only=len(extra),
            hamming_gap=len(miss) + len(extra),
            arbitrary_loss_gap_lower_bound=len(miss),
            arbitrary_loss_can_exact_match=not miss,
            rows=rows,
            missing_coordinates=[list(p) for p in sorted(miss)],
            extra_coordinates=[list(p) for p in sorted(extra)],
            extra_atoms=[
                {"atom": atom, "coordinate": list(pos)}
                for atom, pos in sorted(atoms.items())
                if pos in extra
            ],
        )
    return {"summary": summaries, "trace": records, "rows": row_table}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    data, inner = json.loads(REFERENCE.read_text()), json.loads(INNER.read_text())
    report = analyze(data, inner)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "paper_id": "arxiv:2607.11490v1",
        "figure": "7b",
        "protocol": "results/atomflow-routing-20261218/protocol.md",
        "model": "24x24 binary lattice; labeled atoms follow all 38 recorded paired actions; no fitted deletion",
        "tolerance_cells": 0,
        "inputs": [
            "results/atomflow-grid-20261216/reference.json",
            "results/atomflow-packets-20261217/inner.json",
        ],
        "summary": report["summary"],
        "paper_reproduced": False,
        "interpretation": "Loss-only perturbations cannot create atoms at paper-only final coordinates; their count is a strict lower bound on any remaining cell gap.",
        "author_code": "88131be action sequence already generated from the version-pinned source; this run replays the archived instructions, not source code.",
    }
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    fields = list(report["trace"][0])
    with args.output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(report["trace"])


if __name__ == "__main__":
    main()
