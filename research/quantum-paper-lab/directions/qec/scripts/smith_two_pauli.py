"""Evaluate the later 5-in-74 code against the Smith--Smolin hashing guess."""

import argparse
import csv
import json
import math
from pathlib import Path

import fern_two_pauli as fern


GRID = (0.22, 0.2272, 0.2274, 0.2276, 0.2278, 0.2280)
OUTER = 74
PHYSICAL_LENGTH = 5 * OUTER
DELTA = 1e-12
FINE_STEP = 0.0025
FINE_CUTOFF = 56.0
SOURCE_SMITH = "Smith & Smolin, arXiv:quant-ph/0604107v2, p.4"
SOURCE_FERN = "Fern & Whaley, arXiv:0708.1597v3, p.7"


def h2(p):
    return -p * math.log2(p) - (1 - p) * math.log2(1 - p)


def hashing_root():
    lo, hi = .1, .3
    for _ in range(55):
        p = (lo + hi) / 2
        if 1 - h2(p) - p > 0:
            lo = p
        else:
            hi = p
    return (lo + hi) / 2


# Separately check the hashing boundary and one point with positive hashing rate.
BOUNDARY = hashing_root()
P_VALUES = tuple(sorted((*GRID, BOUNDARY, 0.227091)))


def calculate():
    rows = []
    cross_checks = []
    for p in P_VALUES:
        fern_p = p / 2
        details = fern.logical_residual(OUTER, fern_p, details=True)
        fine_hx = fern.x_conditional_entropy(
            OUTER, fern_p, FINE_STEP, FINE_CUTOFF, details=True)["entropy"]
        fine_iz = fern.z_parity_information(OUTER, fern_p)
        fine_entropy = fine_hx + 1 - fine_iz
        entropy = details["entropy"]
        fine_difference = fine_entropy - entropy
        hashing = 1 - h2(p) - p
        raw_rate = -details["residual"] / PHYSICAL_LENGTH
        clipped = max(0.0, raw_rate)
        raw_above_zero = raw_rate > DELTA
        raw_above_hashing = raw_rate - hashing > DELTA
        row = dict(
            smith_total_p=p, fern_single_axis_p=fern_p,
            physical_channel=dict(pI=1-p, pX=p/2, pY=0.0, pZ=p/2),
            code="5 in 74", physical_qubits=PHYSICAL_LENGTH,
            logical_entropy_bits=entropy, entropy_minus_one=details["residual"],
            rate_raw=raw_rate, rate_clipped=clipped,
            hashing_rate=hashing, hashing_nonnegative=max(0., hashing),
            gain_over_nonnegative_hashing=clipped-max(0., hashing),
            point_type="fixed" if p in GRID else ("hashing" if p==BOUNDARY else "additional"),
            raw_minus_hashing=raw_rate-hashing,
            clipped_minus_hashing=clipped-hashing,
            delta=DELTA, raw_strictly_above_zero=raw_above_zero,
            raw_strictly_above_hashing=raw_above_hashing,
            strictly_above_both=raw_above_zero and raw_above_hashing,
            clipped_strictly_above_zero=clipped > DELTA,
            fine_step_entropy=fine_entropy,
            fine_step_entropy_difference=fine_difference,
            fine_step_passed=abs(fine_difference) <= DELTA,
            source_smith=SOURCE_SMITH, source_code=SOURCE_FERN)
        rows.append(row)

    for outer in (1, 2, 3):
        for p in (0.2272, 0.2276, 0.2280):
            fp = p / 2
            fast = fern.logical_residual(outer, fp, details=True)
            direct = fern.finite_entropy(outer, fp)
            cross_checks.append(dict(
                outer_length=outer, p=p,
                fast_entropy=fast["entropy"], finite_entropy=direct["entropy"],
                absolute_difference=abs(fast["entropy"]-direct["entropy"])))
    maximum_cross = max(item["absolute_difference"] for item in cross_checks)
    return dict(
        title="Smith–Smolin two-Pauli 5-in-74 rate comparison",
        sources={"smith_smolin": SOURCE_SMITH, "fern_whaley": SOURCE_FERN},
        model="Smith total p with pX=pZ=p/2 and pY=0; Fern parameter p/2",
        code="5-in-74", outer_length=OUTER, physical_qubits=PHYSICAL_LENGTH,
        primary_metric="(1-H_logical)/370, alongside 1-h2(p)-p",
        strict_separation_delta=DELTA, rows=rows,
        fine_step=dict(step=FINE_STEP, cutoff=FINE_CUTOFF,
                       all_passed=all(r["fine_step_passed"] for r in rows)),
        small_code_cross_check=dict(cases=cross_checks,
                                    max_absolute_difference=maximum_cross,
                                    passed=maximum_cross < 2e-12),
        scope_note="Later-code construction test of the earlier conjecture; Smith–Smolin's specific search set is unpublished.")


def write_results(output, result):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    fields = list(result["rows"][0])
    with output.with_name("comparison.csv").open("w", encoding="utf-8",
                                                   newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["rows"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = calculate()
    write_results(args.output, result)
    print(json.dumps({"output": str(args.output), "rows": len(result["rows"]),
                      "small_code_cross_check": result["small_code_cross_check"]["passed"],
                      "fine_step": result["fine_step"]["all_passed"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
