"""Birnbaum et al. (2005) — Cs F=4→5, two cavity modes and fixed-detuning g²."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
import qutip as qt
import scipy.sparse as sp
from scipy.sparse.linalg import LinearOperator, gmres, splu

from read_birnbaum_figures import PDF, SHA256, curves, interpolate


def dipoles():
    """Atomic basis g[-4:4], e[-5:5], with unit cycling matrix element (SI Eq. 1)."""
    for q in (-1, 0, 1):
        d = np.zeros((20, 20))
        for m in range(-4, 5):
            d[m+4, 9+m+q+5] = qt.clebsch(4, 1, 5, m, q, m+q)
        yield qt.Qobj(d).to("csr")


def operators(cutoff, caps=None):
    """Project onto n = n_z + n_y + excited <= cutoff, retaining both polarizations."""
    size = cutoff + 1
    atom, z, y = np.indices((20, size, size)).reshape(3, -1)
    m = np.where(atom < 9, atom-4, atom-14)
    e = (atom >= 9).astype(int)
    n = z + y + e
    mask = n <= cutoff
    if caps is not None:
        mask &= (z <= caps[0]) & (y <= caps[1])
    idx = np.flatnonzero(mask)

    def restrict(*ops):
        data = qt.tensor(*ops).to("csr").data.as_scipy()[idx][:, idx]
        return qt.Qobj(data)

    eye = qt.qeye(size)
    a = restrict(qt.qeye(20), qt.destroy(size), eye)
    b = restrict(qt.qeye(20), eye, qt.destroy(size))
    ds = [restrict(d, eye, eye) for d in dipoles()]
    dy = 1j * (ds[0] + ds[2]) / np.sqrt(2)
    v = a.dag() * ds[1] + b.dag() * dy
    return n[idx], m[idx], e[idx], z[idx], y[idx], v + v.dag(), a, b, ds


def levels(ops, excitation):
    n, _, _, _, _, v, *_ = ops
    idx = np.flatnonzero(n == excitation)
    values = np.linalg.eigvalsh(v.full()[np.ix_(idx, idx)])
    groups = np.split(values, 1 + np.flatnonzero(np.diff(values) > 1e-9))
    return [(float(g.mean()), len(g)) for g in groups]


def stationary(ops, x, g, kappa, gamma, split=0., trap=0., *, refine=False, drive_mode="y", full_space=False):
    """Solve the trace-constrained master equation in the probe frame (MHz)."""
    n, m, e, z, y, v, a, b, ds = ops
    beta = np.array([-.15, -.14, -.10, -.03, .06, .18])
    h = g*v + qt.qdiags(-x*g*n - split*y + trap*e*beta[abs(m)], 0)
    if drive_mode not in ("y", "z"):
        raise ValueError("Expected y or z drive")
    probe = b if drive_mode == "y" else a
    drive = 1j*kappa*np.sqrt(.05)*(probe.dag() - probe)
    jumps = [np.sqrt(2*kappa)*c for c in (a, b)] + [np.sqrt(2*gamma)*d for d in ds]
    base = qt.liouvillian(h, jumps).to("csr").data.as_scipy()
    pump = qt.liouvillian(drive).to("csr").data.as_scipy()

    # H preserves parity, and each individual jump either flips it or preserves it.
    parity = (m + z + e) % 2 if drive_mode == "y" else (m + y) % 2
    ii, jj = (np.indices((len(n), len(n))).reshape(2, -1) if full_space else np.where(parity[:, None] == parity))
    keep = ii*len(n) + jj  # column stacking
    rhs = np.zeros(len(keep), complex)
    rhs[0] = kappa
    tr = sp.csr_matrix(rhs[:, None]) @ sp.csr_matrix((ii == jj)[None, :])
    free = base[keep][:, keep] + tr
    driven = pump[keep][:, keep]
    matrix = free + driven
    if n.max() == 2:
        solution = splu(matrix.tocsc()).solve(rhs)
    else:
        # Keep the full drive in low manifolds only for the preconditioner.
        block = n[ii]*(n.max()+1) + n[jj]
        block[(n[ii] <= 2) & (n[jj] <= 2)] = 0
        approx = matrix.tocoo()
        approx.data[block[approx.row] != block[approx.col]] = 0
        approx.eliminate_zeros()
        lu = splu(approx.tocsc())
        pre = LinearOperator(matrix.shape, lu.solve, dtype=complex)
        solution, info = gmres(matrix, rhs, M=pre, rtol=2e-14, maxiter=10, restart=40)
        if info:
            raise ArithmeticError(f"GMRES did not converge: {info}")

        if refine:
            # Correct the original linear system, keeping its trace constraint.
            residual = rhs - matrix @ solution
            correction, info = gmres(matrix, residual, M=pre, rtol=1e-5,
                                     maxiter=10, restart=40)
            if info:
                raise ArithmeticError(f"GMRES correction failed: {info}")
            solution += correction

    vec = np.zeros(len(n)**2, complex)
    vec[keep] = solution
    rho = vec.reshape((len(n), len(n)), order="F")
    pop = rho.diagonal().real
    mean, pairs = float(z@pop), float((z*(z-1))@pop)
    return dict(cutoff=int(n.max()), dimension=len(n), n_z=mean, factorial2=pairs,
                g2=pairs/mean**2, transmission=mean/.05, edge=float(pop[n == n.max()].sum()),
                residual=float(abs((base+pump)@vec).max()), trace_error=float(abs(rho.trace()-1)),
                hermiticity=float(abs(rho-rho.conj().T).max()),
                min_eigenvalue=float(np.linalg.eigvalsh((rho+rho.conj().T)/2)[0]))


# SI Table I, k >= 0. Neither this table nor the plotted values enter the solver.
TABLE = {
    0: [(0, 9)],
    1: [(0, 7), (.667, 1), (.683, 2), (.730, 2), (.803, 2), (.894, 2), (1, 2)],
    2: [(0, 5), (.516, 1), (.556, 2), (.662, 2), (.805, 2), (.966, 3), (.978, 2),
        (1.014, 2), (1.073, 2), (1.155, 2), (1.265, 2), (1.414, 2)]
}
CORRECTED = (33.9, 4.1, 2.6, 4.4, -43.)
POINTS = [
    ("degenerate", -1, CORRECTED[:3], .03, .005, None),
    ("corrected", -1, CORRECTED, .02, .005, 3),
    ("strong_red", -1, (50., 1., 1.), .002, .0005, 2),
    ("strong_blue", 1, (50., 1., 1.), .002, .0005, 2),
]


def write_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def spectrum(dest):
    ops = operators(2)
    energies = [levels(ops, n) for n in range(3)]
    rows = []
    for n, branch in enumerate(energies):
        kmax = len(TABLE[n])-1
        if len(branch) != 2*kmax+1:
            raise ValueError(f"Unexpected number of energy groups for n={n}")
        for k, (value, multiplicity) in enumerate(branch, -kmax):
            target, eta = TABLE[n][abs(k)]
            target *= -1 if k < 0 else 1
            tol = 1.e-12 if abs(target) in (0, 1) else .0005
            rows.append(dict(n=n, k=k, source="p1" if n == 0 else "mirror" if k < 0 else "table",
                             epsilon_paper=target, epsilon=value, delta=value-target,
                             eta_paper=eta, eta=multiplicity, tolerance=tol,
                             passed=eta == multiplicity and abs(value-target) <= tol))
    write_csv(dest/"levels.csv", rows)
    gaps = [min(abs(2*energies[1][i][0]-v) for v, _ in energies[2]) for i in (0, -1)]
    exact = float(2-np.sqrt(2))
    return dict(groups=[len(b) for b in energies], states=[sum(d for _, d in b) for b in energies],
                printed_rows=sum(row["source"] == "table" for row in rows),
                max_abs_delta=max(abs(row["delta"]) for row in rows),
                gaps=gaps, gap_paper=exact, gap_deltas=[v-exact for v in gaps],
                first_nonzero_pair_resonance=min(abs(v)/2 for v, _ in energies[2] if abs(v)>1e-9),
                passed=all(row["passed"] for row in rows) and all(abs(v-exact)<=1e-12 for v in gaps))


def valid(row):
    return (max(row["trace_error"], row["residual"], row["hermiticity"]) < 1e-9
            and row["min_eigenvalue"] >= -1e-9 and min(row["n_z"], row["factorial2"]) > 0)


def fixed_points(dest, figures):
    models = [(f"N{n}", operators(n)) for n in (2, 3, 4)]
    models += [("z2_y1", operators(4, (2, 1))), ("z2_y2", operators(4, (2, 2)))]
    rows, points = [], []
    for name, x, params, target, tol, page in POINTS:
        trials = [dict(case=name, x=x, model=label, **stationary(ops, x, *params))
                  for label, ops in models]
        rows.extend(trials)
        prev, best = trials[1:3]  # predefined N=4, never selected by agreement
        changes = {key: abs(prev[key]/best[key]-1) for key in ("n_z", "factorial2", "g2")}
        delta = best["g2"] - target
        converged = all(map(valid, trials[:3])) and max(changes.values()) < .01
        point = dict(case=name, x=x, parameters=params, paper_g2=target, tolerance=tol,
                     g2=best["g2"], delta=delta, transmission=best["transmission"],
                     relative_change=changes, converged=converged, passed=converged and abs(delta)<=tol)
        if page:
            point.update(interpolate(figures[page], x))
        points.append(point)
    write_csv(dest/"steady.csv", rows)
    return dict(points=points, passed=sum(p["passed"] for p in points),
                max_residual=max(r["residual"] for r in rows), all_valid=all(map(valid, rows)))


def differences(rows, key, tol):
    values = [(abs(row[key]), row["x"]) for row in rows if row[key] is not None]
    largest, x = max(values)
    return dict(count=len(values), within=sum(v<=tol for v, _ in values), tolerance=tol,
                median=float(np.median([v for v, _ in values])), maximum=largest, x_at_max=x)


def scan(dest, figure):
    log_g, t = figure
    transmission = dict(t)
    if not transmission.keys() <= dict(log_g).keys():
        raise ValueError("Expected transmission vertices to be a subset of the g² vertices")
    rows, summary = [], {}
    for label, ops in [("N4", operators(4)), ("z2_y1", operators(4, (2, 1)))]:
        curve = []
        for x, value in log_g:
            result = stationary(ops, x, *CORRECTED)
            if not valid(result):
                raise ArithmeticError(f"Invalid density matrix at {label}, {x}: {result}")
            ref = transmission.get(x)
            curve.append(dict(model=label, x=x, figure_g2=10**value, figure_T=ref,
                              delta_log10_g2=float(np.log10(result["g2"])-value),
                              delta_T=None if ref is None else result["transmission"]-ref,
                              **result))
        rows.extend(curve)
        summary[label] = dict(log10_g2=differences(curve, "delta_log10_g2", .0355),
                              T=differences(curve, "delta_T", .00164),
                              max_residual=max(r["residual"] for r in curve))
    write_csv(dest/"figure2.csv", rows)
    return summary, rows


def plot(path, rows):
    import matplotlib.pyplot as plt

    full, capped = ([r for r in rows if r["model"] == key] for key in ("N4", "z2_y1"))
    x = [r["x"] for r in full]
    fig, axes = plt.subplots(2, 1, sharex=True, figsize=(9, 6))
    fig.subplots_adjust(top=.83, bottom=.12, hspace=.12, left=.12, right=.96)
    fig.suptitle("Photon blockade with birefringence and light shifts", y=.97, fontsize=15)
    for ax, key, ref, ylabel in zip(axes, ("g2", "transmission"), ("figure_g2", "figure_T"),
                                  (r"$g^{(2)}_{yz}(0)$", r"$T_{yz}$")):
        ax.plot(x, [r[ref] for r in full], "o", ms=4.6, mfc="none", mec="#172938",
                label="Supplement, Fig. 2 (red curve)", zorder=4)
        ax.plot(x, [r[key] for r in full], color="#067DA3", lw=2, label=r"Total $N\leq 4$")
        ax.plot(x, [r[key] for r in capped], color="#C65119", lw=1.7, ls="--",
                label=r"Also $n_z\leq 2$, $n_y\leq 1$ (hypothesis)")
        ax.set_ylabel(ylabel, fontsize=13)
        ax.grid(alpha=.2)
        ax.set_xlim(-1.5, 1.5)
        ax.axvline(-1, color="#627687", lw=1, ls=":")
    axes[0].set_yscale("log")
    axes[0].axhline(1, color="#627687", lw=.9, ls=":")
    axes[1].set_ylim(bottom=0)
    axes[1].set_xlabel(r"Probe detuning $(\omega_p-\omega_0)/g_0$", fontsize=12)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center",
               bbox_to_anchor=(.5, .925), ncol=3, frameon=False, fontsize=10)
    fig.savefig(path, dpi=165)
    plt.close(fig)


def run(pdf, output):
    dest = output.parent
    dest.mkdir(parents=True, exist_ok=True)
    figures = {page: curves(pdf, page) for page in (2, 3)}
    energies = spectrum(dest)
    fixed = fixed_points(dest, figures)
    diagnostic, rows = scan(dest, figures[3])
    plot(dest/"figure2.png", rows)
    report = dict(doi="10.1038/nature03804", supplement_sha256=SHA256, empty_cavity_n=.05,
                  spectrum=energies, steady_state=fixed, diagnostic_only=diagnostic,
                  paper_reproduced=False)
    output.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pdf", type=Path, default=PDF)
    args = parser.parse_args()
    run(args.pdf, args.output)
