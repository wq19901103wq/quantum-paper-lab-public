"""Fig. 12 feasible two-product mixtures without a separate vacuum term."""

import argparse
import csv
from itertools import combinations
import json
import math
from pathlib import Path

import w_dual as dual

orth = dual.orth
CONTROL = dual.CONTROL
Q, TOL, GUARD = 0.1, 0.02, 1e-10
TARGETS = (0.1, 0.3, 0.4, 0.5)
SWEEPS, BISECTIONS = 36, 44
PAIRS = tuple(combinations(range(3), 2))


def shape(amplitudes, scale):
    squares = [min(1.0, scale * a * a) for a in amplitudes]
    total = 1 + sum(squares)
    e2 = sum(squares[i] * squares[j] for i, j in PAIRS)
    e3 = math.prod(squares)
    return ((total - 1 + e2) / total**2, (e2 + e3) / total**3, e3 / total**4)


def evaluate(x, arms, m, r, localized):
    h, v = x[:2]
    if not 0.001 <= h <= 0.999 or not (localized or 0.001 <= v <= 0.999):
        return None
    p = 0.9 - r
    # Each finite-odds product contributes p_k/q_k = 1/sum(odds_k).
    shares = (h, 1 - h)
    scales = (0.0 if localized else Q * h / (p * v), Q * (1 - h) / (p * (1 - v)))
    shapes = (x[2:5], x[5:8])

    def cost(scale):
        value = 0.0
        for share, odds, ratios in zip(shares, scales, shapes):
            if odds:
                e2, e3, e4 = shape(ratios, scale)
                value += share * odds * (e2 + odds * (e3 + odds * e4))
        return value

    # Scaling the subordinate odds toward equality increases all e_k.
    lo, hi = 0.0, 1e6
    if cost(hi) < r / Q:
        return None
    for _ in range(BISECTIONS):
        mid = (lo + hi) / 2
        if cost(mid) < r / Q:
            lo = mid
        else:
            hi = mid
    # Interpolate within the final bracket to recover target precision near zero.
    left, right = cost(lo), cost(hi)
    scale = lo + (hi - lo) * (r / Q - left) / (right - left) if right > left else hi
    amplitudes = []
    f = [0.0] * 4
    for arm, share, ratios in zip(arms, shares, shapes):
        values = [math.copysign(min(1.0, math.sqrt(scale) * abs(a)), a) for a in ratios]
        values.insert(arm, 1.0)
        norm = math.sqrt(sum(a * a for a in values))
        a = [z / norm for z in values]
        amplitudes.append(a)
        for i, row in enumerate(m):
            f[i] += share * sum(z * b for z, b in zip(row, a)) ** 2
    return 1 - sum(z * z for z in f), amplitudes, scales, shares


def seed_shape(amplitudes):
    arm = max(range(4), key=lambda j: abs(amplitudes[j]))
    return arm, [z / amplitudes[arm] for j, z in enumerate(amplitudes) if j != arm]


def seeds(witness, r):
    pair = witness["best"]
    x = pair["coordinates"]
    states = [
        [math.exp(x[4 * k + j] / 2) * math.cos(x[8 + 4 * k + j]) for j in range(4)]
        for k in range(2)
    ]
    a, b = map(seed_shape, states)
    w = pair["weights"][1]
    p = w / math.prod(1 + z * z for z in states[0])
    h = p * sum(z * z for z in states[0]) / Q
    yield (h, p / (0.9 - r), *a[1], *b[1]), (a[0], b[0]), False
    for pure in witness["pure_edge_constructions"]:
        arm, ratios = seed_shape(
            [
                math.sqrt(z) * math.cos(phi)
                for z, phi in zip(pure["odds"], pure["phases"])
            ]
        )
        yield (0.5, 0.5, *ratios, *ratios), (arm, arm), False
    pure = min(witness["pure_edge_constructions"], key=lambda item: item["delta"])
    arm, ratios = seed_shape(
        [math.sqrt(z) * math.cos(phi) for z, phi in zip(pure["odds"], pure["phases"])]
    )
    for loc in range(4):
        yield (0.15, 0.0, 0.0, 0.0, 0.0, *ratios), (loc, arm), True


