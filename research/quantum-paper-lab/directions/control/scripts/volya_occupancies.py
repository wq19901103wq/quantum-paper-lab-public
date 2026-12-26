"""Volya & Zelevinsky, quant-ph/0303078v1: Eqs. (5), (15)-(24), Figs. 5-7."""

import argparse
import csv
from itertools import combinations
import json
from pathlib import Path
import re

import numpy as np
from scipy.linalg import eig, eigvals
from scipy.optimize import linear_sum_assignment

from volya_zelevinsky_superradiance import two_spin_energies

BASE = Path(__file__).resolve().parents[1] / "results/volya-occupancies-20261226"
SEED = 20261220
FRAMES = np.array([0, 20, 50, 100, 150, 199])
SPACINGS = (0, 50, 100)
CONFIGS = list(combinations(range(8), 4))
PAIRS = list(combinations(range(8), 2))
OCC = np.array([7 in c for c in CONFIGS])
ENERGY = np.array([sum(c) - 14 for c in CONFIGS], dtype=float)


def source(directory):
    def plots(name):
        return (directory / (name + ".eps")).read_text(encoding="latin1").split("\nnp exec\n")[1:]

    def markers(s):
        # Stroke centres, not separate fill and stroke samples.
        return np.array(re.findall(r"^(-?\d+) (-?\d+) 4 4 rectstroke$", s, re.M), float) + 2

    p = markers(plots("wdn4l8_f1")[0]).reshape(1000, 70, 2)
    real = (p[:, :, 0] - 1662) / 10.9
    width = (p[:, :, 1] - 283) * 200 / 1753
    gamma = width.sum(axis=1) / 35
    occ = []
    for chunk in plots("wo"):
        points = markers(chunk)
        x = (points[:, 0] - 572) * 200 / 1938
        y = (1598 - points[:, 1]) * 2.5 / 1461
        assert np.all(np.diff(x) >= 0)
        occ.append(
            dict(
                points=len(y),
                start=y[0],
                low=min(y),
                high=max(y),
                end=y[-1],
                centers=points.astype(int).tolist(),
            )
        )
    xi = {}
    curves = [s for s in plots("fig3") if re.search(r"^\d+ \d+ l$", s, re.M)]
    for d, s in zip(SPACINGS, curves, strict=True):
        pts = re.findall(r"^(\d+) (\d+) [ml]$", s.split("\nst\n")[0], re.M)
        coords = np.array(pts[1:], float)
        x = np.rint((coords[:, 0] - 534) * 200 / 1402)
        assert np.array_equal(x, np.arange(200))
        xi[str(d)] = ((1460 - coords[:, 1]) * 100 / 1182).tolist()
    return dict(
        fig5=dict(
            frames=len(gamma),
            step_error=max(abs(gamma - np.arange(1000) * 0.4)),
            first_real=real[0].tolist(),
            last_width=width[-1].tolist(),
            gamma_final=gamma[-1],
            sigma=real[0].std(),
        ),
        fig6=occ,
        fig7=xi,
    )


def interaction(seed):
    # Hermitian matrix of independent antisymmetric pairs. For each pair
    # remove its two particles with their fermionic signs, leaving two spectators.
    tri = np.triu_indices(28)
    v = np.empty((28, 28))
    v[tri] = np.random.default_rng(seed).normal(size=len(tri[0]))
    v[tri[::-1]] = v[tri]
    maps = np.zeros((28, 28, 70))
    for k, c in enumerate(CONFIGS):
        for i, j in combinations(range(4), 2):
            rest = tuple(x for x in c if x not in (c[i], c[j]))
            maps[PAIRS.index(rest), PAIRS.index((c[i], c[j])), k] = (-1) ** (i + j - 1)
    # Creation pair is the adjoint of the annihilation pair.
    return (maps.transpose(0, 2, 1) @ v @ maps).sum(axis=0)


def matrix(h, gamma):
    return h - 0.5j * gamma * np.diag(OCC)


def spectrum(h, gamma):
    e, u = eig(matrix(h, gamma), check_finite=False)
    # Complex symmetric H has left rows u.T, with no conjugation here.
    squares = u * u
    n = (squares[OCC].sum(axis=0) / squares.sum(axis=0)).real
    return e, u, n


def fraction(n, literal=True):
    right = 1 - n**2 if literal else 1 - n
    return (np.exp(-50 * n * n) + np.exp(-50 * right**2)).mean() * 100


def spin():
    errors = []
    for g in [0, 0.5, 1, 1.9, 2.1, 4, 100]:
        h = np.array([[-0.25 - 0.5j * g, 0.5], [0.5, -0.25]])
        a, b = eigvals(h)
        x, y = two_spin_energies(1.0, g)
        errors.append(min(max(abs(a - x), abs(b - y)), max(abs(a - y), abs(b - x))))
    shifted = np.array([[-0.5j, 0.5], [0.5, 0.5j]])
    return dict(
        max_error=max(errors),
        rank_at_ep=int(np.linalg.matrix_rank(shifted)),
        nilpotent_norm=float(np.linalg.norm(shifted @ shifted)),
        widths_at_100=[-2 * e.imag for e in two_spin_energies(1.0, 100)],
        literal14_widths_at_2=[-2 * e.imag for e in two_spin_energies(1.0, 1)],
    )


