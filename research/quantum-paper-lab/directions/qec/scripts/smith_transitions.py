"""Locate Smith--Smolin Fig. 1 optimal repetition-length transitions."""

import argparse
import csv
import json
from functools import lru_cache
from pathlib import Path

import smith_rates as rates

MS = range(1, rates.MAX_M + 1)
RATIOS = ("qz_over_qx_9", "qx_over_qz_9")
SCAN_POINTS = 501
DENSE_POINTS = 50_001


def analyze(ratio):
    @lru_cache(maxsize=65536)
    def value(m, p):
        return rates.repetition_rate(m, p, ratio)

    def winner(p):
        return max(MS, key=lambda m: (value(m, p), m))

    scan = [0.30 * i / (SCAN_POINTS - 1) for i in range(SCAN_POINTS)]
    winners = [winner(p) for p in scan]
    # The coarse scan supplies candidate intervals. Check neighboring m pairs
    # within them as well, so multiple closely spaced switches are not merged.
    pairs = {(a, b) for a, b in zip(winners, winners[1:]) if a != b}
    pairs.update((m, m + 1) for m in range(1, rates.MAX_M))
    candidates = []
    for lo, hi in zip(scan, scan[1:]):
        for a, b in pairs:
            if (value(a, lo) - value(b, lo)) * (value(a, hi) - value(b, hi)) < 0:
                candidates.append((lo, hi, a, b))

    threshold = rates.bisect_zero(lambda x: max(value(m, x) for m in MS))
    switches = []
    for lo, hi, before, after in candidates:
        fn = lambda p: value(before, p) - value(after, p)
        if fn(lo) * fn(hi) > 0:
            continue
        for _ in range(rates.ROOT_ITERATIONS):
            mid = (lo + hi) / 2
            if (fn(mid) > 0) == (fn(lo) > 0):
                lo = mid
            else:
                hi = mid
        p = (lo + hi) / 2
        if p >= threshold - 1e-10:
            continue
        left, right = p - 1e-8, p + 1e-8
        vl, vr = winner(left), winner(right)
        if vl != before or vr != after:
            continue
        if switches and abs(p - switches[-1]["p"]) < 1e-10:
            continue
        tied = [m for m in MS if abs(value(m, p) - value(before, p)) <= 1e-10]
        switches.append(
            {
                "p": p,
                "from_m": before,
                "to_m": after,
                "rate": (value(before, p) + value(after, p)) / 2,
                "left_check_p": left,
                "left_best_m": vl,
                "right_check_p": right,
                "right_best_m": vr,
                "left_order_flips": vl == before and vr == after,
                "rate_difference": abs(value(before, p) - value(after, p)),
                "tied_m": tied,
                "skipped_m": list(range(before + 1, after)),
            }
        )

    switches.sort(key=lambda item: item["p"])
    value.cache_clear()

    def heuristic(p):
        qx, qz = rates.probabilities(p, ratio)
        return dict(
            p=p,
            physical_pz=qz * (1 - qx),
            inverse_pz=1 / (qz * (1 - qx)),
            inverse_qz=1 / qz,
        )

    dense = [0.30 * i / (DENSE_POINTS - 1) for i in range(DENSE_POINTS)]
    positive = [(p, winner(p)) for p in dense if p < threshold]
    sequence = []
    for _, m in positive:
        if not sequence or sequence[-1] != m:
            sequence.append(m)
    switch_ms = (
        ([switches[0]["from_m"]] + [switch["to_m"] for switch in switches])
        if switches
        else [winners[0]]
    )
    value.cache_clear()
    return {
        "ratio_interpretation": ratio,
        "positive_p_range_dense_grid": [positive[0][0], positive[-1][0]]
        if positive
        else None,
        "scan_points": SCAN_POINTS,
        "independent_dense_points": DENSE_POINTS,
        "dense_winner_sequence": sequence,
        "switches": switches,
        "monotone_non_decreasing": all(a <= b for a, b in zip(sequence, sequence[1:])),
        "dense_grid_confirms_switch_sequence": sequence == switch_ms,
        "unselected_lengths_1_to_33": sorted(set(MS) - set(sequence)),
        "switch_count": len(switches),
        "envelope_zero_rate_threshold": threshold,
        "inverse_noise_at_envelope_zero": heuristic(threshold),
        "inverse_noise_at_hashing_zero": heuristic(
            rates.bisect_zero(lambda p: rates.hashing_rate(p, ratio))
        ),
        "numerical_tolerances": {
            "root_p": 1e-11,
            "tie_rate": 1e-10,
            "side_offset_p": 1e-8,
        },
        "coverage_limit": "p in [0,0.30], integer m=1..33; 501-point candidate scan plus 50,001-point independent check.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = {
        "paper": "Smith & Smolin, arXiv:quant-ph/0604107v2, Fig. 1, p. 3",
        "metric": "Per-physical-bit coherent-information rate for Z repetition lengths m=1..33.",
        "source_model_and_baseline": "Reuses scripts/smith_rates.py formulas; independent X/Z flips, both qz/qx=9 and qx/qz=9; hashing baseline is discussed in the protocol and prior rates record.",
        "selection": "Maximize signed rate over m; report transitions only where the envelope is positive.",
        "caption_claim": "The caption says optimal m increases with p; it gives no transition coordinates.",
        "paper_reproduced": False,
        "interpretations": {ratio: analyze(ratio) for ratio in RATIOS},
    }
    output = args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        + "\n"
    )
    fields = (
        "ratio_interpretation",
        "p",
        "from_m",
        "to_m",
        "rate",
        "left_check_p",
        "left_best_m",
        "right_check_p",
        "right_best_m",
        "left_order_flips",
        "rate_difference",
        "tied_m",
        "skipped_m",
    )
    with output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for name, data in result["interpretations"].items():
            for item in data["switches"]:
                row = {
                    k: (
                        ";".join(map(str, item[k]))
                        if isinstance(item[k], list)
                        else item[k]
                    )
                    for k in fields[1:]
                }
                writer.writerow({"ratio_interpretation": name, **row})


if __name__ == "__main__":
    main()
