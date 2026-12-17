"""Exhaustive weight-four check for a two-level five-qubit code."""

import argparse
import csv
import math
import itertools
import json
from pathlib import Path

N = 25
GENERATORS = ("XZZXI", "IXZZX", "XIXZZ", "ZXIXZ")
PAULI_ORDER = ("I", "X", "Y", "Z")


def bits_for(word):
    x = z = 0
    for i, p in enumerate(word):
        if p in "XY":
            x |= 1 << i
        if p in "ZY":
            z |= 1 << i
    return x, z


def parity(value):
    return value.bit_count() & 1


def symplectic(x, z, gx, gz):
    return parity(x & gz) ^ parity(z & gx)


def syndrome(x, z, checks):
    result = 0
    for i, (gx, gz) in enumerate(checks):
        result |= symplectic(x, z, gx, gz) << i
    return result


def make_checks(words, block_offset=0):
    out = []
    for word in words:
        x = z = 0
        for i, p in enumerate(word):
            if p in "XY":
                x |= 1 << (block_offset + i)
            if p in "ZY":
                z |= 1 << (block_offset + i)
        out.append((x, z))
    return tuple(out)


INNER_CHECKS = tuple(make_checks(GENERATORS, 5 * b) for b in range(5))
LOCAL_CHECKS = make_checks(GENERATORS)
LX = bits_for("XXXXX")
LZ = bits_for("ZZZZZ")


def make_lifted_outer():
    checks = []
    for word in GENERATORS:
        x = z = 0
        for block, p in enumerate(word):
            offset = 5 * block
            if p in "XY":
                x |= LX[0] << offset
                z |= LX[1] << offset
            if p in "ZY":
                x |= LZ[0] << offset
                z |= LZ[1] << offset
        checks.append((x, z))
    return tuple(checks)


OUTER_CHECKS = make_lifted_outer()
LOGICAL_CHECKS = ((LX[0], LX[1]), (LZ[0], LZ[1]))
CONCAT_LOGICAL_CHECKS = tuple(
    (
        sum(pair[0] << (5 * block) for block in range(5)),
        sum(pair[1] << (5 * block) for block in range(5)),
    )
    for pair in (LX, LZ)
)


def class_of(x, z, checks):
    # Bits denote anticommutation with logical X and logical Z respectively.
    return tuple(symplectic(x, z, *logical) for logical in checks)


def decoder_table(checks):
    best = {}
    for weight in range(6):
        for positions in itertools.combinations(range(5), weight):
            for labels in itertools.product(PAULI_ORDER[1:], repeat=weight):
                x = z = 0
                for pos, p in zip(positions, labels):
                    if p in "XY":
                        x |= 1 << pos
                    if p in "ZY":
                        z |= 1 << pos
                syn = syndrome(x, z, checks)
                best.setdefault(syn, (x, z))
        if len(best) == 16:
            break
    return best


INNER_DECODER = decoder_table(LOCAL_CHECKS)
OUTER_DECODER = decoder_table(LOCAL_CHECKS)


def pauli_errors(weight):
    for positions in itertools.combinations(range(N), weight):
        for labels in itertools.product(PAULI_ORDER[1:], repeat=weight):
            x = z = 0
            for pos, p in zip(positions, labels):
                if p in "XY":
                    x |= 1 << pos
                if p in "ZY":
                    z |= 1 << pos
            yield x, z


def fixed_decode(x, z):
    residual_x = residual_z = 0
    inner_classes = []
    effective_x = effective_z = 0
    for block in range(5):
        mask = 31 << (5 * block)
        bx, bz = x & mask, z & mask
        syn = syndrome(bx >> (5 * block), bz >> (5 * block), LOCAL_CHECKS)
        rx, rz = INNER_DECODER[syn]
        rx <<= 5 * block
        rz <<= 5 * block
        ex, ez = bx ^ rx, bz ^ rz
        residual_x |= ex
        residual_z |= ez
        logical_class = class_of(ex >> (5 * block), ez >> (5 * block), LOGICAL_CHECKS)
        inner_classes.append(logical_class)
        # class=(anticommutes with X, anticommutes with Z)=(z,x).
        effective_x |= logical_class[1] << block
        effective_z |= logical_class[0] << block
    outer_syndrome = syndrome(effective_x, effective_z, LOCAL_CHECKS)
    ox, oz = OUTER_DECODER[outer_syndrome]
    # Lift the outer recovery so the final class is measured on physical representatives.
    recovery_x = recovery_z = 0
    for block in range(5):
        if (ox >> block) & 1:
            recovery_x |= LX[0] << (5 * block)
            recovery_z |= LX[1] << (5 * block)
        if (oz >> block) & 1:
            recovery_x |= LZ[0] << (5 * block)
            recovery_z |= LZ[1] << (5 * block)
    final = class_of(
        residual_x ^ recovery_x, residual_z ^ recovery_z, CONCAT_LOGICAL_CHECKS
    )
    return inner_classes, class_of(ox, oz, LOGICAL_CHECKS), final


