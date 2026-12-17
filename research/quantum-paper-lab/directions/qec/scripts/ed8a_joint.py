"""Joint ED8a window feasibility using exact simultaneous binomial intervals."""

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results"
COUNT_FILES = (
    DATA / "ed8a-correlated-20261216/counts.json",
    DATA / "ed8a-correlated-20261216/extended.json",
)
ROUND_FILE = DATA / "ed8a-rounds-20261215/metrics.json"
REFERENCE = DATA / "ed8a-correlated-20261216/reference.csv"
MODES = ("standard", "correlated", "undecomposed")
ALPHA = 0.05
CELLS = 4 * 20 * len(MODES)


def lepr(p, n):
    return -math.expm1(math.log1p(-2 * p) / n) / 2


def _betacf(a, b, x):
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1e-300 if abs(d) < 1e-300 else d
    d, h = 1 / d, 1 / d
    for m in range(1, 201):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d
        d = 1e-300 if abs(d) < 1e-300 else d
        c = 1 + aa / c
        c = 1e-300 if abs(c) < 1e-300 else c
        d = 1 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d
        d = 1e-300 if abs(d) < 1e-300 else d
        c = 1 + aa / c
        c = 1e-300 if abs(c) < 1e-300 else c
        d = 1 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < 3e-14:
            return h
    raise ArithmeticError("incomplete beta continued fraction did not converge")


def _ibeta(x, a, b):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    front = math.exp(
        math.lgamma(a + b)
        - math.lgamma(a)
        - math.lgamma(b)
        + a * math.log(x)
        + b * math.log1p(-x)
    )
    if x < (a + 1) / (a + b + 2):
        return front * _betacf(a, b, x) / a
    return 1 - front * _betacf(b, a, 1 - x) / b


def _beta_quantile(prob, a, b):
    lo, hi = 0.0, 1.0
    for _ in range(65):
        mid = (lo + hi) / 2
        if _ibeta(mid, a, b) < prob:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def interval(k, n, alpha=ALPHA / CELLS):
    """Two-sided Clopper-Pearson interval; exact marginal coverage >= 1-alpha."""
    tail = alpha / 2
    return (
        0.0 if k == 0 else _beta_quantile(tail, k, n - k + 1),
        1.0 if k == n else _beta_quantile(1 - tail, k + 1, n - k),
    )


def _counts(record, old):
    cells = record["cells"]
    n = record["sampling_summary"]["shots"]
    assert sum(cells) == n == 200000
    undecomposed = record.get("undecomposed")
    if undecomposed is None:
        prior = old[record["distance"], record["rounds"]]
        undecomposed = prior["undecomposed"]["errors"]
        assert prior["sampling_summary"] == record["sampling_summary"]
        assert prior["standard"]["errors"] == cells[1] + cells[3]
    return n, (cells[1] + cells[3], cells[2] + cells[3], undecomposed)


def load():
    records = []
    for path in COUNT_FILES:
        records.extend(json.loads(path.read_text())["records"])
    old = {
        (r["distance"], r["rounds"]): r
        for r in json.loads(ROUND_FILE.read_text())["records"]
    }
    by_key = {(r["distance"], r["rounds"]): r for r in records}
    assert len(by_key) == len(records) == 80
    seeds, rates = {}, {}
    for d in (3, 5, 7, 9):
        for nround in range(1, 21):
            r = by_key[d, nround]
            shots, ks = _counts(r, old)
            seeds[f"{d},{nround}"] = r["sampling_summary"]["seed"]
            rates[d, nround] = [(k / shots, *interval(k, shots)) for k in ks]
    assert len(set(seeds.values())) == 80
    with REFERENCE.open(newline="") as f:
        refs = list(csv.DictReader(f))
    assert len(refs) == 60
    assert {(int(x["distance"]), int(x["rounds"])) for x in refs} == {
        (d, n) for d in (3, 5, 7) for n in range(1, 21)
    }
    return rates, seeds, refs


