#!/usr/bin/env python3
"""Zhang et al., PRA 67 033802 (2003), Eqs. (2), (4), (7).

Pure standard library; vacuum quadrature variance = 1. Visibilities are
amplitudes, alpha is a power efficiency, and reflectivity is r_B squared.
"""
import argparse
from dataclasses import asdict, dataclass, replace
import json
import math
from pathlib import Path
import sys


def linear(db):
    return 10.0 ** (db / 10.0)


def decibels(variance):
    return 10.0 * math.log10(variance)


@dataclass(frozen=True)
class Optics:
    xi1: float = 0.985
    xi2: float = 0.990
    xi3: float = 0.990
    xi4: float = 0.980
    xi5: float = 0.975
    alpha_ax: float = 0.988
    alpha_ap: float = 0.988
    alpha_v: float = 0.988
    reflectivity: float = 0.99

    def __post_init__(self):
        for name, value in asdict(self).items():
            if not math.isfinite(value) or not 0 < value <= 1:
                raise ValueError(f"{name} must be finite and in (0, 1]")


IDEAL = Optics(*([1.0] * 9))
FIGURES = Optics(xi1=.986, xi2=.995, xi3=.995, xi4=.988, xi5=.985)


def victor_variance(squeezed, antisqueezed, optics, gain=1.0, quadrature="x"):
    """Eq. (4); gain is normalized at Victor, not bare electronic gain."""
    if quadrature not in ("x", "p"):
        raise ValueError("quadrature must be x or p")
    if not all(math.isfinite(v) and v > 0 for v in (squeezed, antisqueezed)):
        raise ValueError("variances must be positive and finite")
    if not math.isfinite(gain):
        raise ValueError("gain must be finite")
    xi_a, alpha_a = ((optics.xi2, optics.alpha_ax) if quadrature == "x"
                     else (optics.xi3, optics.alpha_ap))
    b = math.sqrt(optics.reflectivity) * optics.xi4 * optics.xi5 * math.sqrt(optics.alpha_v)
    a = gain * optics.xi1
    return (1 - b*b - a*a + 2*gain*gain/(xi_a*xi_a*alpha_a)
            + squeezed/2*(a+b)**2 + antisqueezed/2*(a-b)**2)


def alice_variance(squeezed, antisqueezed, optics, quadrature="x"):
    """Eq. (7), coherent input."""
    if quadrature not in ("x", "p"):
        raise ValueError("quadrature must be x or p")
    xi_a, alpha_a = ((optics.xi2, optics.alpha_ax) if quadrature == "x"
                     else (optics.xi3, optics.alpha_ap))
    return 1 + (squeezed + antisqueezed - 2)/4 * optics.xi1**2 * xi_a**2 * alpha_a


def fidelity(vx, vp):
    """Eqs. (2)–(3), matched coherent means (unity normalized gains)."""
    if not all(math.isfinite(v) and v > 0 for v in (vx, vp)):
        raise ValueError("variances must be positive and finite")
    return 2 / math.sqrt((1 + vx) * (1 + vp))


def evaluate(squeezed_db, antisqueezed_db, optics):
    s, a = linear(squeezed_db), linear(antisqueezed_db)
    vx = victor_variance(s, a, optics, quadrature="x")
    vp = victor_variance(s, a, optics, quadrature="p")
    return {"variance_x": vx, "variance_p": vp,
            "noise_x_db": decibels(vx), "noise_p_db": decibels(vp),
            "alice_x_db": decibels(alice_variance(s, a, optics)),
            "fidelity": fidelity(vx, vp)}


def metrics():
    actual = Optics()
    bob = replace(actual, xi5=1., alpha_v=1.)
    predicted = evaluate(-3.97, 7., bob)
    detected = evaluate(-3.97, 7., actual)
    # These are equation evaluations at published noise values, not new data.
    measured = fidelity(linear(3.54), linear(3.54))
    corrected = fidelity(linear(3.47), linear(3.47))
    points = []
    for db in range(0, 11, 2):
        for label, optics in (("ideal", IDEAL), ("nonideal", FIGURES)):
            points.append({"squeezing_db": db, "condition": label,
                           **evaluate(-db, db, optics)})
    visibility = []
    for db in (0, 2, 3, 4, 5):
        for xi in (.90, .92, .94, .96, .98, 1.):
            optics = Optics(xi1=xi, xi2=xi, xi3=xi, xi4=xi, xi5=xi)
            visibility.append({"squeezing_db": db, "visibility": xi,
                               **evaluate(-db, db, optics)})
    return {
        "source_id": "kimble-publication-bvfk2-97t92",
        "doi": "10.1103/PhysRevA.67.033802",
        "model": "Eqs. (2)-(7); Gaussian; zero phase offsets; unity normalized gains",
        "budget": {"training_steps": 0, "sampling": "deterministic algebra", "selection": "all preset points"},
        "inputs": {"squeezed_db": -3.97, "antisqueezed_db": 7.,
                   "experimental_optics": asdict(actual), "bob_reference_optics": asdict(bob),
                   "figure_2_3_nonideal_optics": asdict(FIGURES),
                   "figure_2_3_ideal_optics": asdict(IDEAL)},
        "prediction_bob_reference": predicted,
        "prediction_victor_reference": detected,
        "comparison": {"paper_fidelity": .69, "fidelity_delta": predicted["fidelity"]-.69,
                       "fidelity_tolerance": .005, "paper_noise_db": 2.82,
                       "noise_delta_db": predicted["noise_x_db"]-2.82,
                       "noise_tolerance_db": .005,
                       "passed": abs(predicted["fidelity"]-.69) <= .005 and abs(predicted["noise_x_db"]-2.82) <= .005},
        "experimental_offline_conversion": {
            "measured_noise_db": 3.54, "fidelity": measured, "paper_fidelity": .61,
            "delta": measured-.61, "paper_uncertainty": .02,
            "corrected_noise_db": 3.47, "corrected_fidelity": corrected,
            "paper_corrected_fidelity": .62, "corrected_delta": corrected-.62,
            "scope": "published aggregate noise conversion only; no raw experimental records"},
        "classical_ideal": evaluate(0, 0, IDEAL),
        "figure_2_3_points": points,
        "figure_4_points": visibility,
        "limitations": [
            "Bob reference sets ideal Victor and renormalizes gain; not inverse loss at fixed electronic gain",
            "EPR -3.97/+7.0 dB taken from paper; detector back-propagation not independently reconstructed",
            "Figure points assume equal squeezing/antisqueezing dB; no digitized author arrays",
            "No phase fluctuations, frequency dependent electronic gains, or EOM cross coupling",
            "No claim to full paper simulation completion"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="JSON path, or - for stdout")
    args = parser.parse_args()
    result = metrics()
    payload = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if str(args.output) == "-":
        sys.stdout.write(payload)
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
        print(json.dumps(result["comparison"], ensure_ascii=False))


if __name__ == "__main__":
    main()
