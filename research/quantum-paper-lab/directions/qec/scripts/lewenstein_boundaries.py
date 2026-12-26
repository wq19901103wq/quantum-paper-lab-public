"""Lewenstein et al. (2000), Eqs. (19)–(26) and Figs. 1–2."""

import argparse
import csv
import json
from pathlib import Path
import numpy as np
from scipy.linalg import eigvalsh
from scipy.optimize import brentq
from lewenstein_entanglement_witnesses import (
    horodecki_rho_b,
    partial_transpose_b,
    tilde_rho_b,
)

BASE = Path(__file__).resolve().parents[1] / "results/lewenstein-boundaries-20261226"
J = np.eye(4)[::-1]
FLIP = np.kron(np.eye(2), J)
V = (np.eye(8) + 1j * FLIP) / np.sqrt(2)
OMEGA = np.exp(2j * np.pi / 3)
TURN = np.kron([1, OMEGA], [1, OMEGA**2, OMEGA, 1])
ID8 = np.eye(8)
GRID = np.arange(1, 100, 2) / 100
HEIGHT = 352.008
SPANS = (0.35, 0.004)


def extract(folder):
    """Read the four line segments of each marker directly from the original EPS."""
    rows = [dict(b=b) for b in GRID]
    for fig, filename in enumerate(("witness.eps", "addidentity.eps"), 1):
        lines = (folder / filename).read_text(encoding="latin1").splitlines()
        for kind, ink in [("map", "1.00 1.00 0.00 0.00 K"), ("ew", "0.50 0.00 0.50 0.50 K")]:
            pairs = [
                [[float(a) for a in lines[i + j].split()[:2]] for j in (3, 4)]
                for i, line in enumerate(lines)
                if line.strip() == ink
            ]
            strokes = (
                np.array(pairs).reshape(2, 50, 2, 2, 2).transpose(0, 2, 1, 3, 4).reshape(4, 50, 2, 2)
            )
            centers = strokes.mean(axis=2)
            if np.ptp(centers, axis=0).max() > 0.15:
                raise ValueError("marker strokes do not coincide")
            for row, (x, y) in zip(rows, centers.mean(axis=0)):
                key = f"fig{fig}_{kind}"
                row[key + "_x"] = (x - 91.86180) / 446.4
                row[key] = (y - 227.69688) * SPANS[fig - 1] / HEIGHT + (0.65 if fig == 1 else 0)
                if abs(row[key + "_x"] - row["b"]) > 0.0003:
                    raise ValueError(row)
    return rows


def reflect(w):
    """B partial transpose in the tilde basis, expressed in Eq. (23) coordinates."""
    return FLIP @ partial_transpose_b(w) @ FLIP


def coefficients(w, k):
    """e=(1,x), parity k. Diagonals a+d*x², b+h*x+f*x², coupling g*x."""
    a = w[0, 0] + k * w[0, 3]
    d = w[4, 4] + k * w[4, 7]
    b, f, h = w[1, 1], w[5, 5], k * w[1, 6]
    g = w[0, 5] + k * w[2, 4]
    return a, d, b, h, f, g


def determinant(w, k):
    a, d, b, h, f, g = coefficients(w, k)
    return np.array([a * b, a * h, a * f + d * b - g * g, d * h, d * f])


def minimum(poly):
    """Sign and contact of an even-degree homogeneous form on the real projective line."""
    best = (np.inf, 0.0)
    for reverse, p in enumerate((poly, poly[::-1])):
        derivative = np.arange(1, len(p)) * p[1:]
        candidates = [0.0, -1.0, 1.0]
        if len(derivative) > 1:
            candidates.extend(
                z.real for z in np.roots(derivative[::-1]) if abs(z.imag) < 1e-9 and abs(z.real) <= 1.0
            )
        for z in candidates:
            value = np.polynomial.polynomial.polyval(z, p)
            if value < best[0]:
                x = (np.inf if z == 0.0 else 1 / z) if reverse else z
                best = value, x
    return best