def independent_count(weight):
    return math.comb(N, weight) * (3**weight)


def lookup_tables():
    # Encode all raw physical checks and the logical commutation bits together.
    checks = (
        tuple(g for block in INNER_CHECKS for g in block)
        + OUTER_CHECKS
        + CONCAT_LOGICAL_CHECKS
    )
    contributions = []
    for b in range(5):
        offset = 5 * b
        table = []
        for i in range(1024):
            x, z = i & 31, i >> 5
            raw = syndrome(x << offset, z << offset, checks)
            rx, rz = INNER_DECODER[raw >> (4 * b) & 15]
            ez, ex = class_of(x ^ rx, z ^ rz, LOGICAL_CHECKS)
            table.append((raw, (ex | ez << 5) << b))
        contributions.append(table)
    failures = []
    for i in range(1024):
        x, z = i & 31, i >> 5
        rx, rz = OUTER_DECODER[syndrome(x, z, LOCAL_CHECKS)]
        failures.append(class_of(x ^ rx, z ^ rz, LOGICAL_CHECKS) != (0, 0))
    return contributions, failures


def calculate():
    rows = []
    tables, fails = lookup_tables()
    # Compare with every earlier weight as well as the current weight.
    seen = bytearray(1 << 24)
    conflicted = set()
    for weight in range(5):
        expected = independent_count(weight)
        total = failures = 0
        first = None
        before = len(conflicted)
        for x, z in pauli_errors(weight):
            total += 1
            packed = effective = 0
            for b, table in enumerate(tables):
                shift = 5 * b
                a, l = table[((x >> shift) & 31) | (((z >> shift) & 31) << 5)]
                packed ^= a
                effective ^= l
            joint = packed & 0xFFFFFF
            cls = (packed >> 24) + 1
            if seen[joint] and seen[joint] != cls:
                conflicted.add(joint)
            else:
                seen[joint] = cls
            if fails[effective]:
                failures += 1
                if first is None:
                    inner, outer, final = fixed_decode(x, z)
                    if final == (0, 0):
                        raise ValueError("lookup disagrees with physical recovery")
                    first = {
                        "pauli": "".join(
                            PAULI_ORDER[
                                0
                                if not ((x | z) >> i & 1)
                                else 2
                                if ((x >> i & 1) and (z >> i & 1))
                                else 1
                                if (x >> i & 1)
                                else 3
                            ]
                            for i in range(N)
                        ),
                        "inner_logical_classes": [list(c) for c in inner],
                        "outer_correction_class": list(outer),
                        "final_logical_class": list(final),
                    }
        conflicts = len(conflicted) - before
        if total != expected:
            raise AssertionError(
                f"weight {weight}: enumerated {total}, expected {expected}"
            )
        rows.append(
            {
                "weight": weight,
                "total_errors": total,
                "fixed_decoder_failures": failures,
                "first_failure": first,
                "joint_syndrome_conflicts": conflicts,
                "independent_count": expected,
            }
        )
    return rows


def write_outputs(rows, output):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    summary = {
        "paper": "Fern et al., arXiv:quant-ph/0409084v2, p. 11, left column",
        "local_code": "[[5,1,3]] perfect code, two levels (25 qubits)",
        "syndrome_bits": {"inner": 20, "outer": 4, "joint": 24},
        "paper_reported_numeric_values": None,
        "rows": rows,
        "acceptance": {
            "weight_four_failures_gt_zero": rows[4]["fixed_decoder_failures"] > 0,
            "joint_syndrome_conflicts_total_zero": sum(
                r["joint_syndrome_conflicts"] for r in rows
            )
            == 0,
            "independent_counts_match": all(
                r["total_errors"] == r["independent_count"] for r in rows
            ),
        },
    }
    output.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    csv_path = output.with_name("comparison.csv")
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            (
                "weight",
                "paper_fixed_decoder_failures",
                "local_fixed_decoder_failures",
                "failure_difference",
                "paper_joint_conflicts",
                "local_joint_conflicts",
                "conflict_difference",
                "total_errors",
                "independent_count",
            )
        )
        for row in rows:
            writer.writerow(
                (
                    row["weight"],
                    "not reported",
                    row["fixed_decoder_failures"],
                    "not applicable",
                    "not reported",
                    row["joint_syndrome_conflicts"],
                    "not applicable",
                    row["total_errors"],
                    row["independent_count"],
                )
            )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    rows = calculate()
    write_outputs(rows, args.output)
    print(
        json.dumps(
            {
                "output": args.output,
                "weights": len(rows),
                "fixed_decoder_failures": sum(
                    r["fixed_decoder_failures"] for r in rows
                ),
                "joint_syndrome_conflicts": sum(
                    r["joint_syndrome_conflicts"] for r in rows
                ),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
