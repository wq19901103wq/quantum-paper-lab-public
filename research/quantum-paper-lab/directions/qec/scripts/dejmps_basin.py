"""Deutsch et al. (10), conditional Bell populations on the full percentage grid."""
import argparse
from collections import Counter
from decimal import Decimal, localcontext
import json
from pathlib import Path

import numpy as np

import dejmps

TOL = 1e-12
MAXT = 100


def grid():
    for a in range(50, 101):
        for b in range(101-a):
            for c in range(101-a-b):
                yield a, b, c, 100-a-b-c


def step(a, b, c, d):
    n = (a+b)**2 + (c+d)**2
    return ((a*a+b*b)/n, 2*c*d/n, (c*c+d*d)/n, 2*a*b/n), n


def auxiliary(a, b, *_):
    return (2*a-1)*(1-2*b)


def analyze(weights):
    decrease = violation = False
    for t in range(MAXT+1):
        if weights[0] <= .5 or not np.isfinite(weights).all():
            return None, decrease, violation, True
        if 1-weights[0] <= TOL:
            return t, decrease, violation, False
        if t == MAXT:
            break
        nxt, _ = step(*weights)
        decrease |= nxt[0] < weights[0]-TOL
        violation |= auxiliary(*nxt) < auxiliary(*weights)-TOL
        weights = nxt
    return None, decrease, violation, False


def boundary(weights):
    # Direct evaluation and the exact identity for distance from the separatrix.
    naive = weights
    distance = 2*weights[0]-1
    drift = stable = normalization = 0.
    for _ in range(MAXT):
        naive, _ = step(*naive)
        drift = max(drift, abs(naive[0]-.5))
        (_, b, c, d), n = step(*weights)
        distance *= (1-2*weights[1])/n
        weights = ((1+distance)/2, b, c, d)
        stable = max(stable, abs(weights[0]-.5))
        normalization = max(normalization, abs(sum(weights)-1))
    return drift, stable, normalization


def decimal_hit(q):
    with localcontext() as ctx:
        ctx.prec = 80
        a, b, c, d = (Decimal(x)/100 for x in q)
        for t in range(MAXT+1):
            if b+c+d <= Decimal("1e-12"):
                return t
            n = 1-2*(a+b)*(c+d)
            b, c, d = 2*c*d/n, (c*c+d*d)/n, 2*a*b/n
            a = 1-b-c-d
    return None


def first_step_error(weights):
    rho = dejmps.rotate(np.diag(weights), dejmps.BELL.T)
    out, prob = dejmps.purify(rho, rho)
    expected, n = step(*weights)
    return float(abs(dejmps.populations(out)-expected).max()), float(abs(prob-n))


def run():
    hist = Counter()
    main = []
    edge = []
    pop_error = prob_error = 0.
    for q in grid():
        weights = tuple(x/100 for x in q)
        pop, prob = first_step_error(weights)
        pop_error, prob_error = max(pop, pop_error), max(prob, prob_error)
        if q[0] == 50:
            edge.append((*boundary(weights), q))
        else:
            hit, decreased, violated, escaped = analyze(weights)
            if hit is not None:
                hist[hit] += 1
            main.append((q, hit, decreased, violated, escaped))
    slowest = max(hist)
    slow = [row[0] for row in main if row[1] == slowest]
    worst = max(edge, key=lambda row: row[0])
    return dict(tolerance=TOL, max_rounds=MAXT, main_size=len(main),
                missing=len(main)-sum(hist.values()), first_hit=dict(sorted(hist.items())),
                escaped=sum(r[4] for r in main), decreased=sum(r[2] for r in main),
                auxiliary_decreased=sum(r[3] for r in main), slowest_round=slowest,
                slowest_inputs_percent=slow,
                decimal_mismatches=sum(decimal_hit(q) != slowest for q in slow),
                first_step=dict(count=len(main)+len(edge), population_max_error=pop_error,
                                acceptance_max_error=prob_error),
                boundary=dict(count=len(edge), naive_max_drift=worst[0], worst_input=worst[-1],
                              naive_outside=sum(r[0] > TOL for r in edge),
                              stable_max_drift=max(r[1] for r in edge),
                              normalization_error=max(r[2] for r in edge)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(run(), indent=2, allow_nan=False)+"\n")