def _witness(bands, windows):
    """Find shared four-distance LEPR rates inside interval bands/windows."""
    bands = [list(x) for x in bands]
    for i in (2, 1, 0):
        low, high = windows[i]
        bands[i][0] = max(bands[i][0], low * bands[i + 1][0])
        bands[i][1] = min(bands[i][1], high * bands[i + 1][1])
    if any(a > b for a, b in bands):
        return None
    x = sum(bands[0]) / 2
    result = [x]
    for i, (low, high) in enumerate(windows):
        a = max(bands[i + 1][0], x / high)
        b = min(bands[i + 1][1], x / low) if low > 0 else bands[i + 1][1]
        if a > b + 1e-14:
            return None
        x = (a + b) / 2
        result.append(x)
    return result


def analyze():
    rates, seeds, refs = load()
    with REFERENCE.with_name("comparison.csv").open(newline="") as stream:
        previous = {
            (int(x["distance"]), int(x["rounds"])): x
            for x in csv.DictReader(stream)
            if x["window_lo"]
        }
    assert len(previous) == 6
    rows = []
    for ref in refs:
        d, nr = int(ref["distance"]), int(ref["rounds"])
        center, half = float(ref["ratio"]), float(ref["bar_half"])
        row = {
            "distance": d,
            "next_distance": d + 2,
            "rounds": nr,
            "paper": center,
            "bar_half": half,
            "window_lo": center - half,
            "window_hi": center + half,
        }
        old = previous.get((d, nr), {})
        row["original_lo"] = old.get("window_lo")
        row["original_hi"] = old.get("window_hi")
        for j, mode in enumerate(MODES):
            p = rates[d, nr][j][0]
            q = rates[d + 2, nr][j][0]
            row[mode] = lepr(p, nr) / lepr(q, nr)
            row[mode + "_delta"] = row[mode] - center
            row[mode + "_original_pass"] = None
            if old:
                assert abs(float(old[mode]) - row[mode]) < 1e-12
                row[mode + "_original_pass"] = (
                    float(old["window_lo"]) <= row[mode] <= float(old["window_hi"])
                )
        rows.append(row)
    simultaneous = {}
    for j, mode in enumerate(MODES):
        witnesses = {}
        rejected = []
        for nr in range(1, 21):
            bands = [
                tuple(lepr(rates[d, nr][j][i], nr) for i in (1, 2))
                for d in (3, 5, 7, 9)
            ]
            group = sorted(
                (r for r in rows if r["rounds"] == nr), key=lambda r: r["distance"]
            )
            windows = [(r["window_lo"], r["window_hi"]) for r in group]
            w = _witness(bands, windows)
            if w is None:
                rejected.append(nr)
            else:
                witnesses[str(nr)] = w
        feasible = not rejected
        simultaneous[mode] = {
            "outer_confidence_set_intersects_all_60_windows": feasible,
            "lepr_witness_by_round": witnesses,
            "rejected_rounds": rejected,
            "original_six_pass": sum(r[mode + "_original_pass"] is True for r in rows),
            "meaning": (
                "not excluded by the >=95% simultaneous confidence set"
                if feasible
                else "excluded by this >=95% simultaneous confidence set"
            ),
        }
    return rows, {
        "paper_reproduced": False,
        "method": "Exact two-sided Clopper-Pearson intervals for 240 Bernoulli probabilities (4 distance-specific streams with distinct seeds x 20 rounds x 3 decoders), Bonferroni familywise alpha=0.05; per-round shared-distance feasibility uses all three adjacent-ratio windows jointly.",
        "coverage_at_least": 0.95,
        "alpha": ALPHA,
        "binomial_probabilities": CELLS,
        "shots": 16000000,
        "points": 60,
        "shots_per_probability": 200000,
        "seeds_by_distance_round": seeds,
        "streams_have_distinct_seed_per_distance_round": len(set(seeds.values())) == 80,
        "same_shot_decoder_dependence": "preserved; decoders are analyzed separately, never treated as independent replications",
        "simultaneous": simultaneous,
        "limitations": [
            "Bonferroni exact intervals are valid but may be conservative; they use marginal counts and do not exploit dependence among decoder outputs.",
            "Feasibility means not excluded, not that the unknown probabilities fit or that the paper decoder was reproduced.",
            "The 60 graphical half-bars define the requested pointwise windows only; they are not standard errors.",
            "Conclusions cover fixed pure decoders and this local sampling model; no post hoc mixture, author configuration uncertainty, or figure-reading uncertainty is modeled.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    rows, metrics = analyze()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(metrics["simultaneous"], ensure_ascii=False))


if __name__ == "__main__":
    main()
