"""Independent four-mode cavity-noise simulation for Fig. 6, van Loock et al."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

REFERENCE = Path(__file__).resolve().parents[1] / "results/broadband-20261214/reference.csv"
REF_SHA = "e2daa4957a05e408cd9924de1883e600b6f32f380169210b83367c1ab3167ac6"
X0, X1 = 58.1023, 391.537
Y0, Y1 = 77.5353, 353.031
YSCALE = 0.6 / (Y1 - Y0)
PUMPS = (0.1, 0.2, 0.4, 0.6, 1.0)
PEAKS = (0.52, 0.57, 0.74, 0.89, 1.0)
WIDTHS = (1.2, 2.6, 4.2, 5.2, 6.8)
TOL, THRESHOLD, BW_TOL, STEP = 1e-12, 0.51, 0.05, 0.1


def _check(epsilon, omega):
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool)
               and math.isfinite(x) for x in (epsilon, omega)):
        raise ValueError("parameters must be finite real numbers")
    if not 0.0 <= epsilon <= 1.0:
        raise ValueError("epsilon must be in [0, 1]")


def scatter(epsilon, omega):
    """Solve lossless coupled-cavity equations; return complex (G, h)."""
    _check(epsilon, omega)
    s = 1.0 - 1j * omega
    det = s * s - epsilon * epsilon
    if abs(det) < 1e-15:
        raise ZeroDivisionError("critical point: use continuous limit")
    return 2.0 * s / det - 1.0, 2.0 * epsilon / det


def network(epsilon, omega):
    """Propagate four vacuum modes, Bell relay, unit-gain output.
    Returns (optimal_gain, variance_x, variance_p, fidelity); common
    scattering phase rotates outputs, so X/P use |G|, |h|.
    """
    _check(epsilon, omega)
    if epsilon == 1.0 and omega == 0.0:
        return 1.0, 0.0, 0.0, 1.0
    gc, hc = scatter(epsilon, omega)
    g, h = abs(gc), abs(hc)
    xa, xap = [g, h, 0.0, 0.0], [h, g, 0.0, 0.0]
    pa, pap = [g, -h, 0.0, 0.0], [-h, g, 0.0, 0.0]
    xb, xbp = [0.0, 0.0, g, h], [0.0, 0.0, h, g]
    pb, pbp = [0.0, 0.0, g, -h], [0.0, 0.0, -h, g]
    x0 = [a - b for a, b in zip(xa, xb)]
    x1 = [a - b for a, b in zip(xbp, xap)]
    p0 = [a + b for a, b in zip(pa, pb)]
    p1 = [a + b for a, b in zip(pap, pbp)]
    dot = lambda u, v: math.fsum(a * b for a, b in zip(u, v))
    aq = dot(x1, x1) + dot(p1, p1)
    bq = dot(x0, x1) + dot(p0, p1)
    candidates = [0.0, 1.0]
    if aq > 0.0:
        candidates.append(min(1.0, max(0.0, -bq / aq)))
    def vectors(k):
        return ([a + k * b for a, b in zip(x0, x1)],
                [a + k * b for a, b in zip(p0, p1)])
    totals = []
    for k in candidates:
        xk, pk = vectors(k)
        totals.append(0.5 * (dot(xk, xk) + dot(pk, pk)))
    k = candidates[min(range(len(candidates)), key=lambda i: totals[i])]
    xk, pk = vectors(k)
    nx, np = 0.5 * dot(xk, xk), 0.5 * dot(pk, pk)
    return k, nx, np, 1.0 / math.sqrt((1.0 + nx) * (1.0 + np))


def fidelity(epsilon, omega):
    return network(epsilon, omega)[3]


def scattering_check():
    error, samples = 0.0, 0
    for e in (0.0, 0.1, 0.3, 0.5, 0.7, 0.9, 1.0):
        for w in (-2.0, -0.5, 0.0, 0.5, 2.0):
            if e == 1.0 and w == 0.0:
                continue
            g, h = scatter(e, w)
            error = max(error, abs(abs(g) ** 2 - abs(h) ** 2 - 1.0))
            samples += 1
    return dict(max_abs_error=error, samples=samples, tolerance=TOL,
                passed=error <= TOL)


def symmetry_check():
    max_f = max_k = 0.0
    for e in PUMPS:
        for w in (0.3, 0.8, 1.5, 3.0):
            k1, _, _, f1 = network(e, w)
            k2, _, _, f2 = network(e, -w)
            max_f, max_k = max(max_f, abs(f1 - f2)), max(max_k, abs(k1 - k2))
    return dict(max_fidelity_difference=max_f, max_gain_difference=max_k,
                tolerance=TOL, passed=max(max_f, max_k) <= TOL)


def critical_check():
    gain, nx, np, f = network(1.0, 0.0)
    approach = []
    for e, w in ((1.0, 1e-4), (1.0 - 1e-6, 0.0)):
        k, vx, vp, val = network(e, w)
        approach.append(dict(epsilon=e, omega=w, gain=k, variance_x=vx,
                             variance_p=vp, fidelity=val))
    passed = (gain == 1.0 and f == 1.0 and nx == 0.0 and np == 0.0
              and all(abs(v["gain"] - 1.0) <= 1e-3
                      and 1.0 - v["fidelity"] <= 1e-6 for v in approach))
    return dict(gain=gain, variance_x=nx, variance_p=np, fidelity=f,
                approach=approach, passed=passed)


def load_reference():
    if hashlib.sha256(REFERENCE.read_bytes()).hexdigest() != REF_SHA:
        raise ValueError("reference.csv SHA-256 mismatch")
    with REFERENCE.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def compare_vertices():
    rows, summary = [], {}
    for row in load_reference():
        if int(row["figure"]) != 6:
            continue
        e = float(row["epsilon"])
        x, y, lw = float(row["x"]), float(row["y"]), float(row["linewidth"])
        w = 12.0 * (x - X0) / (X1 - X0) - 6.0
        paper = 0.4 + (y - Y0) * YSCALE
        tol = YSCALE * lw / 2.0
        series = "classical" if e == 0.0 else "quantum"
        calc = 0.5 if series == "classical" else fidelity(e, w)
        delta = calc - paper
        item = dict(figure=6, epsilon=e, series=series, x=x, y=y, omega=w,
                    paper=paper, calculated=calc, delta=delta, tolerance=tol,
                    within=abs(delta) <= tol)
        rows.append(item)
        st = summary.setdefault(f"fig6_{series}",
                                dict(points=0, within=0, max_abs_delta=0.0))
        st["points"] += 1
        st["within"] += int(item["within"])
        st["max_abs_delta"] = max(st["max_abs_delta"], abs(delta))
    return rows, summary


def compare_peaks():
    rows = []
    for e, paper in zip(PUMPS, PEAKS):
        _, _, _, calc = network(e, 0.0)
        tol = 1e-9 if e == 1.0 else 0.005
        rows.append(dict(epsilon=e, paper=paper, calculated=calc,
                         delta=calc - paper, tolerance=tol,
                         within=abs(calc - paper) <= tol))
    return rows


def continuous_width(epsilon):
    lo, hi = 0.0, 1.0
    while fidelity(epsilon, hi) >= THRESHOLD:
        hi *= 2.0
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if fidelity(epsilon, mid) >= THRESHOLD:
            lo = mid
        else:
            hi = mid
    return lo + hi


def discrete_width(epsilon):
    n = 0
    while fidelity(epsilon, (n + 1) * STEP) >= THRESHOLD:
        n += 1
    return 2.0 * n * STEP


def compare_bandwidths():
    rows = []
    for e, paper in zip(PUMPS, WIDTHS):
        width, grid = continuous_width(e), discrete_width(e)
        rows.append(dict(epsilon=e, paper_width=paper, continuous_width=width,
                         continuous_delta=width - paper, tolerance=BW_TOL,
                         continuous_within=abs(width - paper) <= BW_TOL,
                         discrete_diagnostic_width=grid,
                         discrete_diagnostic_delta=grid - paper,
                         discrete_diagnostic_within=abs(grid - paper) <= BW_TOL))
    return rows


def evaluate():
    rows, figures = compare_vertices()
    peaks, bandwidths = compare_peaks(), compare_bandwidths()
    scattering, symmetry, critical = (scattering_check(), symmetry_check(),
                                      critical_check())
    checks = dict(
        scattering_identity=scattering["passed"],
        figure_6=all(r["within"] for r in rows),
        peaks=all(r["within"] for r in peaks),
        continuous_bandwidths=all(r["continuous_within"] for r in bandwidths),
        symmetry=symmetry["passed"],
        critical_limit=critical["passed"],
    )
    metrics = dict(
        experiment="broadband-network", paper_reproduced=False,
        scope="Fig. 6 independent four-mode lossless cavity network; Eqs. (27)-(35), (68)-(71)",
        reference_sha256=REF_SHA, scattering=scattering, figures=figures,
        symmetry=symmetry, critical=critical, peaks=peaks, bandwidths=bandwidths,
        summary=dict(
            vertices_within=sum(int(r["within"]) for r in rows),
            vertices_total=len(rows),
            peaks_within=sum(int(r["within"]) for r in peaks),
            peaks_total=len(peaks),
            continuous_bandwidths_within=sum(int(r["continuous_within"]) for r in bandwidths),
            bandwidths_total=len(bandwidths),
            discrete_diagnostic_within=sum(int(r["discrete_diagnostic_within"]) for r in bandwidths),
        ),
        diagnostic_only="step 0.1 scan separate; continuous judgment unchanged",
        checks=checks,
        limitations=[
            "Linear lossless cavity noise, four independent vacuum modes only.",
            "Common scattering phase absorbed by quadrature rotation.",
            "EPS vertices use half printed linewidth.",
            "Step 0.1 scan is post-hoc, not continuous bandwidth.",
        ],
    )
    return rows, metrics


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows, metrics = evaluate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_csv(args.output.parent / "comparison.csv", rows)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2,
                                      allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
