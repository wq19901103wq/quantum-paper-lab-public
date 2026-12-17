#!/usr/bin/env python3
"""Derive Fern & Whaley's Table VII/VIII gain ratios from archived results."""

import argparse
import csv
import json
import math
from pathlib import Path


HERE = Path(__file__).resolve().parents[1]
BOUNDS = HERE / "results/fern-bounds-20261217/comparison.csv"
LOWER = HERE / "results/fern-lower-20261217/comparison.csv"


def rows(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def find(data, **criteria):
    matches = [row for row in data if all(row.get(key) == value for key, value in criteria.items())]
    if len(matches) != 1:
        raise ValueError(f"expected one row for {criteria}, found {len(matches)}")
    return matches[0]


def number(row, key):
    return float(row[key])


def gain_record(table, metric, channel, hashing, bit_phase, lower=None):
    unit = "percentage_points" if metric == "threshold_percent" else "bits"
    records = []
    for label, value in (("Bit/phase", bit_phase), ("Lower", lower)):
        if value is None:
            continue
        delta = value - hashing
        records.append({
            "table": table, "metric": metric, "channel": channel, "method": label,
            "unit": unit, "hashing": hashing, "value": value,
            "absolute_gain": delta,
            "relative_gain_percent": 100.0 * delta / hashing,
        })
    return records


def entropy(channel, pct):
    p = pct / 100
    dist = ((1-p)**2, p*(1-p), p*p, p*(1-p)) if channel == "independent" else (1-2*p, p, p)
    return -sum(x*math.log2(x) for x in dist)


def sensitivity(lower, bounds):
    """Envelope from two endpoint shifts. Not a confidence interval."""
    channels = ("independent", "two_pauli")
    values = [find(lower, channel=c) for c in channels]
    out = []
    for table in ("VII", "VIII"):
        hashes = [number(find(bounds, table=table, method="Hashing", channel=c), "calculated")
                  for c in channels]
        for label, value, error in (("body", "paper_pct", "paper_se_pp"),
                                    ("local_proxy", "local_pct", "se_pp")):
            def gains(sign):
                levels = [number(r, value) + sign*number(r, error) for r in values]
                if table == "VIII":
                    levels = [entropy(c, v) for c, v in zip(channels, levels)]
                return [v-h for v,h in zip(levels, hashes)]
            a, b = gains(0)
            lo, hi = gains(-1), gains(1)
            out.append(dict(table=table, method=label, independent_gain=a, two_pauli_gain=b,
                            gain_ratio_independent_over_two_pauli=a/b,
                            relative_gain_ratio_independent_over_two_pauli=a/b*hashes[1]/hashes[0],
                            low=lo[0]/hi[1], high=hi[0]/lo[1], difference_from_six=a/b-6))
    return out


def make_results():
    bound_rows = rows(BOUNDS)
    lower_rows = rows(LOWER)
    channels = ("independent", "two_pauli")
    results = []
    for channel in channels:
        h7 = number(find(bound_rows, table="VII", metric="threshold_percent", method="Hashing", channel=channel), "paper")
        bp7 = number(find(bound_rows, table="VII", metric="threshold_percent", method="Bit/phase", channel=channel), "paper")
        lo = find(lower_rows, channel=channel)
        lower7 = number(lo, "table_pct")
        h8 = number(find(bound_rows, table="VIII", metric="physical_shannon_entropy_bits", method="Hashing", channel=channel), "paper")
        bp8 = number(find(bound_rows, table="VIII", metric="physical_shannon_entropy_bits", method="Bit/phase", channel=channel), "paper")
        lower8 = number(lo, "table_entropy")
        results.extend(gain_record("VII", "threshold_percent", channel, h7, bp7, lower7))
        results.extend(gain_record("VIII", "physical_shannon_entropy_bits", channel, h8, bp8, lower8))

    ratios = []
    for table, metric in (("VII", "threshold_percent"), ("VIII", "physical_shannon_entropy_bits")):
        for method in ("Bit/phase", "Lower"):
            picked = [r for r in results if r["table"] == table and r["method"] == method]
            a = next(r for r in picked if r["channel"] == "independent")
            b = next(r for r in picked if r["channel"] == "two_pauli")
            ratios.append({"difference_from_six": a["absolute_gain"]/b["absolute_gain"]-6, "table": table, "metric": metric, "method": method,
                           "independent_gain": a["absolute_gain"], "two_pauli_gain": b["absolute_gain"],
                           "gain_ratio_independent_over_two_pauli": a["absolute_gain"] / b["absolute_gain"],
                           "relative_gain_ratio_independent_over_two_pauli":
                               a["relative_gain_percent"] / b["relative_gain_percent"]})

    baseline = []
    for channel in channels:
        for metric, method in (("threshold_percent", "VII"), ("physical_shannon_entropy_bits", "VIII")):
            row = find(bound_rows, table=method, metric=metric, method="Bit/phase", channel=channel)
            baseline.append({"channel": channel, "metric": metric, "code": row["code"],
                             "paper": number(row, "paper"), "calculated": number(row, "calculated"),
                             "delta_calculated_minus_paper": number(row, "delta"),
                             "source_run": row["source_run"], "source_row": row["source_row"],
                             "selection_scope": row["selection_scope"]})

    uncertainty = []
    for channel in channels:
        row = find(lower_rows, channel=channel)
        printed = {"independent": ("11.280(6)%", 0.006, "1.0166(4)", 0.0004),
                   "two_pauli": ("11.400(3)%", 0.003, "1.0025(3)", 0.0003)}[channel]
        uncertainty.append({
            "channel": channel,
            "table_vii_printed": printed[0], "hypothetical_parenthetical_pp": printed[1],
            "table_vii_body_center": number(row, "paper_pct"), "local_pct": number(row, "local_pct"), "table_vii_body_sampling_se_pp": number(row, "paper_se_pp"),
            "table_vii_local_sampling_se_pp": number(row, "se_pp"),
            "table_viii_printed": printed[2], "hypothetical_parenthetical_bits": printed[3],
            "table_viii_local_physical_entropy_bits": number(row, "physical_entropy"),
        })
    intervals = sensitivity(lower_rows, bound_rows)
    # A possible convention only. Compare it with the more precise body rather than assuming it.
    for ratio in ratios:
        if ratio["method"] != "Lower":
            continue
        field = "hypothetical_parenthetical_" + ("pp" if ratio["table"] == "VII" else "bits")
        ea, eb = (x[field] for x in uncertainty)
        a, b = ratio["independent_gain"], ratio["two_pauli_gain"]
        ratio.update(low=(a-ea)/(b+eb), high=(a+ea)/(b-eb))
    return {"body_and_local_sensitivity": intervals, "scope": "derived comparison from archived results; no new threshold search or sampling",
            "gain_by_noise_type": results, "cross_channel_gain_ratios": ratios,
            "exact_two_layer_baseline": baseline, "lower_uncertainties": uncertainty}


def write_csv(path, data):
    fields = ("table", "metric", "method", "channel", "hashing", "value", "unit",
              "absolute_gain", "relative_gain_percent", "independent_gain", "two_pauli_gain",
              "gain_ratio_independent_over_two_pauli", "relative_gain_ratio_independent_over_two_pauli",
              "low", "high", "difference_from_six", "code", "paper", "calculated",
              "delta_calculated_minus_paper", "source_run", "source_row", "selection_scope")
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in data:
            writer.writerow({key: row.get(key, "") for key in fields})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    metrics = make_results()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_csv(args.output.with_name("comparison.csv"),
              metrics["gain_by_noise_type"] + metrics["cross_channel_gain_ratios"] + metrics["body_and_local_sensitivity"] + metrics["exact_two_layer_baseline"])


if __name__ == "__main__":
    main()
