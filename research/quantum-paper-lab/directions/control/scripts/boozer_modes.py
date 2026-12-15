"""Boozer et al. Fig. 12c,d. Constant phase, both linear modes and 32 Cs states."""

import argparse
import csv
import json
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import LinearOperator, gmres, expm_multiply

from boozer_dark import _cg, _same_f_operators
from boozer_recycling import quantum

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "results/boozer-modes-20261216/reference.csv"
KAPPA = 4.2 / 2.6
G = 16 / 2.6
TOL = 0.02 * 0.005 * (6009.492188 - 4659.492188) / (5803.515625 - 4659.492188)
LEVELS = {
    "g3": slice(0, 7),
    "g4": slice(7, 16),
    "e3": slice(16, 23),
    "e4": slice(23, 32),
}
ATOMS = [(s, f, m) for s in "ge" for f in (3, 4) for m in range(-f, f + 1)]
NA, NB = np.indices((3, 3)).reshape(2, -1)
PHOTONS = np.tile(NA + NB, 32)
SECTOR = PHOTONS + np.repeat([f == 3 for s, f, m in ATOMS], 9)
GROUPS = [np.flatnonzero(SECTOR == i) for i in range(6)]


def dagger(a):
    return a.conj().T


def dipole(f, e, q):
    a = np.zeros((32, 32))
    a[LEVELS["g" + str(f)], LEVELS["e" + str(e)]] = [
        [_cg(f, m, 1, q, e, n) for n in range(-e, e + 1)] for m in range(-f, f + 1)
    ]
    return a


def operators(x, theta=np.pi / 2):
    """Use gamma as frequency unit and photon indices (a,b) with b fastest."""
    fields = np.zeros((32, 32), complex)
    for f, intensity in [(3, 9 * x * 13 / 7), (4, 13)]:
        spin = _same_f_operators(f)
        gx, gy, gz = [np.array(spin[a]) for a in ("Ax", "Ay", "Az")]
        drive = (gx + gz) * np.sin(theta) / np.sqrt(2) + 2 * gy * np.cos(theta)
        fields[LEVELS[f"g{f}"], LEVELS[f"e{f}"]] = np.sqrt(intensity) * drive
    fields += dagger(fields)
    for name, shift in zip(LEVELS, (-0.35, 0.35, 0, 0.37)):
        fields[LEVELS[name], LEVELS[name]] += (
            0.75 * shift / 2.6 * np.array(_same_f_operators(int(name[1]))["Fy"])
        )
    h = np.kron(fields, np.eye(9))
    lower = np.diag(np.sqrt([1.0, 2.0]), k=1)
    modes = (np.kron(lower, np.eye(3)), np.kron(np.eye(3), lower))
    dx = (dipole(4, 3, -1) - dipole(4, 3, 1)) / np.sqrt(2)
    for op, mode in zip((dx, dipole(4, 3, 0)), modes):
        exchange = G * np.kron(op, dagger(mode))
        h += exchange + dagger(exchange)
    jumps = [np.sqrt(2 * KAPPA) * np.kron(np.eye(32), m) for m in modes]
    for f, e, branch in ((3, 3, 3 / 4), (4, 3, 1 / 4), (4, 4, 7 / 12), (3, 4, 5 / 12)):
        for q in (-1, 0, 1):
            jumps.append(np.sqrt(2 * branch) * np.kron(dipole(f, e, q), np.eye(9)))
    assert np.allclose(h, dagger(h)) and np.all(h[SECTOR[:, None] != SECTOR] == 0)
    decay = KAPPA * PHOTONS + np.repeat([s == "e" for s, f, m in ATOMS], 9)
    np.testing.assert_allclose(
        sum((j * j).sum(0) for j in jumps), 2 * decay, rtol=1e-13
    )
    return -1j * h - np.diag(decay), jumps


