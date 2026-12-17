"""Replay all completed fixed-budget cells from the Fern five-qubit run."""

import argparse
import csv
import json
from pathlib import Path

import fern_five_precision as fp

HERE = fp.HERE.parent / "fern-five-cells-20261217"


def reproduce(batches):
    controls = fp.first.comparison(
        json.loads((fp.first.HERE / "batches.json").read_text())
    )["controls"]
    if not all(c["passed"] for c in controls):
        raise ValueError("failed low-level control")
    if not 1 <= len(batches) <= len(fp.FACTORS):
        raise ValueError("invalid number of completed cells")
    results = []
    for key, batch in zip(fp.FACTORS, batches):
        cfg = fp.plan(*key)
        if cfg != batch["config"]:
            raise ValueError("nonconsecutive or modified sampling plan")
        grids = iter(batch["measurements"])

        def read(grid):
            data = next(grids, None)
            if data is None or grid != data["grid"]:
                raise ValueError("missing or incorrect grid")
            return data

        results.append(fp.evaluate(cfg, read))
        if next(grids, None) is not None:
            raise ValueError("extra grid")
    return dict(
        source="Jesse Fern, quant-ph/0703258v3, Tables III and IV, five-qubit code",
        tolerance_pp=fp.first.TOL,
        controls=controls,
        planned_cells=len(fp.FACTORS),
        completed_cells=len(results),
        passed=sum(r["passed"] for r in results),
        total_trees=sum(r["trees"] for r in results),
        comparisons=results,
        paper_reproduced=False,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--batches", type=Path, default=HERE / "batches.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = reproduce(json.loads(args.batches.read_text()))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(report["comparisons"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(report["comparisons"])


if __name__ == "__main__":
    main()
