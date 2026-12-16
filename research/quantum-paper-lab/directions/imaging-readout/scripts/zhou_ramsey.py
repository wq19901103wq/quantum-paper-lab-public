"""Independent standard-library variable-projection Ramsey fits (Fig. 4)."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARAMS = (
    "contrast",
    "sigma_ms",
    "Delta_omega_rad_per_ms",
    "Delta_omega_over_2pi_kHz",
    "phi_rad",
    "l0",
)


def read_points(path):
    with open(path, newline="") as stream:
        return sorted(
            (float(r["t_ms"]), float(r["occupation_l"]), float(r["error_bar"]))
            for r in csv.DictReader(stream)
            if r["section"] == "data_point"
        )


def solve(matrix, rhs):
    a = [list(row) + [value] for row, value in zip(matrix, rhs)]
    for k in range(3):
        p = max(range(k, 3), key=lambda i: abs(a[i][k]))
        a[k], a[p] = a[p], a[k]
        if abs(a[k][k]) < 1e-14:
            raise ValueError("singular design")
        q = a[k][k]
        a[k] = [x / q for x in a[k]]
        for i in range(3):
            if i != k:
                q = a[i][k]
                a[i] = [x - q * y for x, y in zip(a[i], a[k])]
    return [a[i][3] for i in range(3)]


def project(points, f, g, weighted=False):
    matrix = [[0.0] * 3 for _ in range(3)]
    rhs = [0.0] * 3
    design = []
    for t, y, err in points:
        e = math.exp(-g * t * t)
        row = (1.0, e * math.cos(math.tau * f * t), e * math.sin(math.tau * f * t))
        w = 1 / (err * err) if weighted else 1.0
        design.append((row, y, w))
        for i in range(3):
            rhs[i] += w * row[i] * y
            for j in range(3):
                matrix[i][j] += w * row[i] * row[j]
    try:
        coef = solve(matrix, rhs)
    except ValueError:
        return math.inf, None
    loss = sum(
        w * (y - sum(a * b for a, b in zip(row, coef))) ** 2 for row, y, w in design
    )
    return loss, coef


def fit(points, weighted=False):
    if len(points) < 6 or any(e <= 0 for _, _, e in points):
        raise ValueError("need six points and positive ROI standard deviations")
    dt = points[1][0] - points[0][0]
    if dt <= 0 or any(
        abs((b[0] - a[0]) - dt) > 1e-8 for a, b in zip(points, points[1:])
    ):
        raise ValueError("alias protocol requires a uniform grid")
    span = points[-1][0] - points[0][0]
    nyquist = 0.5 / dt
    nf = math.ceil(nyquist * span * 8)
    df = nyquist / nf
    lo, hi = 1e-5 / span**2, 100 / dt**2
    gs = [0.0] + [lo * (hi / lo) ** (i / 47) for i in range(48)]
    grid = []
    for i in range(nf + 1):
        f = i * df
        loss, g = min((project(points, f, g, weighted)[0], g) for g in gs)
        grid.append((loss, f, g))
    seeds = [
        r
        for i, r in enumerate(grid)
        if (i == 0 or r[0] <= grid[i - 1][0]) and (i == nf or r[0] <= grid[i + 1][0])
    ]
    refined = []
    for loss, f, g in sorted(seeds)[:12]:
        sf, sg = df, max(g * 0.5, lo)
        for _ in range(180):
            choices = [(loss, f, g)]
            for a, b in (
                (-1, 0),
                (1, 0),
                (0, -1),
                (0, 1),
                (-1, -1),
                (-1, 1),
                (1, -1),
                (1, 1),
            ):
                ff, gg = f + a * sf, g + b * sg
                if 0 <= ff <= nyquist and 0 <= gg <= hi:
                    choices.append((project(points, ff, gg, weighted)[0], ff, gg))
            best = min(choices)
            if best[0] < loss:
                loss, f, g = best
            else:
                sf *= 0.5
                sg *= 0.5
            if sf < 1e-10 and sg < 1e-12:
                break
        refined.append((loss, f, g))
    refined.sort()
    loss, f, g = refined[0]
    _, (offset, u, v) = project(points, f, g, weighted)
    phase = (math.atan2(-v, u) + math.pi) % math.tau - math.pi
    parameters = dict(
        zip(
            PARAMS,
            (
                math.hypot(u, v),
                1 / math.sqrt(2 * g) if g else None,
                math.tau * f,
                f,
                phase,
                offset,
            ),
        )
    )
    # Reflection f -> sampling_frequency-f is indistinguishable on this grid.
    alias_f = 1 / dt - f
    alias_loss = project(points, alias_f, g, weighted)[0]
    return {
        "parameters": parameters,
        "objective": loss,
        "n": len(points),
        "frequency_band_kHz": [0, nyquist],
        "coarse_frequency_count": nf + 1,
        "coarse_decay_count": len(gs),
        "refined_basins": len(refined),
        "other_basins": [{"objective": s, "f_kHz": ff} for s, ff, _ in refined[1:4]],
        "alias_f_kHz": alias_f,
        "alias_objective_difference": alias_loss - loss,
    }


def run(input_dir=None):
    folder = Path(input_dir) if input_dir else ROOT / "references/zhou-readout"
    result = {
        "status_scope": "execution",
        "paper_reproduced": False,
        "identity": "offline_refit_fig4",
        "panels": {},
    }
    rows = []
    for panel, printed_t, printed_f, method in zip(
        "abc",
        (6.43, 7.00, 6.83),
        (0.767, 0.769, 0.770),
        ("threshold 200 ms", "Bayesian EM 12.5 ms", "PI-Network Bayesian EM 12.5 ms"),
    ):
        path = folder / ("fig4" + panel + ".csv")
        points = read_points(path)
        # Read comparison values only after both fits have finished.
        fits = {
            mode: fit(points, mode == "inverse_variance")
            for mode in ("equal", "inverse_variance")
        }
        with path.open(newline="") as stream:
            author = {
                r["parameter"]: float(r["value"])
                for r in csv.DictReader(stream)
                if r["section"] == "fit_parameter" and r["parameter"] in PARAMS
            }
        for mode, fitted in fits.items():
            fitted["differences_from_table"] = {}
            for name, value in fitted["parameters"].items():
                delta = value - author[name] if value is not None else None
                fitted["differences_from_table"][name] = delta
                printed = (
                    printed_t
                    if name == "sigma_ms"
                    else (printed_f if name == "Delta_omega_over_2pi_kHz" else None)
                )
                tolerance = 0.005 if name == "sigma_ms" else 0.0005
                rows.append(
                    {
                        "panel": panel,
                        "weighting": mode,
                        "parameter": name,
                        "author_table": author[name],
                        "refit": value,
                        "delta_table": delta,
                        "printed": printed,
                        "delta_printed": value - printed if printed is not None else "",
                        "within_half_last_digit": abs(value - printed) <= tolerance
                        if printed is not None
                        else "",
                    }
                )
        result["panels"][panel] = {
            "method": method,
            "input_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "author_table": author,
            "fits": fits,
        }
    return result, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result, rows = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    )
    with (args.output.parent / "comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
