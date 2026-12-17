"""Conditional probabilities for Duan-Kimble complex superpositions."""

import argparse
import cmath
import csv
import itertools
import json
import math
from pathlib import Path

try:
    from duan_clicks import channel, fidelity, forward, norm2
except ModuleNotFoundError:
    from scripts.duan_clicks import channel, fidelity, forward, norm2

ARCHIVE = Path(__file__).resolve().parents[1] / "results/duan-20261214/states.csv"
TOL = 1e-10
NS = range(2, 11)


def poly_value(coeff, z):
    value = 0j
    for a in reversed(coeff):
        value = value * z + a
    return value


def roots(coeff):
    """Durand-Kerner roots for ascending coefficients; stdlib only."""
    scale = max(abs(a / coeff[-1]) for a in coeff[:-1])
    radius = 1.0 + scale
    degree = len(coeff) - 1
    z = [radius * cmath.exp(2j * math.pi * (k + 0.271) / degree) for k in range(degree)]
    for _ in range(4000):
        updated = []
        for k, x in enumerate(z):
            den = coeff[-1]
            for j, other in enumerate(z):
                if j != k:
                    den *= x - other
            updated.append(x - poly_value(coeff, x) / den)
        error = max(abs(a - b) for a, b in zip(updated, z))
        z = updated
        if error < 2e-14:
            break
    else:
        raise ArithmeticError("Durand-Kerner iteration did not converge")
    residual = max(abs(poly_value(coeff, x)) for x in z)
    if residual > TOL:
        raise ArithmeticError(f"root residual too large: {residual}")
    return z, residual


def multiply(a, b):
    out = [0j] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] += x * y
    return out


def target_coefficients(n):
    values = [(j + 1) * cmath.exp(1j * (0.37 * j + 0.19 * j * j)) for j in range(n + 1)]
    size = math.sqrt(sum(abs(x) ** 2 for x in values))
    return [x / size for x in values]


def design(target):
    n = len(target) - 1
    coeff = [
        target[k]
        * (1 / math.sqrt(math.factorial(n) * math.factorial(k) * math.factorial(n - k)))
        for k in range(n + 1)
    ]
    degree = max(k for k, x in enumerate(coeff) if abs(x) > 0)
    padded = [(0j, 1 + 0j)] * (n - degree)
    rs, residual = roots(coeff[: degree + 1]) if degree else ([], 0.0)
    factors = padded + [
        (1 / math.sqrt(1 + abs(r) ** 2), -r / math.sqrt(1 + abs(r) ** 2)) for r in rs
    ]
    rebuilt = [1 + 0j]
    for a, b in factors:
        rebuilt = multiply(rebuilt, [b, a])
    # Root factorization is defined up to a common complex scalar.
    q = sum(x.conjugate() * y for x, y in zip(rebuilt, coeff)) / sum(
        abs(x) ** 2 for x in rebuilt
    )
    reconstruction = max(abs(x - q * y) for x, y in zip(coeff, rebuilt))
    if reconstruction > TOL:
        raise ArithmeticError(f"polynomial reconstruction residual {reconstruction}")
    return factors, residual, reconstruction


def settings_for(factors):
    settings = []
    for a, b in factors:
        theta = math.atan2(abs(b), abs(a))
        phi = cmath.phase(-b) - cmath.phase(a)
        settings.append((theta, math.atan2(math.sin(phi), math.cos(phi))))
    return settings


def probabilities(n, settings, target):
    raw, fids = {}, {}
    for bits in itertools.product((0, 1), repeat=n):
        state = forward(n, [channel(*settings[m], bits[m]) for m in range(n)])
        raw[bits] = norm2(state)
        fids[bits] = fidelity(state, target)
    total = sum(raw.values())
    return {bits: p / total for bits, p in raw.items()}, fids, total