def margin(w, contacts):
    """An existing zero forces a double factor throughout the subtraction."""
    best = (np.inf, 0, 0.0)
    for k in (1, -1):
        p = determinant(w, k)
        for sign, r in contacts:
            if sign == k:
                if np.isinf(r):
                    p = p[:-2]
                elif r == 0:
                    p = p[2:]
                else:
                    # Preserve leading zeros, including contact at infinity.
                    factor = np.array([r * r, -2 * r, 1.0])
                    mat = np.zeros((len(p), len(p) - 2))
                    for j in range(len(p) - 2):
                        mat[j : j + 3, j] = factor
                    p = np.linalg.lstsq(mat, p, rcond=None)[0]
        value, x = minimum(p)
        if value < best[0]:
            best = value, k, x
    return best


def orbit(w, k, x):
    """A new product contact and its C3 orbit, in the original real basis."""
    a, d, b, h, f, g = coefficients(w, k)
    if np.isinf(x):
        e = np.array([0.0, 1.0])
    else:
        e = np.array([1.0, x]) / np.hypot(1, x)
    u, v = e
    block = [[a * u * u + d * v * v, g * u * v], [g * u * v, b * u * u + h * u * v + f * v * v]]
    y, z = np.linalg.eigh(block)[1][:, 0]
    vertex = np.kron(e, np.array([y, z, k * z, k * y]) / np.sqrt(2))
    return [vertex * TURN**i for i in range(1 if u * v == 0 else 3)]


def optimize(beta):
    eig, basis = np.linalg.eigh(horodecki_rho_b(beta).real)
    kernel = basis[:, eig < 1e-10]
    p = kernel @ kernel.T
    w = p + reflect(p)
    contacts = []
    vertices = []
    steps = []
    for step in range(4):
        if not step:
            direction = ID8
        else:
            q = np.linalg.qr(np.array(vertices).T)[0]
            p = (ID8 - q @ q.conj().T).real
            direction = p + reflect(p)
        lo, hi = 0.0, np.trace(w) / np.trace(direction)
        for _ in range(56):
            mid = (lo + hi) / 2
            trial = w - mid * direction
            if (
                margin(trial, contacts)[0] < 0
                or min(np.linalg.eigvalsh(trial[:4, :4])[0], np.linalg.eigvalsh(trial[4:, 4:])[0])
                < -2e-14
            ):
                hi = mid
            else:
                lo = mid
        w -= lo * direction
        check_products(w)
        if not step:
            first = w / np.trace(w)
        _, k, x = margin(w, contacts)
        if abs(x) < 1e-10:
            x = 0.0
        if abs(x) > 1e10:
            x = np.inf
        contacts.append((k, x))
        vertices.extend(orbit(w, k, x))
        steps.append(lo)
    if len(vertices) != 8 or len([r for k, r in contacts if r == 0 or np.isinf(r)]) != 2:
        raise ArithmeticError(contacts)
    return w / np.trace(w), first, np.array(vertices), steps


def extension(w, rho):
    return np.einsum("aicj,akcl->ikjl", w.reshape(2, 4, 2, 4), rho.reshape(2, 4, 2, 4)).reshape(16, 16)


def scores(w, t):
    rho = horodecki_rho_b(t).real
    return np.trace(w @ rho), eigvalsh(extension(w, rho))[0]


def limits(w, b):
    rho = horodecki_rho_b(b).real
    ew, pm = [brentq(lambda t: scores(w, t)[i], b, 1, xtol=1e-14) for i in (0, 1)]
    return dict(
        fig1_ew=ew,
        fig1_map=pm,
        fig2_ew=-np.trace(w @ rho),
        fig2_map=-eigvalsh(extension(w, rho), extension(w, ID8))[0],
    )


def check_products(w):
    """For fixed radius det(W_e - zI) is affine in cos(3 phi). Test both ends."""
    mask = np.abs(TURN[:, None] - TURN[None, :]) < 1e-10
    sym = np.where(mask, (w + reflect(w)) / 2, 0)
    if np.linalg.norm(w - sym) > 1e-11 or np.max(abs(w - w.T)) > 1e-12:
        raise ArithmeticError("C3 or reflection error")
    shifted = sym + 1e-10 * ID8
    for k in (1, -1):
        a, d, b, h, f, _ = coefficients(shifted, k)
        if min(a, d, b, f, 4 * b * f - h * h, minimum(determinant(shifted, k))[0]) <= 0:
            raise ArithmeticError("negative product expectation")


