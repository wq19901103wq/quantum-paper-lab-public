"""Near-field Bloch bands for section II.2 of arXiv:2504.17014v2.

Use the circular-polarization matrix elements and finite cell sums in Zenodo
17209638/other_lattices, in energy units Gamma0/(k d)**3. The hopping terms
are shared by every B0 and V0. Evaluate the whole momentum grid in one batch.
"""
import argparse
import csv
from pathlib import Path

import numpy as np


def bloch_hopping(lattice, atoms, extent):
    points = np.linspace(0, 1, 31)
    k = np.stack(np.meshgrid(points, points, indexing="ij"), axis=-1)
    n = 2 * len(atoms)
    half = np.zeros((*k.shape[:2], n, n), complex)
    for x in range(extent + 1):
        for y in range(-extent, extent + 1):
            for i, a in enumerate(atoms):
                for j, b in enumerate(atoms):
                    if x == 0 and (y < 0 or (y == 0 and j <= i)):
                        continue
                    cell = np.array([x, y]) + b - a
                    r = cell @ lattice
                    angle = np.arctan2(r[1], r[0])
                    flip = 3 * np.exp(2j * angle)
                    polarization = np.array([[1, flip], [flip.conjugate(), 1]])
                    wave = np.exp(2j * np.pi * (k @ cell))
                    block = -3 / (8 * np.linalg.norm(r)**3) * polarization
                    half[:, :, 2*i:2*i+2, 2*j:2*j+2] += wave[:, :, None, None] * block
    return half + half.swapaxes(-1, -2).conj()


def bands(hamiltonian):
    e, v = np.linalg.eigh(hamiltonian)
    ux = (v[:-1].conj() * v[1:]).sum(axis=-2)
    uy = (v[:, :-1].conj() * v[:, 1:]).sum(axis=-2)
    loops = ux[:, :-1] * uy[1:] * ux[:, 1:].conj() * uy[:-1].conj()
    chern = -np.angle(loops).sum(axis=(0, 1)) / (2*np.pi)
    low, high = e.min(axis=(0, 1)), e.max(axis=(0, 1))
    gaps = low[1:] - high[:-1]
    direct = np.diff(e, axis=-1).min(axis=(0, 1))
    def adjacent(gap):
        return np.minimum(np.r_[gap, np.inf], np.r_[np.inf, gap])
    return zip(chern, adjacent(gaps)/(high-low), adjacent(direct))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    triangular = np.array([[1, 0], [.5, np.sqrt(3)/2]])
    settings = [
        ("honeycomb", triangular, [[0, 0], [1/3, 1/3]], 10, [12], [0]),
        ("square", np.eye(2), [[0, 0], [.5, .5]], 5, range(11), range(21)),
        ("triangular", triangular, [[0, 0]], 5, np.arange(0, 1, .1), [0]),
        ("triangular_V", triangular, [[0, 0], [1/3, 1/3], [2/3, 2/3]], 5,
         range(0, 21, 2), range(0, 41, 2)),
    ]
    with args.out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["lattice", "B0", "V0", "band", "chern_if_isolated", "flatness", "direct_gap"])
        for name, lattice, atoms, extent, fields, potentials in settings:
            base = bloch_hopping(lattice, np.array(atoms), extent)
            for b in fields:
                for v in potentials:
                    onsite = np.tile([-b, b], len(atoms))
                    onsite[-2:] += v
                    for i, (chern, flatness, gap) in enumerate(bands(base + np.diag(onsite))):
                        writer.writerow([name, b, v, i, chern if gap > 1e-8 else "", flatness, gap])


if __name__ == "__main__":
    main()
