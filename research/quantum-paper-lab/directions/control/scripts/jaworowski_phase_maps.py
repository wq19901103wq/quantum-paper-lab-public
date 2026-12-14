"""Exact sector Hamiltonians for the full grids of Figs. 13/14 and spectrum 3a.

Run with PYTHONPATH pointing to the three shared modules in the author's archive.
The angular basis, dipolar couplings and Laughlin polynomials are the author's.
"""
import argparse
import json
from itertools import permutations
from math import comb
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import eigsh

import NonHermitianAngularMomentumED as ed
import sympy_wavefunctions as sw

K = 2 * np.pi


def positions(size, d):
    xs, ys = ed.GetLatticePointsSegment(size, [[d*3**.5/2, -d/2], [d*3**.5/2, d/2]],
                                        [[1/3, 1/3], [2/3, 2/3]], d)
    return np.concatenate([np.array(ed.RotateAll(xs, ys, l, 6)).T for l in range(6)])


def particle_matrix(pos, d, dissipative=False):
    fn = ed.AntiHermitianInteractionFiniteCircularFullTransform if dissipative else ed.RealDipolarInteractionFiniteCircularFullTransform
    terms = fn(pos, 12/(K*d)**3, 0, K, -1, 6, *([] if dissipative else [True]))
    h = np.zeros((2*len(pos), 2*len(pos)), complex)
    for kind, *args in terms:
        if kind == 'onsite':
            i, pol, val = args
            h[2*i+pol, 2*i+pol] += val
        else:
            i, j, a, b, val = args
            h[2*i+a, 2*j+b] += val
    return h


