#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Post-hoc offline re-pooling of the Peters revised Fig. 4c SAC affine cooling
curve (hot condition, +12.5 MHz / 800 microK, all 100 time points).

Pure standard-library only (Python 3.9+). Reads the saved numpy evaluation
archives with zipfile + struct + ast.literal_eval (curve_n is a <i8 scalar,
curve_mean is <f8 length 100), pools the frozen-author and the retrained
five training seeds by survivor count, enumerates all 5^5 with-replacement
paired-seed draws (3125) and compares that full bootstrap distribution with a
finite 2000-draw sample (stdlib MT19937, seed 4026). Leave-one-out over the
five seeds locates which trained policy drives the start-time gap.

This is a LOCAL diagnostic and an offline recomputation. It does not re-run
the official 97/100 acceptance from results/peters-sac-20261212/metrics.json
and it does not repeat the survivor-group diagnosis of CAVITY_COMPARISON.md.

Run from directions/control:
    python3 -B scripts/peters_affine.py --output results/peters-affine-20261215/metrics.json
The parent directory is created automatically and comparison.csv is written
beside the JSON output (LF endings).
"""

import argparse
import ast
import csv
import hashlib
import io
import itertools
import json
import math
import random
import struct
import zipfile
from pathlib import Path

SEEDS = [11, 22, 33, 44, 55]
HOT = "hot_delta12p5"
N_TIMES = 100
FROZEN_DIR = "results/cavity-full-20261102/evaluations"  # frozen author rerun
TRAINED_DIR = "results/peters-sac-20261212/evaluations"  # retrained SAC policies
REF_METRICS = "results/peters-sac-20261212/metrics.json"
DRAW_COUNT = 2000
BOOTSTRAP_SEED = 4026
CSV_NAME = "comparison.csv"


# ---------------------------------------------------------------- npz reading
def read_npy(raw):
    """Parse one .npy member -> (header dict, descr, shape, payload bytes)."""
    fp = io.BytesIO(raw)
    if fp.read(6) != b"\x93NUMPY":
        raise ValueError("bad .npy magic")
    major, _minor = fp.read(2)
    if major == 2:
        hlen = struct.unpack("<I", fp.read(4))[0]
    elif major == 1:
        hlen = struct.unpack("<H", fp.read(2))[0]
    else:
        raise ValueError("unsupported .npy version: %d" % major)
    header = ast.literal_eval(fp.read(hlen).decode("latin-1"))
    descr = header["descr"]
    shape = tuple(header["shape"])
    if (descr, shape) not in (("<i8", ()), ("<f8", (N_TIMES,))):
        raise ValueError("unexpected dtype or shape")
    payload = fp.read()
    if len(payload) != math.prod(shape) * 8:
        raise ValueError("bad .npy payload length")
    return header, descr, shape, payload


def load_curve(path):
    """Return (curve_n int, curve_mean list of N_TIMES floats) from an npz."""
    n = None
    mean = None
    with zipfile.ZipFile(str(path)) as z:
        for name in z.namelist():
            if name not in ("curve_n.npy", "curve_mean.npy"):
                continue
            with z.open(name) as f:
                _h, descr, shape, payload = read_npy(f.read())
            key = name[:-4]
            if key == "curve_n":
                if descr == "<i8" and shape == ():
                    n = struct.unpack("<q", payload)[0]
            elif key == "curve_mean":
                if descr == "<f8" and shape == (N_TIMES,):
                    mean = list(struct.unpack("<%dd" % N_TIMES, payload))
    if n is None or mean is None:
        raise ValueError("missing curve_n/curve_mean in %s" % path)
    return n, mean


def sha256_bytes(path):
    h = hashlib.sha256()
    with open(str(path), "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


# ------------------------------------------------------------------ pooling
def pooled(records):
    """Weighted mean of per-seed curves by survivor count."""
    total = sum(r[0] for r in records)
    acc = [0.0] * N_TIMES
    for n, mean in records:
        for t in range(N_TIMES):
            acc[t] += mean[t] * n
    if total == 0:
        raise ValueError("zero pooled survivors")
    return total, [acc[t] / total for t in range(N_TIMES)]


def draw_delta(indices, author, trained):
    """Pool author and trained curves over the same seed indices (paired)."""
    _, a = pooled([author[i] for i in indices])
    _, b = pooled([trained[i] for i in indices])
    return [y - x for x, y in zip(a, b)]


# --------------------------------------------------------------- statistics
def quantile(sorted_vals, q):
    """numpy-style linear interpolation quantile."""
    n = len(sorted_vals)
    if n == 0:
        raise ValueError("empty quantile input")
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_vals[lo]
    frac = pos - lo
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * frac


def col_stats(deltas, center, spacings):
    """Per-column population SD (ddof=0) and per-draw max standardized deviation."""
    n = len(deltas)
    means = [0.0] * N_TIMES
    for row in deltas:
        for t in range(N_TIMES):
            means[t] += row[t]
    means = [m / n for m in means]
    sd = [0.0] * N_TIMES
    for row in deltas:
        for t in range(N_TIMES):
            d = row[t] - means[t]
            sd[t] += d * d
    sd = [math.sqrt(s / n) for s in sd]
    maxstd = []
    for row in deltas:
        best = 0.0
        for t in range(N_TIMES):
            if sd[t] > spacings[t]:
                v = abs(row[t] - center[t]) / sd[t]
                if v > best:
                    best = v
        maxstd.append(best)
    return means, sd, maxstd


def bands(sd, critical, spacings, delta):
    tolerance = [critical * sd[t] for t in range(N_TIMES)]
    passing = [abs(delta[t]) <= tolerance[t] + spacings[t] for t in range(N_TIMES)]
    return tolerance, passing


# --------------------------------------------------------------------- main
def build_records(root, seed_dir, paths_by_seed):
    records = []
    for seed in SEEDS:
        n, mean = load_curve(root / seed_dir / paths_by_seed[seed])
        records.append((n, mean))
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("results/peters-affine-20261215/metrics.json"),
        help="Where to write metrics.json (parent dirs auto-created).",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="control directory root (default: current working directory)",
    )
    args = parser.parse_args()
    root = args.root or Path.cwd()

    out_path = args.output.resolve()
    out_dir = out_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    # inputs ---------------------------------------------------------
    names = ["affine_%d_hot_delta12p5.npz" % s for s in SEEDS]
    frozen = build_records(root, FROZEN_DIR, {s: names[i] for i, s in enumerate(SEEDS)})
    trained = build_records(root, TRAINED_DIR, {s: names[i] for i, s in enumerate(SEEDS)})
    all_inputs = [root / FROZEN_DIR / names[i] for i in range(len(SEEDS))] + [
        root / TRAINED_DIR / names[i] for i in range(len(SEEDS))
    ]
    input_hashes = [
        {"path": str(p.relative_to(root)), "sha256": sha256_bytes(p)} for p in sorted(all_inputs)
    ]

    # pooled means ---------------------------------------------------
    tot_a, a = pooled(frozen)
    tot_b, b = pooled(trained)
    delta = [b[t] - a[t] for t in range(N_TIMES)]
    spacings = [math.ulp(max(abs(a[t]), abs(b[t]))) for t in range(N_TIMES)]

    # reference cross-check -------------------------------------------
    ref = json.loads((root / REF_METRICS).read_text())["hot_curves"]["affine"]
    ref_check = {
        "metrics_path": REF_METRICS,
        "max_abs_author_diff_uK": max(abs(x - y) for x, y in zip(a, ref["author"])),
        "max_abs_trained_diff_uK": max(abs(x - y) for x, y in zip(b, ref["trained"])),
        "points_passing_reported": ref["points_passing"],
        "outside_times_ms_reported": ref["outside_band_times_ms"],
    }

    # full enumeration 5^5 --------------------------------------------
    all_draws = list(itertools.product(range(len(SEEDS)), repeat=len(SEEDS)))
    deltas_full = [draw_delta(d, frozen, trained) for d in all_draws]
    _m, sd_full, maxstd_full = col_stats(deltas_full, delta, spacings)
    crit_full = quantile(sorted(maxstd_full), 0.95)
    tol_full, pass_full = bands(sd_full, crit_full, spacings, delta)

    # finite sampling (stdlib MT19937, seed 4026) ----------------------
    rng = random.Random(BOOTSTRAP_SEED)
    sample_draws = [
        tuple(rng.randrange(len(SEEDS)) for _ in range(len(SEEDS))) for _ in range(DRAW_COUNT)
    ]
    deltas_sample = [draw_delta(d, frozen, trained) for d in sample_draws]
    _m, sd_sample, maxstd_sample = col_stats(deltas_sample, delta, spacings)
    crit_sample = quantile(sorted(maxstd_sample), 0.95)
    tol_sample, pass_sample = bands(sd_sample, crit_sample, spacings, delta)

    # finite vs full ----------------------------------------------------
    rel = []
    for t in range(N_TIMES):
        if sd_full[t] > spacings[t]:
            rel.append(abs(sd_sample[t] / sd_full[t] - 1.0) * 100.0)
    rel_all = rel or [0.0]
    finite_vs_full = {
        "max_abs_relative_sd_diff_percent": max(rel_all),
        "mean_abs_relative_sd_diff_percent": sum(rel_all) / len(rel_all),
        "critical_full": crit_full,
        "critical_sample": crit_sample,
        "critical_relative_diff_percent": abs(crit_sample - crit_full) / crit_full * 100.0,
    }
    archived = ref["tolerance"]
    finite_vs_full["max_abs_archived_band_change_uK"] = max(
        abs(x - y) for x, y in zip(archived, tol_full)
    )
    outside_full = [i for i in range(N_TIMES) if not pass_full[i]]
    outside_sample = [i for i in range(N_TIMES) if not pass_sample[i]]
    finite_vs_full["points_passing_full"] = int(sum(pass_full))
    finite_vs_full["points_passing_sample"] = int(sum(pass_sample))
    finite_vs_full["outside_count_full"] = len(outside_full)
    finite_vs_full["outside_count_sample"] = len(outside_sample)
    finite_vs_full["outside_sets_equal"] = outside_full == outside_sample

    # leave-one-out per training seed -----------------------------------
    loo = {}
    changes = {}
    for i, seed in enumerate(SEEDS):
        keep = [j for j in range(len(SEEDS)) if j != i]
        tot_la, la = pooled([frozen[j] for j in keep])
        tot_lb, lb = pooled([trained[j] for j in keep])
        dloo = [lb[t] - la[t] for t in range(N_TIMES)]
        change = [dloo[t] - delta[t] for t in range(N_TIMES)]
        changes[seed] = change
        loo["remove_%d" % seed] = {
            "author_survivors": int(tot_la),
            "trained_survivors": int(tot_lb),
            "delta": dloo,
            "delta_change": change,
        }
    # ordering at the start time point (the largest official outlier)
    start_order = sorted(SEEDS, key=lambda s: abs(changes[s][0]), reverse=True)
    loo["start_time_impact_ordering"] = start_order
    loo["max_abs_delta_change_uK"] = max(abs(changes[s][t]) for s in SEEDS for t in range(N_TIMES))
    loo["dominant_seed_at_start"] = start_order[0]

    # time axis -----------------------------------------------------------
    times = ref["time_ms"]

    # JSON document --------------------------------------------------------
    result = {
        "figure": "Peters revised Fig. 4c, affine SAC policy, hot +12.5 MHz / 800 uK cooling curve, all 100 time points",
        "status_note": "Local post-hoc diagnostic + offline re-pooling. Does not replace the official 97/100 "
        "acceptance of results/peters-sac-20261212/metrics.json and does not repeat the "
        "survivor-group diagnosis of CAVITY_COMPARISON.md.",
        "inputs": {
            "frozen_author_dir": FROZEN_DIR,
            "retrained_dir": TRAINED_DIR,
            "seeds": SEEDS,
            "files": input_hashes,
        },
        "pooled": {
            "author_total_survivors": int(tot_a),
            "trained_total_survivors": int(tot_b),
            "author_per_seed_n": [int(r[0]) for r in frozen],
            "trained_per_seed_n": [int(r[0]) for r in trained],
            "author_curve": a,
            "trained_curve": b,
            "delta": delta,
            "reference_check": ref_check,
        },
        "resampling": {
            "rule": "With-replacement paired-seed draws; the same seed indices are used for the frozen-author "
            "and the retrained pools; center for standardization is the empirical pooled delta.",
            "full_enumeration": {
                "draws": len(all_draws),
                "per_column_sd": sd_full,
                "critical_95_max_standardized_deviation": crit_full,
                "tolerance": tol_full,
                "points_passing": int(sum(pass_full)),
                "outside_times_ms": [times[i] for i in outside_full],
            },
            "finite_2000": {
                "draws": DRAW_COUNT,
                "rng": "Python stdlib random.Random (MT19937), seed %d" % BOOTSTRAP_SEED,
                "note": "Indicative draw; not bit-identical to the numpy default_rng(4026) draws of "
                "peters_sac_compare.py (PCG64).",
                "per_column_sd": sd_sample,
                "critical_95_max_standardized_deviation": crit_sample,
                "tolerance": tol_sample,
                "points_passing": int(sum(pass_sample)),
                "outside_times_ms": [times[i] for i in outside_sample],
            },
            "finite_vs_full": finite_vs_full,
        },
        "loo": loo,
    }

    out_path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")

    # comparison.csv --------------------------------------------------------
    csv_path = out_dir / CSV_NAME
    header = [
        "time_ms",
        "author_pool",
        "trained_pool",
        "delta",
        "sd_full",
        "sd_sample",
        "crit_full",
        "crit_sample",
        "tol_full",
        "tol_sample",
        "pass_full",
        "pass_sample",
        "tol_archived",
    ]
    header += ["change_rm_%d" % s for s in SEEDS]
    with open(str(csv_path), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        for t in range(N_TIMES):
            row = [
                times[t],
                a[t],
                b[t],
                delta[t],
                sd_full[t],
                sd_sample[t],
                crit_full,
                crit_sample,
                tol_full[t],
                tol_sample[t],
                int(pass_full[t]),
                int(pass_sample[t]),
                archived[t],
            ]
            row += [changes[s][t] for s in SEEDS]
            w.writerow([("%.12g" % x) if isinstance(x, float) else x for x in row])

    print("wrote %s" % out_path)
    print("wrote %s" % csv_path)
    print("author survivors=%d trained survivors=%d" % (tot_a, tot_b))
    print("critical: full=%.6f sample=%.6f" % (crit_full, crit_sample))
    print(
        "points passing: full=%d/100 sample=%d/100" % (int(sum(pass_full)), int(sum(pass_sample)))
    )
    print("start impact order (seed):", start_order)


if __name__ == "__main__":
    main()