class Model:
    """No-jump propagation preserves n_a+n_b+1_{F=3}. Jumps change it by 0 or ±1."""

    def __init__(self, x):
        drift, jumps = operators(x)
        self.blocks = []
        self.channels = [[] for g in GROUPS]
        self.spectra = []
        for g in GROUPS:
            a = drift[np.ix_(g, g)]
            self.blocks.append(a)
            eig, v = np.linalg.eig(a)
            if np.max(eig.real) >= 0:
                raise ValueError("requires decay in every sector")
            self.spectra.append((eig, v, np.linalg.inv(v)))
        for j, op in enumerate(jumps):
            r, c = op.nonzero()
            assert len(set(c)) == len(c)
            for k, g in enumerate(GROUPS):
                ix = SECTOR[c] == k
                if not ix.any():
                    continue
                targets = np.unique(SECTOR[r[ix]])
                assert len(targets) == 1
                dest = int(targets[0])
                src_col = np.searchsorted(g, c[ix])
                dst_row = np.searchsorted(GROUPS[dest], r[ix])
                scale = op[r[ix], c[ix]]
                self.channels[k].append((dest, j, src_col, dst_row, scale))
        self.cuts = np.cumsum([0] + [len(g) ** 2 for g in GROUPS])

    def split(self, v):
        return [
            v[i:j].reshape(len(g), len(g))
            for g, i, j in zip(GROUPS, self.cuts, self.cuts[1:])
        ]

    def feed(self, state):
        out = [np.zeros_like(b) for b in self.blocks]
        for block, channels in zip(state, self.channels):
            for dest, _, src, dst, scale in channels:
                out[dest][np.ix_(dst, dst)] += (
                    block[np.ix_(src, src)] * scale[:, None] * scale
                )
        return out

    def density(self):
        # Integrate each no-jump block analytically. R(X) solves A R + R A† = -X.
        transforms = []
        for eig, v, w in self.spectra:
            transforms.append(
                (v, w, dagger(v), dagger(w), -1 / (eig[:, None] + eig.conj()))
            )
        source = np.zeros(self.cuts[-1], complex)
        source[9 * 18 + 9] = (
            1  # e4 vacuum has nonzero jump rate under left null functional
        )

        def action(vec):
            rho = self.split(vec)
            gain = self.feed(rho)
            diff = []
            for b, (v, w, vh, wh, kernel), incoming in zip(rho, transforms, gain):
                diff.append((b - v @ ((w @ incoming @ wh) * kernel) @ vh).ravel())
            return np.concatenate(diff) + source * sum(np.trace(m) for m in rho)

        operator = LinearOperator((len(source),) * 2, matvec=action, dtype=complex)
        vector, info = gmres(
            operator, source, rtol=1e-12, atol=0, restart=40, maxiter=16
        )
        if info:
            raise ArithmeticError(f"steady solve failed: {info}")
        state = self.split(vector)
        norm = sum(np.trace(b) for b in state)
        residual = max(
            np.max(abs(a @ b + b @ dagger(a) + j))
            for a, b, j in zip(self.blocks, state, self.feed(state))
        )
        herm = max(np.max(abs(b - dagger(b))) for b in state)
        smallest = min(np.linalg.eigvalsh(b).min() for b in state)
        if max(abs(norm - 1), residual, herm) > 1e-8 or smallest < -1e-9:
            raise ArithmeticError((norm, residual, herm, smallest))
        return state, norm, residual, herm, smallest

    def steady(self):
        state, norm, residual, herm, smallest = self.density()
        diag = np.zeros(288)
        for block, g in zip(state, GROUPS):
            diag[g] = np.diag(block).real
        a, b = diag.reshape(32, 9).sum(0) @ np.stack([NA, NB], axis=1)
        return dict(
            prediction=(a + b) / 2,
            na=a,
            nb=b,
            trace_error=abs(norm - 1),
            residual=residual,
            hermiticity=herm,
            min_eig=smallest,
            ceiling=diag.reshape(32, 9)[:, np.maximum(NA, NB) == 2].sum(),
        )


def dark_residual(f):
    drift, _ = operators(0.17, 0.0)
    _, basis = np.linalg.eigh(_same_f_operators(f)["Fy"])
    state = np.zeros((32, 9), complex)
    state[LEVELS["g" + str(f)], 0] = basis[:, f]
    return float(np.linalg.norm(drift @ state.ravel()))


def jumping(path):
    """Both output modes leak at 2*kappa*n. Estimate their mean, not sum."""
    groups = {0.17: [], 0.83: []}
    with path.open() as f:
        for i, r in enumerate(csv.DictReader(f)):
            x = float(r["x"])
            if (int(r["burn"]), int(r["window"]), int(r["seed"]), x) != (
                1024,
                16384,
                2026121600 + i,
                (0.17 if i < 16 else 0.83),
            ):
                raise ValueError("unexpected trajectory")
            groups[x].append(
                (int(r["a"]) + int(r["b"])) / (4 * KAPPA * int(r["window"]))
            )
    checks = []
    for x, values in groups.items():
        if len(values) != 16:
            raise ValueError("incomplete jump archive")
        stationary = Model(x).steady()["prediction"]
        mean = np.mean(values)
        se = np.std(values, ddof=1) / np.sqrt(len(values))
        if not abs(mean - stationary) <= 5 * se:
            raise ArithmeticError("jump/steady discrepancy")
        checks.append(
            dict(
                x=x,
                stationary=stationary,
                jumps=mean,
                stderr=se,
                z=(mean - stationary) / se,
            )
        )
    return checks


