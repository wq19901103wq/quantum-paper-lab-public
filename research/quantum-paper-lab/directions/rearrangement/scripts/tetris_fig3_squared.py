"""Test Lee et al.'s squared-distance assignment on Wang Fig. 3 sequential inputs."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import scipy
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

from tetris_fig3 import assignment_distance


def replay(row, seed):
    side, size = row["reservoir_side"], row["L"]
    start = (side - size) // 2
    target = np.zeros((side, side), dtype=bool)
    target[start:start + size, start:start + size] = True
    targets = np.argwhere(target)
    rng = np.random.default_rng([seed, 0, size])
    linear_totals, squared_plan_lengths = [], []
    for _ in range(row["trials"]):
        loaded = rng.random((side, side)) < 0.5
        if loaded.sum() < len(targets):
            continue
        # A squared-distance optimum may move an atom already on a target.
        squared = cdist(targets, np.argwhere(loaded), metric="sqeuclidean")
        pairs = linear_sum_assignment(squared)
        length = np.sqrt(squared[pairs]).sum()
        linear = assignment_distance(np.argwhere(target & ~loaded), np.argwhere(loaded & ~target))
        linear_totals.append(linear)
        squared_plan_lengths.append(length)
    linear, lengths = np.asarray(linear_totals), np.asarray(squared_plan_lengths)
    assert len(lengths) == row["success"]
    np.testing.assert_allclose([linear.mean(), linear.std(ddof=1)], [row["mean"], row["sd"]], rtol=1e-12)
    change = lengths - linear
    assert np.all(change >= -1e-9)
    result = {key: row[key] for key in ("N", "L", "reservoir_side", "trials", "success", "paper_mean", "paper_sd")}
    result.update(linear_mean=float(linear.mean()), mean=float(lengths.mean()), sd=float(lengths.std(ddof=1)),
                  minus_paper_mean=float(lengths.mean() - row["paper_mean"]),
                  minus_paper_sd=float(lengths.std(ddof=1) - row["paper_sd"]),
                  paired_mean_change=float(change.mean()), paired_se=float(change.std(ddof=1) / np.sqrt(len(change))))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = args.baseline.read_bytes()
    baseline = json.loads(data)
    rows = [replay(row, baseline["seed"]) for row in baseline["rows"] if row["group"] == "sequential"]
    result = dict(reference="https://arxiv.org/abs/1704.07074", paper=baseline["paper"],
                  scope="Diagnostic only. All loaded sites eligible. Minimize sum of squared Euclidean lengths, "
                        "report sum of Euclidean lengths. SciPy assignment ties in row-major input order. "
                        "No collision or movement scheduling model.",
                  units="lattice spacings", seed=baseline["seed"], baseline_sha256=hashlib.sha256(data).hexdigest(),
                  versions=dict(numpy=np.__version__, scipy=scipy.__version__), rows=rows)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
