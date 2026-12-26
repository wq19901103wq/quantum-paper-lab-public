"""Four-qubit SLOCC examples from Verstraete et al., quant-ph/0109033v2."""

import argparse
import csv
import json
from itertools import combinations
from pathlib import Path
import numpy as np
import sympy as sp
import mpmath as mp
from verstraete_four_qubit_slocc import (
    basis_vec,
    canonical_families,
    slocc_spectrum,
    m_alpha,
    three_tangle_pure,
    SY,
)

BASE = Path(__file__).resolve().parents[1] / "results/verstraete-jordan-20261226"
PARAMS = (0.8, 0.6, 0.4, 0.3)
G_INPUTS = [PARAMS, (0.8, 0.6j, 0.4 + 0.2j, 0.3), tuple(2 * x for x in PARAMS)]
T = sp.Matrix([[1, 0, 0, 1], [0, sp.I, sp.I, 0], [0, -1, 1, 0], [sp.I, 0, 0, -sp.I]]) / sp.sqrt(2)
A, B, C, D = map(sp.Rational, ("0.8", "0.6", "0.4", "0.3"))


def signed(*pairs):
    return {sign * x: blocks for x, blocks in pairs for sign in (1, -1)}


def jordan():
    families = canonical_families(*PARAMS)
    fix = families["L_ab3"].copy()
    fix[[7, 11]] *= -1
    families["L_ab3_minus"] = fix
    targets = {
        "G_abcd": signed(*[(v, [1]) for v in (A, B, C, D)]),
        "L_abc2": signed((A, [1]), (B, [1]), (C, [2])),
        "L_a2b2": signed((A, [2]), (B, [2])),
        "L_ab3": signed((A, [1]), (B, [3])),
        "L_a4": signed((A, [4])),
        "L_a2_03+1": signed((A, [2]), (0, [3, 1])),
        "L_05+3": {0: [5, 3]},
        "L_07+1": {0: [7, 1]},
        "L_03+1_03+1": {0: [3, 3, 1, 1]},
        "L_ab3_minus": signed((A, [3]), (B, [1])),
    }

    def exact(z):
        return sp.nsimplify(z.real, rational=True) + sp.I * sp.nsimplify(z.imag, [sp.sqrt(2)])

    def display(spec):
        return " | ".join(f"{x}: {','.join(map(str, spec[x]))}" for x in sorted(spec))

    rows = []
    for name, v in families.items():
        raw = sp.Matrix(4, 4, [exact(z) for z in v])
        if np.max(abs(np.array(raw, complex).ravel() - v)) > 1e-14:
            raise ArithmeticError(name)
        r = sp.simplify(T * raw * T.H)
        p = sp.BlockMatrix([[sp.zeros(4), r], [r.T, sp.zeros(4)]]).as_explicit()
        actual = {}
        for val in targets[name]:
            shift = p - sp.eye(8) * val
            mat = sp.eye(8)
            gaps = [0]
            for _ in range(8):
                mat = sp.simplify(mat * shift)
                gaps.append(8 - mat.rank())
                if gaps[-1] == gaps[-2]:
                    break
            counts = np.diff(gaps)
            actual[val] = [int(np.sum(counts > j)) for j in range(int(counts[0]))]
        if sum(map(sum, actual.values())) != 8:
            raise ArithmeticError(name)
        rows.append(
            dict(
                family=name,
                target=display(targets[name]),
                observed=display(actual),
                match=targets[name] == actual,
            )
        )
    return rows


def ket(*terms):
    return sum(map(basis_vec, terms))


def representatives():
    f = canonical_families(0, 0, 0, 0)
    return {
        "W4": ket("1000", "0100", "0010", "0001"),
        "L_07+1": f["L_07+1"],
        "L_05+3": f["L_05+3"],
        "three_terms": ket("0001", "0110", "1000"),
    }


def discriminant(v):
    """Cayley hyperdeterminant as the discriminant of det(M0+z M1)."""
    a, b, c, d, e, f, g, h = v
    return (a * h + d * e - b * g - c * f) ** 2 - 4 * (a * d - b * c) * (e * h - f * g)


def slices(v, traced):
    return np.moveaxis(v.reshape((2,) * 4), traced, 0).reshape(2, 8).T


