"""Offline cavity linewidth and teleportation comparison for quant-ph/9902030v2."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

REFERENCE = Path(__file__).resolve().parents[1] / "results/broadband-20261214/reference.csv"
BETA, ETA2, PUMP, SIDEBAND, FSR, FINESSE = 0.9, 0.97, 0.77, 1.1, 790, 180
TARGETS = (0.56, 0.453, 0.453, 0.815)
TOLERANCES = (0.005, 0.0005, 0.0005, 0.0005)
PUMPS = (0.1, 0.2, 0.4, 0.6, 1.0)


def quiet(epsilon, omega, beta):
    pole = 1 + epsilon - 1j * omega
    return abs(2 * beta / pole - 1)**2 + abs(2 * math.sqrt(beta * (1 - beta)) / pole)**2


def spectrum(figure, epsilon, omega):
    if not epsilon:
        return 0.5
    if figure == 7:
        return 1 / (quiet(epsilon, omega, BETA) + 1 / ETA2)
    noise = quiet(epsilon, omega, 1)
    if figure == 6:
        noise = 2 * noise / (1 + noise**2)
    return 1 / (1 + noise)


def bandwidth(figure, epsilon):
    q = 1 / 0.51 - 1
    ratio = q if figure == 5 else q / (1 + math.sqrt(1 - q*q))
    return 2 * math.sqrt(4 * epsilon / (1 - ratio) - (1 + epsilon)**2)


def compare():
    rows = []

    def add(group, metric, epsilon, omega, paper, value, tolerance):
        delta = value - paper
        rows.append(dict(group=group, metric=metric, epsilon=epsilon, omega=omega,
                         paper=paper, value=value, delta=delta, tolerance=tolerance,
                         passed=abs(delta) <= tolerance))

    width = FSR / FINESSE
    omega_total = 2 * SIDEBAND / width
    # Separate diagnostic: infer the field pole from a periodic Airy power
    # response at the same measured intensity FWHM (not a change to Eq. 62).
    log_loss = 2 * math.asinh(math.sin(math.pi / (2 * FINESSE)))
    pole_width = FSR * log_loss / math.pi
    cases = {}
    for name, total_width, epsilon, omega in (
        ("measured_total", width, PUMP, omega_total),
        ("output_only", width / BETA, PUMP, BETA * omega_total),
        ("wrong_inverse", width, PUMP, omega_total / BETA),
        ("output_only_pump_external", width / BETA, BETA * PUMP, BETA * omega_total),
        ("printed", width, PUMP, TARGETS[0]),
        ("airy_pole", pole_width, PUMP, 2 * SIDEBAND / pole_width),
    ):
        noise = quiet(epsilon, omega, BETA) + (1 - ETA2) / ETA2
        cases[name] = dict(total_fwhm_mhz=total_width, output_fwhm_mhz=BETA * total_width,
                           normalization_fwhm_mhz=2 * SIDEBAND / omega)
        for metric, paper, value, tolerance in zip(
            ("omega", "Vx", "Vp", "F"), TARGETS, (omega, 2*noise, 2*noise, 1/(1+noise)), TOLERANCES
        ):
            add(name, metric, epsilon, omega, paper, value, tolerance)

    # Intersect printed precision intervals in the monotone noise variable V/2.
    low = max((TARGETS[1] - TOLERANCES[1])/2, 1/(TARGETS[3] + TOLERANCES[3]) - 1)
    high = min((TARGETS[1] + TOLERANCES[1])/2, 1/(TARGETS[3] - TOLERANCES[3]) - 1)
    required = [math.sqrt(4 * PUMP * BETA / (1/ETA2 - n) - (1 + PUMP)**2)
                for n in (low, high)]
    joint = [max(required[0], 0.555), min(required[1], 0.565)]

    content = REFERENCE.read_bytes()
    if hashlib.sha256(content).hexdigest() != "e2daa4957a05e408cd9924de1883e600b6f32f380169210b83367c1ab3167ac6":
        raise ValueError("Unexpected archived EPS coordinates")
    yscale = 0.6 / (353.031 - 77.5353)
    for row in csv.DictReader(content.decode("ascii").splitlines()):
        figure, epsilon = int(row["figure"]), float(row["epsilon"])
        omega = 12 * (float(row["x"]) - 58.1023) / (391.537 - 58.1023) - 6
        paper = 0.4 + (float(row["y"]) - 77.5353) * yscale
        add(f"fig{figure}", "curve" if epsilon else "classical", epsilon, omega,
            paper, spectrum(figure, epsilon, omega), yscale * float(row["linewidth"]) / 2)
    for figure, peaks, widths in (
        (5, (0.6, 0.69, 0.84, 0.94, 1), (5.8, 8.6, 12.4, 15.2, 19.6)),
        (6, (0.52, 0.57, 0.74, 0.89, 1), (1.2, 2.6, 4.2, 5.2, 6.8)),
    ):
        for epsilon, peak, paper_width in zip(PUMPS, peaks, widths):
            tolerance = 1e-9 if peak == 1 else (0.05 if peak == 0.6 else 0.005)
            add(f"fig{figure}", "peak", epsilon, 0, peak, spectrum(figure, epsilon, 0), tolerance)
            calculated = bandwidth(figure, epsilon)
            add(f"fig{figure}", "bandwidth", epsilon, calculated / 2, paper_width, calculated, 0.05)
    return dict(inputs=dict(f_mhz=SIDEBAND, fsr_mhz=FSR, finesse=FINESSE, beta=BETA,
                            eta2=ETA2, epsilon=PUMP), joint_omega=joint, cases=cases, rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    output = parser.parse_args().output
    if output.name == "comparison.csv":
        parser.error("--output must differ from comparison.csv")
    result = compare()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    with output.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=result["rows"][0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["rows"])


if __name__ == "__main__":
    main()
