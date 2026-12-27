"""Parker v1: zero-gain contours and the density of the Gaussian readout."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from numpy.polynomial.chebyshev import chebroots

from parker_surfaces import BASE, SIGN, WEIGHTS, initial

OVERLAP = np.exp(-2)
GRAM = np.kron([[1, OVERLAP], [OVERLAP, 1]], [[1, OVERLAP], [OVERLAP, 1]])
Z = 1 + 2 * np.prod(WEIGHTS) * OVERLAP**2
INPUT_CONCURRENCE = 2 * np.prod(WEIGHTS) * (1 - OVERLAP**2) / Z


class Readout:
    def __init__(self, mu):
        if mu not in (0, .5):
            raise ValueError("Harmonics are defined only for the two paper resolutions")
        self.u = u = 1 + mu**2
        self.h = 2 / (1 + u**2)
        self.a_width = u + 1 / u
        self.b_decay = u / (1 + u**2)
        j, k = np.broadcast_arrays(SIGN[:, None], SIGN[None, :])
        linear = (-j + k / u).ravel()
        self.b_slope = 2 * (k.ravel() - linear / self.a_width) / u
        self.offset = -1 - 1 / u + linear**2 / self.a_width
        self.phase = (self.h * (u * j - k)).ravel()
        self.frequency = 2 if mu == 0 else self.h / 2
        order = np.rint(np.abs(self.phase[:, None] - self.phase) / self.frequency)
        self.harmonics = np.eye(int(order.max()) + 1)[order.astype(int)]
        self.factor = 2 / (np.pi * Z**2 * u * self.a_width)

    def amplitudes(self, b):
        return np.outer(WEIGHTS, WEIGHTS).ravel() * np.exp(
            -self.b_decay * b[..., None]**2 + self.b_slope * b[..., None] + self.offset
        )

    def polynomial(self, b):
        amp = self.amplitudes(np.asarray(b))
        products = amp[..., :, None] * amp[..., None, :] * GRAM
        norm = np.einsum("...ij,ijn->...n", products, self.harmonics)
        det = (1 - OVERLAP**2) * np.abs(amp[..., 0] * amp[..., 3] - amp[..., 1] * amp[..., 2])
        return norm, 2 * det / INPUT_CONCURRENCE

    def evaluate(self, a, b):
        norm, threshold = self.polynomial(b)
        cosines = np.cos(np.asarray(a)[..., None] * self.frequency * np.arange(norm.shape[-1]))
        n = np.sum(norm * cosines, axis=-1)
        concurrence = INPUT_CONCURRENCE * threshold / n
        p = (1 + np.sqrt(np.maximum(0, 1 - concurrence**2))) / 2
        q = np.maximum(1 - p, np.finfo(float).tiny)
        entropy = -p * np.log2(p) - q * np.log2(q)
        return entropy, self.factor * n * np.exp(-2 * np.asarray(a)**2 / self.a_width)

    def crossings(self, b, limit):
        norm, threshold = self.polynomial(b)
        norm[0] -= threshold
        roots = chebroots(norm)
        angles = np.sort(np.arccos(roots.real[(abs(roots.imag) < 1e-10) &
                                             (roots.real > -1) & (roots.real < 1)]))
        # Both plotted domains are within a monotone half-period of cos.
        assert self.frequency * limit <= np.pi
        positive = angles[angles < self.frequency * limit] / self.frequency
        return np.r_[-positive[::-1], positive]

    def mass(self):
        """Integrate each pair of Gaussian terms over the whole readout plane."""
        weights = np.outer(WEIGHTS, WEIGHTS).ravel()
        phase_diff = self.phase[:, None] - self.phase
        slope = self.b_slope[:, None] + self.b_slope
        exponent = (self.offset[:, None] + self.offset
                    + slope**2 / (8 * self.b_decay) - phase_diff**2 * self.a_width / 8)
        # exp(-2a²/A) gives the normalized Fourier factor exp(-Δ² A/8).
        return float(self.factor * np.pi * np.sqrt(self.a_width / (4 * self.b_decay))
                     * np.sum(weights[:, None] * weights * GRAM * np.exp(exponent)))


def probabilities(readout, n):
    """Midpoint integration split at both exact window edges in physical a."""
    windows = [np.pi / 2, np.pi / (2 * readout.h)]
    edges = sorted(set([-8, 8, *windows, *(-edge for edge in windows)]))
    a, da = (np.concatenate(parts) for parts in zip(*[
        (left + (np.arange(n) + .5) * (right - left) / n, np.full(n, (right - left) / n))
        for left, right in zip(edges, edges[1:])
    ]))
    cosines = np.cos(np.outer(np.arange(readout.harmonics.shape[-1]), a * readout.frequency))
    envelope = readout.factor * np.exp(-2 * a**2 / readout.a_width) * da
    sums = np.zeros(6)
    for left, right in [(-10, -1), (-1, 1), (1, 10)]:
        db = (right - left) / n
        b = left + (np.arange(n) + .5) * db
        for block in np.array_split(b, max(1, n // 64)):
            norm, threshold = readout.polynomial(block)
            values = norm @ cosines
            density = values * envelope * db
            gain = values < threshold[:, None]
            sums[:2] += [density.sum(), density[gain].sum()]
            if left == -1:
                for index, window in enumerate(windows):
                    mask = np.abs(a) < window
                    sums[2+2*index:4+2*index] += [density[:, mask].sum(),
                                                 density[:, mask][gain[:, mask]].sum()]
    return dict(zip(["total", "positive", "a_window", "positive_a_window",
                     "phase_window", "positive_phase_window"], map(float, sums)))


def compare(readout, rows, scale, details):
    a = np.pi * np.array([float(row["a_over_pi"]) for row in rows])
    b = np.array([float(row["b"]) for row in rows])
    paper = np.array([float(row["paper"]) for row in rows])
    paper_gain = paper - float(rows[0]["plane"])
    entropy, density = readout.evaluate(a / scale, b)
    gain = entropy - initial(.3, 1)
    delta = entropy - paper
    mismatches = (gain > 0) != (paper_gain > 0)
    if details is not None:
        details.extend(dict(a_over_pi=float(x / np.pi), b=float(y), paper=float(p),
                            entropy=float(e), gain=float(g), density=float(f / scale))
                       for x, y, p, e, g, f in zip(a, b, paper, entropy, gain, density))
    return {
        "matches": int(np.sum(abs(delta) <= [float(row["tol"]) for row in rows])),
        "max_abs_delta_ebit": float(max(abs(delta))),
        "paper_peak_entropy": float(max(paper)), "peak_entropy": float(max(entropy)),
        "peak_entropy_delta": float(max(entropy) - max(paper)),
        "paper_peak_gain": float(max(paper_gain)), "peak_gain": float(max(gain)),
        "paper_positive": int(sum(paper_gain > 0)), "positive": int(sum(gain > 0)),
        "mismatches": [[round(float(x / np.pi), 4), float(y), float(pg), float(g)]
                       for x, y, pg, g in zip(a[mismatches], b[mismatches],
                                             paper_gain[mismatches], gain[mismatches])],
        "crossings_a_over_pi_by_b": {
            str(y): (readout.crossings(y, np.pi / (2 * scale)) * scale / np.pi).tolist()
            for y in sorted(set(b))
        },
    }


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--details", type=Path, help="Optional per-vertex JSON")
    args = parser.parse_args()
    results, details = {"input_entropy": initial(.3, 1)}, {}
    for figure, mu in [(4, 0), (5, .5)]:
        readout = Readout(mu)
        with (BASE / f"fig{figure}.csv").open() as source:
            rows = list(csv.DictReader(source))
        figure_result = {"mu": mu, "h": readout.h, "analytic_total": readout.mass()}
        for name, scale in [("a", 1), ("phase", readout.h)]:
            vertices = details.setdefault(f"fig{figure}_{name}", []) if args.details else None
            figure_result[name] = compare(readout, rows, scale, vertices)
        figure_result["probabilities"] = probabilities(readout, 1000)
        coarse = probabilities(readout, 500)
        figure_result["max_refinement_delta"] = max(
            abs(value - coarse[key]) for key, value in figure_result["probabilities"].items()
        )
        results[f"fig{figure}"] = figure_result
    write_json(args.output, results)
    if args.details:
        write_json(args.details, details)


if __name__ == "__main__":
    main()