def interval(w, bounds):
    """At u=t/(1+sqrt(1-t²)), the scaled state is A/u + B + C*u."""
    a = horodecki_rho_b(0).real / 2
    c = a.copy()
    c[4, 7] = c[7, 4] = -c[4, 7]
    base = 8 * horodecki_rho_b(1).real - a - c

    def change(t):
        return t / (1 + np.sqrt(1 - t * t))

    u = change(bounds["fig1_ew"])
    ew_zero = abs(np.trace(w @ a))
    ew_root = abs(np.trace(w @ (base + c * u)))
    ew_slope = np.trace(w @ c)
    u = change(bounds["fig1_map"])
    A, B, C = [extension(w, x) for x in (a, base, c)]
    m, v = np.linalg.eigh(A + B + u * C)
    z = v[:, 0]
    err = max(ew_zero, ew_root, abs(m[0]), np.linalg.norm(A @ z), -eigvalsh(A)[0], -eigvalsh(C)[0])
    slope = min(ew_slope, z @ C @ z)
    return err, slope


def analytical(b):
    """VII.C, printed matrices in the unrotated basis."""
    a = np.diag([0.0, 1, 1, 0, 0, 1, 1, 0])
    a[1, 6] = a[6, 1] = -2
    other = ID8.copy()
    for i, j, x in [(0, 3, 1), (4, 7, -1), (0, 5, -2), (2, 7, -2)]:
        other[i, j] = other[j, i] = x
    rho = horodecki_rho_b(b).real
    return np.trace(a @ rho), np.trace(other @ rho)


def compare(b):
    w, first, zeros, steps = optimize(b)
    check_products(w)
    rho = tilde_rho_b(b)
    wt = V @ w @ V.conj().T
    psi = np.eye(4).ravel()
    # (22) must track changes of basis on C and B.
    rotated = 1j * J.ravel()
    out = extension(wt, rho)
    literal = abs(psi @ out @ psi - np.trace(wt @ rho))
    identity = max(
        abs(rotated.conj() @ out @ rotated - np.trace(wt @ rho)),
        abs(psi @ extension(w, horodecki_rho_b(b)) @ psi - np.trace(wt @ rho)),
    )
    spectrum = max(abs(eigvalsh(out) - eigvalsh(extension(w, horodecki_rho_b(b)))))
    residual = max(abs(np.diag(zeros.conj() @ w @ zeros.T)))
    bounds = limits(w, b)
    err, slope = interval(w, bounds)
    aexp, bexp = analytical(b)
    data = dict(
        b=b,
        **bounds,
        eps1_trace_one=steps[0] / 6,
        **{f"step_{i + 1}": x for i, x in enumerate(steps)},
        first_noise=-np.trace(first @ horodecki_rho_b(b).real),
        sigma_min=np.linalg.svd(zeros, compute_uv=False)[-1],
        contact_error=residual,
        map_identity_error=identity,
        unrotated_error=literal,
        spectrum_error=spectrum,
        ppt_min=eigvalsh(partial_transpose_b(rho))[0],
        symmetry_error=max(np.max(abs(partial_transpose_b(z) - z)) for z in (rho, wt)),
        interval_error=err,
        slope=slope,
        A_expectation=aexp,
        B_expectation=bexp,
    )
    if not (
        data["sigma_min"] > 1e-8
        and residual < 1e-9
        and max(spectrum, identity) < 1e-12
        and data["ppt_min"] >= -1e-12
        and data["symmetry_error"] < 1e-12
        and slope > 0
        and err < 1e-11
        and abs(aexp) < 1e-12
        and bexp < 0
        and all(s > 0 for s in steps)
        and abs(np.trace(w) - 1) < 1e-12
        and b < bounds["fig1_ew"] < bounds["fig1_map"] < 1
        and 0 < data["first_noise"] < bounds["fig2_ew"] < bounds["fig2_map"]
        and eigvalsh(extension(w, ID8))[0] > 0
    ):
        raise ArithmeticError(data)
    return data


