"""Independent cavity simulation for broadband teleportation Figs. 5 and 7."""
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
PUMPS = (0.0, 0.1, 0.2, 0.4, 0.6, 0.8, 1.0)
OMEGAS = (-5.0, -2.0, -1.0, -0.3, 0.0, 0.3, 1.0, 2.0, 5.0)
LOSS_BETAS = (0.2, 0.5, 0.9)
TOL = 1e-12


def _check(epsilon, omega, beta, eta2=1.0):
    if not all(isinstance(x, (int, float)) and math.isfinite(x)
               for x in (epsilon, omega, beta, eta2)):
        raise ValueError("parameters must be finite numbers")
    if not 0.0 <= epsilon <= 1.0 or not 0.0 < beta <= 1.0 or not 0.0 < eta2 <= 1.0:
        raise ValueError("epsilon, beta or eta2 out of range")


def _linear_solve(epsilon, omega, rhs1, rhs2):
    s = 1.0 - 1j * omega
    a, b, c, d = s, -epsilon, -epsilon, s
    det = a * d - b * c
    if abs(det) < 1e-15:
        raise ZeroDivisionError("critical point: use squeezed eigenchannel")
    return (d * rhs1 - b * rhs2) / det, (-c * rhs1 + a * rhs2) / det


def scattering(epsilon, omega, beta=1.0):
    """Return rows of the two-output/four-input Bogoliubov matrix S."""
    _check(epsilon, omega, beta)
    gamma, rho = 2.0 * beta, 2.0 * (1.0 - beta)
    sg, sr = math.sqrt(gamma), math.sqrt(rho)

    def output(r1, r2, subtract):
        a1, a2 = _linear_solve(epsilon, omega, r1, r2)
        return sg * a1 - subtract[0], sg * a2 - subtract[1]

    b1 = output(sg, 0.0, (1.0, 0.0))
    c1 = output(sr, 0.0, (0.0, 0.0))
    b2 = output(0.0, sg, (0.0, 1.0))
    c2 = output(0.0, sr, (0.0, 0.0))
    return ((b1[0], c1[0], b2[0], c2[0]),
            (b1[1], c1[1], b2[1], c2[1]))


def squeezed_coefficients(epsilon, omega, beta=1.0):
    """Coefficients of the squeezed output combination; only this channel at criticality."""
    _check(epsilon, omega, beta)
    gamma, rho = 2.0 * beta, 2.0 * (1.0 - beta)
    if epsilon == 1.0 and omega == 0.0:
        denominator = 2.0
        return (gamma - denominator) / denominator, math.sqrt(gamma * rho) / denominator
    s_matrix = scattering(epsilon, omega, beta)
    return s_matrix[0][0] - s_matrix[0][2], s_matrix[0][1] - s_matrix[0][3]


def lossless_eq29(epsilon, omega):
    """Eq. (29) with gamma=2, kappa=epsilon, Omega=omega."""
    denominator = (1.0 - 1j * omega) ** 2 - epsilon * epsilon
    return ((epsilon * epsilon + 1.0 + omega * omega) / denominator,
            2.0 * epsilon / denominator)


def commutation_error(epsilon, omega, beta):
    """Max absolute error of S diag(1,1,-1,-1) Sdagger = diag(1,-1)."""
    s_matrix = scattering(epsilon, omega, beta)
    signs = (1.0, 1.0, -1.0, -1.0)
    c00 = sum(signs[k] * abs(s_matrix[0][k]) ** 2 for k in range(4))
    c11 = sum(signs[k] * abs(s_matrix[1][k]) ** 2 for k in range(4))
    c01 = sum(signs[k] * s_matrix[0][k] * s_matrix[1][k].conjugate() for k in range(4))
    c10 = sum(signs[k] * s_matrix[1][k] * s_matrix[0][k].conjugate() for k in range(4))
    return max(abs(c00 - 1.0), abs(c11 + 1.0), abs(c01), abs(c10))


def variance_fidelity(epsilon, omega, beta=1.0, eta2=1.0):
    _check(epsilon, omega, beta, eta2)
    u, v = squeezed_coefficients(epsilon, omega, beta)
    loss = (1.0 - eta2) / eta2
    variance = 2.0 * (abs(u) ** 2 + abs(v) ** 2 + loss)
    return variance, 1.0 / (1.0 + 0.5 * variance)


def fidelity(epsilon, omega, beta=1.0, eta2=1.0):
    return variance_fidelity(epsilon, omega, beta, eta2)[1]


