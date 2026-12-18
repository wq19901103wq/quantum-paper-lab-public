"""Add explicit fully separable witnesses at the two missing R values."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import w_cohorts
import w_reflectivity
import w_dual

CONTROL = Path(__file__).resolve().parents[1]
RESULT = CONTROL / "results/w-product-points-20261218"
Q, TOL, BINS = 0.1, 0.02, 4096
TARGETS = (0.2, 0.6)
BASE_ETA = {11: 0.50, 12: 0.55}
FILES = (
    "results/w-state-20261214/loss.csv",
    "results/w-cohorts-20261216/metrics.json",
    "results/w-dual-20261215/metrics.json",
    "results/w-common-angle-20261217/metrics.json",
    "results/w-mixture-20261215/comparison.csv",
)


def input_singles(components):
    mix = []
    mass = q = vacuum = 0.0
    for item in components:
        weight = item["weight"]
        local = [
            tuple(z / math.sqrt(sum(v * v for v in pair)) for z in pair)
            for pair in item["local"]
        ]
        if weight < 0:
            raise ValueError("negative product-state mixture weight")
        mass += weight
        vacuum += weight * math.prod(pair[0] ** 2 for pair in local)
        amps = [
            local[j][1] * math.prod(local[k][0] for k in range(4) if k != j)
            for j in range(4)
        ]
        q += weight * sum(x * x for x in amps)
        mix.append((weight, amps, local))
    if abs(mass - 1) > 1e-10 or abs(q - Q) > 1e-10:
        raise ValueError("mixture normalization or q constraint failed")
    return mix, q, vacuum


def observe(mix, q, eta):
    matrix = w_reflectivity.network(eta)
    clicks = [
        sum(
            weight * sum(row[j] * amps[j] for j in range(4)) ** 2
            for weight, amps, _ in mix
        )
        for row in matrix
    ]
    f = [x / q for x in clicks]
    return 1 - sum(x * x for x in f), f


def certify_interval(mix, q, figure, low, high):
    theta0 = math.asin(math.sqrt(BASE_ETA[figure]))
    step = (high - low) / BINS
    peak = max(
        observe(mix, q, math.sin(theta0 + low + step * i) ** 2)[0]
        for i in range(BINS + 1)
    )
    return peak + 4.0 * step, peak


def run(output):
    paths = [CONTROL / p for p in FILES]
    targets = {}
    with paths[0].open(newline="", encoding="utf-8") as f:
        targets = {
            (int(r["figure"]), float(r["R"])): float(r["paper"])
            for r in csv.DictReader(f)
            if (r["stage"], r["mode"], r["cut"], r["arm"])
            == ("output", "eq30", "separable", "1")
            and float(r["R"]) <= 0.6
        }
    cohorts = json.loads(paths[1].read_text(encoding="utf-8"))
    dual = json.loads(paths[2].read_text(encoding="utf-8"))
    angle = json.loads(paths[3].read_text(encoding="utf-8"))
    with paths[4].open(newline="", encoding="utf-8") as f:
        bounds = {
            (int(r["figure"]), float(r["R"])): float(r["new_lower"])
            for r in csv.DictReader(f)
        }
    if len(targets) != 12 or len(angle["common_delta_intervals"]) != 1:
        raise ValueError("source curve or angle interval is incomplete")
    span = angle["common_delta_intervals"][0]
    old = {float(w["R"]): w for w in cohorts["witnesses"]}
    seeds = {float(w["R"]): w for w in dual["witnesses"]}
    new_witnesses = {}
    for R in TARGETS:
        candidate, calls = w_cohorts.search(
            w_dual.orth.wm.wo.output_matrix(12, 0), R, seeds[R]
        )
        new_witnesses[R] = dict(**candidate, search_calls=calls)

    rows, witness_records = [], []
    for R in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6):
        witness = old.get(R)
        if witness is None:
            witness = new_witnesses[R]
            source = "本次有限候选搜索"
        else:
            source = "W_COHORTS 固定归档"
        components = witness["components"]
        mix, q, vacuum = input_singles(components)
        r = sum(
            weight
            * sum(
                abs(a) ** 2
                for mask, a in enumerate(
                    [
                        math.prod(local[j][(mask >> j) & 1] for j in range(4))
                        for mask in range(16)
                    ]
                )
                if sum((mask >> j) & 1 for j in range(4)) > 1
            )
            for weight, _, local in mix
        )
        p = vacuum
        expected_r = w_dual.target_r(R)
        constraint_error = abs(8 * p * r / (3 * q * q) - R)
        if constraint_error > 1e-10:
            raise ArithmeticError(
                f"full product expansion failed at R={R}: {constraint_error}"
            )
        state_record = dict(
            R=R,
            source=source,
            components=components,
            p=p,
            q=q,
            r=r,
            reconstructed_R=8 * p * r / (3 * q * q),
            delta_at_printed_eta={},
            max_constraint_error=max(
                constraint_error,
                abs(q - Q),
                abs(sum(c["weight"] for c in components) - 1),
            ),
        )
        for fig in (11, 12):
            d, f = observe(mix, q, BASE_ETA[fig])
            state_record["delta_at_printed_eta"][str(fig)] = dict(
                delta=d, difference=d - targets[(fig, R)], F=f
            )
            rows.append(
                dict(
                    figure=fig,
                    R=R,
                    paper_delta=targets[(fig, R)],
                    global_lower=bounds[(fig, R)],
                    feasible_upper=d,
                    difference=d - targets[(fig, R)],
                    lower_difference=bounds[(fig, R)] - targets[(fig, R)],
                    tolerance_low=targets[(fig, R)] - TOL,
                    tolerance_high=targets[(fig, R)] + TOL,
                    status=(
                        "排除（可行上界）"
                        if d < targets[(fig, R)] - TOL
                        else "排除（全局下界）"
                        if bounds[(fig, R)] > targets[(fig, R)] + TOL
                        else "界内有重叠／未决"
                    ),
                )
            )
            upper, peak = certify_interval(mix, q, fig, span["low"], span["high"])
            state_record.setdefault("common_angle", {})[str(fig)] = dict(
                max_sampled=peak,
                interval_upper=upper,
                difference_to_paper=peak - targets[(fig, R)],
                status=("整段排除" if upper < targets[(fig, R)] - TOL else "未排除"),
            )
        witness_records.append(state_record)

    data = dict(
        task="explicit fully separable product-mixture points R=0.2,0.6",
        paper_reproduced=False,
        q=Q,
        tolerance=TOL,
        model=dict(
            R="8pr/(3q^2), archived large-p root",
            eta=BASE_ETA,
            loss="output arm, power transmission 0.60; Eq. (30) row normalization",
        ),
        angle_interval=span,
        interval_subdivisions=BINS,
        interval_derivative_bound=8.0,
        source_files=FILES,
        source_sha256={
            name: hashlib.sha256((CONTROL / name).read_bytes()).hexdigest()
            for name in FILES
        },
        records=rows,
        witnesses=witness_records,
        limitations=[
            "New states use finite deterministic coordinate search; they are feasible upper bounds, not global minima.",
            "Interval bound uses binary64 arithmetic and the inherited analytic derivative bound; no directed rounding.",
            "Graph values are digitized centers; conclusions use the inherited absolute tolerance ±0.02.",
        ],
    )
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    run(parser.parse_args().output)
