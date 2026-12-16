"""Add 320,000 Concat-Matching shots for GraphQEC Fig. S1 d=7, p=0.0045.

Reuses sample_graphqec_matching.simulate with fresh seeds (start=1000, i.e.
425242..425273) and compares both the fresh 320k and the combined 400k shots
with the initial-submission count (7,101 errors in 80,000 shots).
"""

import argparse
import csv
import json
from pathlib import Path
import time

from graphqec_d5 import estimate
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--initial", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    from sample_graphqec_matching import COMMIT, INITIAL, digest, initialize, simulate

    root = args.upstream.resolve()
    git = ["git", "-C", str(root)]
    if subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip() != COMMIT:
        raise ValueError("unexpected checkout")
    if subprocess.check_output(git + ["status", "--porcelain", "--", "graphqec"]):
        raise ValueError("dirty upstream")
    if digest(args.initial.read_bytes()) != INITIAL:
        raise ValueError("unexpected initial counts")
    initialize(root)

    started = time.monotonic()
    extra = simulate(7, 0.0045, 320_000, start=1000)
    old_errors = 7538
    author_errors = 7101
    total_shots = 400_000
    combined_errors = old_errors + extra["errors"]
    local, se = estimate(combined_errors, total_shots, 7)
    author, ase = estimate(author_errors, 80_000, 7)
    delta = local - author
    limit = 3 * (se * se + ase * ase) ** 0.5
    extra_rate, extra_se = estimate(extra["errors"], 320_000, 7)
    comparison = dict(
        d=7,
        p=0.0045,
        method="ConcatMatching",
        shots=total_shots,
        old_80k_errors=old_errors,
        extra_320k_errors=extra["errors"],
        combined_errors=combined_errors,
        author_errors_80k=author_errors,
        local_per_round=local,
        local_se=se,
        author_per_round=author,
        difference=delta,
        limit_3se=limit,
        within=abs(delta) < limit,
        extra_320k_per_round=extra_rate,
        extra_320k_difference=extra_rate - author,
        figure_read=0.01376846411815432,
        difference_vs_figure=local - 0.01376846411815432,
    )
    args.output.mkdir(parents=True, exist_ok=True)
    metrics = dict(
        paper_reproduced=False,
        scope="GraphQEC Fig. S1 Concat-Matching d=7 p=0.0045, 80k existing + 320k fresh",
        seed_start=1000,
        seeds=[425242, 425273],
        dem_sha256=extra["dem_sha256"],
        stream_errors=extra["stream_errors"],
        elapsed_seconds=time.monotonic() - started,
        comparison=comparison,
    )
    (args.output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    with (args.output / "comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(comparison))
        w.writeheader()
        w.writerow(comparison)
    print(json.dumps(comparison, indent=2), flush=True)


if __name__ == "__main__":
    main()