class Sector:
    """Construct P†HP using one representative per rotational orbit."""
    def __init__(self, basis, mom, l):
        self.l = l
        orbits, index, phase, norms = mom
        reps = np.array([orbit[0] for orbit in orbits[l]])
        self.reps = reps
        self.norms = norms[l, reps]
        sites = np.array(basis)
        rows, cols = np.nonzero(sites[reps])
        n = np.count_nonzero(sites[0])
        nsite = sites.shape[1]
        self.levels = (2*cols + sites[reps[rows], cols]-1).reshape(-1, n)
        rows, cols = np.nonzero(sites)
        self.all_levels = (2*cols + sites[rows, cols]-1).reshape(-1, n)
        self.site_index = index[l]
        self.site_coeff = np.exp(1j*K*phase[l]/6) / np.sqrt(np.maximum(norms[l], 1))
        self.site_coeff[index[l] < 0] = 0
        self.edges = []
        ranks = np.array([[comb(i, j+1) for i in range(nsite)] for j in range(n)])
        for j in range(n):
            for target in range(2*nsite):
                free = np.all(self.levels//2 != target//2, axis=1)
                src = np.flatnonzero(free)
                moved = self.levels[src].copy()
                moved[:, j] = target
                moved.sort(axis=1)
                rank = sum(ranks[k, moved[:, k]//2] for k in range(n))
                bits = sum((moved[:, k]%2) << (n-k-1) for k in range(n))
                config = rank*2**n+bits
                valid = index[l, config] >= 0
                src, config = src[valid], config[valid]
                factor = np.conj(self.site_coeff[config])*np.sqrt(self.norms[src])
                self.edges.append((src.astype('i'), index[l, config].astype('i'), target,
                                   self.levels[src, j].astype('i'), factor))

    def matrix(self, h):
        count = len(self.reps)
        diagonal = np.diag(h)[self.levels].sum(axis=1)
        rows, cols, vals = [np.arange(count)], [np.arange(count)], [diagonal]
        for src, dst, target, origin, factor in self.edges:
            rows.append(dst)
            cols.append(src)
            vals.append(factor*h[target, origin])
        return coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                          shape=(count, count)).tocsr()

    def unfold(self, vec):
        return vec[self.site_index] * self.site_coeff.reshape((-1,) + (1,)*(vec.ndim-1))


def get_basis(n, nsite):
    b = ed.GenerateBasis(n, nsite)
    return b, ed.FindAngularMomentumEigenstates(b, n, 6)


def orbitals(sectors, base, pot, v):
    modes, means = [], []
    for s, matrix, diag in zip(sectors, base, pot):
        h = matrix.copy()
        h.flat[::h.shape[0]+1] += v*diag
        eigenvalues, vec = np.linalg.eig(h)
        vec = vec[:, np.argsort(eigenvalues.real)[:2]]
        modes.append(s.unfold(vec))
        # radial coordinate is constant within a rotational orbit
        means.append(np.sqrt(diag) @ abs(vec)**2)
    return np.transpose(modes, (2, 0, 1)).reshape(12, -1), np.transpose(means).ravel()


def projected(orbitals, sector, occupation, q, prefactors, vec):
    # The model and ED states carry the same L. All rotations of a representative
    # give equal terms in their inner product, with net weight sqrt(orbit length).
    levels = sector.levels
    terms = []
    for occ, pref in zip(occupation, prefactors):
        proj = np.zeros(len(levels), complex)
        for perm in permutations(occ):
            prod = np.ones(len(levels), complex)
            for j, p in enumerate(perm):
                prod *= orbitals[p, levels[:, j]].conj()
            proj += prod
        terms.append(proj * pref * np.sqrt(sector.norms))
    amps = np.array(terms) @ vec
    return np.sum(abs(q.conj().T @ amps)**2, axis=0)


def save_map(out, name, grid, ds, vs):
    np.savetxt(out/name, grid, header=f"{ds[0]} {ds[-1]} {ds[1]-ds[0]} {vs[0]} {vs[-1]} {vs[1]-vs[0]}")


def check_zero_trap(out, size, spbasis, sp, sptrap, target, model, cutoff):
    occupation, q = model
    prefactors = sw.GetPrefactors(occupation, cutoff)
    results = []
    for d in np.linspace(.01, .5, 20)[9:11]:
        points = positions(size, d)
        h = particle_matrix(points, d) * (K*d)**3
        multi = target.matrix(h)
        rng = np.random.default_rng(141)
        seed = rng.normal(size=multi.shape[0]) + 1j*rng.normal(size=multi.shape[0])
        energies, vectors = eigsh(multi, 3, which="SA", tol=2e-13, ncv=50, v0=seed)
        order = np.argsort(energies)
        energies, vectors = energies[order], vectors[:, order]
        modes, _ = orbitals(sp, [s.matrix(h).toarray() for s in sp], sptrap, 0)
        terms = ed.RealDipolarInteractionFiniteCircularFullTransform(points, 12/d**3/K**3, 0, K, -1, 6, True)
        author_modes = []
        basis, momenta = spbasis
        for l in range(6):
            h1 = ed.GenerateCRSHamiltonianWithAngularMomentum(l, terms, basis, 6, momenta)
            e, v = np.linalg.eig(h1.todense())
            pair = np.asarray(v)[:, np.argsort(e.real)[:2]]
            author_modes.append(ed.ConvertEigenstates(pair, basis, momenta, l, 6))
        author_modes = np.transpose(author_modes, (2, 0, 1)).reshape(12, -1)
        residual = np.linalg.norm(multi @ vectors - vectors*energies, axis=0)/abs(energies)
        results.append(dict(
            d0=float(d), energies_scaled=energies.tolist(), relative_residual=residual.tolist(),
            overlap_rerun=projected(modes, target, occupation, q, prefactors, vectors).tolist(),
            overlap_author_orbitals=projected(author_modes, target, occupation, q, prefactors, vectors).tolist(),
            single_particle_inner_abs=abs((author_modes.conj()*modes).sum(axis=1)).tolist(),
        ))
    (out/"fig14-check.json").write_text(json.dumps(results, indent=2) + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("case", choices=["13", "14", "3"])
    p.add_argument("size", type=float)
    p.add_argument("particles", type=int)
    p.add_argument("out", type=Path)
    p.add_argument("--check-zero-trap", action="store_true",
                   help="Only diagnose the two zero-trap points in Fig. 14 (size 2.1, three particles)")
    a = p.parse_args()
    if a.check_zero_trap and (a.case, a.size, a.particles) != ("14", 2.1, 3):
        p.error("--check-zero-trap applies to Figure 14 at size 2.1 with three particles")
    size, n, out = a.size, a.particles, a.out
    out.mkdir(parents=True, exist_ok=True)
    pos = positions(size, 1)
    spbasis = get_basis(1, len(pos))
    sp = [Sector(*spbasis, l) for l in range(6)]
    radius2 = np.repeat(np.sum(pos**2, axis=1), 2)
    sptrap = [radius2[s.levels].sum(axis=1) for s in sp]
    l0 = n*(n-1)%6
    if a.case != "13":
        basis = get_basis(n, len(pos))
        target = Sector(*basis, l0)
        trap = radius2[target.levels].sum(axis=1)
        m = 9 if a.case == "3" and n == 3 else 7 if a.case == "3" else 2*(n-1)
        models = sw.GetFewLowestEdgeStatesMmax(n, 2, 6 if a.case == "3" else 0, m)
    if a.check_zero_trap:
        check_zero_trap(out, size, spbasis, sp, sptrap, target, models[0], m)
        return
    if a.case == "3":
        d, v = (.05, 3) if n == 3 else (.3, 10)
        points = positions(size, d)
        scale = (K*d)**3
        h = particle_matrix(points, d) * scale
        ah = particle_matrix(points, d, True)
        modes, _ = orbitals(sp, [s.matrix(h).toarray() for s in sp], sptrap, v)
        rows = []
        for l in range(6):
            s = target if l == l0 else Sector(*basis, l)
            multi = s.matrix(h)
            multi.setdiag(multi.diagonal()+v*radius2[s.levels].sum(axis=1))
            e, vec = eigsh(multi, 10, which="SA", tol=2e-13)
            order = np.argsort(e)
            e, vec = e[order]/scale, vec[:, order]
            occupation, q = models[(l-l0)%6]
            ovs = projected(modes, s, occupation, q, sw.GetPrefactors(occupation, m), vec)
            rates = -2*(vec.conj()*(s.matrix(ah) @ vec)).sum(axis=0).imag
            rows.extend(np.column_stack((np.full(len(e), l), e, ovs, rates)))
            print("sector", l, flush=True)
        name = f"spectrum_OBC_d0={d:.4f}_hermTrue_simpFalse_D0={size:.4f}_Npart={n}_B0=12.0000_Vquad0={v:.4f}_rtrunc=-1.0000_mmax{m}.txt"
        np.savetxt(out/name, rows, header="# L, re(E), overlap, antiherm rate, ")
        return
    length = 100 if a.case == "13" or (n == 2 and size == 1.6) else 50 if n == 2 else 20
    ds, vs = np.linspace(.01, .5, length), np.linspace(0, 10, length)
    grids = {key: np.full((length, length), np.nan) for key in ([4, 9] if a.case == "13" else [m])}
    if a.case == "14":
        occupation, q = models[0]
        prefactors = sw.GetPrefactors(occupation, m)
    for i, d in enumerate(ds):
        h = particle_matrix(positions(size, d), d)*(K*d)**3
        spm = [s.matrix(h).toarray() for s in sp]
        if a.case == "14":
            multi = target.matrix(h)
            diag = multi.diagonal().copy()
            warm = None
        for j, v in enumerate(vs):
            modes, means = orbitals(sp, spm, sptrap, v)
            for cutoff, grid in grids.items():
                valid = np.all(np.diff(means[:cutoff+1]) > 0)
                if a.case == "13":
                    grid[i,j] = valid
                elif valid:
                    multi.setdiag(diag + v*trap)
                    # A small deterministic component allows competing branches across crossings.
                    rng = np.random.default_rng(i*length+j)
                    fresh = rng.normal(size=len(diag)) + 1j*rng.normal(size=len(diag))
                    seed = fresh if warm is None else warm + 0.05*fresh/np.linalg.norm(fresh)
                    _, vectors = eigsh(multi, 1, which="SA", v0=seed, tol=4e-12)
                    warm = vectors[:, 0]
                    grid[i,j] = projected(modes, target, occupation, q, prefactors, warm)
        print("row", i+1, "/", length, flush=True)
    for key, grid in grids.items():
        prefix = f"phasediagram_landau_OBC_maxo={key}" if a.case == "13" else f"phasediagram_gsoverlap_OBC_Npart={n}"
        save_map(out, f"{prefix}_hermTrue_D0={size:.4f}_B0=12.0000_rtrunc=-1.0000.txt", grid, ds, vs)


if __name__ == "__main__":
    main()
