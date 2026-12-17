"""Recompute GraphQEC Table 1 error bars from published counts (stdlib only)."""

import argparse
import csv
import json
import math
from pathlib import Path

QEC = Path(__file__).resolve().parents[1]
RESULTS = QEC / "results"
TABLE = QEC / "references/graphqec-table1.csv"


def transform(q, r):
    if not 0 <= 2 * q < 1 or r <= 0:
        raise ValueError("invalid q or rounds")
    return -math.expm1(math.log1p(-2 * q) / r) / 2


def derivative(q, r):
    return (1 - 2 * q) ** (1 / r - 1) / r


def x2_bounds(b, l, k):
    if k < 1 or not 0 <= b <= l <= b * k:
        raise ValueError("inconsistent block and bit counts")
    if b == 0:
        return 0, 0
    low, rem = divmod(l, b)
    minimum = (b - rem) * low**2 + rem * (low + 1) ** 2
    if k == 1:
        return minimum, minimum
    # Reserve one error in every failed shot before concentrating extras.
    full, tail = divmod(l - b, k - 1)
    maximum = full * k * k + (b - full) + tail * (2 + tail)
    return minimum, maximum


def row_stats(row):
    n, k, r = (int(row[x]) for x in ("shots", "k", "rmax"))
    # `errors` in the release table is the logical-bit error count, not block count.
    l = int(row["errors"])
    b = int(row["failed_shots"])
    q = l / (n * k)
    f = transform(q, r + 1)
    g = derivative(q, r + 1)
    independent_q = math.sqrt(q * (1 - q) / (n * k))
    bounds = x2_bounds(b, l, k)
    mu = l / n
    vx = [max(0.0, s / n - mu * mu) for s in bounds]
    shot_se_q = [math.sqrt(v / (n * k * k)) for v in vx]
    shot_se_q_nminus1 = [v * math.sqrt(n / (n - 1)) for v in shot_se_q]
    # Exact archived shot histogram, where available, supplies the sample variance.
    hist = archived_hist(row)
    exact_pop = exact_sample = None
    hist_x2 = sum(i * i * count for i, count in enumerate(hist)) if hist else None
    if hist:
        if len(hist) != k + 1 or sum(hist) != n:
            raise ValueError("local histogram shape or count differs")
        local_mean = sum(i * v for i, v in enumerate(hist)) / sum(hist)
        g_local = derivative(local_mean / k, r + 1)
        exact_var = hist_x2 / n - local_mean**2
        exact_pop = math.sqrt(max(0, exact_var) / (n * k * k))
        exact_sample = exact_pop * math.sqrt(n / (n - 1))
    return {
        "shots": n,
        "failed_shots": b,
        "wrong_bits": l,
        "k": k,
        "r": r + 1,
        "q": q,
        "paper_value_from_counts": f,
        "paper_value_delta_from_print": f - float(row["mean"]),
        "printed_value": float(row["mean"]),
        "print_tolerance": float(row["tolerance"]),
        "print_within_tolerance": abs(f - float(row["mean"]))
        <= float(row["tolerance"]),
        "published_csv_se": float(row["csv_std"]),
        "printed_se": float(row["std"]),
        "q_se_independent_bits": independent_q,
        "s11_se_independent_bits": g * independent_q,
        "q_se_whole_shot_population_bounds": shot_se_q,
        "s11_se_whole_shot_population_bounds": [g * x for x in shot_se_q],
        "q_se_whole_shot_n_minus_1_bounds": shot_se_q_nminus1,
        "s11_se_whole_shot_n_minus_1_bounds": [g * x for x in shot_se_q_nminus1],
        "histogram_source": "local archived run" if hist else None,
        "local_wrong_bits": sum(i * v for i, v in enumerate(hist)) if hist else None,
        "histogram": hist,
        "histogram_sum_x2": hist_x2,
        "q_se_whole_shot_hist_population": exact_pop,
        "q_se_whole_shot_hist_n_minus_1": exact_sample,
        "s11_se_whole_shot_hist_population": g_local * exact_pop if hist else None,
        "s11_se_whole_shot_hist_n_minus_1": g_local * exact_sample if hist else None,
        "csv_se_within_shot_bounds": (
            g * shot_se_q[0] <= float(row["csv_std"]) <= g * shot_se_q[1]
        ),
        "rounded_se_band_overlaps_shot_bounds": (
            float(row["std"]) + float(row["tolerance"]) >= g * shot_se_q[0]
            and float(row["std"]) - float(row["tolerance"]) <= g * shot_se_q[1]
        ),
        "published_se_rounds_to_print": abs(float(row["std"]) - g * independent_q)
        <= float(row["tolerance"]),
        "printed_se_within_shot_bounds": g * shot_se_q[0]
        <= float(row["std"])
        <= g * shot_se_q[1],
        "csv_se_minus_independent_bit_s11": float(row["csv_std"]) - g * independent_q,
        "printed_se_minus_independent_bit_s11": float(row["std"]) - g * independent_q,
    }


