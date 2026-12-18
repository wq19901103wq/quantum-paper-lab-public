"""Joint shared-coverage feasibility for Yan Fig. 3a Large MLP."""

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/yan-coverage-20261217/counts.json"
SEEDS = (17, 29, 43)
PAPER = {
    3: dict(
        mean=1.6766662082492614,
        mwpm=1.6599997417936598,
        minimum=1.6620004903756393,
        maximum=1.703985186770021,
        mean_tol=0.2467733845817258,
        mwpm_tol=0.24554870973458348,
        y=(118.207188, 120.860782, 120.540824, 120.540824 - 0.37422 * 17.708197),
        bounds=(1.4, 2.0),
    ),
    5: dict(
        mean=7.516685788461051,
        mwpm=1.3699976718215132,
        minimum=7.251970105877471,
        maximum=7.804150525227096,
        mean_tol=0.58320454624932,
        mwpm_tol=0.23567184880366432,
        y=(74.206026, 151.765741, 75.839496, 75.839496 - 0.37422 * 8.934324),
        bounds=(1.0, 8.0),
    ),
}
Y_TOP, Y_BOTTOM = 166.108845, 71.366819


def read_pct(y, bounds):
    lo, hi = bounds
    return lo * (hi / lo) ** ((Y_TOP - y) / (Y_TOP - Y_BOTTOM))


def band_for_rate(a, b, low, high):
    """p interval for a + p*(b-a) in [low, high]."""
    if a == b:
        return [0.0, 1.0] if low <= a <= high else None
    x, y = (low - a) / (b - a), (high - a) / (b - a)
    lower, upper = max(0.0, min(x, y)), min(1.0, max(x, y))
    return [lower, upper] if lower <= upper else None


def common_band(bands):
    if any(b is None for b in bands):
        return None
    lo, hi = max(b[0] for b in bands), min(b[1] for b in bands)
    return [lo, hi] if lo <= hi else None


def error_rate(groups, key, seed=None):
    group = groups[key]
    errors = group["errors"]
    value = errors[SEEDS.index(seed)] if seed is not None else sum(errors) / len(errors)
    return 100 * value / group["n"]


def scalar_rate(groups, field):
    total = sum(g["n"] for g in groups.values())
    return 100 * sum(g[field] for g in groups.values()) / total


def endpoint_band(y, bounds, extra_pp=0.0):
    # Half of one PDF coordinate unit around the endpoint reading.
    lo, hi = sorted((read_pct(y - 0.5, bounds), read_pct(y + 0.5, bounds)))
    return [max(0.0, lo - extra_pp), hi + extra_pp]


