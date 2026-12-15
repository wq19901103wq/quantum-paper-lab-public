#!/usr/bin/env python3
"""Fixed-configuration loading diagnosis; Python 3.11 standard library only."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/tetris-supply-20261215/comparison.csv"
ALPHA = 0.05 / 54


def logcdf(n, k, p):
    """Log P(Bin(n,p)<=k), lower-side sum; no tail subtraction."""
    if k < 0:
        return -math.inf
    if k >= n or p == 0:
        return 0.0
    if p == 1:
        return -math.inf
    # Sum relative to the largest term in this truncated support.
    mode = min(k, int((n + 1) * p))
    peak = (math.lgamma(n + 1) - math.lgamma(mode + 1)
            - math.lgamma(n - mode + 1) + mode * math.log(p)
            + (n - mode) * math.log1p(-p))
    terms = [1.0]
    term = 1.0
    for j in range(mode, 0, -1):
        term *= j / (n - j + 1) * (1 - p) / p
        terms.append(term)
    term = 1.0
    for j in range(mode, k):
        term *= (n - j) / (j + 1) * p / (1 - p)
        terms.append(term)
    return min(0.0, peak + math.log(math.fsum(terms)))


def q(row, p):
    return math.exp(logcdf(row["sites"], row["N"] - 1, p))


def decreasing_root(fun, target):
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if fun(mid) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def cp(k, n):
    # Direct upper tail by binomial symmetry, not 1-CDF.
    low = 0.0
    high = 1.0 if k == n else decreasing_root(
        lambda x: logcdf(n, k, x), math.log(ALPHA))
    # Upper-tail function is increasing, invert via complement parameter.
    if k:
        low = 1 - decreasing_root(
            lambda x: logcdf(n, n - k, x), math.log(ALPHA))
    return low, high


def load_rows():
    with SOURCE.open(encoding="utf-8", newline="") as f:
        rows = [{key: (int(r[key]) if key in
                 ("L", "N", "side", "sites", "trials", "observed") else r[key])
                 for key in ("group", "L", "N", "side", "sites", "trials", "observed")}
                for r in csv.DictReader(f) if r["kind"] == "point"]
    assert len(rows) == 28
    archived = json.loads((ROOT / "results/tetris-fig3-20261211/metrics.json").read_text())["rows"]
    assert len(archived) == 28
    for r, a in zip(rows, archived):
        assert all(r[k] == a[k] for k in ("group", "L", "N", "trials"))
        assert r["observed"] == a["insufficient"]
        assert r["side"] == a["reservoir_side"]
    a = next(r for r in rows if r["group"] == "compact" and r["L"] == 10)
    b = next(r for r in rows if r["group"] == "sequential" and r["L"] == 10)
    assert all(a[k] == b[k] for k in ("L", "N", "side", "sites", "trials", "observed"))
    for r in rows:
        assert r["trials"] == 10000
        assert r["sites"] == r["side"] ** 2
        assert r["side"] == (r["L"] + 1 if r["group"] == "staggered"
                             else math.ceil(math.sqrt(2) * r["L"] + 1))
        assert r["N"] == ((r["L"] ** 2 + 1) // 2 if r["group"] == "staggered"
                          else r["L"] ** 2)
    return rows


def calculate():
    rows = load_rows()
    unique = [r for r in rows if not (r["group"] == "sequential" and r["L"] == 10)]
    windows = {}
    for name, selected in (("points28", rows), ("streams27", unique)):
        mean = lambda p: math.fsum(q(r, p) for r in selected) / len(selected)
        windows[name] = {
            "loading_interval_left_open_right_closed": [
                decreasing_root(mean, .00185), decreasing_root(mean, .00175)],
            "rate_at_50": mean(.5),
            "observed_rate": sum(r["observed"] for r in selected) /
                             sum(r["trials"] for r in selected)}
    for r in unique:
        a, b = cp(r["observed"], r["trials"])
        r["q_interval"] = [a, b]
        r["loading_interval"] = [decreasing_root(lambda p: q(r, p), b),
                                  1.0 if a == 0 else decreasing_root(lambda p: q(r, p), a)]
        n, k = r["sites"], r["N"] - 1
        r["sensitivity_at_50"] = math.exp(
            math.log(n) + math.lgamma(n) - math.lgamma(k + 1)
            - math.lgamma(n - k) - (n - 1) * math.log(2))
        r["q_at_50"] = q(r, .5)
    lower = max(unique, key=lambda r: r["loading_interval"][0])
    upper = min(unique, key=lambda r: r["loading_interval"][1])
    interval = [lower["loading_interval"][0], upper["loading_interval"][1]]
    label = lambda r: {"group": r["group"], "L": r["L"]}
    for w in windows.values():
        a, b = w["loading_interval_left_open_right_closed"]
        w["overlaps_simultaneous_interval"] = max(a, interval[0]) < min(b, interval[1])
        w["rate_minus_paper_at_50"] = w["rate_at_50"] - .0018
    return {"paper_rate": .0018, "paper_print_window": [.00175, .00185],
            "confidence": .95, "method": "Bonferroni exact binomial, 27 streams",
            "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            "windows": windows, "shared_loading_interval": interval,
            "retains_50": interval[0] <= .5 <= interval[1],
            "lower_constraint": label(lower), "upper_constraint": label(upper),
            "most_sensitive": label(max(unique, key=lambda r: r["sensitivity_at_50"])),
            "points": unique}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    fields = ["group", "L", "N", "sites", "trials", "observed", "q_at_50",
              "q_interval", "loading_interval", "sensitivity_at_50"]
    with args.output.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(result["points"])
    print(json.dumps({k: v for k, v in result.items() if k != "points"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
