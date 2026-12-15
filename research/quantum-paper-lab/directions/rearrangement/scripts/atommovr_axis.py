"""Offline 100-shot compatibility check for AtomMovr Fig. 3 lower-bound sizes.

Uses only the Python 3 standard library.  The primary input is the archived
paired shots (Euclidean and grid bottleneck distances from each initial state).
"""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import random

BASE = Path(__file__).resolve().parents[1]
RUN_DIR = Path("results/atommovr-fig3-20261210")
AUTHOR_DIR = Path("results/atommovr-fig3-author-20261210")
SHOTS_ZIP = RUN_DIR / "shots.zip"
FRESH_METRICS = RUN_DIR / "metrics.json"
AUTHOR_METRICS = AUTHOR_DIR / "metrics.json"

SIZES = (49, 81, 144, 225, 324, 441)
RESERVOIR_SIDE = (10, 14, 18, 22, 26, 30)
MAPPINGS = (
    ("notebook", "Notebook 目标规模"),
    ("same_target", "图上目标数"),
)
DISTANCES = (("Z*", "euclidean_ms"), ("Z* (grid)", "moves_ms"))
SHOTS = 100
BLOCK = 10
RESAMPLES = 10000
SEED = 20261216
ALPHA = 0.05
MEAN_TOL = 1e-9
GRID_STEP_MS = 5e-6 / 0.1 * 1000.0

CSV_FIELDS = (
    "mapping",
    "mapping_label",
    "target_sites",
    "actual_n",
    "reservoir_side",
    "distance",
    "paper_ms",
    "local_mean_ms",
    "metrics_mean_ms",
    "mean_check_abs_ms",
    "local_sd_ms",
    "single_batch_se_ms",
    "two_batch_se_ms",
    "delta_ms",
    "delta_percent",
    "simultaneous_low_ms",
    "simultaneous_high_ms",
    "standardized_delta",
    "paper_inside",
)


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def mean_and_sd(values, ddof=1):
    n = len(values)
    if n <= ddof:
        raise ValueError("Not enough observations")
    avg = math.fsum(values) / n
    variance = math.fsum((x - avg) ** 2 for x in values) / (n - ddof)
    return avg, math.sqrt(variance)


def read_paper(path):
    data = json.loads(Path(path).read_text())
    paper = data.get("paper_times_ms")
    if not isinstance(paper, dict):
        raise ValueError("Missing paper_times_ms in author metrics")
    result = {}
    for paper_name, _ in DISTANCES:
        values = paper.get(paper_name)
        if not isinstance(values, list) or len(values) != len(SIZES):
            raise ValueError(f"Unexpected paper series: {paper_name}")
        if any(
            not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0
            for v in values
        ):
            raise ValueError(f"Invalid paper value in {paper_name}")
        result[paper_name] = [float(v) for v in values]
    return result


def read_metrics_rows(path):
    data = json.loads(Path(path).read_text())
    rows = {}
    for row in data.get("rows", []):
        method, mapping = row.get("method"), row.get("mapping")
        if method in dict(DISTANCES) and mapping in dict(MAPPINGS):
            key = (mapping, method, int(row["axis_n"]))
            if key in rows:
                raise ValueError(f"Duplicate metrics row: {key}")
            if (
                int(row.get("n_samples", -1)) != SHOTS
                or int(row.get("times_count", -1)) != SHOTS
            ):
                raise ValueError(f"Unexpected sample count: {key}")
            rows[key] = row
    for mapping, _ in MAPPINGS:
        for paper_name, _ in DISTANCES:
            for n in SIZES:
                if (mapping, paper_name, n) not in rows:
                    raise ValueError(f"Missing metrics row: {(mapping, paper_name, n)}")
    return rows


def read_paired_zip(path):
    import zipfile

    paired = {}
    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        for mapping, _ in MAPPINGS:
            paired[mapping] = []
            for i, n in enumerate(SIZES):
                expected_n = RESERVOIR_SIDE[i] ** 2 if mapping == "notebook" else n
                expected_side = int(math.ceil(math.sqrt(expected_n / 0.5)))
                shots = []
                for first in range(0, SHOTS, BLOCK):
                    member = f"shots/{mapping}-{i}-{first:02}.json"
                    if member not in names:
                        raise ValueError(f"Missing shot block: {member}")
                    shots.extend(json.loads(archive.read(member)))
                if [s.get("shot") for s in shots] != list(range(SHOTS)):
                    raise ValueError(f"Unexpected shot indices: {mapping}-{i}")
                if len(shots) != SHOTS:
                    raise ValueError(f"Unexpected shot count: {mapping}-{i}")
                pairs = []
                for shot in shots:
                    if (
                        int(shot["target_sites"]) != expected_n
                        or int(shot["reservoir_side"]) != expected_side
                    ):
                        raise ValueError(
                            f"Unexpected target/array metadata: {mapping}-{i}"
                        )
                    e, m = float(shot["euclidean_ms"]), float(shot["moves_ms"])
                    if (
                        not math.isfinite(e)
                        or not math.isfinite(m)
                        or e < 0
                        or m < 0
                        or e > m + 1e-12
                    ):
                        raise ValueError(f"Invalid paired bound values: {mapping}-{i}")
                    pairs.append((e, m))
                paired[mapping].append(pairs)
    return paired


