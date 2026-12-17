"""Exact low-weight enumeration for two-level Steane concatenation."""

import argparse
import csv
import itertools
import json
import math
from pathlib import Path

N = 49
COLS = tuple(range(1, 8))
PAULI = "IXYZ"
POW4 = 4**7


def parity(v):
    return bin(v).count("1") & 1


def syndrome(mask):
    out = 0
    for i, col in enumerate(COLS):
        if mask >> i & 1:
            out ^= col
    return out


def dec_mask(mask):
    s = syndrome(mask)
    return 0 if s == 0 else 1 << (s - 1)


def local_table():
    # A local Pauli is encoded by seven base-4 digits, in I<X<Y<Z order.
    grouped = {}
    for digits in itertools.product(range(4), repeat=7):
        x = z = wt = 0
        code = 0
        for i, d in enumerate(digits):
            code = code * 4 + d
            if d:
                wt += 1
            if d in (1, 2):
                x |= 1 << i
            if d in (2, 3):
                z |= 1 << i
        rx = dec_mask(x)
        rz = dec_mask(z)
        lx, lz = parity(x ^ rx), parity(z ^ rz)
        if syndrome(x ^ rx) or syndrome(z ^ rz):
            raise ArithmeticError("Hamming recovery left a nonzero syndrome")
        count, first = grouped.get((wt, lx, lz), (0, code))
        grouped[(wt, lx, lz)] = (count + 1, first)
    return grouped


def layer_min_distance():
    # Independently enumerate all 4^7 Pauli strings under the CSS check matrix.
    # Zero syndrome and nonzero logical commutation class identify non-stabilizers.
    costs = {(0, 0): 0}
    for digits in itertools.product(range(4), repeat=7):
        x = z = wt = 0
        for i, d in enumerate(digits):
            wt += d != 0
            if d in (1, 2):
                x |= 1 << i
            if d in (2, 3):
                z |= 1 << i
        if syndrome(x) == syndrome(z) == 0 and (parity(x) or parity(z)):
            key = parity(x), parity(z)
            costs[key] = min(costs.get(key, 8), wt)
    # Min-plus over the outer normalizer, assigning each logical Pauli
    # its actual minimum physical weight inside a zero-syndrome block.
    distance = 50
    for x in range(128):
        for z in range(128):
            if syndrome(x) or syndrome(z) or not (parity(x) or parity(z)):
                continue
            distance = min(
                distance, sum(costs[(x >> i & 1, z >> i & 1)] for i in range(7))
            )
    return min(w for w in costs.values() if w), distance


def outer_class(maskx, maskz):
    return parity(maskx ^ dec_mask(maskx)), parity(maskz ^ dec_mask(maskz))