def archived_hist(row):
    code = row["profile"]
    decoder = row["decoder"]
    # Histograms are pooled fixed-run diagnostics, not the first-release sample.
    if code == "[[72,12,6]]":
        data = json.loads((RESULTS / "graphqec-bb72-20261216/metrics.json").read_text())
        return data.get("histograms", {}).get(
            "72-" + ("BPOSD" if decoder == "BPOSD" else "GraphQEC")
        )
    if code == "[[144,12,12]]":
        if decoder == "GraphQEC":
            data = json.loads(
                (RESULTS / "graphqec-bb144-full-20261218/metrics.json").read_text()
            )
            return data["network_histogram"]
        data = json.loads((RESULTS / "graphqec-bb72-20261216/metrics.json").read_text())
        return data["histograms"]["144-BPOSD"]
    return None


def calculate():
    with TABLE.open(encoding="utf-8", newline="") as f:
        source = list(csv.DictReader(f))
    if len(source) != 19:
        raise ValueError("expected 19 Table 1 simulation rows")
    rows = []
    for raw in source:
        # The CSV's `errors` counts wrong logical bits. Failed-shot totals are
        # retained from the already archived release-count analysis.
        raw = dict(raw)
        if raw["profile"] == "[[72,12,6]]" and raw["decoder"] == "GraphQEC":
            raw["failed_shots"] = "1555"
        elif raw["profile"] == "[[72,12,6]]" and raw["decoder"] == "BPOSD":
            raw["failed_shots"] = "6116"
        elif raw["profile"] == "[[144,12,12]]" and raw["decoder"] == "GraphQEC":
            raw["failed_shots"] = "1273"
        elif raw["profile"] == "[[144,12,12]]" and raw["decoder"] == "BPOSD":
            raw["failed_shots"] = "3524"
        else:
            raw["failed_shots"] = raw["errors"]
        stats = row_stats(raw)
        rows.append(
            {
                "line": int(raw["line"]),
                "profile": raw["profile"],
                "decoder": raw["decoder"],
                "source": raw,
                **stats,
            }
        )
    return {
        "scope": "19 Table 1 simulation rows; count-derived error-bar comparison; no sampling",
        "source": "arXiv:2502.19971v2 Table 1; first-release full_acc_results.csv",
        "method": "S11 delta-method propagation; N and N-1 whole-shot variance bounds; independent logical-bit approximation",
        "records": rows,
    }


def write(result, output):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="\n") as f:
        f.write(
            json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        )
    flat = []
    for row in result["records"]:
        flat.append(
            {
                k: json.dumps(
                    v, ensure_ascii=False, separators=(",", ":"), allow_nan=False
                )
                if isinstance(v, (list, dict))
                else v
                for k, v in row.items()
            }
        )
    with output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(f, fieldnames=list(flat[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(flat)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    write(calculate(), args.output)


if __name__ == "__main__":
    main()
