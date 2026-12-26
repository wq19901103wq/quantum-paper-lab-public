"""Wootters (1998), Eqs. (11)–(24): attain the two-qubit convex roof explicitly."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.linalg import hadamard, null_space
from scipy.optimize import brentq, minimize
from scipy.stats import unitary_group

from wootters_entanglement_of_formation import E_of_C, SPIN_FLIP, concurrence, random_two_qubit_state

SEED = 20261220
ROUND_OFF = 32 * np.finfo(float).eps


def spectrum(rho):
    """Subnormalized columns and Eq. (10) via singular values of sqrt(rho) Y sqrt(rho)*."""
    values, vectors = np.linalg.eigh(rho)
    keep = values > ROUND_OFF
    v = vectors[:, keep] * np.sqrt(values[keep])
    root = v @ vectors[:, keep].conj().T
    lam = np.linalg.svd(root @ SPIN_FLIP @ root.conj(), compute_uv=False)
    return v, float(max(0., lam[0] - sum(lam[1:])))


def tilde_basis(v):
    """Solve tau u* = lambda u as a real symmetric eigenproblem, including degeneracies."""
    tau = v.conj().T @ SPIN_FLIP @ v.conj()
    a, b = tau.real, tau.imag
    values, vectors = np.linalg.eigh(np.block([[a, b], [b, -a]]))
    pos = vectors[:, values > ROUND_OFF][:, ::-1]
    real, imag = np.split(pos, 2)
    u = real + 1j * imag
    if not u.shape[1]:
        u = np.eye(len(tau), dtype=complex)
    elif u.shape[1] < len(tau):
        u = np.column_stack((u, null_space(u.conj().T)))
    x = v @ u
    return x, np.real(np.diag(x.conj().T @ SPIN_FLIP @ x.conj()))


def zero_ensemble(x, lam):
    """Eqs. (23)–(24): close the first two sides against the aligned last two."""
    a, b = lam[:2]
    length = sum(lam[2:])
    angle = np.arccos(np.clip((length**2 - a*a - b*b) / (2*a*b), -1., 1.))
    opposite = np.angle(-(a + b * np.exp(1j * angle)))
    phases = np.exp(.5j * np.array([0., angle, opposite, opposite]))
    padded = np.pad(x, ((0, 0), (0, 4-len(lam))))
    return (padded * phases) @ hadamard(4) / 2


def pre(z):
    return np.vdot(z, SPIN_FLIP @ z.conj()).real / np.vdot(z, z).real


def optimal_decomposition(v):
    """Equalize signed preconcurrences, freezing one column after each rotation."""
    x, lam = tilde_basis(v)
    target = lam[0] - sum(lam[1:])
    if target < -ROUND_OFF:
        return zero_ensemble(x, lam)
    x[:, 1:] *= 1j  # Eq. (14), before applying real orthogonal transformations
    active = list(range(len(lam)))
    while len(active) > 1:
        order = sorted(active, key=lambda i: pre(x[:, i]))
        i, j = order[0], order[-1]
        a, b = x[:, i], x[:, j]
        if pre(a) >= target or pre(b) <= target:
            break  # equal up to roundoff; check all normalized columns below
        theta = brentq(lambda t: pre(np.cos(t)*a + np.sin(t)*b) - target,
                       0., np.pi/2, xtol=1e-15)
        c, s = np.cos(theta), np.sin(theta)
        x[:, i], x[:, j] = c*a + s*b, -s*a + c*b
        active.remove(i)
    return x


def measure(z):
    """Independent pure-state checks via the Schmidt spectrum and 2|det A|."""
    weights = np.sum(abs(z)**2, axis=0)
    states = z.T[weights > 0].reshape(-1, 2, 2)
    probs = weights[weights > 0]
    states = states / np.sqrt(probs[:, None, None])
    spec = np.linalg.eigvalsh(states @ states.conj().transpose(0, 2, 1))
    entropy = -(spec * np.log2(np.where(spec > 0, spec, 1.))).sum(axis=1)
    a, b, c, d = states.reshape(-1, 4).T
    cs = 2 * abs(a*d - b*c)
    return float(probs @ entropy), float(probs @ cs), cs


def bfgs(v, initial):
    """Replay the earlier QR search after removing only numerical null directions."""
    padded = np.pad(v, ((0, 0), (4-v.shape[1], 0)))

    def objective(params):
        q, _ = np.linalg.qr((params[:16] + 1j * params[16:]).reshape(4, 4))
        z = padded @ q.conj()
        total = 0.
        for col in z.T:
            weight = np.vdot(col, col).real
            if weight > 1e-14:
                total += weight * E_of_C(abs(np.vdot(col, SPIN_FLIP @ col.conj())) / weight)
        return total

    return minimize(objective, initial, method="BFGS", options={"gtol": 1e-7})


def controls():
    bell = np.array([[1,0,0,1], [1,0,0,-1], [0,1,1,0], [0,1,-1,0]]) / np.sqrt(2)
    yield "singlet", np.outer(bell[3], bell[3]), 1.
    prod = np.array([1, 2, 3, 6])
    yield "product", np.outer(prod, prod) / (prod @ prod), 0.
    for name, weights in (("mixed", [.25]*4), ("rank3", [1/3]*3+[0.]),
                          ("boundary", [.5,.2,.2,.1]), ("degenerate", [.7,.1,.1,.1])):
        yield name, bell.T @ np.diag(weights) @ bell, max(0., 2*max(weights)-1)


def evaluate(name, rho, expected=None):
    v, c = spectrum(rho)
    z = optimal_decomposition(v)
    ent, avg_c, cs = measure(z)
    target = E_of_C(c)
    old_c = concurrence(rho)
    row = dict(case=name, rank=v.shape[1], components=z.shape[1], C=c, E=target,
                entropy=ent, delta=ent-target, avg_C=avg_c,
                component_error=float(max(abs(cs-c))),
                reconstruction=float(np.linalg.norm(z @ z.conj().T-rho)),
                weight_error=float(abs(np.linalg.norm(z)**2-1)),
                control_error=None if expected is None else max(abs(c-expected), abs(ent-E_of_C(expected))),
                legacy_C=old_c, legacy_E_delta=E_of_C(old_c)-target)
    return row, z


def run(output):
    rng = np.random.default_rng(SEED)
    rows, random_rows, ensembles = [], [], {}

    def record(name, rho, expected=None):
        row, z = evaluate(name, rho, expected)
        rows.append(row)
        ensembles[str(name)] = {key: np.stack((m.real, m.imag), axis=-1).tolist()
                                for key, m in (("rho", rho), ("columns", z))}
        return row

    for i in range(1, 13):
        rho = random_two_qubit_state(rng)
        row = record(i, rho)
        v, c = spectrum(rho)
        for j in range(30):
            q = unitary_group.rvs(4, random_state=rng)
            z = v @ q[-v.shape[1]:].conj()
            e, mean_c, _ = measure(z)
            random_rows.append(dict(case=i, trial=j+1, C_gap=mean_c-c, E_gap=e-row["E"],
                                    reconstruction=float(np.linalg.norm(z @ z.conj().T-rho))))
        initial = rng.normal(size=32)
        vals, vecs = np.linalg.eigh(rho)
        old = bfgs(vecs * np.sqrt(np.maximum(vals, 0.)), initial)
        opt = bfgs(v, initial)
        row.update(old_status=int(old.status), old_gap=float(old.fun-E_of_C(row["legacy_C"])),
                   old_vs_stable=float(old.fun-row["E"]),
                   bfgs_status=int(opt.status), bfgs_delta=float(opt.fun-row["E"]))
    for case in controls():
        record(*case)
    metrics = dict(seed=SEED, states=len(rows), random_decompositions=len(random_rows),
                   max_old_gap=max(abs(r["old_gap"]) for r in rows[:12]),
                   max_old_vs_stable=max(abs(r["old_vs_stable"]) for r in rows[:12]),
                   max_bfgs_gap=max(abs(r["bfgs_delta"]) for r in rows[:12]),
                   bfgs_nonzero_status=[r["case"] for r in rows[:12] if r["bfgs_status"]],
                   max_legacy_E_shift=max(abs(r["legacy_E_delta"]) for r in rows[:12]),
                   max_entropy_gap=max(abs(r["delta"]) for r in rows),
                   max_component_gap=max(r["component_error"] for r in rows),
                   max_reconstruction=max(r["reconstruction"] for r in rows),
                   max_weight_error=max(r["weight_error"] for r in rows),
                   max_control_gap=max(r["control_error"] for r in rows[12:]),
                   max_random_reconstruction=max(r["reconstruction"] for r in random_rows),
                   min_random_C_gap=min(r["C_gap"] for r in random_rows),
                   min_random_E_gap=min(r["E_gap"] for r in random_rows))
    checks = dict(
        controls=metrics["max_control_gap"] < 1e-12,
        valid=all(r["components"] <= 4 and r["reconstruction"] < 1e-12
                  and r["weight_error"] < 1e-12 for r in rows),
        attained=all(abs(r["delta"]) < 1e-9 and r["component_error"] < 1e-9 for r in rows),
        bound=all(r["C_gap"] > -1e-9 and r["E_gap"] > -1e-9 and r["reconstruction"] < 1e-12
                  for r in random_rows))
    metrics.update(checks=checks, paper_reproduced=all(checks.values()))
    output.parent.mkdir(parents=True, exist_ok=True)
    for filename, data in (("comparison.csv", rows), ("random.csv", random_rows)):
        with output.with_name(filename).open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=data[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(data)
    output.with_name("ensembles.json").write_text(json.dumps(ensembles, allow_nan=False)+"\n")
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