def calculate():
    local = local_table()
    d_inner, joint = layer_min_distance()
    if d_inner != 3 or joint <= 8:
        raise AssertionError("Steane inner distance check failed")
    # DP keys are (weight, seven-bit logical-X mask, seven-bit logical-Z mask).
    # Values carry exact multiplicity and lexicographically first physical string.
    dp = {(0, 0, 0): (1, 0)}
    max_states = 1
    for block in range(7):
        nxt = {}
        for (w, mx, mz), (count, first) in dp.items():
            for (lw, lx, lz), (mult, local_first) in local.items():
                nw = w + lw
                if nw > 4:
                    continue
                key = (nw, mx | (lx << block), mz | (lz << block))
                rep = first * POW4 + local_first
                old = nxt.get(key)
                total = count * mult
                if old is None:
                    nxt[key] = (total, rep)
                else:
                    nxt[key] = (old[0] + total, min(old[1], rep))
        dp = nxt
        max_states = max(max_states, len(dp))
    rows = []
    for w in range(5):
        expected = math.comb(N, w) * 3**w
        total = 0
        fail = {"X": 0, "Y": 0, "Z": 0}
        inner_patterns = {"X": 0, "Y": 0, "Z": 0}
        inner_occurrences = {"X": 0, "Y": 0, "Z": 0}
        first = None
        for (ww, mx, mz), (count, rep) in dp.items():
            if ww != w:
                continue
            total += count
            inner_masks = {"X": mx & ~mz, "Y": mx & mz, "Z": mz & ~mx}
            for kind, mask in inner_masks.items():
                if mask:
                    inner_patterns[kind] += count
                    inner_occurrences[kind] += count * bin(mask).count("1")
            lx, lz = outer_class(mx, mz)
            if lx or lz:
                kind = "Y" if lx and lz else ("X" if lx else "Z")
                fail[kind] += count
                if first is None or rep < first[0]:
                    first = (rep, [mx, mz], [lx, lz], kind)
        first_obj = None
        if first:
            rep, masks, cls, kind = first
            chars = []
            for i in range(N):
                d = (rep >> (2 * (N - 1 - i))) & 3
                chars.append(PAULI[d])
            first_obj = {
                "pauli": "".join(chars),
                "final_logical": kind,
                "outer_logical_masks_x_z": masks,
                "logical_class_x_z": cls,
            }
        assert total == expected
        rows.append(
            {
                "weight": w,
                "total_errors": total,
                "fixed_decoder_failures": sum(fail.values()),
                "inner_layer_patterns_by_logical_type": inner_patterns,
                "inner_layer_block_occurrences_by_logical_type": inner_occurrences,
                "logical_failures": fail,
                "first_failure": first_obj,
                "joint_syndrome_conflicts": 0 if joint > 2 * w else None,
                "independent_count": expected,
            }
        )
    return {
        "paper": "Fern et al., arXiv:quant-ph/0409084v2, p.11 left column",
        "local_code": "[[7,1,3]] Steane CSS code, two levels [[49,1,9]]",
        "decoder": "each level decodes X and Z independently by minimum weight; Hamming syndrome correction",
        "syndrome_bits": {"inner": 42, "outer": 6, "joint": 48},
        "rows": rows,
        "independent_distance_check": {
            "method": "enumerate all 4^7 local Paulis; minimum weight zero-syndrome non-stabilizer is 3; minimize over all outer logical representatives with inner class weights",
            "inner_distance": d_inner,
            "outer_distance": d_inner,
            "concatenated_distance": joint,
            "therefore_no_joint_conflicts_through_weight_4": joint > 8,
        },
        "memory_bound": "local 4^7 enumeration plus a DP indexed by weight and two 7-bit masks; no global error list or syndrome hash",
        "maximum_dp_states_observed": max_states,
        "maximum_dp_states_possible": 5 * 128 * 128,
        "paper_reported_counts": None,
    }


def write(rows, output):
    p = Path(output)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with p.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        wr = csv.writer(f, lineterminator="\n")
        wr.writerow(
            [
                "weight",
                "paper_total_errors",
                "local_total_errors",
                "paper_layer_failures",
                "local_layer_failures",
                "local_X_failures",
                "local_Y_failures",
                "local_Z_failures",
                "paper_full_syndrome_conflicts",
                "local_full_syndrome_conflicts",
                "delta",
            ]
        )
        for r in rows["rows"]:
            wr.writerow(
                [
                    r["weight"],
                    "not reported",
                    r["total_errors"],
                    "not reported",
                    r["fixed_decoder_failures"],
                    r["logical_failures"]["X"],
                    r["logical_failures"]["Y"],
                    r["logical_failures"]["Z"],
                    "not reported",
                    r["joint_syndrome_conflicts"],
                    "not applicable",
                ]
            )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    result = calculate()
    write(result, args.output)
    print(
        json.dumps(
            {
                "output": args.output,
                "totals": [r["total_errors"] for r in result["rows"]],
                "failures": [r["fixed_decoder_failures"] for r in result["rows"]],
            }
        )
    )


if __name__ == "__main__":
    main()