def verify(best, arms, m, R, localized):
    delta, amplitudes, scales, shares = best
    mix, components = [], []
    for k, (a, odds, share) in enumerate(zip(amplitudes, scales, shares)):
        if localized and k == 0:
            local = [(0.0, 1.0) if j == arms[0] else (1.0, 0.0) for j in range(4)]
            weight = Q * share
        else:
            local = [(1.0, math.sqrt(odds) * z) for z in a]
            weight = Q * share * math.prod(1 + b * b for _, b in local) / odds
        mix.append((weight, orth.wm.product(local)))
        components.append(dict(weight=weight, local=local))
    obs = orth.direct(mix, m)
    other = orth.wm.observe(mix, m)
    r = dual.target_r(R)
    errors = [
        abs(sum(w for w, _ in mix) - 1),
        abs(obs["p"] - (0.9 - r)),
        abs(obs["q"] - Q),
        abs(obs["r"] - r),
        abs(obs["R"] - R),
        abs(obs["delta"] - delta),
        abs(sum(obs["F"]) - 1),
    ]
    errors.extend(abs(sum(abs(z) ** 2 for z in psi) - 1) for _, psi in mix)
    errors.extend(abs(obs[key] - other[key]) for key in ("p", "q", "r", "R", "delta"))
    errors.extend(abs(a - b) for a, b in zip(obs["F"], other["F"]))
    if min(w for w, _ in mix) < 0 or max(errors) > GUARD:
        raise ArithmeticError(f"Product mixture failed at R={R}: {max(errors):.3g}")
    return dict(components=components, observed=obs, max_error=max(errors))


def search(m, R, witness):
    r = dual.target_r(R)
    choices = []
    calls = 0
    for x, arms, localized in seeds(witness, r):
        x = list(x)
        indices = (0, 5, 6, 7) if localized else range(8)
        best = evaluate(x, arms, m, r, localized)
        calls += 1
        if best is None:
            continue
        step = 0.16
        for _ in range(SWEEPS):
            previous = best
            for j in indices:
                start = x[j]
                selected = start
                for sign in (-1, 1):
                    x[j] = start + sign * step
                    trial = evaluate(x, arms, m, r, localized)
                    calls += 1
                    if trial is not None and trial[0] < best[0] - 1e-14:
                        best, selected = trial, x[j]
                x[j] = selected
            if best is previous:
                step /= 2
        checked = verify(best, arms, m, R, localized)
        choices.append(dict(localized=localized, dominant_arms=arms, **checked))
    return min(choices, key=lambda c: c["observed"]["delta"]), calls


def run(output):
    paths = [
        CONTROL / "results" / name
        for name in (
            "w-hull-20261216/metrics.json",
            "w-dual-20261215/metrics.json",
            "w-output-20261215/comparison.csv",
        )
    ]
    hull, dual_input = [
        json.loads(path.read_text(encoding="utf-8")) for path in paths[:2]
    ]
    witnesses = {w["R"]: w for w in dual_input["witnesses"]}
    with paths[2].open(newline="", encoding="utf-8") as f:
        paper = {
            float(row["R"]): float(row["paper"])
            for row in csv.DictReader(f)
            if (row["figure"], row["cut"], row["arm"]) == ("12", "separable", "1")
        }
    m = orth.wm.wo.output_matrix(12, 0)
    orth.geometry(m)
    records, checked = [], []
    for old in hull["records"]:
        R, lower, prior = (old[key] for key in ("R", "lower", "upper"))
        if abs(paper[R] - old["paper"]) > 1e-12:
            raise ValueError("Fig. 12 input mismatch")
        upper, candidate, calls = prior, None, 0
        if R in TARGETS:
            best, calls = search(m, R, witnesses[R])
            candidate = best["observed"]["delta"] + GUARD
            upper = min(prior, candidate)
            checked.append(dict(R=R, **best))
        if lower > upper + GUARD:
            raise ArithmeticError(f"Bounds cross at R={R}")
        records.append(
            dict(
                R=R,
                paper=paper[R],
                lower=lower,
                prior_upper=prior,
                candidate_upper=candidate,
                upper=upper,
                gain=prior - upper,
                lower_difference=lower - paper[R],
                upper_difference=upper - paper[R],
                status=dual.wd.classify(lower, upper, paper[R]),
                calls=calls,
            )
        )
    result = dict(
        q=Q,
        tolerance=TOL,
        M=m,
        guard=GUARD,
        budget=dict(seeds=9, sweeps=SWEEPS, bisections=BISECTIONS),
        inputs=[str(path.relative_to(CONTROL)) for path in paths],
        records=records,
        witnesses=checked,
    )
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    with output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    run(parser.parse_args().output)
