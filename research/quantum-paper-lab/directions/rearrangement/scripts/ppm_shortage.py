"""Conditional shortage moments for Li Fig.5a; Python 3.11 standard library."""

import argparse
import csv
import json
import math
from pathlib import Path
import random
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[1]
SIZES = (10, 14, 17, 20, 22, 25, 27, 28, 30, 32)
SEED = 2026121607
# Integer partitions with multinomial multiplicities of distinct row choices.
PARTITIONS = {
    1: [((1,), 1)],
    2: [((2,), 1), ((1, 1), 1)],
    3: [((3,), 1), ((2, 1), 3), ((1, 1, 1), 1)],
    4: [((4,), 1), ((3, 1), 4), ((2, 2), 3), ((2, 1, 1), 6), ((1, 1, 1, 1), 1)],
}


@lru_cache(None)
def binomial(n):
    return tuple(math.comb(n, k) / (2**n) for k in range(n + 1))


def convolution(a, b):
    out = [0.0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        if x:
            for j, y in enumerate(b):
                if y:
                    out[i + j] += x * y
    return out


def summarize(raw):
    mean = raw[0]
    variance = max(0.0, raw[1] - mean * mean)
    fourth = max(
        0.0, raw[3] - 4 * mean * raw[2] + 6 * mean * mean * raw[1] - 3 * mean**4
    )
    return dict(
        mean=mean, variance=variance, sd=math.sqrt(variance), central_fourth=fourth
    )


def exact(L):
    """Exchangeability + <=4 distinguished rows; no tail truncation."""
    if L < 1:
        raise ValueError("L must be positive")
    M = (5 * L + 1) // 2
    threshold = L * L
    accept = math.fsum(binomial(L * M)[threshold:])
    row = binomial(M)
    tails = {}
    for r in range(1, min(4, L) + 1):
        probs = binomial((L - r) * M)
        tail = [0.0] * (len(probs) + 1)
        for i in range(len(probs) - 1, -1, -1):
            tail[i] = tail[i + 1] + probs[i]
        tails[r] = tail

    def moment(kind, order):
        total = 0.0
        for partition, coefficient in PARTITIONS[order]:
            r = len(partition)
            if r > L:
                continue
            poly = [1.0]
            for power in partition:
                weighted = [
                    p * ((max(L - x, 0) if kind == "D" else int(x < L)) ** power)
                    for x, p in enumerate(row)
                ]
                poly = convolution(poly, weighted)
            tail = tails[r]
            value = math.fsum(
                p
                * (
                    1.0
                    if threshold - s <= 0
                    else tail[threshold - s]
                    if threshold - s < len(tail)
                    else 0.0
                )
                for s, p in enumerate(poly)
            )
            falling = math.prod(range(L - r + 1, L + 1))
            total += coefficient * falling * value
        return total / accept

    return dict(
        L=L,
        width=M,
        acceptance=accept,
        p_D_zero=(math.fsum(row[L:]) ** L) / accept,
        **{
            kind: summarize([moment(kind, k) for k in range(1, 5)])
            for kind in ("D", "J")
        },
    )


def simulate(L, attempts, seed):
    rng = random.Random(seed)
    M = (5 * L + 1) // 2
    ds, js = [], []
    for _ in range(attempts):
        counts = [rng.getrandbits(M).bit_count() for _ in range(L)]
        if sum(counts) >= L * L:
            ds.append(sum(max(L - x, 0) for x in counts))
            js.append(sum(x < L for x in counts))
    if not ds:
        raise ValueError("no retained draws")
    return dict(
        attempts=attempts,
        retained=len(ds),
        rejected=attempts - len(ds),
        seed=seed,
        p_D_zero=ds.count(0) / len(ds),
        **{
            key: summarize(
                [math.fsum(x**k for x in values) / len(values) for k in range(1, 5)]
            )
            for key, values in [("D", ds), ("J", js)]
        },
    )


def sd_se(stats, n):
    v = stats["variance"]
    return (
        math.sqrt(max(0.0, stats["central_fourth"] - v * v) / (4 * n * v)) if v else 0.0
    )


def iid_bound(L, stats, paper_mean, paper_sd, margin):
    """Var(sum_i^D Y_i)=ED Var(Y)+Var(D) E(Y)^2, Y independent of D."""
    mu = (paper_mean - L) / stats["mean"]
    lower = mu * mu * stats["variance"]
    integer_lower = lower + stats["mean"] * (mu % 1) * (1 - mu % 1)
    # Only a normal-sampling sensitivity calculation: paper fourth moment unknown.
    low_mean = max(L, paper_mean - margin - 3 * paper_sd / math.sqrt(1000))
    high_sd = paper_sd + margin + 3 * paper_sd / math.sqrt(2 * 999)
    conservative = ((low_mean - L) / stats["mean"]) ** 2 * stats["variance"]
    return dict(
        extra_mean=mu,
        real_min_variance=lower,
        integer_min_variance=integer_lower,
        observed_variance=paper_sd**2,
        required_extra_variance=(paper_sd**2 - lower) / stats["mean"],
        variance_gap=lower - paper_sd**2,
        sensitivity_min_variance=conservative,
        sensitivity_paper_max_variance=high_sd**2,
        sensitivity_conflict=conservative > high_sd**2,
    )


def run(output):
    with (ROOT / "results/ppm-markers-20261216/reference.csv").open() as stream:
        refs = {
            int(r["L"]): r
            for r in csv.DictReader(stream)
            if r["panel"] == "a" and r["dataset"] == "paper-rect"
        }
    if set(refs) != set(SIZES):
        raise ValueError("expected ten original rectangular markers")
    details, comparison = [], []
    for L in SIZES:
        theory = exact(L)
        budget = simulate(L, 1000, SEED + L)
        validation = simulate(L, 20000, SEED + 100000 + L)
        ref = refs[L]
        paper, paper_sd, margin = (
            float(ref[k]) for k in ("paper", "paper_sd", "read_margin")
        )
        validation_checks = {}
        for kind in ("D", "J"):
            t = theory[kind]
            n = validation["retained"]
            validation_checks[kind] = dict(
                mean_error=validation[kind]["mean"] - t["mean"],
                mean_tolerance=6 * t["sd"] / math.sqrt(n),
                sd_error=validation[kind]["sd"] - t["sd"],
                sd_tolerance=6 * sd_se(t, n),
            )
            for_check = validation_checks[kind]
            for_check["within_tolerance"] = (
                abs(for_check["mean_error"]) <= for_check["mean_tolerance"]
                and abs(for_check["sd_error"]) <= for_check["sd_tolerance"]
            )
            predicted = L + t["mean"]
            tol_mean = margin + 3 * paper_sd / math.sqrt(1000)
            # Model fourth moment plus a normal approximation for the paper SD.
            tol_sd = margin + 3 * math.hypot(
                sd_se(t, 1000), paper_sd / math.sqrt(2 * 999)
            )
            comparison.append(
                dict(
                    L=L,
                    N=L * L,
                    hypothesis="L+" + kind,
                    paper_mean=paper,
                    paper_sd=paper_sd,
                    predicted_mean=predicted,
                    predicted_sd=t["sd"],
                    mean_delta=predicted - paper,
                    sd_delta=t["sd"] - paper_sd,
                    read_margin=margin,
                    mean_tolerance=tol_mean,
                    sd_tolerance_approx=tol_sd,
                    mean_compatible=abs(predicted - paper) <= tol_mean,
                    sd_compatible_approx=abs(t["sd"] - paper_sd) <= tol_sd,
                )
            )
        p = theory["p_D_zero"]
        p_error = validation["p_D_zero"] - p
        p_tol = 6 * math.sqrt(p * (1 - p) / validation["retained"])
        details.append(
            dict(
                exact=theory,
                budget=budget,
                validation=validation,
                validation_checks=validation_checks,
                zero_check=dict(
                    error=p_error,
                    tolerance=p_tol,
                    within_tolerance=abs(p_error) <= p_tol,
                ),
                iid=iid_bound(L, theory["D"], paper, paper_sd, margin),
            )
        )
    result = dict(
        paper="https://doi.org/10.1364/OE.578094",
        scope="Fig5a rectangular shortage diagnosis; not author algorithm",
        seed=SEED,
        budget_attempts_per_L=1000,
        independent_validation_attempts_per_L=20000,
        paper_trials_per_point=1000,
        details=details,
        all_validation_pass=all(
            all(c["within_tolerance"] for c in d["validation_checks"].values())
            and d["zero_check"]["within_tolerance"]
            for d in details
        ),
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, separators=(",", ":"), allow_nan=False) + "\n")
    with output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(comparison[0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(comparison)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    run(parser.parse_args().output)
