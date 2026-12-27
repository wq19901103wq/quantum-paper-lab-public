"""Threshold diagnostics for Murao et al., quant-ph/9712045v1, Table I and p. 3."""
import argparse
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path

import numpy as np

from ghz_survival import A, B, TARGET, density, reduce_pair, step, werner

TOL = 1e-10
STEPS = 200


def trajectory(n, f, budget, omit_minus=False):
    weights = werner(n, f, omit_minus)
    fidelities = [f]
    for j in range(budget):
        weights, _ = step(weights, 2 if omit_minus else 1 + j % 2)
        fidelities.append(float(weights[0, 0]))
    return weights, np.maximum.accumulate(fidelities)


def bisect(predicate, low, high, iterations=34):
    for _ in range(iterations):
        middle = (low + high) / 2
        if predicate(middle):
            high = middle
        else:
            low = middle
    return low, high


def convergence(n, budget):
    def final(f):
        return trajectory(n, f, budget)[0]

    low, high = bisect(lambda f: final(f)[0, 0] >= 1 - TOL, 2.**-n, 1.)
    uniform_positive = np.zeros((2, 2**(n-1)))
    uniform_positive[0] = 2.**(1-n)
    mixed_error = float(np.max(np.abs(final(low) - uniform_positive)))
    pure_error = abs(1 - float(final(high)[0, 0]))
    if max(mixed_error, pure_error) > TOL:
        raise RuntimeError(f"Unresolved endpoints for N={n}, budget={budget}")
    return dict(bracket=[low, high], mixed_error=mixed_error, pure_error=pure_error)


def pair_fidelity(n, f, omit_minus):
    bell = reduce_pair(density(werner(n, f, omit_minus)), n)
    return float((bell[0, 0] + bell[3, 3] + 2 * bell[0, 3]) / 2)


def pair_boundary(n, omit_minus):
    return sum(bisect(lambda f: pair_fidelity(n, f, omit_minus) > .5,
                      0., 1., iterations=44)) / 2


def no_pair(n, fraction, decimal):
    m = 2**(n-1)
    direct = 1 / m
    # Only the positive sign and equal retained bits contribute to Phi+.
    indirect = Fraction(m, 3*m - 2)
    projected = pair_boundary(n, True)
    return dict(n=n, paper_direct=direct, direct=direct,
                p2_final=[float(trajectory(n, direct + offset, 50, True)[0][0, 0])
                          for offset in (-1e-4, 0, 1e-4)],
                paper_fraction=fraction, paper_decimal=decimal,
                indirect_exact=str(indirect), indirect_projected=projected,
                delta_decimal=float(indirect) - float(decimal),
                delta_fraction=float(indirect - Fraction(fraction)),
                projected_at_paper_decimal=pair_fidelity(n, float(decimal), True))


def grid_diagnostic(label, steps):
    values = list(map(Decimal, A))
    if any(value % unit for value, unit in zip(values, steps)):
        return dict(grid=label, representable=False)
    ceilings, floors = [], []
    for n, (value, unit) in enumerate(zip(values, steps), 2):
        ceilings.append(trajectory(n, float(value), STEPS)[1])
        floors.append(trajectory(n, float(value - unit), STEPS)[1])
    upper = np.min(ceilings, axis=0)
    lower = np.max(floors, axis=0)
    feasible = np.flatnonzero(lower[1:] < upper[1:]) + 1
    fixed = np.flatnonzero((lower[1:] < TARGET) & (TARGET <= upper[1:])) + 1
    best = int(np.argmax(upper[1:] - lower[1:])) + 1
    return dict(grid=label, representable=True, feasible_budget_count=len(feasible),
                first_feasible_budget=int(feasible[0]) if feasible.size else None,
                first_budget_at_old_target=int(fixed[0]) if fixed.size else None,
                widest_interval=dict(budget=best, exclusive_lower=float(lower[best]),
                                     inclusive_upper=float(upper[best])))


def run():
    table = []
    steps = [Decimal(1).scaleb(Decimal(value).as_tuple().exponent) for value in A]
    for n, (value, unit, paper_b) in enumerate(zip(A, steps, B), 2):
        two_hundred = convergence(n, 200)
        four_hundred = convergence(n, 400)
        critical = sum(four_hundred["bracket"]) / 2
        paper_b_measured = pair_boundary(n, False)
        hit_steps = np.flatnonzero(trajectory(n, float(value), STEPS)[1] >= TARGET)
        scaled = Decimal(str(critical)) / unit
        table.append(dict(n=n, paper_a=value, at_200=two_hundred, at_400=four_hundred,
                          delta_a=critical - float(value), first_step=int(hit_steps[0]),
                          nearest_printed=str(round(scaled) * unit),
                          ceiling_printed=str(scaled.to_integral_value(rounding="ROUND_CEILING") * unit),
                          old_two_significant_match=format(critical, ".2g") == format(float(value), ".2g"),
                          paper_b=paper_b, projected_b=paper_b_measured,
                          delta_b=paper_b_measured - paper_b))
    grids = [grid_diagnostic(str(unit), [Decimal(unit)] * len(A))
             for unit in ("0.01", "0.001", "0.0001")]
    return dict(paper="quant-ph/9712045v1", table_i=table,
                no_pair=[no_pair(n, fraction, decimal) for n, fraction, decimal in
                         [(3, "2/5", "0.4"), (4, "65/23", "0.35846"), (5, "125/377", "0.328912")]],
                grids=grids + [grid_diagnostic("printed_last_place", steps)],
                near_attractor_tolerance=TOL, finite_budget_max=STEPS, old_target=TARGET)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    output = parser.parse_args().output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(run(), indent=2, allow_nan=False) + "\n", encoding="utf-8")