def table(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def plot(path, rows, comparisons):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 2, figsize=(10, 6.1), height_ratios=[3, 1], layout="constrained")
    for i, title in enumerate(["Detection boundary  b′", "Identity admixture  λ"]):
        ax, lower = axes[:, i]
        for kind, label, color in (("ew", "Witness", "#196155"), ("map", "Positive map", "#bc5423")):
            points = [r for r in comparisons if r["figure"] == i + 1 and r["method"] == kind]
            x = [r["b"] for r in points]
            ax.plot(x, [r["computed"] for r in points], color=color, lw=1.6, label=label)
            ax.scatter(
                [r["eps_b"] for r in points],
                [r["paper"] for r in points],
                marker="o",
                s=17,
                facecolors="none",
                edgecolors=color,
                lw=0.9,
            )
            lower.scatter(x, [r["error_pt"] for r in points], s=10, color=color)
        if i == 1:
            ax.plot(
                GRID,
                [r["first_noise"] for r in rows],
                "--",
                label="First subtraction",
                lw=1.2,
                color="#627794",
            )
        ax.plot(
            [],
            [],
            ls="",
            marker="o",
            ms=4,
            markerfacecolor="none",
            color="#38404b",
            label="Original EPS",
        )
        ax.set_title(f"Fig. {i + 1}   {title}", loc="left")
        ax.legend(frameon=False, fontsize=9)
        lower.axhline(0, lw=0.8, color="#505968")
        lower.set(xlabel="Construction parameter b", ylabel="Error (pt)", ylim=(-0.15, 0.15))
        for panel in (ax, lower):
            panel.set_xlim(0, 1)
            panel.grid(alpha=0.17)
            panel.spines[["top", "right"]].set_visible(False)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def run(output, source=None):
    output.parent.mkdir(parents=True, exist_ok=True)
    if source:
        reference = extract(source)
    else:
        with (BASE / "reference.csv").open() as f:
            reference = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]
    if [r["b"] for r in reference] != list(GRID):
        raise ValueError("wrong grid")
    table(output.with_name("reference.csv"), reference)
    data = [compare(b) for b in GRID]
    table(output.with_name("steps.csv"), data + [compare(b) for b in (0.2, 0.5, 0.8)])
    rows = []
    summary = []
    for fig, span in enumerate(SPANS, 1):
        for kind in ("ew", "map"):
            key = f"fig{fig}_{kind}"
            group = []
            for original, calc in zip(reference, data):
                delta = calc[key] - original[key]
                group.append(
                    dict(
                        figure=fig,
                        method=kind,
                        b=calc["b"],
                        eps_b=original[key + "_x"],
                        paper=original[key],
                        computed=calc[key],
                        difference=delta,
                        error_pt=delta * HEIGHT / span,
                    )
                )
            rows.extend(group)
            extremum = min if fig == 1 and kind == "map" else max
            summary.append(
                dict(
                    figure=fig,
                    method=kind,
                    worst=max(group, key=lambda r: abs(r["error_pt"])),
                    paper_extreme=extremum(group, key=lambda r: r["paper"]),
                    computed_extreme=extremum(group, key=lambda r: r["computed"]),
                )
            )
    table(output.with_name("comparison.csv"), rows)
    ew, pm = scores(optimize(0.01)[0], 0.70)
    maxima = {
        k: max(r[k] for r in data)
        for k in (
            "map_identity_error",
            "unrotated_error",
            "spectrum_error",
            "contact_error",
            "symmetry_error",
            "interval_error",
        )
    }
    minima = {k: min(r[k] for r in data) for k in ("sigma_min", "slope", "ppt_min")}
    passed = sum(int(abs(r["error_pt"]) <= 1) for r in rows)
    metrics = dict(
        paper_reproduced=passed == 200,
        points=len(rows),
        within_one_pt=passed,
        within_015_pt=sum(int(abs(r["error_pt"]) <= 0.15) for r in rows),
        max_b_error=max(abs(r["eps_b"] - r["b"]) for r in rows),
        extrema=summary,
        maxima=maxima,
        minima=minima,
        counterexample=dict(b=0.01, t=0.7, expectation=ew, map_min=pm),
    )
    plot(output.with_name("comparison.png"), data, rows)
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n")
    print(passed, maxima, minima)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--eps", type=Path, help="Directory containing the two original EPS files")
    args = parser.parse_args()
    run(args.output, args.eps)