def match(e, other):
    return linear_sum_assignment(abs(e[:, None] - other[None, :]))[1]


def derivative_check(h, g, e, n):
    dx = 1e-4
    points = []
    for s in [-1, 1]:
        y = eigvals(matrix(h, g + s * dx))
        points.append(y[match(e, y)])
    return max(abs(n + (points[1] - points[0]).imag / dx))


def track(h):
    """Follow all states by maximum overlap, frozen labels from zero decay."""
    rows = []
    prev = None
    trace_error = occ_error = fd_error = 0.0
    for k in range(1000):
        g = 0.4 * k
        e, u, n = spectrum(h, g)
        if prev is None:
            order = e.real.argsort()
            y = eigvals(matrix(h, 1e-6))
            weak = max(abs(-2 * y[match(e, y)].imag / 1e-6 - n))
            start = e.real.std()
        else:
            order = linear_sum_assignment(-abs(prev.conj().T @ u))[1]
        e, prev, n = e[order], u[:, order], n[order]
        w = -2 * e.imag
        trace_error = max(trace_error, abs(w.sum() - 35 * g))
        occ_error = max(occ_error, abs(n.sum() - 35))
        if k in (50, 125, 250):
            fd_error = max(fd_error, derivative_check(h, g, e, n))
        rows.append(n[:13])
    y = np.array(rows)
    region = y[:501]
    final_gamma = g
    peak_gamma = 0.4 * int(region.max(axis=1).argmax())
    e, _, n = spectrum(h, peak_gamma)
    return dict(
        final_gamma=final_gamma,
        peak_gamma=peak_gamma,
        peak_fd_error=derivative_check(h, peak_gamma, e, n),
        sigma=start,
        trace_error=trace_error,
        occupancy_error=occ_error,
        weak_limit_error=weak,
        finite_difference_error=fd_error,
        fast=int(sum(w > 0.8 * final_gamma)),
        slow=int(sum(w < 0.2 * final_gamma)),
        initial13=y[0].tolist(),
        end13=region[-1].tolist(),
        min13=region.min(),
        max13=region.max(),
        below=int((region.min(axis=0) < 0).sum()),
        above=int((region.max(axis=0) > 1).sum()),
        last_width=np.sort(w).tolist(),
    ), y


def sample(v, d, grid):
    h = v + np.diag(d * ENERGY)
    out = []
    for g in grid:
        n = spectrum(h, g)[2]
        out.append([fraction(n), fraction(n, False)])
    return np.array(out)


