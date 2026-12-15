"""Finite iid phase-sampling diagnostic; Python 3.11 standard library only."""

import argparse
import bisect
import csv
import hashlib
import itertools
import json
import math
import random
from pathlib import Path
import neutral_exchangeable as archive

ROOT = Path(__file__).resolve().parents[1]
REPEATS = (1, 4, 16, 32, 100)
TRIALS = 200000
SEED = 50505420261216
# 2 models * 4 N * 5 repeat budgets; union bound for all reported intervals.
ALPHA = 0.05 / 40
EXCHANGE = ROOT / "results/neutral-exchangeable-20261216/metrics.json"
EXCHANGE_SHA = "d5d0d743a985cc145352450a6abb1fc9273fb071d22f6753381ef858e1c51ef8"


def configuration_loss(counts, table):
    """All 2**N computational branches, including repeated-phase subsets."""
    n = sum(counts)
    terms = []
    for sub in itertools.product(*(range(c + 1) for c in counts)):
        m = sum(sub)
        if m:
            weight = math.prod(math.comb(c, s) for c, s in zip(counts, sub))
            terms.append(weight * table[m, sub])
    return math.fsum(terms) / 2**n


def distribution(k, n, table):
    """Exact enumeration modulo permutation, with integer ordered multiplicity."""
    rows = [(configuration_loss(c, table), w, c) for c, w in archive.multisets(k, n)]
    if sum(w for _, w, _ in rows) != k**n:
        raise ArithmeticError("phase weights")
    return rows


def summarize(rows, denominator, reference, tolerance):
    mean = math.fsum(x * w for x, w, _ in rows) / denominator
    return dict(
        mean=mean,
        variance=math.fsum(w * (x - mean) ** 2 for x, w, _ in rows) / denominator,
        minimum=min(x for x, _, _ in rows),
        maximum=max(x for x, _, _ in rows),
        difference=mean - reference,
        paper=reference,
        tolerance=tolerance,
        passed=abs(mean - reference) <= tolerance,
        configurations=denominator,
        multisets=len(rows),
        single_success_weight=sum(
            w for x, w, _ in rows if abs(x - reference) <= tolerance
        ),
        phase_weight_sum=sum(w for _, w, _ in rows),
    )


def kl_interval(hits, trials, alpha=ALPHA):
    """Conservative binomial Chernoff inversion, coverage >=1-alpha."""
    p = hits / trials
    threshold = math.log(2 / alpha) / trials

    def kl(q):
        if q == 0:
            return 0.0 if p == 0 else math.inf
        if q == 1:
            return 0.0 if p == 1 else math.inf
        return (p * math.log(p / q) if p else 0.0) + (
            (1 - p) * math.log((1 - p) / (1 - q)) if p < 1 else 0.0
        )

    lo, hi = 0.0, p
    for _ in range(60):
        mid = (lo + hi) / 2
        if kl(mid) > threshold:
            lo = mid
        else:
            hi = mid
    lower = hi if hits else 0.0
    lo, hi = p, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if kl(mid) > threshold:
            hi = mid
        else:
            lo = mid
    return [lower, lo if hits < trials else 1.0]


def mean_probabilities(rows, k, n, reference, tolerance, rng, trials=TRIALS):
    denominator = k**n
    exact = sum(w for x, w, _ in rows if abs(x - reference) <= tolerance) / denominator
    minimum = min(x for x, _, _ in rows)
    maximum = max(x for x, _, _ in rows)
    if maximum < reference - tolerance or minimum > reference + tolerance:
        return {
            str(r): dict(
                probability=0.0, interval=[0.0, 0.0], method="exact support exclusion"
            )
            for r in REPEATS
        }
    cdf, values, total = [], [], 0
    for x, w, _ in rows:
        total += w
        cdf.append(total)
        values.append(x)
    hits = {r: 0 for r in REPEATS[1:]}
    for _ in range(trials):
        total_loss = 0.0
        for j in range(1, max(REPEATS) + 1):
            # Integer tickets avoid rounding the rational phase probabilities.
            total_loss += values[bisect.bisect_right(cdf, rng.randrange(denominator))]
            if j in hits and abs(total_loss / j - reference) <= tolerance:
                hits[j] += 1
    out = {
        "1": dict(
            probability=exact, interval=[exact, exact], method="exact enumeration"
        )
    }
    out.update(
        {
            str(r): dict(
                probability=h / trials,
                interval=kl_interval(h, trials),
                hits=h,
                trials=trials,
                method="fixed-seed Monte Carlo; Chernoff interval",
            )
            for r, h in hits.items()
        }
    )
    return out