def correlation(x, paper):
    """Unresolved two-mode HBT, Eq. 17. Condition on either cavity leak."""
    state, *_ = Model(x).density()
    drift, ops = operators(x)
    rho = np.zeros_like(drift)
    for b, g in zip(state, GROUPS, strict=True):
        rho[np.ix_(g, g)] = b
    n = np.diag(rho).real @ PHOTONS
    initial = sum(op @ rho @ dagger(op) for op in ops[:2]) / (2 * KAPPA * n)
    # Row-major vectorization, restricting to sector-diagonal matrix elements.
    eye = sparse.eye(288)

    def kron(a, b):
        return sparse.kron(sparse.csr_matrix(a), sparse.csr_matrix(b), format="csr")

    full = kron(drift, eye) + kron(eye, drift.conj())
    for j in ops:
        full += kron(j, j.conj())
    keep = np.flatnonzero(SECTOR[:, None] == SECTOR)
    generator = full[keep, :][:, keep]
    # Time in units of 1/gamma. The paper gives sigma in ns, gamma/(2*pi) in MHz.
    sigma = 0.005 * 2 * np.pi * 2.6
    t = np.linspace(0, 8, 129)
    paths = expm_multiply(
        generator, initial.ravel()[keep], start=0, stop=t[-1] * sigma, num=len(t)
    )
    diag = paths[:, np.searchsorted(keep, np.arange(288) * 289)]
    values = (diag @ PHOTONS).real / n
    moment = (np.diag(rho).real @ (PHOTONS * (PHOTONS - 1))) / n**2
    trace_err = np.max(abs(diag.sum(axis=1) - 1))
    if trace_err > 1e-9 or abs(moment - values[0]) > 1e-9:
        raise ArithmeticError("invalid conditional state")
    weights = np.exp(-t * t / 2)

    def avg(step):
        return np.trapz((weights * values)[::step], t[::step]) / np.trapz(
            weights[::step], t[::step]
        )

    smooth = avg(1)
    error = abs(smooth - avg(2))
    if error > 1e-7:
        raise ArithmeticError("increase quadrature resolution")
    return dict(
        x=x,
        paper=paper,
        tolerance=0.05,
        raw=values[0],
        factorial=moment,
        max_trace_error=trace_err,
        sigma_ns=5,
        smoothed=smooth,
        quadrature_change=error,
        delta=smooth - paper,
        passed=bool(abs(smooth - paper) <= 0.05),
    )


def main(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with REF.open() as f:
        data = list(csv.DictReader(f))
    rows = []
    for line in data:
        x, ref = float(line["x"]), float(line["paper"])
        if x:
            value = Model(x).steady()
        else:
            value = dict.fromkeys(
                (
                    "prediction",
                    "na",
                    "nb",
                    "trace_error",
                    "residual",
                    "hermiticity",
                    "min_eig",
                    "ceiling",
                ),
                0.0,
            )
        baseline = quantum(9 * x * 13 / 7)["n"] if x else 0.0
        diff = value["prediction"] - ref
        rows.append(
            dict(
                panel=line["panel"],
                x=x,
                paper=ref,
                **value,
                delta=diff,
                passed=bool(abs(diff) <= TOL),
                four_level=baseline,
            )
        )
    with path.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    result = dict(
        dimensions=list(map(len, GROUPS)),
        tolerance=TOL,
        panels={},
        g2_zero=[correlation(0.17, 0.3), correlation(0.83, 0.6)],
        jump_checks=jumping(REF.with_name("jumps.csv")),
        dark_residuals=[dark_residual(f) for f in (3, 4)],
        paper_reproduced=False,
    )
    if max(result["dark_residuals"]) > 1e-10:
        raise ArithmeticError("unexpected light at zero phase")
    for label, n in (("12c", 51), ("12d", 48)):
        group = [r for r in rows if r["panel"] == label]
        if len(group) != n:
            raise ValueError("missing reference points")
        result["panels"][label] = dict(
            count=n,
            passed=sum(r["passed"] for r in group),
            worst=max(group, key=lambda r: abs(r["delta"])),
            max_residual=max(r["residual"] for r in group),
            min_eigenvalue=min(r["min_eig"] for r in group),
            max_ceiling=max(r["ceiling"] for r in group),
        )
    path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    main(parser.parse_args().output)
