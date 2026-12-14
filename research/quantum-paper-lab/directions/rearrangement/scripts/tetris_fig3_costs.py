"""Replay the seven sequential Fig. 3 points with separate assignment and scoring distances."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import scipy
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist


def optimal_with_sources(costs, source_ids):
    restricted = costs[:, np.sort(source_ids)]
    return restricted[linear_sum_assignment(restricted)].sum()


def scores(targets, sources, compare_sources=False):
    straight = cdist(targets, sources, metric="euclidean")
    grid = cdist(targets, sources, metric="cityblock")
    original_pairs = linear_sum_assignment(straight)
    grid_pairs = linear_sum_assignment(grid)
    totals = straight[original_pairs].sum(), grid[original_pairs].sum(), grid[grid_pairs].sum()
    if not compare_sources:
        return totals
    original_sources = original_pairs[1]
    grid_sources = grid_pairs[1]
    replaced = np.setdiff1d(original_sources, grid_sources, assume_unique=True).size
    fixed_grid = optimal_with_sources(grid, original_sources)
    fixed_straight = optimal_with_sources(straight, grid_sources)
    return (*totals, fixed_grid, fixed_straight, replaced)


def compare(row, seed, reference=None):
    size, side = row["L"], row["reservoir_side"]
    start = (side - size) // 2
    target = np.zeros((side, side), dtype=bool)
    target[start:start + size, start:start + size] = True
    rng = np.random.default_rng([seed, 0, size])
    values = []
    for trial in range(row["trials"]):
        loaded = rng.random((side, side)) < .5
        if loaded.sum() < row["N"]:
            continue
        result = scores(np.argwhere(target & ~loaded), np.argwhere(loaded & ~target),
                        compare_sources=reference is not None)
        if trial < 20:
            # The two optimal totals are invariant to fixing occupied sites.
            # Cross-scoring a particular optimal assignment can depend on ties.
            full = scores(np.argwhere(target), np.argwhere(loaded))
            np.testing.assert_allclose([result[0], result[2]], [full[0], full[2]], atol=1e-10)
        values.append(result)
    assert len(values) == row["success"]
    samples = np.asarray(values).T
    straight, rescored, grid = samples[:3]
    assert np.all(rescored >= grid) and np.all(grid + 1e-10 >= straight)
    np.testing.assert_allclose([straight.mean(), straight.std(ddof=1)],
                               [row["mean"], row["sd"]], rtol=1e-12)
    out = {k: row[k] for k in ("L", "N", "reservoir_side", "trials", "success",
                                 "insufficient", "paper_mean", "paper_sd")}
    plans = {"straight": straight, "rescore": rescored, "grid": grid}
    changes = {"score_change": rescored - straight, "assignment_change": grid - rescored,
               "combined_change": grid - straight}
    if reference is not None:
        fixed_grid, fixed_straight, replaced = samples[3:]
        assert np.all(grid <= fixed_grid) and np.all(fixed_grid <= rescored)
        assert np.all(fixed_straight >= straight - 1e-10)
        same_set = replaced == 0
        assert np.all(fixed_grid[same_set] == grid[same_set])
        np.testing.assert_allclose(fixed_straight[same_set], straight[same_set], atol=1e-10, rtol=0)
        plans.update(grid_with_straight_sources=fixed_grid, straight_with_grid_sources=fixed_straight)
        changes.update(rematch_same_sources=fixed_grid - rescored,
                       allow_new_sources=grid - fixed_grid,
                       change_sources_at_straight_cost=fixed_straight - straight)
        np.testing.assert_array_equal(changes["rematch_same_sources"] + changes["allow_new_sources"],
                                      changes["assignment_change"])
        out["source_sets"] = dict(changed=int(np.count_nonzero(~same_set)),
                                  mean_atoms_replaced=float(replaced.mean()),
                                  changed_equal_grid_cost=int(np.count_nonzero(~same_set & (fixed_grid == grid))),
                                  changed_lower_grid_cost=int(np.count_nonzero(fixed_grid > grid)))
    for name, sample in plans.items():
        out[name] = dict(mean=float(sample.mean()), sd=float(sample.std(ddof=1)),
                         minus_paper=float(sample.mean() - row["paper_mean"]))
    for name, diff in changes.items():
        out[name] = dict(mean=float(diff.mean()), paired_se=float(diff.std(ddof=1) / np.sqrt(len(diff))))
    if reference is not None:
        assert out["success"] == reference["success"] and out["N"] == reference["N"]
        for name in ("straight", "rescore", "grid"):
            for field in ("mean", "sd"):
                np.testing.assert_allclose(out[name][field], reference[name][field], atol=1e-10, rtol=0)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--selection-reference", type=Path,
                        help="Split rematching from source selection and verify the archived three scores.")
    args = parser.parse_args()
    source = args.baseline.read_bytes()
    baseline = json.loads(source)
    baseline_hash = hashlib.sha256(source).hexdigest()
    references = {}
    if args.selection_reference:
        reference_bytes = args.selection_reference.read_bytes()
        archive = json.loads(reference_bytes)
        if archive["baseline_sha256"] != baseline_hash or archive["seed"] != baseline["seed"]:
            raise ValueError("Reference belongs to a different baseline or seed")
        references = {row["N"]: row for row in archive["rows"]}
    rows = []
    for row in baseline["rows"]:
        if row["group"] == "sequential":
            reference = references[row["N"]] if args.selection_reference else None
            result = compare(row, baseline["seed"], reference)
            rows.append(result)
            print(result["N"], result["grid"], flush=True)
    metrics = dict(paper=baseline["paper"], reference_url=baseline["reference_url"],
                   baseline_sha256=baseline_hash, seed=baseline["seed"],
                   versions=dict(numpy=np.__version__, scipy=scipy.__version__),
                   units="lattice spacings", rows=rows)
    if args.selection_reference:
        metrics["costs_sha256"] = hashlib.sha256(reference_bytes).hexdigest()
        metrics["scope"] = ("Sequential comparison on the original random stream, occupied target sites fixed. "
                            "Lock Euclidean-selected sources, rematch at city-block cost, then free source selection. "
                            "Also score city-block-selected sources after Euclidean rematching. "
                            "Source identities follow SciPy ties in row-major coordinate order.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
