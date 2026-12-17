"""Expanded R=0.5 search: two product components, each with positive vacuum mass."""
import argparse
import csv
import json
import math
from pathlib import Path
import random

import w_cohorts as base
import w_dual as dual

CONTROL = base.CONTROL
R_TARGET = 0.5
SEED = 20261217
RESTARTS = 48
SWEEPS = 80


def expanded_search(m, witness):
    r = dual.target_r(R_TARGET)
    starts = []
    for x, arms, localized in base.seeds(witness, r):
        x = list(x)
        if localized:
            # Replace the zero-vacuum localized boundary by its finite-odds
            # approximation; both mixture components then have p_k > 0.
            x[1] = 0.001
        starts.append((x, arms))
    if not starts:
        raise ArithmeticError("no finite-vacuum two-product seeds")
    rng = random.Random(SEED)
    choices, calls = [], 0
    for restart in range(RESTARTS):
        origin, arms = starts[restart % len(starts)]
        x = origin[:]
        if restart >= len(starts):
            for j in range(8):
                x[j] += rng.gauss(0.0, 0.7)
        current = base.evaluate(x, arms, m, r, False)
        calls += 1
        if current is None:
            continue
        step = 0.35
        for _ in range(SWEEPS):
            changed = False
            for j in range(8):
                best, selected = current, x[j]
                for sign in (-1, 1):
                    trial_x = x[:]
                    trial_x[j] += sign * step
                    trial = base.evaluate(trial_x, arms, m, r, False)
                    calls += 1
                    if trial is not None and trial[0] < best[0] - 1e-14:
                        best, selected = trial, trial_x[j]
                if best is not current:
                    x[j] = selected
                    current = best
                    changed = True
            if not changed:
                step *= 0.5
            if step < 1e-7:
                break
        checked = base.verify(current, arms, m, R_TARGET, False)
        # Each component's local |0000> probability is the product of its
        # four normalized local vacuum probabilities.
        vacua = [math.prod(1.0/(1.0+b*b) for _, b in c["local"])
                 for c in checked["components"]]
        if min(vacua) <= 0:
            raise ArithmeticError("component vacuum probability is not positive")
        choices.append(dict(restart=restart, component_vacuum_probabilities=vacua,
                            **checked))
    if not choices:
        raise ArithmeticError("all expanded starts were infeasible")
    return min(choices, key=lambda c: c["observed"]["delta"]), calls, len(choices)


def run(output):
    output = Path(output)
    if output.name == "comparison.csv":
        raise ValueError("JSON output path required")
    hull = json.loads((CONTROL / "results/w-hull-20261216/metrics.json").read_text())
    cohorts = json.loads((CONTROL / "results/w-cohorts-20261216/metrics.json").read_text())
    dual_input = json.loads((CONTROL / "results/w-dual-20261215/metrics.json").read_text())
    witnesses = {w["R"]: w for w in dual_input["witnesses"]}
    source = CONTROL / "results/w-output-20261215/comparison.csv"
    with source.open(newline="", encoding="utf-8") as stream:
        points = [row for row in csv.DictReader(stream)
                  if (row["figure"], row["cut"], row["arm"]) == ("12", "separable", "1")]
    paper = {float(row["R"]): float(row["paper"]) for row in points}
    old = {row["R"]: row for row in hull["records"]}
    cohort_old = {row["R"]: row for row in cohorts["records"]}
    if len(points) != 9 or R_TARGET not in paper:
        raise ValueError("expected archived original Fig.  12 points")
    m = base.orth.wm.wo.output_matrix(12, 0)
    best, calls, feasible = expanded_search(m, witnesses[R_TARGET])
    prior = cohort_old[R_TARGET]
    candidate_upper = best["observed"]["delta"] + base.GUARD
    upper = min(prior["upper"], candidate_upper)
    lower = prior["lower"]
    if abs(lower-old[R_TARGET]["lower"]) > base.GUARD:
        raise ArithmeticError("archived hull and cohort lower bounds disagree")
    if lower > upper + base.GUARD:
        raise ArithmeticError("lower and feasible upper crossed")
    record = dict(
        R=R_TARGET, paper=paper[R_TARGET], lower=lower, prior_upper=prior["upper"],
        candidate_upper=candidate_upper, upper=upper,
        gain=prior["upper"]-upper, lower_difference=lower-paper[R_TARGET],
        upper_difference=upper-paper[R_TARGET],
        band=[paper[R_TARGET]-base.TOL, paper[R_TARGET]+base.TOL],
        status=dual.wd.classify(lower, upper, paper[R_TARGET]),
        restart_count=RESTARTS, feasible_restarts=feasible, evaluations=calls,
    )
    result = dict(
        scope="Lougovski Fig. 12, R=0.5; fully separable mixture of two product states",
        paper_url="https://arxiv.org/pdf/0903.0851v1",
        q=base.Q, tolerance=base.TOL, guard=base.GUARD,
        model=dict(loss="output arm, power transmission 0.60, eq. (30) row normalization",
                   reflectivity=0.55, network=m, mixture_components=2,
                   each_component_positive_vacuum=True),
        budget=dict(seed=SEED, restarts=RESTARTS, coordinate_sweeps=SWEEPS,
                    coordinates_per_sweep=8, evaluations=calls,
                    selection="minimum directly recomputed feasible Delta"),
        inputs=["results/w-cohorts-20261216/metrics.json",
                "results/w-hull-20261216/metrics.json",
                "results/w-dual-20261215/metrics.json",
                "results/w-output-20261215/comparison.csv"],
        result=record,
        witness=best,
        conclusion="Finite search supplies an upper bound only; it does not establish a global minimum.",
        limitations=["No directed rounding; floating-point residual guard is 1e-10.",
                     "The loss location is not uniquely specified by the paper.",
                     "The original plotted value is digitized; no exact tabulated value."],
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2)+"\n",
                      encoding="utf-8")
    with output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(record), lineterminator="\n")
        writer.writeheader()
        writer.writerow(record)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    print(json.dumps(run(parser.parse_args().output)["result"], allow_nan=False))
