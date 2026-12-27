"""Stratified X/Z BP baseline for Liu–Poulin Fig. 2."""
import argparse
from itertools import combinations, islice
import json
import math
from pathlib import Path
import platform

import numpy as np

from nbp_toric import CYCLES, EPSILON, TEST_P, _gf2_rref, bp_decode, toric_graphs

CLASSES = ("exact", "degenerate", "unflagged", "flagged")
JOINT_CLASS = np.maximum.outer(np.arange(4), np.arange(4))
SEED = 181107836
EXACT = 3


def logical_checks(graph):
    """Select both quotient generators using binary rank."""
    l = graph["l"]
    candidates = np.zeros((4, 2 * l**2), dtype=int)
    candidates[0, :l] = candidates[1, :l**2:l] = 1
    candidates[2, l**2:l**2+l] = candidates[3, l**2::l] = 1
    checks = candidates[~((candidates @ graph["h_stab"].T) % 2).any(axis=1)]
    if len(checks) != 2 or len(_gf2_rref(np.vstack([graph["h_check"], checks]))[1]) != l**2 + 1:
        raise ValueError("Expected two independent logical checks")
    return checks


def classify(residual, graph, checks):
    flagged = ((residual @ graph["h_check"].T) % 2).any(axis=1)
    unflagged = ((residual @ checks.T) % 2).any(axis=1)
    return np.where(flagged, 3, np.where(unflagged, 2, residual.any(axis=1)))


def legacy_checks(graph):
    """Parallel loops used by the archived L=8 readout, before binary rank selection."""
    first = graph["logicals"][0]
    stride = graph["l"] if first[1] else 1
    return np.stack([first, np.roll(first, stride)])


def sector(graph, draws, seed, epsilon):
    rng = np.random.default_rng(seed)
    n = graph["n_vars"]
    counts = []
    legacy = []
    checks = logical_checks(graph)
    old_checks = legacy_checks(graph)
    for weight in range(11):
        if weight == EXACT:
            # Translate anchored patterns across n/2 edges of each orientation.
            # Each unanchored pattern is then counted once per nonzero bit.
            patterns = ((anchor, *rest) for anchor in (0, n//2)
                        for rest in combinations([i for i in range(n) if i != anchor], weight-1))
        elif weight < EXACT:
            patterns = combinations(range(n), weight)
        else:
            patterns = (rng.choice(n, weight, replace=False) for _ in range(draws))
        counts_at_weight = np.zeros((2, 4), dtype=np.int64)
        while indices := list(islice(patterns, 512)):
            errors = np.zeros((len(indices), n), dtype=np.uint8)
            errors[np.arange(len(indices))[:, None], np.asarray(indices, dtype=int)] = 1
            syndrome = (errors @ graph["h_check"].T) % 2
            prior = np.full(errors.shape, np.log(1 / TEST_P - 1))
            residual = errors ^ (bp_decode(graph, prior, syndrome, epsilon=epsilon) > 0.5)
            for row, readout in zip(counts_at_weight, (checks, old_checks)):
                row += np.bincount(classify(residual, graph, readout), minlength=4)
        if weight == EXACT:
            numerators = counts_at_weight * (n//2)
            if (numerators % weight).any():
                raise ValueError("Anchored counts are not translation invariant")
            counts_at_weight = numerators // weight
        counts.append(counts_at_weight[0])
        legacy.append(counts_at_weight[1])
    return np.array(counts), np.array(legacy)


def sector_estimate(counts, mass):
    """Estimate class probabilities and their multinomial covariance."""
    sizes = counts.sum(axis=1)
    fractions = counts / sizes[:, None]
    covariance = np.zeros((4, 4))
    for q, n, m in zip(fractions[EXACT+1:], sizes[EXACT+1:], mass[EXACT+1:]):
        covariance += m**2 / (n - 1) * (np.diag(q) - np.outer(q, q))
    return mass @ fractions, covariance


def joint_estimate(x, z, cx, cz):
    """Use class priority over independent sectors, propagating sampling error."""
    rates = np.bincount(JOINT_CLASS.ravel(), np.outer(x, z).ravel(), minlength=4)
    dx = np.array([(JOINT_CLASS == i) @ z for i in range(4)])
    dz = np.array([(JOINT_CLASS == i).T @ x for i in range(4)])
    # The product of independent estimated marginals has a second-order term.
    cross = np.array([[np.trace((JOINT_CLASS == i).T @ cx @ (JOINT_CLASS == j) @ cz)
                       for j in range(4)] for i in range(4)])
    return rates, dx @ cx @ dx.T + dz @ cz @ dz.T + cross


def summary(rates, covariance):
    failure = np.array([0, 0, 1, 1])
    rates = [*rates, failure @ rates]
    errors = [*np.diag(covariance), failure @ covariance @ failure]
    return {label: {"rate": float(rate), "se": math.sqrt(max(0, var))}
            for label, rate, var in zip((*CLASSES, "total_failure"), rates, errors)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--draws", type=int, default=50_000, help="samples per side and sampled weight")
    parser.add_argument("--epsilon", type=float, choices=(EPSILON, 1e-9), default=EPSILON)
    args = parser.parse_args()
    if args.draws < 2:
        parser.error("--draws must be at least 2")
    graph_x, graph_z = toric_graphs(8)
    x, old_x = sector(graph_x, args.draws, SEED, args.epsilon)
    z, old_z = sector(graph_z, args.draws, SEED + 1, args.epsilon)
    n = graph_x["n_vars"]
    mass = np.array([math.comb(n, w) * TEST_P**w * (1 - TEST_P)**(n - w)
                     for w in range(11)])
    px, cx = sector_estimate(x, mass)
    pz, cz = sector_estimate(z, mass)
    joint = np.outer(x.sum(axis=0), z.sum(axis=0))
    joint_counts = [int(joint[JOINT_CLASS == i].sum()) for i in range(4)]
    # Bonferroni one-sided Clopper–Pearson bounds on the zero-hit strata
    # of the rare class, across both sides. These are not total CIs.
    sampled = slice(EXACT+1, None)
    zero_upper = -math.expm1(math.log(0.05 / (2 * len(mass[sampled]))) / args.draws)
    metrics = {
        "l": 8, "p": TEST_P, "cycles": CYCLES, "epsilon": args.epsilon, "seeds": [SEED, SEED + 1],
        "python": platform.python_version(), "numpy": np.__version__,
        "classes": CLASSES, "max_exact_weight": EXACT, "weight_mass_0_to_10": mass.tolist(),
        "draws_per_sampled_weight": args.draws,
        "x_counts_by_weight": x.tolist(), "z_counts_by_weight": z.tolist(),
        "legacy_missed_logicals_by_weight_x": (x[:, 2] - old_x[:, 2]).tolist(),
        "legacy_missed_logicals_by_weight_z": (z[:, 2] - old_z[:, 2]).tolist(),
        "cartesian_pair_counts_unweighted": joint_counts,
        "x": summary(px, cx), "z": summary(pz, cz),
        "joint": summary(*joint_estimate(px, pz, cx, cz)),
        "omitted_mass_single": float(1 - mass.sum()),
        "omitted_mass_joint": float(1 - mass.sum()**2),
        "unflagged_zero_strata_upper_x": float(mass[sampled][x[sampled, 2] == 0].sum() * zero_upper),
        "unflagged_zero_strata_upper_z": float(mass[sampled][z[sampled, 2] == 0].sum() * zero_upper),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, indent=2) + "\n")


if __name__ == "__main__":
    main()
