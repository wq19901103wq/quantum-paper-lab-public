"""Target-independent ordered CSS quotient bases; Python 3.11 standard library."""
import argparse
import csv
import hashlib
import json
from itertools import product
from pathlib import Path

import lahiri_gross_basis as old

N = 144
K = 12


def rref(rows, order):
    rows = [r for r in rows if r]
    pivots = []
    for col in order:
        pos = next((i for i in range(len(pivots), len(rows))
                    if rows[i] >> col & 1), None)
        if pos is None:
            continue
        i = len(pivots)
        rows[i], rows[pos] = rows[pos], rows[i]
        for j in range(len(rows)):
            if j != i and rows[j] >> col & 1:
                rows[j] ^= rows[i]
        pivots.append(col)
    return rows[:len(pivots)], pivots


def kernel(rows, order):
    reduced, pivots = rref(rows, order)
    return [sum(1 << p for row, p in zip(reduced, pivots) if row >> f & 1)
            | (1 << f) for f in order if f not in pivots]


def remainder(row, reduced, pivots):
    for base, p in zip(reduced, pivots):
        if row >> p & 1:
            row ^= base
    return row


def quotient(check, stabilizers, order):
    reduced, pivots = rref(stabilizers, order)
    chosen = []
    for row in kernel(check, order):
        if remainder(row, reduced, pivots):
            chosen.append(row)
            reduced, pivots = rref(reduced + [row], order)
    return chosen


def combine(coefficients, basis):
    value = 0
    for i, row in enumerate(basis):
        if coefficients >> i & 1:
            value ^= row
    return value


def pairing(xs, zs):
    return [old.bits(j for j, z in enumerate(zs) if old.joined_parity(x, z))
            for x in xs]


def dualize(xs, zs, keep):
    inv = old.invert_matrix(pairing(xs, zs), len(xs))
    if keep == "X":
        zs = [combine(row, zs) for row in old.transpose_matrix(inv, len(xs))]
    else:
        xs = [combine(row, xs) for row in inv]
    return xs, zs


def candidates():
    for blocks, layout, direction, keep in product(
            ("LR", "RL"), ("ij", "ji"), ("left", "right"), ("X", "Z")):
        local = ([6*i+j for i in range(12) for j in range(6)] if layout == "ij"
                 else [6*i+j for j in range(6) for i in range(12)])
        order = [72*b+q for b in ((0, 1) if blocks == "LR" else (1, 0))
                 for q in local]
        if direction == "right":
            order = order[::-1]
        yield "-".join((blocks, layout, direction, keep)), order, keep


def canonical(xs, zs, order, keep):
    # No flip or target input: the quotient rule cannot fit either.
    return dualize(quotient(zs, xs, order), quotient(xs, zs, order), keep)


def difference(a, b):
    return dict(xor="".join(str(int(x != y)) for x, y in zip(a, b)),
                positions=[i for i, (x, y) in enumerate(zip(a, b)) if x != y],
                hamming=sum(x != y for x, y in zip(a, b)))


def evaluate():
    xs, zs = old.checks()
    bx, bz = old.logical_basis()
    flip_indices = old.read_flip_literal()
    flip = old.bits(flip_indices)
    bravyi = old.bitstring_of(old.syndrome(flip, bz))
    checks = old.verify_code(flip, xs, zs, bx, bz, old.syndrome(flip, bz))
    if not all(v for k, v in checks.items() if k.endswith("_ok") or isinstance(v, bool)):
        raise ValueError("invalid input CSS code")
    if len(flip_indices) != 30 or len(set(flip_indices)) != 30:
        raise ValueError("expected fixed 30-site flip")
    records = []
    csv_rows = []
    natural = list(range(N))
    rx, px = rref(xs, natural)
    rz, pz = rref(zs, natural)
    bravyi_mask = old.bitstring_bits(bravyi)
    for name, order, keep in candidates():
        lx, lz = canonical(xs, zs, order, keep)
        if len(lx) != K or len(lz) != K:
            raise ValueError("quotient dimension")
        # A,B express canonical X,Z in Bravyi quotient coordinates.
        a = pairing(lx, bz)
        b = pairing(lz, bx)
        ai = old.invert_matrix(a, K)
        bi = old.invert_matrix(b, K)
        validations = dict(
            dual=pairing(lx, lz) == [1 << i for i in range(K)],
            x_kernel=all(not old.joined_parity(x, z) for x in lx for z in zs),
            z_kernel=all(not old.joined_parity(z, x) for z in lz for x in xs),
            x_cosets=all(not remainder(x ^ combine(c, bx), rx, px)
                         for x, c in zip(lx, a)),
            z_cosets=all(not remainder(z ^ combine(c, bz), rz, pz)
                         for z, c in zip(lz, b)),
            inverse_x_cosets=all(not remainder(x ^ combine(c, lx), rx, px)
                                 for x, c in zip(bx, ai)),
            inverse_z_cosets=all(not remainder(z ^ combine(c, lz), rz, pz)
                                 for z, c in zip(bz, bi)),
            coordinate_dual=pairing(a, b) == [1 << i for i in range(K)])
        observed = old.bitstring_of(old.syndrome(flip, lz))
        predicted = "".join(str(old.joined_parity(row, bravyi_mask)) for row in b)
        validations["readout_transform"] = observed == predicted
        if not all(validations.values()):
            raise ValueError((name, validations))
        dp = difference(observed, old.TARGET)
        db = difference(observed, bravyi)
        records.append(dict(candidate=name, bitstring=observed,
                            paper_difference=dp, bravyi_difference=db,
                            X_rows_hex=[hex(x) for x in lx],
                            Z_rows_hex=[hex(z) for z in lz],
                            X_from_Bravyi=a, Z_from_Bravyi=b,
                            Bravyi_X_from_canonical=ai, Bravyi_Z_from_canonical=bi,
                            checks=validations))
        csv_rows.append(dict(candidate=name, paper=old.TARGET, calculated=observed,
                             paper_xor=dp["xor"], paper_hamming=dp["hamming"],
                             bravyi=bravyi, bravyi_xor=db["xor"],
                             bravyi_hamming=db["hamming"], tolerance=0))
    paths = [Path(__file__), Path(old.__file__), old.SCRIPT]
    return dict(scope="ordered CSS quotient diagnostic only", paper_reproduced=False,
                reproduction_status="diagnostic-only", target=old.TARGET,
                bravyi_bits=bravyi, bravyi_paper_difference=difference(bravyi, old.TARGET),
                flip=list(flip_indices), input_checks=checks,
                hashes={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                candidate_count=len(records), candidates=records,
                exact_matches=sum(r["bitstring"] == old.TARGET for r in records)), csv_rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result, rows = evaluate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    with (args.output.parent / "comparison.csv").open(
            "w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(dict(candidate_count=len(rows), exact_matches=result["exact_matches"],
                          rows=rows), ensure_ascii=False))


if __name__ == "__main__":
    main()
