"""Change only row displacement on compact rows where all atoms fit in the target band."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from tetris_fig3 import parallel_distance


def compare(row, seed):
    size, side = row["L"], row["reservoir_side"]
    offset = (side - size) // 2
    rng = np.random.default_rng([seed, 0, size])
    samples = []
    insufficient = unfilled = 0
    for _ in range(row["trials"]):
        loaded = rng.random((side, side)) < .5
        if loaded.sum() < row["N"]:
            insufficient += 1
            continue
        original = parallel_distance(loaded, size, offset, False)
        variant = parallel_distance(loaded, size, offset, False, compact_surplus=True)
        if (original < 0) != (variant < 0):
            raise ValueError("Changing horizontal displacement affected selection")
        if original < 0:
            unfilled += 1
            continue
        samples.append((original, variant))
    before, after = np.array(samples).T
    assert (len(before), insufficient, unfilled) == (row["success"], row["insufficient"], row["unfilled"])
    np.testing.assert_allclose([before.mean(), before.std(ddof=1)], [row["mean"], row["sd"]], rtol=1e-12)
    diff = after - before
    return dict(N=row["N"], L=size, trials=row["trials"], insufficient=insufficient, unfilled=unfilled,
                success=len(before), paper_mean=row["paper_mean"], paper_sd=row["paper_sd"],
                original_mean=float(before.mean()), original_minus_paper=row["difference"],
                variant_mean=float(after.mean()), variant_sd=float(after.std(ddof=1)),
                variant_minus_paper=float(after.mean() - row["paper_mean"]),
                change=float(diff.mean()), paired_se=float(diff.std(ddof=1) / np.sqrt(len(diff))),
                changed_trials=int(np.count_nonzero(diff)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    raw = args.baseline.read_bytes()
    baseline = json.loads(raw)
    rows = [compare(row, baseline["seed"]) for row in baseline["rows"] if row["group"] == "compact"]
    report = dict(paper=baseline["paper"], baseline_sha256=hashlib.sha256(raw).hexdigest(),
                  seed=baseline["seed"], units="lattice spacings", rows=rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
