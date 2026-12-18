"""Finite zero-rate length scan on fixed-qz asymmetric bit-flip paths."""

import argparse
import csv
import json
import math
from pathlib import Path

import smith_asymptotic as asymptotic

QZS = (0.01, 0.005)
M_MAX = 256
BISECTIONS = 45


def rate(qz, m, qx):
    phase = (1 - (1 - 2 * qz) ** m) / 2
    return (1 - asymptotic.hx(m, qx) - asymptotic.h2(phase)) / m


def solve_zero(qz, m, hashing_qx):
    """Solve the upper crossing between hashing_qx and the symmetric point."""
    lo, hi = hashing_qx, 0.5
    if rate(qz, m, lo) < -2e-14 or rate(qz, m, hi) > 2e-14:
        raise ValueError("root not bracketed")
    for _ in range(BISECTIONS):
        mid = (lo + hi) / 2
        if rate(qz, m, mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def calculate(qzs=QZS, m_max=M_MAX):
    scans, summaries = [], []
    for qz in qzs:
        hashing_qx = asymptotic.solve_qx(qz)
        rows = []
        for m in range(1, m_max + 1):
            qx_zero = solve_zero(qz, m, hashing_qx)
            rows.append(
                {
                    "qz": qz,
                    "m": m,
                    "hashing_qx": hashing_qx,
                    "zero_rate_qx": qx_zero,
                    "rate_at_root": rate(qz, m, qx_zero),
                    "qx_span": qx_zero - hashing_qx,
                }
            )
        winner = max(rows, key=lambda row: (row["zero_rate_qx"], -row["m"]))
        # Reuse fixed-qz hashing-boundary results already archived for the other
        # three length-selection criteria; do not recompute or reinterpret them.
        archive = (
            Path(__file__).resolve().parents[1]
            / "results/smith-asymptotic-20261217/metrics.json"
        )
        archived = next(
            r for r in json.loads(archive.read_text())["results"] if r["qz"] == qz
        )
        if abs(archived["qx"] - hashing_qx) > 1e-13:
            raise ValueError("changed hashing point")
        candidate_m = winner["m"]
        references = {
            "one_over_qz": round(1 / qz),
            "hashing_entropy_minimum": archived["entropy_min_m"],
            "hashing_per_bit_rate_maximum": archived["maximum_rate_m"],
        }
        length_comparisons = {}
        for label, ref_m in references.items():
            candidate_h = asymptotic.hx(candidate_m, hashing_qx) + asymptotic.h2(
                (1 - (1 - 2 * qz) ** candidate_m) / 2
            )
            ref_h = asymptotic.hx(ref_m, hashing_qx) + asymptotic.h2(
                (1 - (1 - 2 * qz) ** ref_m) / 2
            )
            candidate_r = (1 - candidate_h) / candidate_m
            ref_r = (1 - ref_h) / ref_m
            length_comparisons[label] = {
                "reference_m": ref_m,
                "candidate_m_minus_reference_m": candidate_m - ref_m,
                "conditional_entropy_at_hashing_candidate_m": candidate_h,
                "conditional_entropy_at_hashing_reference_m": ref_h,
                "candidate_minus_reference_conditional_entropy": candidate_h - ref_h,
                "rate_at_hashing_candidate_m": candidate_r,
                "rate_at_hashing_reference_m": ref_r,
                "candidate_minus_reference_rate": candidate_r - ref_r,
            }
        scans.extend(rows)
        summaries.append(
            {
                "qz": qz,
                "hashing_qx": hashing_qx,
                "m_min": 1,
                "m_max": m_max,
                "lengths_scanned": len(rows),
                "best_threshold_m": winner["m"],
                "best_threshold_qx": winner["zero_rate_qx"],
                "best_threshold_qx_minus_hashing_qx": winner["zero_rate_qx"]
                - hashing_qx,
                "zero_rate_residual": winner["rate_at_root"],
                "comparison_to_archived_hashing_point": archived,
                "length_comparisons_at_hashing_point": length_comparisons,
                "finite_scan_only": True,
            }
        )
    return {
        "paper": "Smith & Smolin, arXiv:quant-ph/0604107v2 p.3",
        "source": "https://arxiv.org/pdf/quant-ph/0604107v2#page=3",
        "model": "Independent bit and phase flips: px=qx(1-qz), py=qx*qz, pz=qz(1-qx); qz fixed, qx varied. Z repetition-code signed rate is [1-H_X(m,qx)-h2((1-(1-2qz)^m)/2)]/m, with H_X from smith_asymptotic.hx.",
        "primary_metric": "For each integer m, the upper qx root of the signed per-physical-bit rate on [hashing_qx, 0.5]; select the m with greatest root.",
        "baseline": "Hashing boundary h2(qx)+h2(qz)=1. Archived comparisons are the hashing-point 1/qz length, conditional-entropy minimizer, and maximum-rate length from smith-asymptotic-20261217/metrics.json.",
        "budget": {
            "qz": list(qzs),
            "m": f"1..{m_max}",
            "bisections_per_root": BISECTIONS,
            "roots": len(qzs) * m_max,
            "training": 0,
            "sampling": 0,
        },
        "selection": "Choose the highest qx zero-rate root among every scanned integer m; ties choose the smaller m. No extrapolation beyond m_max.",
        "numerical_tolerance": "45 bisections; bracket width is (0.5-hashing_qx)/2^45. The calculated residual is reported and is not an independently specified paper tolerance.",
        "results": summaries,
        "roots": scans,
        "paper_reports_specific_length": False,
        "scope_limit": "Finite local fixed-qz paths, qz=.01,.005 and m=1..256. No global-in-m claim and no identification with Fig. 1 fixed qx/qz=9 scan.",
    }


def write(output, data):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        fields = list(data["roots"][0])
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(data["roots"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    write(args.output, calculate())
