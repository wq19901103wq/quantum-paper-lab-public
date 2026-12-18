"""Exhaustive 100-epoch selection check for Yan Fig. 3a Large MLP."""

import argparse
import csv
import itertools
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEEDS = (17, 29, 43)
Y = {
    3: (118.207188, 120.540824, 120.540824 - 0.37422 * 17.708197, 120.860782),
    5: (74.206026, 75.839496, 75.839496 - 0.37422 * 8.934324, 151.765741),
}
MWPM = {3: 835, 5: 679}


def pct(y, d):
    lo, hi = (1.4, 2.0) if d == 3 else (1.0, 8.0)
    return lo * (hi / lo) ** ((166.108845 - y) / (166.108845 - 71.366819))


def tol(y, d):
    p = pct(y, d)
    return pct(y - 0.5, d) - p + 3 * math.sqrt(2 * p * (100 - p) / 50000)


def load_histories(d):
    out = []
    base = ROOT / f"results/yan-mlp-large-d{d}-100k-20261217"
    for seed in SEEDS:
        rows = json.loads((base / f"mlp-seed{seed}/history.json").read_text())
        if len(rows) != 100 or any(
            (r["seed"], r["epoch"]) != (seed, i) for i, r in enumerate(rows, 1)
        ):
            raise ValueError(f"incomplete or misordered history d{d} seed{seed}")
        counts = []
        for r in rows:
            x = r["selection_ler"] * 50000
            if not math.isfinite(x) or abs(x - round(x)) > 1e-7:
                raise ValueError(
                    "history does not represent integer 50,000-shot counts"
                )
            counts.append(round(x))
        best_epoch, best_count = 0, 50001
        stopped = False
        for epoch, (row, n) in enumerate(zip(rows, counts), 1):
            if n < best_count:  # one shot is 2e-5 accuracy, above min_delta=1e-5
                best_epoch, best_count = epoch, n
            patience = epoch - best_epoch
            if (row["best_epoch"], row["patience"]) != (best_epoch, patience):
                raise ValueError("history does not replay best-epoch/patience rule")
            stop = epoch == 150 or (epoch >= 100 and patience >= 10)
            if stop:
                stopped = True
                if epoch != len(rows):
                    raise ValueError("history continued after the paper stopping rule")
        if not stopped:
            raise ValueError("history ended before the paper stopping rule")
        out.append(counts)
    return out