def load_inputs(base=BASE, zip_path=None, metrics_path=None, author_path=None):
    base = Path(base)
    zip_path = Path(zip_path) if zip_path is not None else base / SHOTS_ZIP
    metrics_path = (
        Path(metrics_path) if metrics_path is not None else base / FRESH_METRICS
    )
    author_path = (
        Path(author_path) if author_path is not None else base / AUTHOR_METRICS
    )
    paper = read_paper(author_path)
    metrics_rows = read_metrics_rows(metrics_path)
    paired = read_paired_zip(zip_path)
    source = {
        "kind": "shots_zip",
        "path": zip_path.relative_to(base).as_posix()
        if zip_path.is_relative_to(base)
        else zip_path.name,
        "sha256": sha256_file(zip_path),
        "paired_distances": True,
    }
    return paper, metrics_rows, paired, source


def check_original_means(paired, metrics_rows):
    checks = []
    for mapping, _ in MAPPINGS:
        for i, n in enumerate(SIZES):
            pairs = paired[mapping][i]
            for value_index, (paper_name, _) in enumerate(DISTANCES):
                values = [pair[value_index] for pair in pairs]
                zmean, zsd_pop = mean_and_sd(values, ddof=0)
                row = metrics_rows[(mapping, paper_name, n)]
                mmean, msd = float(row["mean_ms"]), float(row["sd_ms"])
                dmean, dsd = zmean - mmean, zsd_pop - msd
                checks.append(
                    {
                        "mapping": mapping,
                        "target_sites": n,
                        "distance": paper_name,
                        "zip_mean_ms": zmean,
                        "metrics_mean_ms": mmean,
                        "mean_difference_ms": dmean,
                        "abs_mean_difference_ms": abs(dmean),
                        "zip_population_sd_ms": zsd_pop,
                        "metrics_sd_ms": msd,
                        "sd_difference_ms": dsd,
                        "abs_sd_difference_ms": abs(dsd),
                        "within_tolerance": max(abs(dmean), abs(dsd)) <= MEAN_TOL,
                    }
                )
    return {
        "kind": "shots_zip",
        "cells_checked": len(checks),
        "tolerance_ms": MEAN_TOL,
        "max_abs_mean_difference_ms": max(c["abs_mean_difference_ms"] for c in checks),
        "max_abs_sd_difference_ms": max(c["abs_sd_difference_ms"] for c in checks),
        "all_within_tolerance": all(c["within_tolerance"] for c in checks),
        "rows": checks,
    }


def quantile(sorted_values, probability):
    if not sorted_values:
        raise ValueError("Empty bootstrap distribution")
    pos = probability * (len(sorted_values) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_values) - 1)
    frac = pos - lo
    return sorted_values[lo] * (1.0 - frac) + sorted_values[hi] * frac


def bootstrap_critical(paired, two_batch_se, resamples, seed):
    """Two independent 100-shot resamples per stratum, preserving distance pairs."""
    rng = random.Random(seed)
    n = SHOTS
    correction = math.sqrt(n / (n - 1))
    tstars = []
    # Each stratum is resampled independently.  The two distance values from one
    # initial state are drawn together, preserving their within-shot pairing.
    for _ in range(resamples):
        max_t = 0.0
        for i, pairs in enumerate(paired):
            se_e, se_m = two_batch_se[i]
            sum_ae = sum_am = sum_be = sum_bm = 0.0
            for _ in range(n):
                e, m = pairs[rng.randrange(n)]
                sum_ae += e
                sum_am += m
            for _ in range(n):
                e, m = pairs[rng.randrange(n)]
                sum_be += e
                sum_bm += m
            de = (sum_ae - sum_be) / n * correction
            dm = (sum_am - sum_bm) / n * correction
            te = abs(de) / se_e
            tm = abs(dm) / se_m
            if te > max_t:
                max_t = te
            if tm > max_t:
                max_t = tm
        tstars.append(max_t)
    tstars.sort()
    return tstars