def one_case(n):
    target = target_coefficients(n)
    factors, root_residual, reconstruction = design(target)
    designed = settings_for(factors)
    # The phase convention in DUAN_COMPARISON is intentionally reported as-is.
    corrected = [(theta, -phi) for theta, phi in designed]
    fixed = (0,) * n
    pc, fc, tc = probabilities(n, designed, target)
    pp, fp, tp = probabilities(n, corrected, target)
    baseline, fb, tb = probabilities(n, [(0.0, 0.0)] * n, target)
    ghz_factors = [
        (1 / math.sqrt(2), -cmath.exp(1j * (2 * j + 1) * math.pi / n) / math.sqrt(2))
        for j in range(n)
    ]
    real, fr, tr = probabilities(n, settings_for(ghz_factors), target)
    real_own = [0j] * (n + 1)
    real_own[0] = real_own[n] = 1 / math.sqrt(2)
    _, fr_own, _ = probabilities(n, settings_for(ghz_factors), real_own)
    expected_total = (n + 1) * math.factorial(n) ** 2
    weight_error = max(abs(t / expected_total - 1) for t in (tc, tp, tb, tr))
    matching = [bits for bits in fp if abs(1 - fp[bits]) <= TOL]
    return {
        "total_weight_relative_error": weight_error,
        "phase_corrected_success_count": len(matching),
        "phase_corrected_success_probability": math.fsum(pp[x] for x in matching),
        "physical_all_h_probability": pc[fixed],
        "max_probability_difference_on_conjugation": max(
            abs(pp[x] - pc[x]) for x in pc
        ),
        "n": n,
        "paper_fidelity_target": 1.0,
        "physical_fidelity": fc[fixed],
        "physical_delta_from_paper": fc[fixed] - 1,
        "phase_corrected_fidelity": fp[fixed],
        "phase_corrected_delta_from_paper": fp[fixed] - 1,
        "conditional_preparation_probability": pp[fixed],
        "unrotated_dicke_baseline_probability": baseline[fixed],
        "delta_vs_unrotated": pp[fixed] - baseline[fixed],
        "real_ghz_probability": real[fixed],
        "delta_vs_real_ghz": pp[fixed] - real[fixed],
        "real_ghz_target_fidelity": fr_own[fixed],
        "real_ghz_fidelity_to_complex_target": fr[fixed],
        "physical_probability_total": sum(pc.values()),
        "phase_corrected_probability_total": sum(pp.values()),
        "root_residual": root_residual,
        "polynomial_reconstruction_residual": reconstruction,
        "enumerated_records": 2**n,
        "conditional_emission_model_total_weight": tc,
    }


def build():
    rows = [one_case(n) for n in NS]
    with ARCHIVE.open(newline="") as stream:
        ref = {int(r["n"]): r for r in csv.DictReader(stream) if r["kind"] == "complex"}
    if set(ref) != set(NS):
        raise ValueError("incomplete archived phase comparison")
    for r in rows:
        old = ref[r["n"]]
        r["physical_delta_vs_archive"] = r["physical_fidelity"] - float(
            old["physical0"]
        )
        r["corrected_delta_vs_archive"] = r["phase_corrected_fidelity"] - float(
            old["corrected0"]
        )
    max_root = max(r["root_residual"] for r in rows)
    max_rebuild = max(r["polynomial_reconstruction_residual"] for r in rows)
    max_norm = max(abs(r["physical_probability_total"] - 1) for r in rows)
    checks = {
        "all_phase_reference_matches": all(
            max(
                abs(r["physical_delta_vs_archive"]),
                abs(r["corrected_delta_vs_archive"]),
            )
            <= TOL
            for r in rows
        ),
        "emission_weight_sum": all(
            r["total_weight_relative_error"] <= TOL for r in rows
        ),
        "per_record_probability_preserved": all(
            r["max_probability_difference_on_conjugation"] <= TOL for r in rows
        ),
        "all_2_to_10": len(rows) == 9,
        "root_reconstruction": max(max_root, max_rebuild) <= TOL,
        "normalized_conditional_probabilities": max_norm <= TOL,
        "all_h_fidelity_phase_corrected": max(
            abs(r["phase_corrected_delta_from_paper"]) for r in rows
        )
        <= TOL,
    }
    return {
        "title": "Duan-Kimble Eqs. (5)-(6): conditional probability for complex superpositions",
        "paper": "L.-M. Duan and H. J. Kimble, PRL 90, 253601 (2003), pp. 3-4, Eqs. (5)-(6), arXiv:quant-ph/0301164v1",
        "scope": "Conditional on one photon from each of N pulses; lossless uniform symmetric model; probabilities are not absolute source success rates.",
        "target": "normalized coefficients (j+1) exp[i(0.37j+0.19j^2)], j=0..N",
        "tolerance": TOL,
        "inputs": [
            "scripts/duan_clicks.py",
            str(ARCHIVE.relative_to(ARCHIVE.parents[2])),
        ],
        "rows": rows,
        "max_root_residual": max_root,
        "max_polynomial_reconstruction_residual": max_rebuild,
        "max_probability_normalization_error": max_norm,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "limitations": [
            "No absolute photon-generation probability, losses, detector errors, or nonuniform coupling.",
            "The paper gives target fidelity 1 but no numeric success probability for these exact complex targets.",
            "The existing physical phase convention is preserved; the phase-reversed result is reported separately.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    output = parser.parse_args().output
    output.parent.mkdir(parents=True, exist_ok=True)
    result = build()
    output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(result["rows"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(result["rows"])


if __name__ == "__main__":
    main()
