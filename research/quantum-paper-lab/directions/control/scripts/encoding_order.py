"""Figure 4 projection bounds and deterministic single-qubit RX synthesis."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

ARCHIVE = Path(__file__).resolve().parents[1] / "results/schuld-encoding-20261227"
PANELS = ("S1", "S3", "S5", "P3", "P5")
H = np.array([[1, 1], [1, -1]]) / np.sqrt(2)


def target(x, caption=False):
    phase = x[:, None] * np.arange(1, 6) * (2 if caption else 1)
    return 0.1 * (np.cos(phase) + (1 if caption else -1)*np.sin(phase)).sum(axis=1)


def basis(x, order):
    phase = x[:, None]*np.arange(1, order+1)
    return np.column_stack((np.ones_like(x), np.cos(phase), np.sin(phase)))


def rmse(residual):
    return float(np.sqrt(np.mean(residual**2)))


def spectral_factor(series):
    # series runs from frequency -r to r. Select the r inside roots.
    order = len(series)//2
    roots = np.roots(series[::-1])
    inside = roots[abs(roots) < 1]
    if len(inside) != order:
        raise ValueError("Expected strictly positive, full-degree spectrum")
    factor = np.poly(inside)[::-1]
    return factor * np.sqrt(series[order].real / np.vdot(factor, factor).real)


def rot_angles(unitary):
    # Remove global phase, then match PennyLane Rot(phi, theta, omega).
    su = unitary / np.sqrt(unitary[0, 0]*unitary[1, 1] - unitary[0, 1]*unitary[1, 0])
    a, b = np.angle(su[:, 0])
    return [-a-b, 2*np.arctan2(abs(su[1, 0]), abs(su[0, 0])), b-a]


def synthesize(coeff):
    """Real DC/cos/sin coefficients with a strict triangle bound below 1."""
    cos, sin = np.split(coeff[1:], 2)
    order = len(cos)
    positive = (cos - 1j*sin)/2
    if abs(coeff[0]) + 2*sum(abs(positive)) >= 1:
        raise ValueError("Synthesis requires a certified strict amplitude bound")
    series = np.r_[positive[::-1].conj(), coeff[0], positive]
    dc = np.eye(1, 2*order+1, order)[0]
    state = np.array([spectral_factor((dc+series)/2), spectral_factor((dc-series)/2)])

    # In a basis aligned with the leading coefficient, only the second
    # component has a z^r term and its constant term vanishes.
    bases = []
    for _ in range(order):
        u, v = state[:, -1] / np.linalg.norm(state[:, -1])
        frame = np.array([[v.conj(), u], [-u.conj(), v]])
        rotated = frame.conj().T @ state
        if max(abs(rotated[0, -1]), abs(rotated[1, 0])) > 1e-10:
            raise ValueError("Polynomial peeling residual exceeds tolerance")
        state = np.array([rotated[0, :-1], rotated[1, 1:]])
        bases.append(frame)

    u, v = state[:, 0] / np.linalg.norm(state[:, 0])
    prep = np.array([[u, -v.conj()], [v, u.conj()]])
    frames = bases[::-1]
    gates = [H @ prep, *(H @ frame @ H for frame in frames[:-1]), frames[-1] @ H]
    return np.array([rot_angles(gate) for gate in gates])


def serial(x, angles):
    """Evolve |0> with explicit RX and PennyLane-convention Rot matrices."""
    state = np.zeros((2, len(x)), complex)
    state[0] = 1
    c, s = np.cos(x/2), -1j*np.sin(x/2)
    for index, (phi, theta, omega) in enumerate(angles):
        a = np.exp(-0.5j*(phi+omega))*np.cos(theta/2)
        b = np.exp(0.5j*(omega-phi))*np.sin(theta/2)
        state = np.array([[a, -b.conj()], [b, a.conj()]]) @ state
        if index < len(angles)-1:
            u, v = state
            state = np.array([c*u+s*v, s*u+c*v])
    return abs(state[0])**2 - abs(state[1])**2


def calculate():
    x = np.linspace(-6, 6, 70)
    y = target(x)
    period = np.linspace(0, 2*np.pi, 2048, endpoint=False)
    bounds, projections = {}, {}
    for order in range(1, 6):
        design = basis(x, order)
        coeff = np.linalg.lstsq(design, y, rcond=None)[0]
        projection = design @ coeff
        projected_period = basis(period, order) @ coeff
        angles = synthesize(coeff)
        circuit = serial(x, angles)
        error = max(float(max(abs(circuit-projection))),
                    float(max(abs(serial(period, angles)-projected_period))))
        if error > 1e-10:
            raise ValueError(f"Serial synthesis failed for r={order}: {error}")
        bounds[order] = dict(
            grid_floor=rmse(projection-y),
            period_floor=float(0.1*np.sqrt(5-order)),
            caption_grid_floor=rmse(design @ np.linalg.lstsq(design, target(x, True), rcond=None)[0]
                                    - target(x, True)),
            serial_grid_rmse=rmse(circuit-y),
            serial_max_projection_error=error,
            rot_angles=angles.tolist(),
        )
        projections[order] = projection

    with (ARCHIVE / "training.csv").open(newline="") as source:
        training = list(csv.DictReader(source))
    previous = json.loads((ARCHIVE / "metrics.json").read_text())
    panels = {}
    for panel in PANELS:
        floor = bounds[int(panel[1:])]["grid_floor"]
        runs = [row for row in training if row["arm"] == "main" and row["panel"] == panel]
        if sorted((int(row["seed"]), int(row["steps"])) for row in runs) != [
            (seed, 200) for seed in range(42, 47)
        ] or not all(abs(float(row["lower_bound"])-floor) < 1e-12 for row in runs):
            raise ValueError(f"Unexpected training archive for {panel}")
        final = np.array([float(row["rmse"]) for row in runs])
        median = float(np.median(final))
        dot_rmse = previous["panels"][panel]["paper_rmse"]
        formula_rmse = previous["panels"][panel]["line_vs_formula_rmse"]
        panels[panel] = dict(
            paper_dots_rmse=dot_rmse, paper_formula_rmse=formula_rmse,
            paper_formula_minus_floor=formula_rmse-floor,
            terminal_median=median, terminal_hits=int(sum(final <= .05)),
            terminal_minus_paper_dots=median-dot_rmse,
            terminal_minus_paper_formula=median-formula_rmse,
            terminal_minus_floor=median-floor,
            max_above_band=max(float(row["above_band"]) for row in runs),
            min_top_harmonic=min(float(row["last_harmonic"]) for row in runs),
        )
    return dict(bounds=bounds, panels=panels), (x, y, *projections.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--points", type=Path, help="Optional fitted values on the 70-point grid")
    args = parser.parse_args()
    metrics, points = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")
    if args.points:
        args.points.parent.mkdir(parents=True, exist_ok=True)
        np.savetxt(args.points, np.column_stack(points), delimiter=",", comments="",
                   header="x,target,r1,r2,r3,r4,r5")


if __name__ == "__main__":
    main()