def write(path, rows):
    with path.open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def save(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def run(output, directory=None):
    output.parent.mkdir(parents=True, exist_ok=True)
    if directory:
        data = source(directory)
        output.with_name("reference.json").write_text(
            json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n"
        )
    else:
        data = json.loads((BASE / "reference.json").read_text())
    primary = interaction(SEED)
    tracks = {}
    occ = []
    for d in (0.5, 1):
        tracks[str(d)], a = track(primary + np.diag(d * ENERGY))
        for k, row in enumerate(a):
            occ.append(
                dict(spacing=d, gamma=round(0.4 * k, 1), **{f"n{i}": n for i, n in enumerate(row)})
            )
    write(output.with_name("occupation.csv"), occ)
    # Diagnostic only. Set the Fig. 5 caption spacing and match the width
    # of the first frame by changing a single multiplier on V, then freeze it.
    h = primary - np.eye(70) * primary.trace() / 70
    field = 0.5 * np.diag(ENERGY)
    scale = max(
        np.roots(
            [
                (h * h).sum(),
                2 * (h * field).sum(),
                (field * field).sum() - 70 * data["fig5"]["sigma"] ** 2,
            ]
        )
    )
    samples = []
    widths = []
    for seed in range(SEED, SEED + 32):
        v = interaction(seed)
        widths.append([np.linalg.eigvalsh(v + d * np.diag(ENERGY)).std() for d in (0.5, 1)])
        samples.append([sample(v, d, FRAMES)[:, 0] for d in SPACINGS])
    samples = np.array(samples)
    widths = np.array(widths)
    rows = []
    summaries = {}
    for i, d in enumerate(SPACINGS):
        paper = np.array(data["fig7"][str(d)])
        main = sample(primary, d, range(len(paper)))
        diagnostic = sample(primary * scale, d, range(len(paper)))[:, 0]
        for g, p in enumerate(paper):
            rows.append(
                dict(
                    spacing=d,
                    gamma=g,
                    paper=p,
                    computed=main[g, 0],
                    delta=main[g, 0] - p,
                    symmetric=main[g, 1],
                    rescaled=diagnostic[g],
                )
            )
        vals = samples[:, i]
        change = vals[:, -1] - vals[:, 0]
        outside = (paper[FRAMES] < vals.min(axis=0) - 100 / 1182) | (
            paper[FRAMES] > vals.max(axis=0) + 100 / 1182
        )
        summaries[str(d)] = dict(
            mae=np.mean(abs(main[:, 0] - paper)),
            symmetric_mae=np.mean(abs(main[:, 1] - paper)),
            rescaled_mae=np.mean(abs(diagnostic - paper)),
            matches=int(sum(abs(main[:, 0] - paper) <= 100 / 1182)),
            outside=int(sum(outside)),
            paper_change=paper[-1] - paper[0],
            min_change=min(change),
            max_change=max(change),
        )
    write(output.with_name("fractions.csv"), rows)
    write(
        output.with_name("ensemble.csv"),
        [
            dict(
                seed=j + SEED,
                sigma05=widths[j, 0],
                sigma1=widths[j, 1],
                spacing=d,
                **{f"g{g}": x for g, x in zip(FRAMES, table[i])},
            )
            for j, table in enumerate(samples)
            for i, d in enumerate(SPACINGS)
        ],
    )
    # The previous model retains only disjoint, large matrix elements.
    rng = np.random.default_rng(SEED)
    rng.normal(size=(8, 8))
    x = rng.normal(size=(8, 8, 8, 8))
    t = (x - x.swapaxes(0, 1) - x.swapaxes(2, 3) + x.swapaxes(0, 1).swapaxes(2, 3)) / 8
    largest = max(abs(t[a, b, c, d]) for a, b in PAIRS for c, d in PAIRS if len({a, b, c, d}) == 4)
    report = dict(
        legacy_max=largest,
        paper_id="doi:10.1088/1464-4266/5/3/385",
        spin=spin(),
        tracks=tracks,
        sigma_range=[widths.min(axis=0).tolist(), widths.max(axis=0).tolist()],
        scale=scale,
        summaries=summaries,
    )
    plot(output.with_name("comparison.png"), data, rows, occ, samples, scale)
    save(output, report)
    return report


def plot(path, data, rows, occ, samples, scale):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker as ticker

    fig, axes = plt.subplots(2, 3, figsize=(12, 6.45), layout="constrained")
    ink, teal, red = "#172c46", "#007d78", "#ba5124"
    for a in axes.flat:
        a.spines[["right", "top"]].set_visible(False)
        a.tick_params(labelsize=8)
        a.grid(axis="y", color="#dfe7ea", linewidth=0.6)
        a.set(xlim=(0, 200), xlabel=r"Decay width  $\gamma$")
        a.xaxis.set_major_locator(ticker.MultipleLocator(50))
    for a, d in zip(axes[0], SPACINGS):
        pts = [v for v in rows if v["spacing"] == d]
        heights = samples[:, SPACINGS.index(d)]
        a.vlines(
            FRAMES,
            heights.min(axis=0),
            heights.max(axis=0),
            color=teal,
            lw=4,
            alpha=0.3,
            label="32 draws, range",
            clip_on=False,
        )
        for name, label, c, line in (
            ("paper", "Fig. 7", ink, "-"),
            ("computed", "Unit variance", teal, "-"),
            ("rescaled", f"Diagnostic: {scale:.2f} × V", red, "--"),
        ):
            a.plot([v[name] for v in pts], line, color=c, lw=1.65, label=label)
        a.set(title=rf"$\Delta\epsilon={d}$", ylim=(-2, 104))
    axes[0, 0].set_ylabel("Segregation  (%)")
    axes[0, 2].legend(frameon=False, loc="lower right", fontsize=8)
    a = axes[1, 0]
    for s in data["fig6"]:
        x, y = np.array(s["centers"]).T
        a.scatter((x - 572) * 200 / 1938, (1598 - y) * 2.5 / 1461, color=ink, s=0.45, linewidths=0)
    a.set(title="Fig. 6  /  14 EPS groups", ylabel="Effective occupation")
    for a, d in zip(axes[1, 1:], (0.5, 1)):
        curves = [r for r in occ if r["spacing"] == d and r["gamma"] <= 200]
        for i in range(13):
            a.plot(
                [v["gamma"] for v in curves],
                [v[f"n{i}"] for v in curves],
                color=teal,
                alpha=0.72,
                lw=0.85,
            )
        a.set_title(rf"13 states  /  $\Delta\epsilon={d}$")
    for a in axes[1, :2]:
        a.set_ylim(-0.85, 2.2)
    # The peak at spacing 1 is above 9. Keep the full scale visible.
    axes[1, 2].set_ylim(-0.85, 10.3)
    fig.savefig(path, dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--source", type=Path)
    a = p.parse_args()
    print(run(a.output, a.source)["summaries"])