def analyze_mapping(mapping, label, paired, metrics_rows, paper, resamples, seed):
    local_means = {}
    local_sd = {}
    actual_n = []
    sides = []
    for i, n in enumerate(SIZES):
        actual = RESERVOIR_SIDE[i] ** 2 if mapping == "notebook" else n
        side = int(math.ceil(math.sqrt(actual / 0.5)))
        actual_n.append(actual)
        sides.append(side)
        pairs = paired[mapping][i]
        for value_index, (paper_name, _) in enumerate(DISTANCES):
            vals = [p[value_index] for p in pairs]
            local_means[i, paper_name], local_sd[i, paper_name] = mean_and_sd(vals)

    two_batch_se = []
    single_batch_se = []
    for i in range(len(SIZES)):
        se_pair = []
        se_single_pair = []
        for paper_name, _ in DISTANCES:
            se1 = local_sd[(i, paper_name)] / math.sqrt(SHOTS)
            se_single_pair.append(se1)
            se_pair.append(math.sqrt(2.0) * se1)
        two_batch_se.append(tuple(se_pair))
        single_batch_se.append(tuple(se_single_pair))

    tstars = bootstrap_critical(paired[mapping], two_batch_se, resamples, seed)
    critical = quantile(tstars, 1.0 - ALPHA)

    rows = []
    for i, n in enumerate(SIZES):
        for d_index, (paper_name, _) in enumerate(DISTANCES):
            key = (i, paper_name)
            paper_ms = paper[paper_name][i]
            local = local_means[key]
            diff = local - paper_ms
            se1 = single_batch_se[i][d_index]
            se2 = two_batch_se[i][d_index]
            half = critical * se2
            low, high = local - half, local + half
            metrics_row = metrics_rows[(mapping, paper_name, n)]
            metrics_mean = float(metrics_row["mean_ms"])
            rows.append(
                {
                    "mapping": mapping,
                    "mapping_label": label,
                    "target_sites": n,
                    "actual_n": actual_n[i],
                    "reservoir_side": sides[i],
                    "distance": paper_name,
                    "paper_ms": paper_ms,
                    "local_mean_ms": local,
                    "metrics_mean_ms": metrics_mean,
                    "mean_check_abs_ms": abs(local - metrics_mean),
                    "local_sd_ms": local_sd[key],
                    "single_batch_se_ms": se1,
                    "two_batch_se_ms": se2,
                    "delta_ms": diff,
                    "delta_percent": 100.0 * diff / paper_ms,
                    "simultaneous_low_ms": low,
                    "simultaneous_high_ms": high,
                    "standardized_delta": abs(diff) / se2,
                    "paper_inside": low <= paper_ms <= high,
                }
            )

    t_obs = max(r["standardized_delta"] for r in rows)
    p_value = (1 + sum(t >= t_obs for t in tstars)) / (resamples + 1)
    max_abs = max(rows, key=lambda r: abs(r["delta_ms"]))
    max_rel = max(rows, key=lambda r: abs(r["delta_percent"]))
    key_rows = [r for r in rows if r["target_sites"] == 441]
    summary = {
        "mapping": mapping,
        "label": label,
        "target_sites": list(SIZES),
        "actual_n": actual_n,
        "reservoir_side": sides,
        "method": "paired_stratified_two_batch_bootstrap",
        "cells": len(rows),
        "shots_per_stratum": SHOTS,
        "resamples": resamples,
        "seed": seed,
        "alpha": ALPHA,
        "critical_value": critical,
        "max_standardized_delta": t_obs,
        "p_value": p_value,
        "simultaneous_compatible": t_obs <= critical,
        "cells_outside_simultaneous_band": sum(not r["paper_inside"] for r in rows),
        "max_abs_delta_ms": abs(max_abs["delta_ms"]),
        "max_abs_delta_cell": {
            "target_sites": max_abs["target_sites"],
            "distance": max_abs["distance"],
            "delta_ms": max_abs["delta_ms"],
            "two_batch_se_ms": max_abs["two_batch_se_ms"],
        },
        "max_abs_relative_delta_percent": abs(max_rel["delta_percent"]),
        "max_abs_relative_delta_cell": {
            "target_sites": max_rel["target_sites"],
            "distance": max_rel["distance"],
            "delta_percent": max_rel["delta_percent"],
        },
        "largest_scale_441": [
            {
                k: r[k]
                for k in (
                    "distance",
                    "paper_ms",
                    "local_mean_ms",
                    "delta_ms",
                    "delta_percent",
                    "simultaneous_low_ms",
                    "simultaneous_high_ms",
                    "paper_inside",
                )
            }
            for r in key_rows
        ],
        "rows": rows,
    }
    return summary, rows


