"""Enumerate uncorrected accepted records for endpoint Dicke superpositions."""

from __future__ import annotations

import argparse
import cmath
import csv
import importlib.util
import json
import math
from pathlib import Path

TOL = 1e-10
HERE = Path(__file__).resolve().parent
_SPEC = importlib.util.spec_from_file_location("duan_clicks", HERE / "duan_clicks.py")
_DK = importlib.util.module_from_spec(_SPEC)
assert _SPEC and _SPEC.loader
_SPEC.loader.exec_module(_DK)


def target_endpoint(n: int, ratio: float) -> list[complex]:
    """(D_0 + ratio*D_N)/sqrt(1+ratio^2), symmetric-basis amplitudes."""
    v = [0j] * (n + 1)
    v[0] = 1 / math.sqrt(1 + ratio * ratio)
    v[n] = ratio / math.sqrt(1 + ratio * ratio)
    return v


def polynomial_factors(n: int, ratio: float) -> list[tuple[complex, complex]]:
    """Normalized factors of 1 + ratio*x**n; each root has multiplicity one."""
    # Roots satisfy x**n = -1/ratio. Product(1 - x/root) = 1 + ratio*x**n.
    rho = ratio ** (-1.0 / n)
    factors = []
    for j in range(n):
        root = rho * cmath.exp(1j * (2 * j + 1) * math.pi / n)
        b = -1 / root
        scale = math.sqrt(1 + abs(b) ** 2)
        factors.append((1 / scale, b / scale))
    return factors


def settings_from_factors(
    factors: list[tuple[complex, complex]],
) -> list[tuple[float, float]]:
    settings = []
    for a, b in factors:
        # forward increments k with the first coefficient. A polynomial
        # a+b*x therefore needs the physical row (b,a), up to phase.
        theta = math.atan2(abs(a), abs(b))
        # Physical h row is (cos(theta), -sin(theta)*exp(-i*phi)).
        phi = cmath.phase(-b)
        settings.append((theta, math.atan2(math.sin(phi), math.cos(phi))))
    return settings


def enumerate_target(n: int, ratio: float) -> dict:
    settings = settings_from_factors(polynomial_factors(n, ratio))
    target = target_endpoint(n, ratio)
    summary, probs, fids = _DK.evaluate(n, settings, target)
    accepted = [bits for bits, f in fids.items() if abs(1.0 - f) <= TOL]
    success = sum(probs[b] for b in accepted)
    fixed = (0,) * n
    return {
        "accepted_count": len(accepted),
        "accepted_records": [
            "".join("h" if bit == 0 else "v" for bit in b) for b in accepted
        ],
        "success_probability": success,
        "fixed_h_probability": probs[fixed],
        "fixed_h_fidelity": fids[fixed],
        "max_fidelity": summary["max_fidelity"],
        "total_probability": summary["total_prob"],
        "classification_error": max(
            (abs(fids[b] - 1.0) for b in accepted), default=0.0
        ),
    }


def baseline(n: int, ratio: float) -> dict:
    target = target_endpoint(n, ratio)
    summary, probs, fids = _DK.evaluate(n, [(0.0, 0.0)] * n, target)
    return {
        "fixed_h_probability": probs[(0,) * n],
        "max_fidelity": summary["max_fidelity"],
        "accepted_count": summary["success_count"],
        "success_probability": summary["aggregate_prob"],
        "total_probability": summary["total_prob"],
    }


