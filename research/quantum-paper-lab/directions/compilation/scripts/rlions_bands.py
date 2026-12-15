"""Offline fixed-denominator percentile bands for archived RLIonS QV durations."""
import argparse
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path
import random
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "references/rlions-qv.jsonl.gz"
REFERENCE = ROOT / "results/rlions-bands-20261215/reference.json"
SIZES = tuple(range(6, 51, 4))
METHODS = {"4": ("x", "heuristic"), "5": ("x", "q", "q3"),
           "6": ("x", "linear")}
SEED = 20261215
RESAMPLES = 1000


def positive(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("expected numeric observation")
    if not math.isfinite(value) or value <= 0:
        raise ValueError("expected finite positive observation")
    return value


def load_samples(path):
    groups = {n: [] for n in SIZES}
    with gzip.open(path, "rt", encoding="utf-8") as source:
        meta = json.loads(next(source))
        for line in source:
            case = json.loads(line)
            if case["ions"] not in groups:
                raise ValueError("unexpected ion count")
            values = {m: positive(case["runs"][m][0])
                      for m in ("x", "q", "q3", "linear")}
            values.update(name=case["name"], ops=positive(case["ops"]),
                          heuristic=positive(case["heuristic"]))
            groups[case["ions"]].append(values)
    for cases in groups.values():
        if len(cases) != 100 or len({c["name"] for c in cases}) != 100:
            raise ValueError("expected 100 distinct cases per size")
    return meta, groups


def percentile(sorted_values, p):
    """Linear interpolation at (n - 1) * p, including endpoints."""
    if not sorted_values or not 0 <= p <= 1:
        raise ValueError("invalid percentile")
    index = (len(sorted_values) - 1) * p
    lo = int(index)
    hi = min(lo + 1, len(sorted_values) - 1)
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (index - lo)


def bootstrap(values, seed, resamples=RESAMPLES):
    if not values or resamples < 2:
        raise ValueError("insufficient samples or resamples")
    rng = random.Random(seed)
    n = len(values)
    draws = sorted(sum(values[rng.randrange(n)] for _ in range(n)) / n
                   for _ in range(resamples))
    return percentile(draws, .025), percentile(draws, .975)


def analyze(path=INPUT, reference_path=REFERENCE):
    meta, groups = load_samples(path)
    reference = json.loads(Path(reference_path).read_text(encoding="utf-8"))
    rows = []
    denominators = {}
    for fig, methods in METHODS.items():
        if set(reference[fig]) != set(methods):
            raise ValueError("reference methods differ")
        for method in methods:
            if len(reference[fig][method]) != len(SIZES):
                raise ValueError("reference size count differs")
        for i, n in enumerate(SIZES):
            cases = groups[n]
            denominator = mean(c["heuristic" if fig == "4" else "ops"] for c in cases)
            denominators[f"{fig}:{n}"] = denominator
            tolerance = .001 if fig == "4" else .01
            for method in methods:
                values = [c[method] / denominator for c in cases]
                center = mean(values)
                lower, upper = bootstrap(values, f"{SEED}:{fig}:{method}:{n}")
                bounds = reference[fig][method][i]
                if len(bounds) != 2:
                    raise ValueError("expected lower/upper reference pair")
                row = dict(figure=fig, method=method, ions=n, count=len(cases),
                           denominator=denominator, tolerance=tolerance)
                for label, paper, local in (("mean", meta[fig][method][i], center),
                                             ("lower", bounds[0], lower),
                                             ("upper", bounds[1], upper)):
                    if paper is not None and (not isinstance(paper, (int, float))
                                              or not math.isfinite(paper)):
                        raise ValueError("invalid reference")
                    difference = None if paper is None else local - paper
                    row.update({f"paper_{label}": paper, f"local_{label}": local,
                                f"difference_{label}": difference,
                                f"passed_{label}": None if paper is None else
                                abs(difference) <= tolerance})
                rows.append(row)
    summaries = {}
    for fig in METHODS:
        subset = [r for r in rows if r["figure"] == fig]
        summaries[fig] = {}
        for label in ("mean", "lower", "upper"):
            diffs = [abs(r[f"difference_{label}"]) for r in subset
                     if r[f"difference_{label}"] is not None]
            summaries[fig][label] = dict(total=len(subset), available=len(diffs),
                passed=sum(r[f"passed_{label}"] is True for r in subset),
                missing=sum(r[f"passed_{label}"] is None for r in subset),
                max_abs_difference=max(diffs, default=None))
    metrics = dict(seed=SEED, seed_rule="20261215:figure:method:ions",
                   resamples=RESAMPLES, confidence=.95,
                   percentile="linear interpolation at (B-1)*p",
                   input_sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(),
                   reference_sha256=hashlib.sha256(Path(reference_path).read_bytes()).hexdigest(),
                   cases=1200, denominators=denominators, figures=summaries,
                   all_available_passed=all(r[f"passed_{k}"] is not False
                       for r in rows for k in ("mean", "lower", "upper")),
                   complete_bands_match=all(r[f"passed_{k}"] is True
                       for r in rows for k in ("lower", "upper")),
                   paper_reproduced=False)
    return metrics, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=INPUT)
    parser.add_argument("--reference", type=Path, default=REFERENCE)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    metrics, rows = analyze(args.input, args.reference)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as target:
        target.write(json.dumps(metrics, ensure_ascii=False, indent=2,
                                sort_keys=True, allow_nan=False) + "\n")
    with args.output.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