def analyze(paper, metrics_rows, paired, resamples=RESAMPLES, seed=SEED):
    checks = check_original_means(paired, metrics_rows)
    if not checks["all_within_tolerance"]:
        raise ValueError("Archived shot means do not match metrics.json")
    summaries = {}
    for offset, (mapping, label) in enumerate(MAPPINGS):
        summary, _ = analyze_mapping(
            mapping,
            label,
            paired,
            metrics_rows,
            paper,
            resamples=resamples,
            seed=seed + offset,
        )
        summaries[mapping] = summary
    return {
        "paper_reproduced": False,
        "analysis": "offline_paired_stratified_bootstrap_axis_compatibility",
        "scope": "Supplemental diagnosis of two lower-bound size mappings at the original 100-shot budget; no new simulation.",
        "time_unit": "ms",
        "physical_time": {
            "grid_spacing_m": 5e-6,
            "speed_m_per_s": 0.1,
            "ms_per_grid_spacing": GRID_STEP_MS,
            "definition": "Lower-bound time = bottleneck distance in grid-spacing units * spacing / speed * 1000; physical reconfiguration time, not CPU time.",
        },
        "budget": {
            "shots_per_mapping_scale": SHOTS,
            "paired_initial_states_per_mapping": SHOTS * len(SIZES),
            "paired_bound_values_per_mapping": SHOTS * len(SIZES) * len(DISTANCES),
            "bootstrap_resamples": resamples,
            "seed": seed,
            "confidence": 1.0 - ALPHA,
            "cells_in_simultaneous_test": 2 * len(SIZES),
        },
        "decision_rule": {
            "null": "Each published 12-point batch and the local batch are independent 100-shot batches from the same mapping distribution.",
            "statistic": "max over 12 cells of |local mean - published mean| / two-batch standard error",
            "critical_value": "95th percentile of the stratified two-batch bootstrap max statistic",
            "compatible": "max statistic <= critical value (equivalently all 12 simultaneous intervals contain the published value)",
            "factor": "Two-batch SE includes both the local 100-shot batch and the published 100-shot batch; within-shot distance pairing is preserved.",
        },
        "assumptions": [
            "Local and published lower-bound points use the same physical model, target geometry and initial-state sampling distribution for a given mapping.",
            "Within a mapping and scale, the 100 initial states are independent and identically distributed; the Euclidean and grid bounds from one initial state are paired and resampled together.",
            "Different scales and the two mappings are independent strata.",
            "Published points are treated as means of an independent 100-shot batch; their plotted +/-10% bars are not used as standard deviations.",
            "A non-rejection is compatibility with the published points, not proof that the authors used that mapping.",
        ],
        "observed_check": checks,
        "mappings": summaries,
    }


def compact_for_json(metrics, source):
    """Keep detailed per-cell values in CSV; JSON keeps concise evidence."""
    output = {
        key: value
        for key, value in metrics.items()
        if key not in ("observed_check", "mappings")
    }
    check = dict(metrics["observed_check"])
    check.pop("rows", None)
    output["observed_check"] = check
    mappings = {}
    for mapping, summary in metrics["mappings"].items():
        slim = {key: value for key, value in summary.items() if key != "rows"}
        mappings[mapping] = slim
    output["mappings"] = mappings
    output["detailed_cells_file"] = "comparison.csv"
    output["data_source"] = source
    return output


def format_csv_rows(rows):
    output = []
    for r in rows:
        out = {}
        for field in CSV_FIELDS:
            value = r[field]
            if isinstance(value, bool):
                value = "true" if value else "false"
            elif isinstance(value, float):
                value = format(value, ".12g")
            out[field] = value
        output.append(out)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--resamples", type=int, default=RESAMPLES)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    if args.resamples <= 0:
        raise ValueError("--resamples must be positive")
    paper, metrics_rows, paired, source = load_inputs()
    metrics = analyze(
        paper, metrics_rows, paired, resamples=args.resamples, seed=args.seed
    )
    rows = []
    for mapping, _ in MAPPINGS:
        rows.extend(metrics["mappings"][mapping]["rows"])
    output = compact_for_json(metrics, source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(output, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    with args.output.with_name("comparison.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=list(CSV_FIELDS), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(format_csv_rows(rows))
    check = metrics["observed_check"]
    print(
        f"source={source['kind']} checked_cells={check['cells_checked']} "
        f"max_mean_diff_ms={check['max_abs_mean_difference_ms']:.3g}"
    )
    for mapping, _ in MAPPINGS:
        s = metrics["mappings"][mapping]
        print(
            f"{mapping}: max_std={s['max_standardized_delta']:.3f} "
            f"critical={s['critical_value']:.3f} p={s['p_value']:.4g} "
            f"compatible={s['simultaneous_compatible']} "
            f"outside={s['cells_outside_simultaneous_band']}"
        )


if __name__ == "__main__":
    main()