def reduced_examples():
    rows = []
    x, y = sp.symbols("x y")
    for name, v in representatives().items():
        targets = {
            "W4": [0.0] * 4,
            "L_07+1": [0.0, 0.5, 0.5, 0.5],
            "L_05+3": [0.0, 0.5, 0.5, 0.5],
            "three_terms": [2 / 3, 0.0, 0.0, 2 / 3],
        }[name]
        for q in range(4):
            cols = slices(v.real.astype(int), q)
            form = sp.expand(discriminant(x * cols[:, 0] + y * cols[:, 1]))
            # If both columns already have zero tangle, zero is attained.
            # Pure fourth powers give the same average in every isometric decomposition.
            if form.subs({x: 0, y: 1}) == form.subs({x: 1, y: 0}) == 0:
                roof = 0.0
            elif form in (x**4, y**4):
                roof = 2 / np.vdot(v, v).real
            else:
                raise ArithmeticError(form)
            rows.append(
                dict(
                    state=name,
                    metric="roof",
                    traced=str(q + 1),
                    polynomial=str(form),
                    paper=targets[q],
                    computed=roof,
                    error=roof - targets[q],
                )
            )
        for traced in combinations(range(4), 2):
            keep = tuple(q for q in range(4) if q not in traced)
            m = v.reshape((2,) * 4).transpose(keep + traced).reshape(4, 4) / np.linalg.norm(v)
            singular = np.linalg.svd(m.T @ np.kron(SY, SY) @ m, compute_uv=False)
            concurrence = max(0.0, 2 * singular[0] - singular.sum())
            label = "".join(str(q + 1) for q in traced)
            ref = 0.5 if name == "W4" or (name == "L_05+3" and label in ("13", "14")) else 0.0
            if name == "three_terms" and label == "23":
                ref = 2 / 3
            rows.append(
                dict(
                    state=name,
                    metric="concurrence",
                    traced=label,
                    polynomial="",
                    paper=ref,
                    computed=concurrence,
                    error=concurrence - ref,
                )
            )
    return rows


def maps():
    f = canonical_families(0, 0, 0, 0)

    def g(*args):
        return canonical_families(*args)["G_abcd"]

    cluster = ket("0000", "0011", "1100") - ket("1111")
    # Each row applies the permutation, X mask, then S^p on each qubit.
    cases = [
        ("product", f["L_abc2"], 6, "0000", ket("0000")),
        ("EPR24", f["L_a2b2"], 3, "0000", ket("0000", "0101")),
        ("EPR12+34", g(1, 0, 0, 0), 0, "0000", ket("0000", "0011", "1100", "1111")),
        ("EPR13+24", g(1, 1, 1, 1), 0, "0000", ket("0000", "0101", "1010", "1111")),
        ("GHZ234", f["L_03+1_03+1"], 0, "0000", ket("0000", "0111")),
        ("W234", f["L_a2_03+1"], 7, "0000", ket("0001", "0010", "0100")),
        ("W4", f["L_ab3"], 3, "0000", representatives()["W4"]),
        ("three_terms", f["L_a4"], 3, "0032", representatives()["three_terms"]),
        ("cluster", cluster, 0, "1010", g(1 + 1j, 0, 0, 1 - 1j)),
    ]
    rows = []
    for name, v, mask, powers, target in cases:
        perm = (0, 1, 3, 2) if name == "three_terms" else (0, 1, 2, 3)
        source = v.reshape((2,) * 4).transpose(perm).ravel()
        out = source[np.arange(16) ^ mask]
        for q, p in enumerate(powers):
            out[np.arange(16) & (8 >> q) != 0] *= 1j ** int(p)
        out /= np.linalg.norm(out)
        target = target / np.linalg.norm(target)
        phase = np.vdot(target, out)
        error = np.max(abs(out - target * phase / abs(phase)))
        rows.append(
            dict(
                state=name,
                order="".join(str(i + 1) for i in perm),
                flips=f"{mask:04b}",
                powers=powers,
                error=error,
            )
        )
    return rows


def precise_average(params, method):
    """Evaluate the four subnormalised columns on the supplied G inputs at 60 digits."""
    with mp.workdps(60):
        a, b, c, d = [mp.mpc(str(complex(t).real), str(complex(t).imag)) for t in params]
        q = 8 * a * a * d * d + 8 * b * b * c * c - 4 * (a * a + d * d) * (b * b + c * c)
        r = (a * a - d * d) * (b * b - c * c)
        Q, R = (q, r) if method == "printed" else (q / (4 * r), 1)
        beta = mp.sqrt(-Q + mp.sqrt(Q**2 - R))
        scale = 2 * (1 + abs(beta) ** 2) * sum(abs(t) ** 2 for t in (a, b, c, d))

        def term(x, y):
            return 2 * mp.sqrt(abs(r * (x**4 + y**4) / 4 + q * x * x * y * y / 8)) / scale

        return float(sum(term(*pair) for pair in ((1, beta), (beta, 1), (1, -beta), (-beta, 1))))