def load_reference():
    if hashlib.sha256(REFERENCE.read_bytes()).hexdigest() != REF_SHA:
        raise ValueError("reference.csv SHA-256 mismatch")
    with REFERENCE.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def compare_figures():
    rows = []
    summary = {}
    for row in load_reference():
        figure = int(row["figure"])
        if figure not in (5, 7):
            continue
        epsilon = float(row["epsilon"])
        x, y, linewidth = float(row["x"]), float(row["y"]), float(row["linewidth"])
        omega = 12.0 * (x - X0) / (X1 - X0) - 6.0
        paper = 0.4 + (y - Y0) * YSCALE
        tolerance = YSCALE * linewidth / 2.0
        series = "classical" if epsilon == 0.0 else "quantum"
        if series == "classical":
            calculated = 0.5
        else:
            beta, eta2 = (0.9, 0.97) if figure == 7 else (1.0, 1.0)
            calculated = fidelity(epsilon, omega, beta, eta2)
        delta = calculated - paper
        item = dict(figure=figure, epsilon=epsilon, series=series, x=x, y=y,
                    omega=omega, paper=paper, calculated=calculated, delta=delta,
                    tolerance=tolerance, within=abs(delta) <= tolerance)
        rows.append(item)
        key = f"fig{figure}_{series}"
        stats = summary.setdefault(key, dict(points=0, within=0, max_abs_delta=0.0))
        stats["points"] += 1
        stats["within"] += int(item["within"])
        stats["max_abs_delta"] = max(stats["max_abs_delta"], abs(delta))
    return rows, summary


def evaluate():
    max_coefficient_error = 0.0
    coefficient_count = 0
    for epsilon in PUMPS:
        for omega in OMEGAS:
            if epsilon == 1.0 and omega == 0.0:
                continue
            s_matrix = scattering(epsilon, omega, 1.0)
            g29, g_small = lossless_eq29(epsilon, omega)
            errors = (abs(s_matrix[0][0] - g29), abs(s_matrix[0][2] - g_small),
                      abs(s_matrix[1][0] - g_small), abs(s_matrix[1][2] - g29))
            max_coefficient_error = max(max_coefficient_error, *errors)
            coefficient_count += 1
    max_commutation_error = 0.0
    commutation_count = 0
    for beta in LOSS_BETAS:
        for epsilon in PUMPS:
            for omega in OMEGAS:
                if epsilon == 1.0 and omega == 0.0:
                    continue
                max_commutation_error = max(
                    max_commutation_error, commutation_error(epsilon, omega, beta))
                commutation_count += 1
    rows, figures = compare_figures()
    critical5 = variance_fidelity(1.0, 0.0, 1.0, 1.0)
    critical7 = variance_fidelity(1.0, 0.0, 0.9, 0.97)
    critical7_expected = 1.0 / (2.0 - 0.9 + 0.03 / 0.97)
    text_omega = 0.56
    mhz_omega = 2.0 * 1.1 * 180.0 / 790.0
    v_text, f_text = variance_fidelity(0.77, text_omega, 0.9, 0.97)
    v_mhz, f_mhz = variance_fidelity(0.77, mhz_omega, 0.9, 0.97)
    checks = dict(
        lossless_eq29=max_coefficient_error <= TOL,
        lossy_commutation=max_commutation_error <= TOL,
        figures_5_7=all(r["within"] for r in rows),
        critical=(abs(critical5[1] - 1.0) <= TOL
                  and abs(critical7[1] - critical7_expected) <= TOL),
        eq62_conversion=abs(mhz_omega - text_omega) <= 0.005,
        eq62_printed_values=(abs(v_text - 0.453) <= 0.0005
                             and abs(f_text - 0.815) <= 0.0005),
    )
    metrics = dict(
        experiment="broadband-cavity", paper_reproduced=False,
        scope="Fig. 4 cavity to Figs. 5/7; Eqs. (27)-(35), (62), (74)-(78)",
        reference_sha256=REF_SHA,
        lossless_eq29=dict(max_abs_error=max_coefficient_error, tolerance=TOL,
                           samples=coefficient_count, passed=checks["lossless_eq29"]),
        lossy_commutation=dict(max_abs_error=max_commutation_error, tolerance=TOL,
                               samples=commutation_count, passed=checks["lossy_commutation"],
                               expected="diag(1,-1); exact critical point excluded"),
        figures=figures,
        critical=dict(fig5_variance=critical5[0], fig5_fidelity=critical5[1],
                      fig7_variance=critical7[0], fig7_fidelity=critical7[1],
                      fig7_expected=critical7_expected, passed=checks["critical"]),
        eq62=dict(pump=0.77, beta=0.9, eta2=0.97, text_omega=text_omega,
                  mhz_omega=mhz_omega, omega_delta=mhz_omega - text_omega,
                  omega_tolerance=0.005, omega_within=checks["eq62_conversion"],
                  text_variance=v_text, text_fidelity=f_text,
                  mhz_variance=v_mhz, mhz_fidelity=f_mhz,
                  frequency_sets_fidelity_delta=f_mhz - f_text,
                  printed_variance=0.453, printed_fidelity=0.815,
                  printed_tolerance=0.0005),
        bandwidth_reassessment="not performed; retain prior continuous-root judgment",
        checks=checks,
        limitations=[
            "Only Figs. 5 and 7; entanglement-swapping Fig. 6 is outside this scope.",
            "Linear cavity noise with independent vacuum and detection inefficiency only.",
            "Digitized EPS coordinates are compared within half the printed linewidth.",
            "Discrete scan diagnostics do not override the continuous bandwidth judgment.",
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