def analyze_split(d, groups, extra_endpoint_pp=0.0, calculate_extra=True):
    paper = PAPER[d]
    n = sum(g["n"] for g in groups.values())
    seen = groups["seen"]["n"]
    mean_band = band_for_rate(
        error_rate(groups, "novel"),
        error_rate(groups, "seen"),
        paper["mean"] - paper["mean_tol"],
        paper["mean"] + paper["mean_tol"],
    )
    # MWPM has no seed dimension; solve its seen/novel mixture directly.
    mwpm_band = band_for_rate(
        100 * groups["novel"]["mwpm"] / groups["novel"]["n"],
        100 * groups["seen"]["mwpm"] / groups["seen"]["n"],
        paper["mwpm"] - paper["mwpm_tol"],
        paper["mwpm"] + paper["mwpm_tol"],
    )
    # The extrema are order statistics: at least one seed must reach each endpoint band.
    # Enumerate candidate p intervals induced by each possible min/max seed identity.
    min_bounds = endpoint_band(paper["y"][2], paper["bounds"], extra_endpoint_pp)
    max_bounds = endpoint_band(paper["y"][3], paper["bounds"], extra_endpoint_pp)
    endpoint_candidates = []
    rates = [
        (error_rate(groups, "novel", s), error_rate(groups, "seen", s)) for s in SEEDS
    ]
    # For each possible min and max seed, impose endpoint inclusion and order constraints.
    for imin in range(3):
        for imax in range(3):
            bmin = band_for_rate(*rates[imin], *min_bounds)
            bmax = band_for_rate(*rates[imax], *max_bounds)
            constraints = [mean_band, mwpm_band, bmin, bmax]
            for j, (a, b) in enumerate(rates):
                if j != imin:
                    constraints.append(band_for_rate(a, b, min_bounds[0], 100.0))
                if j != imax:
                    constraints.append(band_for_rate(a, b, 0.0, max_bounds[1]))
            endpoint_candidates.append(common_band(constraints))
    feasible = [b for b in endpoint_candidates if b is not None]
    # Candidate intervals are unioned; retain components for transparent reporting.
    feasible.sort(key=lambda b: b[0])
    merged = []
    for b in feasible:
        if merged and b[0] <= merged[-1][1] + 1e-12:
            merged[-1][1] = max(merged[-1][1], b[1])
        else:
            merged.append(b[:])
    observed_p = seen / n
    integer_ranges = []
    for lo, hi in merged:
        a, z = math.ceil(lo * n - 1e-10), math.floor(hi * n + 1e-10)
        if a <= z:
            integer_ranges.append([a, z])
    nearest = None
    if integer_ranges:
        nearest = min((max(a, min(seen, b)) - seen for a, b in integer_ranges), key=abs)
    values = [a + observed_p * (b - a) for a, b in rates]
    actual = dict(
        mean=sum(values) / 3,
        mwpm=scalar_rate(groups, "mwpm"),
        minimum=min(values),
        maximum=max(values),
    )
    extra_needed = 0.0 if merged else None
    if (
        not merged
        and calculate_extra
        and common_band([mean_band, mwpm_band]) is not None
    ):
        left, right = 0.0, 100.0
        for _ in range(70):
            mid = (left + right) / 2
            if analyze_split(d, groups, mid, calculate_extra=False)[
                "joint_feasible_fraction_components"
            ]:
                right = mid
            else:
                left = mid
        extra_needed = right
    return {
        "observed_percent": actual,
        "delta_pp": {k: v - paper[k] for k, v in actual.items()},
        "n": n,
        "observed_seen_count": seen,
        "observed_seen_fraction": observed_p,
        "mean_fraction_band": mean_band,
        "mwpm_fraction_band": mwpm_band,
        "joint_feasible_fraction_components": merged,
        "joint_feasible_seen_count_integer": integer_ranges,
        "nearest_feasible_seen_count_change": nearest,
        "minimum_additional_endpoint_tolerance_pp": extra_needed,
        "minimum_endpoint_pct_band": min_bounds,
        "maximum_endpoint_pct_band": max_bounds,
    }


def intersection(a, b):
    out = []
    for x in a:
        for y in b:
            lo, hi = max(x[0], y[0]), min(x[1], y[1])
            if lo <= hi:
                out.append([lo, hi])
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    counts = json.loads(SOURCE.read_text(encoding="utf-8"))
    results = {}
    for d in (3, 5):
        selection = analyze_split(d, counts[str(d)]["selection"])
        final = analyze_split(d, counts[str(d)]["final"])
        both = intersection(
            selection["joint_feasible_fraction_components"],
            final["joint_feasible_fraction_components"],
        )
        results[str(d)] = {
            "selection": selection,
            "independent_final_test": final,
            "both_sets_same_fraction_feasible": both,
        }
    output = {
        "protocol": "results/yan-shared-coverage-20261218/protocol.md",
        "source": "results/yan-coverage-20261217/counts.json",
        "interpretation": "post-hoc fixed within-group rates; no reweighting is retraining or author data",
        "paper": PAPER,
        "distances": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(output, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    with args.output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        fields = [
            "distance",
            "set",
            "n",
            "observed_seen_count",
            "observed_seen_fraction",
            "observed_percent",
            "delta_pp",
            "minimum_additional_endpoint_tolerance_pp",
            "mean_fraction_band",
            "mwpm_fraction_band",
            "joint_feasible_fraction_components",
            "joint_feasible_seen_count_integer",
            "nearest_feasible_seen_count_change",
        ]
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for d, row in results.items():
            for name in ("selection", "independent_final_test"):
                record = {"distance": d, "set": name, **row[name]}
                writer.writerow(
                    {
                        k: json.dumps(record[k], separators=(",", ":"))
                        if isinstance(record.get(k), (list, dict))
                        else record.get(k)
                        for k in fields
                    }
                )
            writer.writerow(
                {
                    "distance": d,
                    "set": "both_sets_same_fraction",
                    "joint_feasible_fraction_components": json.dumps(
                        row["both_sets_same_fraction_feasible"], separators=(",", ":")
                    ),
                }
            )


if __name__ == "__main__":
    main()