def analyze(d):
    curves = load_histories(d)
    ym, ymin, ymax, ymw = Y[d]
    paper_mean, paper_min, paper_max, paper_mwpm = (
        pct(x, d) for x in (ym, ymin, ymax, ymw)
    )
    mean_band = tol(ym, d)
    mwpm_band = tol(ymw, d)
    # Endpoint reading bands use the same half vertical PDF-coordinate unit,
    # propagated through the original logarithmic axis.
    low = pct(ymin + 0.5, d)
    high = pct(ymax - 0.5, d)
    best = None
    count_mean = count_range = count_both = 0
    for combo in itertools.product(*curves):
        avg = sum(combo) / 1500
        vals = [x / 500 for x in combo]
        mean_ok = abs(avg - paper_mean) <= mean_band
        range_ok = min(vals) >= low and max(vals) <= high
        if mean_ok:
            count_mean += 1
        if range_ok:
            count_range += 1
        if mean_ok and range_ok:
            count_both += 1
        score = max(
            abs(avg - paper_mean) / mean_band,
            max(0.0, low - min(vals)) / (paper_min - low),
            max(0.0, max(vals) - high) / (high - paper_max),
        )
        if best is None or (score, abs(avg - paper_mean)) < (
            best[0],
            abs(best[2] - paper_mean),
        ):
            best = (score, combo, avg, vals, mean_ok, range_ok)
    chosen = []
    for c in curves:
        chosen.append(min(range(100), key=lambda i: (c[i], i)))
    selected = [curves[j][i] for j, i in enumerate(chosen)]
    count_low = math.ceil(low * 500 - 1e-12)
    count_high = math.floor(high * 500 + 1e-12)
    nearest = []
    for c in curves:
        e, n, observed = min(
            (
                (abs(x - min(max(x, count_low), count_high)), i, x)
                for i, x in enumerate(c)
            ),
            key=lambda z: (z[0], z[1]),
        )
        nearest.append(
            dict(
                epoch=n + 1,
                observed_errors=c[n],
                required_errors=min(max(c[n], count_low), count_high),
                changes=e,
            )
        )
    lower_bound = sum(x["changes"] for x in nearest)
    paper_mwpm_errors = MWPM[d]
    mwpm_delta = paper_mwpm_errors / 500 - paper_mwpm
    return dict(
        distance=d,
        shots_per_epoch=50000,
        epochs=100,
        seeds=list(SEEDS),
        paper_pct=dict(mean=paper_mean, low=paper_min, high=paper_max, mwpm=paper_mwpm),
        tolerances_pp=dict(mean=mean_band, mwpm=mwpm_band, endpoint_half_pixel=0.5),
        mwpm=dict(
            errors=paper_mwpm_errors,
            local_errors=paper_mwpm_errors,
            local_pct=paper_mwpm_errors / 500,
            delta_pp=mwpm_delta,
            within=abs(mwpm_delta) <= mwpm_band,
        ),
        original_rule=dict(
            epochs=[i + 1 for i in chosen],
            errors=selected,
            mean_pct=sum(selected) / 1500,
        ),
        epoch_triples=100**3,
        feasible_mean=count_mean,
        feasible_individual_ranges=count_range,
        feasible_mean_and_ranges=count_both,
        per_seed_range_errors=[count_low, count_high],
        minimum_error_count_changes_lower_bound=lower_bound,
        nearest_per_seed_range_adjustments=nearest,
        closest=dict(
            epochs=[curves[j].index(x) + 1 for j, x in enumerate(best[1])],
            errors=list(best[1]),
            mean_pct=best[2],
            individual_pct=best[3],
            mean_ok=best[4],
            ranges_ok=best[5],
            normalized_max_violation=best[0],
        ),
        any_triple_satisfies_all=(count_both > 0 and abs(mwpm_delta) <= mwpm_band),
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    a = ap.parse_args()
    result = {
        "source_files": [
            f"results/yan-mlp-large-d{d}-100k-20261217/mlp-seed{s}/history.json"
            for d in (3, 5)
            for s in SEEDS
        ],
        "figures": [analyze(d) for d in (3, 5)],
        "scope": "diagnostic exhaustive epoch substitution; not a paper reproduction",
    }
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    with a.output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            (
                "distance",
                "paper_mean_pct",
                "selected_mean_pct",
                "selected_epochs",
                "mean_tolerance_pp",
                "triples",
                "mean_feasible",
                "range_feasible",
                "joint_feasible",
                "closest_mean_pct",
                "closest_epochs",
                "closest_errors",
                "mwpm_errors",
                "mwpm_delta_pp",
                "min_count_changes_bound",
                "all_three_feasible",
            )
        )
        for x in result["figures"]:
            w.writerow(
                (
                    x["distance"],
                    f"{x['paper_pct']['mean']:.6f}",
                    f"{x['original_rule']['mean_pct']:.6f}",
                    "/".join(map(str, x["original_rule"]["epochs"])),
                    f"{x['tolerances_pp']['mean']:.6f}",
                    x["epoch_triples"],
                    x["feasible_mean"],
                    x["feasible_individual_ranges"],
                    x["feasible_mean_and_ranges"],
                    f"{x['closest']['mean_pct']:.6f}",
                    "/".join(map(str, x["closest"]["epochs"])),
                    "/".join(map(str, x["closest"]["errors"])),
                    x["mwpm"]["errors"],
                    f"{x['mwpm']['delta_pp']:.6f}",
                    x["minimum_error_count_changes_lower_bound"],
                    x["any_triple_satisfies_all"],
                )
            )


if __name__ == "__main__":
    main()