def build() -> dict:
    rows = []
    for n in range(2, 13):
        ghz = enumerate_target(n, 1.0)
        unequal = enumerate_target(n, 2.0)
        expected_ghz = (2.0 ** (n // 2) if n % 2 == 0 else 1) * 2.0 ** (1 - n) / (n + 1)
        expected_unequal = 5.0 / ((n + 1) * (1 + 2.0 ** (2.0 / n)) ** n)
        rows.append(
            {
                "n": n,
                "ghz": ghz,
                "unequal_D0_plus_2DN": unequal,
                "dicke_baseline_ghz": baseline(n, 1.0),
                "dicke_baseline_unequal": baseline(n, 2.0),
                "ghz_formula_success_probability": expected_ghz,
                "ghz_formula_absolute_error": abs(
                    ghz["success_probability"] - expected_ghz
                ),
                "unequal_formula_success_probability": expected_unequal,
                "unequal_formula_absolute_error": abs(
                    unequal["success_probability"] - expected_unequal
                ),
                "ghz_predicted_fixed_h": 2.0 ** (1 - n) / (n + 1),
                "dicke_predicted_fixed_h": 1.0 / (n + 1),
            }
        )
    maxima = {
        "ghz_formula_absolute_error": max(
            r["ghz_formula_absolute_error"] for r in rows
        ),
        "unequal_formula_absolute_error": max(
            r["unequal_formula_absolute_error"] for r in rows
        ),
        "ghz_total_probability_error": max(
            abs(r["ghz"]["total_probability"] - 1) for r in rows
        ),
        "unequal_total_probability_error": max(
            abs(r["unequal_D0_plus_2DN"]["total_probability"] - 1) for r in rows
        ),
        "baseline_fixed_probability_error": max(
            max(
                abs(r["dicke_baseline_ghz"]["fixed_h_probability"] - 1 / (r["n"] + 1)),
                abs(
                    r["dicke_baseline_unequal"]["fixed_h_probability"]
                    - 1 / (r["n"] + 1)
                ),
            )
            for r in rows
        ),
    }
    return {
        "paper": "Duan & Kimble, PRL 90, 253601 (2003), Eqs. (5)-(6)",
        "scope": "conditional on one photon from each of N pulses; uniform lossless coupling; not absolute success rate",
        "tolerance": TOL,
        "n_range": [2, 12],
        "derivation": {
            "target_polynomial": "1 + r*x^N",
            "root_multiplicity": "N distinct simple roots for r != 0",
            "root_radius": "r^(-1/N)",
            "record_complement": "Each pulse selects one of two orthogonal output rows; for unequal endpoint amplitudes the row magnitudes change, lifting GHZ record degeneracy.",
            "ghz_acceptance": "odd N: only h^N; even N: 2^(N/2) records",
            "ghz_success_probability": "2^(1-N)*c_N/(N+1), c_N=1 for odd N and 2^(N/2) for even N",
            "unequal_acceptance": "r=2: only h^N for every N",
            "unequal_success_probability": "5/((N+1)*(1+2^(2/N))^N)",
        },
        "maxima": maxima,
        "all_checks_passed": max(maxima.values()) <= TOL,
        "rows": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    out = parser.parse_args().output
    out.parent.mkdir(parents=True, exist_ok=True)
    result = build()
    out.write_text(
        json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    fields = [
        "n",
        "target",
        "accepted_count",
        "success_probability",
        "formula_success_probability",
        "formula_absolute_error",
        "fixed_h_probability",
        "max_fidelity",
        "baseline_success_probability",
        "baseline_fixed_h_probability",
        "baseline_max_fidelity",
        "accepted_records",
    ]
    with out.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in result["rows"]:
            for key, label in (
                ("ghz", "GHZ"),
                ("unequal_D0_plus_2DN", "(D0+2DN)/sqrt(5)"),
            ):
                item = row[key]
                ref = row[
                    "dicke_baseline_ghz" if key == "ghz" else "dicke_baseline_unequal"
                ]
                writer.writerow(
                    {
                        "n": row["n"],
                        "target": label,
                        "accepted_count": item["accepted_count"],
                        "success_probability": item["success_probability"],
                        "formula_success_probability": row[
                            "ghz_formula_success_probability"
                            if key == "ghz"
                            else "unequal_formula_success_probability"
                        ],
                        "formula_absolute_error": row[
                            "ghz_formula_absolute_error"
                            if key == "ghz"
                            else "unequal_formula_absolute_error"
                        ],
                        "fixed_h_probability": item["fixed_h_probability"],
                        "max_fidelity": item["max_fidelity"],
                        "baseline_success_probability": ref["success_probability"],
                        "baseline_fixed_h_probability": ref["fixed_h_probability"],
                        "baseline_max_fidelity": ref["max_fidelity"],
                        "accepted_records": ";".join(item["accepted_records"]),
                    }
                )


if __name__ == "__main__":
    main()
