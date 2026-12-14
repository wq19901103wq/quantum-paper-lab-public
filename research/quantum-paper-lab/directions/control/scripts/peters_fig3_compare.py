"""Compare the revised Fig. 3 sweeps and archived-policy outputs to the authors' source data."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np


def read_sweep(path, axis):
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    values = {float(row[axis]): {key: float(v) if v else None for key, v in row.items()
                                 if key != axis} for row in rows}
    if len(values) != len(rows):
        raise ValueError(f"Duplicate {axis} in {path}")
    return values


def compare_sweeps(source, local):
    rows = []
    for axis, folder, grid in (
        ("detuning", "experimental_run_detuning_sweep", range(-105, 106, 10)),
        ("photon_number", "experimental_run_photon_count_sweep", range(1, 82, 4)),
    ):
        for noisy in (False, True):
            suffix = "_noisy" if noisy else ""
            name = f"{axis}_sweep_results_mlp_sim{suffix}.csv"
            archive = read_sweep(source / folder / name, axis)
            rerun = read_sweep(local / name, axis)
            if set(archive) != set(grid) or set(rerun) != set(grid):
                raise ValueError(f"Unexpected grid in {name}")
            for value in grid:
                a, b = archive[value], rerun[value]
                if a.keys() != b.keys():
                    raise ValueError(f"Unexpected columns in {name}")
                if any((a[k] is None) != (b[k] is None) for k in a):
                    raise ValueError(f"Different missing values at {axis}={value} in {name}")
                delta = {k: b[k] - a[k] if a[k] is not None else None for k in a}
                rows.append(dict(axis=axis, value=value, noisy=noisy, source=f"{folder}/{name}",
                                 author=a, measured=b, difference=delta))
    return rows


def compare_policies(source, local):
    from_author, from_run = [directory / "policy_comparison.npz" for directory in (source, local)]
    with np.load(from_author) as a, np.load(from_run) as b:
        if set(a.files) != set(b.files):
            raise ValueError("Unexpected policy arrays")
        fields = {}
        for key in a.files:
            x, y = a[key], b[key]
            if x.shape != y.shape or x.dtype != y.dtype:
                raise ValueError(f"Incompatible {key}")
            record = dict(shape=x.shape, dtype=str(x.dtype), identical=np.array_equal(x, y))
            if x.dtype.kind in "fiu":
                record["max_abs_difference"] = float(np.max(np.abs(x.astype(float) - y.astype(float))))
            fields[key] = record
        means = {}
        sensitivities = {}
        for name, arr in (("author", a), ("measured", b)):
            depth = arr["depth"].astype(float)
            means[name] = dict(mean_sim=float(depth[:, 0].mean()), mean_expt=float(depth[:, 1].mean()),
                               fraction_expt_deeper=float((depth[:, 1] > depth[:, 0]).mean()))
            sums = arr["episode_sum_squared_kernels"].sum(axis=0)
            sensitivities[name] = np.sqrt(sums / arr["episode_states"].sum()).tolist()
        means["difference"] = {k: means["measured"][k] - means["author"][k] for k in means["author"]}
        difference = np.subtract(sensitivities["measured"], sensitivities["author"])
        sensitivities["difference"] = difference.tolist()
        sensitivities["max_abs_difference"] = float(np.abs(difference).max())
    hashes = {k: hashlib.sha256(p.read_bytes()).hexdigest()
              for k, p in (("author", from_author), ("measured", from_run))}
    return dict(fields=fields, depth_summary=means, rms_sensitivity=sensitivities, sha256=hashes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Original data/source_data_fig3")
    parser.add_argument("--local", type=Path, required=True, help="Rerun CSVs and policy_comparison.npz")
    args = parser.parse_args()
    rows = compare_sweeps(args.source, args.local)
    metrics = dict(sweep_rows=rows, offline=compare_policies(args.source, args.local))
    (args.local / "metrics.json").write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
