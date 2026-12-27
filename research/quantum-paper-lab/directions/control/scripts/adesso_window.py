"""Bound the three-mode counterexample window in quant-ph/0412125v4."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from adesso_teleportation import covariance, fidelity, noise, pt_min
from adesso_optimal_teleportation import eta_n, fidelity_opt


CONTRASTS = np.array([[2, -1, -1], [-1, 2, -1], [-1, -1, 2]]) / math.sqrt(6)
COLLECTIVE = np.ones(3) / math.sqrt(3)
VACUUM = np.eye(3)
MOMENT_T = 100.


def evaluate(r):
    x, p = covariance(3, r, 0., 1., 2.)
    gain = -p[2, :2].sum() / p[2, 2]
    vx, vp = noise(x, p, gain)
    d = .25 * math.log(vp / vx)
    f = fidelity(vx * math.exp(2*d), vp * math.exp(-2*d))
    conditional_p = p[:2, :2] - np.outer(p[:2, 2], p[2, :2]) / p[2, 2]
    eta = pt_min(x[:2, :2], conditional_p)

    scale = math.exp(-2*r)
    x, p = scale*x, p/scale
    vacuum_error = max(float(np.linalg.norm(q @ COLLECTIVE - COLLECTIVE)) for q in (x, p))
    variances = np.einsum("ij,jk,ik->i", CONTRASTS, x, CONTRASTS)
    pt = []
    for i in range(3):
        flip = VACUUM.copy()
        flip[i, i] = -1
        pt.append(math.sqrt(np.linalg.eigvals(x @ flip @ p @ flip).real.min()))

    # Divide by the biseparable lower bound before taking the logarithm.
    log_moment_ratio = float(np.logaddexp.reduce((variances - 1) * (MOMENT_T**2 / 2)))
    tail_ratio = sum(math.erfc(3 / math.sqrt(2*v)) for v in variances) / math.erfc(3/math.sqrt(2))
    displacement_min = min(float(np.linalg.eigvalsh(q - VACUUM)[0]) for q in (x, p))
    return dict(
        r=r, r1=r+d, r2=r-d, gain=gain, fidelity=f, fidelity_minus_classical=f-.5,
        fidelity_minus_eq11=f-fidelity_opt(3, r, 1., 2.),
        eta_local=eta, eta_minus_eq11=eta-eta_n(3, r, 1., 2.),
        collective_vacuum_error=vacuum_error,
        relative_x_variance=float(variances.mean()), coherent_displacement_min=displacement_min,
        cut_pt_min=pt, tail_ratio_L3=tail_ratio, log_cosh_moment_ratio=log_moment_ratio,
    )


def summarize():
    lower = brentq(lambda r: evaluate(r)["relative_x_variance"] - 1, 0., .5, xtol=1e-14)
    upper = brentq(lambda r: evaluate(r)["fidelity_minus_classical"], 0., .5, xtol=1e-14)
    eta_upper = brentq(lambda r: evaluate(r)["eta_local"] - 1, 0., .5, xtol=1e-14)
    analytic = [math.log(2)/4, math.log(2.75)/4]
    delta = 1e-4
    positions = dict(zero=0., lower_outside=lower-delta, lower=lower, lower_inside=lower+delta,
                     midpoint=(lower+upper)/2, previous=.25, upper_inside=upper-delta,
                     upper=upper, upper_outside=upper+delta)
    return dict(
        n1=1, n2=2, moment_t=MOMENT_T, boundary_offset=delta,
        interval_analytic_open_closed=analytic, interval_numeric_open_closed=[lower, upper],
        numeric_minus_analytic=[lower-analytic[0], upper-analytic[1]],
        eta_one_r=eta_upper, eta_one_minus_fidelity_root=eta_upper-upper,
        points={label: evaluate(r) for label, r in positions.items()},
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summarize(), indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