def generic():
    rows = []
    for label, (a, b, c, d) in zip(("real", "complex", "scaled"), G_INPUTS):
        v = canonical_families(a, b, c, d)["G_abcd"]
        q = 8 * a * a * d * d + 8 * b * b * c * c - 4 * (a * a + d * d) * (b * b + c * c)
        r = (a * a - d * d) * (b * b - c * c)
        # Coefficients of the quartic of an unnormalised slice.
        for k in range(4):
            m = slices(v, k)
            for t in (0, 1, -1, 1j, 2):
                expected = r * (1 + t**4) / 4 + q * t * t / 8
                if abs(discriminant(m[:, 0] + t * m[:, 1]) - expected) > 1e-12:
                    raise ArithmeticError(label)
            m = m / np.linalg.norm(v)
            for method, Q, R in (("printed", q, r), ("quartic", q / (4 * r), 1)):
                z = np.sqrt(-Q + np.sqrt(Q**2 - R + 0j))
                u = np.array([[1, z, 1, -z], [z, 1, -z, 1]]) / np.sqrt(2 * (1 + abs(z) ** 2))
                out = m @ u
                vals = [three_tangle_pure(col) for col in out.T]
                rows.append(
                    dict(
                        case=label,
                        traced=k + 1,
                        method=method,
                        beta_real=z.real,
                        beta_imag=z.imag,
                        isometry=np.max(abs(u @ u.conj().T - np.eye(2))),
                        reconstruction=np.max(abs(out @ out.conj().T - m @ m.conj().T)),
                        max_tangle=max(vals),
                        average_60d=precise_average((a, b, c, d), method),
                        average_sqrt=np.dot(np.sum(abs(out) ** 2, axis=0), np.sqrt(vals)),
                    )
                )
    return rows


def filters():
    rng = np.random.default_rng(123)
    psi = rng.normal(size=16) + 1j * rng.normal(size=16)
    psi /= np.linalg.norm(psi)
    v = psi.copy()
    mats = [np.eye(2) for _ in range(4)]
    smallest = np.inf
    step_error = 0.0
    for _ in range(200):
        for q in range(4):
            m = slices(v, q).T
            val, z = np.linalg.eigh(m @ m.conj().T)
            if val[0] <= 0:
                raise ArithmeticError("whitening requires full local rank")
            smallest = min(smallest, val[0])
            f = (z * (np.prod(val) ** 0.25 / np.sqrt(val))) @ z.conj().T
            step_error = max(step_error, abs(f[0, 0] * f[1, 1] - f[0, 1] * f[1, 0] - 1))
            mats[q] = f @ mats[q]
            v = np.moveaxis((f @ m).reshape((2,) * 4), 0, q).ravel()
            v /= np.linalg.norm(v)
    joint = np.kron(np.kron(*mats[:2]), np.kron(*mats[2:]))
    out = joint @ psi
    norm2 = np.vdot(out, out).real
    err = max(np.max(abs(slices(v, k).T @ slices(v, k).conj() - np.eye(2) / 2)) for k in range(4))

    def moments(vec):
        r = slocc_spectrum(vec)[2]
        return np.array([np.trace(np.linalg.matrix_power(r @ r.T, i)) for i in range(1, 5)])

    before = moments(psi)
    after = moments(v)
    phases = []
    for step in range(32):
        phase = np.exp(2j * np.pi * step / 32)
        data = dict(phase_step=step)
        for state, vec in (("before", psi), ("after", v)):
            eigs = slocc_spectrum(vec * phase)[0]
            if len(eigs) != 4:
                raise ArithmeticError(eigs)
            for alpha in (1, 2, 4):
                data[f"M{alpha}_{state}"] = m_alpha(eigs, alpha)
        phases.append(data)
    ratios = [abs(r[f"M{a}_after"] * norm2 - r[f"M{a}_before"]) for a in (1, 2, 4) for r in phases]
    checks = dict(
        marginal=err,
        smallest_input_eigenvalue=smallest,
        step_det_error=step_error,
        norm_squared=norm2,
        determinant_error=max(abs(m[0, 0] * m[1, 1] - m[0, 1] * m[1, 0] - 1) for m in mats),
        applied_error=np.max(abs(out / np.sqrt(norm2) - v)),
        power_sum_error=np.max(abs(after * norm2 ** np.arange(1, 5) - before)),
        scaled_error=max(ratios),
        ranges={
            k: [min(r[k] for r in phases), max(r[k] for r in phases)]
            for k in phases[0]
            if k.startswith("M")
        },
    )
    return phases, checks


def write(path, rows):
    with path.open("w", newline="") as stream:
        wr = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)


def run(output):
    output.parent.mkdir(parents=True, exist_ok=True)
    blocks = jordan()
    states = maps()
    reductions = reduced_examples()
    g = generic()
    phases, local = filters()
    for filename, rows in [
        ("blocks", blocks),
        ("maps", states),
        ("reductions", reductions),
        ("ensembles", g),
        ("filters", phases),
    ]:
        write(output.with_name(filename + ".csv"), rows)
    results = dict(
        paper_reproduced=False,
        jordan_matches=sum(r["match"] for r in blocks[:-1]),
        alternative_signs=blocks[-1]["match"],
        map_error=max(r["error"] for r in states),
        reduction_error=max(abs(r["error"]) for r in reductions),
        decomposition_error=max(max(r["reconstruction"], r["isometry"]) for r in g),
        generic={
            method: dict(
                within_tolerance=sum(
                    int(r["max_tangle"] <= 1e-10 and r["average_60d"] <= 1e-10)
                    for r in g
                    if r["method"] == method
                ),
                max_tangle=max(r["max_tangle"] for r in g if r["method"] == method),
                max_average_sqrt_60d=max(r["average_60d"] for r in g if r["method"] == method),
            )
            for method in ("printed", "quartic")
        },
        filter_checks=local,
    )
    output.write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
    print(output.read_text())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