def nested_single(k, table, references, tolerance):
    """One ordered five-phase draw; four prefixes share their phases."""
    hits = 0
    for nodes in itertools.product(range(k), repeat=5):
        if all(
            abs(
                configuration_loss(tuple(nodes[:n].count(i) for i in range(k)), table)
                - references[str(n)]
            )
            <= tolerance
            for n in archive.N_RANGE
        ):
            hits += 1
    return dict(success_weight=hits, configurations=k**5, probability=hits / k**5)


def evaluate():
    data = archive.load_source()
    raw = EXCHANGE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXCHANGE_SHA:
        raise ValueError("exchange archive SHA mismatch")
    exchange = json.loads(raw)
    refs, tol = data["reference"], data["tolerance"]
    rng = random.Random(SEED)
    result = dict(
        scope="Fig.3D finite K=6 iid uniform phase diagnostic",
        paper_reproduced=False,
        K=6,
        dt=0.05,
        reference=refs,
        tolerance=tol,
        repeats=REPEATS,
        trials_per_N=TRIALS,
        seed=SEED,
        simultaneous_confidence_at_least=0.95,
        interval_method="binomial Chernoff KL inversion; union bound over 40 cells; independent-N product",
        source_sha256=archive.SHA,
        exchange_sha256=EXCHANGE_SHA,
        models={},
    )
    for model in archive.MODELS:
        table, source_means = archive.loss_table(data, model, "fine")
        ent = dict(a=data["models"][model]["a"], distributions={}, independent={})
        per_n = {}
        for n in archive.N_RANGE:
            key = str(n)
            rows = distribution(6, n, table)
            s = summarize(rows, 6**n, refs[key], tol)
            s["quadrature_error"] = s["mean"] - source_means[key]
            u = exchange["models"][model]["steps"]["0.05"]["uniform_crosscheck"][
                "values"
            ][key]
            s["exchangeable_uniform_error"] = s["mean"] - u
            if (
                max(abs(s["quadrature_error"]), abs(s["exchangeable_uniform_error"]))
                > 1e-12
            ):
                raise ArithmeticError("archive mean mismatch")
            ent["distributions"][key] = s
            per_n[key] = mean_probabilities(rows, 6, n, refs[key], tol, rng)
        for r in REPEATS:
            cells = {key: v[str(r)] for key, v in per_n.items()}
            ent["independent"][str(r)] = dict(
                per_N=cells,
                simultaneous_probability=math.prod(
                    v["probability"] for v in cells.values()
                ),
                simultaneous_interval=[
                    math.prod(v["interval"][i] for v in cells.values()) for i in (0, 1)
                ],
            )
        ent["nested_single"] = nested_single(6, table, refs, tol)
        result["models"][model] = ent
    return result


def run(output):
    result = evaluate()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with (output.parent / "comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "model",
                "N",
                "paper",
                "mean",
                "difference",
                "variance",
                "minimum",
                "maximum",
                "tolerance",
                "passed",
            ]
        )
        for model, ent in result["models"].items():
            for n, row in ent["distributions"].items():
                w.writerow(
                    [model, n]
                    + [
                        row[k]
                        for k in (
                            "paper",
                            "mean",
                            "difference",
                            "variance",
                            "minimum",
                            "maximum",
                            "tolerance",
                            "passed",
                        )
                    ]
                )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
