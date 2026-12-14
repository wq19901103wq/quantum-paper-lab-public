"""Test the loading distribution and target position separately on the same staggered inputs."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from tetris_fig3 import parallel_distance


def summary(values, insufficient, row):
    success = values[values >= 0]
    mean, sd = float(success.mean()), float(success.std(ddof=1))
    return dict(success=len(success), insufficient=int(insufficient),
                unfilled=len(values)-int(insufficient)-len(success), mean=mean, sd=sd,
                mean_minus_paper=mean-row["paper_mean"], sd_minus_paper=sd-row["paper_sd"])


def paired(original, alternative):
    shared = (original >= 0) & (alternative >= 0)
    changes = alternative[shared] - original[shared]
    return dict(paired_success=len(changes), paired_change=float(changes.mean()),
                paired_se=float(changes.std(ddof=1) / np.sqrt(len(changes))))


def compare(row, seed):
    size, side, target = row["L"], row["reservoir_side"], row["N"]
    assert side == size + 1 and target == (size * size + 1) // 2
    rng = np.random.default_rng([seed, 1, size])
    rounding = np.random.default_rng([seed, 1, size, 1])
    trials = row["trials"]
    distances = np.full((trials, 2), -1, dtype=int)
    positions = {(dy, dx): np.full(trials, -1, dtype=int) for dy, dx in ((0, 1), (1, 0), (1, 1))}
    deficient = np.zeros(2, dtype=int)
    for trial in range(trials):
        u = rng.random((side, side))
        count = u.size // 2 + (rounding.integers(2) if u.size % 2 else 0)
        cutoff = np.partition(u.ravel(), count - 1)[count - 1]
        fixed = u <= cutoff
        assert fixed.sum() == count
        independent = u < .5
        for method, mask in enumerate((independent, fixed)):
            if mask.sum() < target:
                deficient[method] += 1
            else:
                distances[trial, method] = parallel_distance(mask, size, 0, True)
        if independent.sum() >= target:
            for (dy, dx), values in positions.items():
                values[trial] = parallel_distance(independent, size, dy, True, column_offset=dx)
    original = distances[:, 0]
    before = summary(original, deficient[0], row)
    after = summary(distances[:, 1], deficient[1], row)
    for key in ("success", "insufficient", "unfilled"):
        assert before[key] == row[key]
    np.testing.assert_allclose([before["mean"], before["sd"]], [row["mean"], row["sd"]], rtol=1e-12)
    anchors = [dict(row_offset=dy, column_offset=dx, **summary(values, deficient[0], row),
                    **paired(original, values)) for (dy, dx), values in positions.items()]
    return dict(L=size, N=target, side=side, trials=trials, paper_mean=row["paper_mean"],
                paper_sd=row["paper_sd"], independent=before, fixed=after,
                fixed_vs_independent=paired(original, distances[:, 1]), independent_other_anchors=anchors)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    raw = args.baseline.read_bytes()
    baseline = json.loads(raw)
    rows = [compare(row, baseline["seed"]) for row in baseline["rows"] if row["group"] == "staggered"]
    report = dict(paper=baseline["paper"], baseline_sha256=hashlib.sha256(raw).hexdigest(),
                  seed=baseline["seed"], units="lattice spacings", rows=rows)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
