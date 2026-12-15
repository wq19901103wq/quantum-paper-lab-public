#!/usr/bin/env python3
"""Exact translation-commutant diagnostic for the gross code (standard library)."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import lahiri_gross_basis as gross

W = 12
IDENTITY = [1 << i for i in range(W)]


def act(rows, vector):
    return gross.bits(i for i, row in enumerate(rows) if (row & vector).bit_count() & 1)


def transpose(rows):
    return gross.transpose_matrix(rows, W)


def multiply(a, b):
    return [combine(b, row) for row in a]


def combine(rows, mask):
    out = 0
    for i, row in enumerate(rows):
        if mask >> i & 1:
            out ^= row
    return out


def power(a, n):
    out = IDENTITY[:]
    for _ in range(n):
        out = multiply(out, a)
    return out


def move(mask, dx, dy):
    return gross.translated_flip([i for i in range(144) if mask >> i & 1], dx, dy)


def translation(dx, dy, lx, lz):
    # Column j contains the fixed-basis coordinates of physical T(X_j).
    return transpose([gross.syndrome(move(x, dx, dy), lz) for x in lx])


def equations(tx, ty, source=None, target=None):
    """Unknown bit 12*i+j is M[i,j]; RHS occupies bit 144."""
    out = []
    for t in (tx, ty):
        for i in range(W):
            for j in range(W):
                row = 0
                for k in range(W):
                    if t[k] >> j & 1:
                        row ^= 1 << (W * i + k)
                    if t[i] >> k & 1:
                        row ^= 1 << (W * k + j)
                out.append(row)
    if source is not None:
        for i in range(W):
            out.append((source << (W * i)) | (((target >> i) & 1) << 144))
    return out


def eliminate(eqs, n):
    """RREF with row-combination provenance; exact 0=1 certificate if inconsistent."""
    rows = [[v, 1 << i] for i, v in enumerate(eqs)]
    r, pivots = 0, []
    for c in range(n):
        pick = next((j for j in range(r, len(rows)) if rows[j][0] >> c & 1), None)
        if pick is None:
            continue
        rows[r], rows[pick] = rows[pick], rows[r]
        for j in range(len(rows)):
            if j != r and rows[j][0] >> c & 1:
                rows[j][0] ^= rows[r][0]
                rows[j][1] ^= rows[r][1]
        pivots.append(c)
        r += 1
    mask = (1 << n) - 1
    conflict = next(
        (trace for row, trace in rows if not row & mask and row >> n & 1), None
    )
    null = []
    for c in range(n):
        if c not in pivots:
            v = 1 << c
            for j, p in enumerate(pivots):
                if rows[j][0] >> c & 1:
                    v |= 1 << p
            null.append(v)
    particular = (
        None
        if conflict is not None
        else sum(((rows[j][0] >> n) & 1) << p for j, p in enumerate(pivots))
    )
    return dict(rank=r, nullspace=null, particular=particular, conflict=conflict)


def cyclic(tx, ty, source, target):
    """Find a polynomial annihilating source but not target by orbit elimination."""
    monomials = [(i, j) for i in range(12) for j in range(6)]
    matrices = [multiply(power(tx, i), power(ty, j)) for i, j in monomials]
    sv = [act(m, source) for m in matrices]
    tv = [act(m, target) for m in matrices]
    basis, obstruction = {}, None
    for k, v in enumerate(sv):
        trace = 1 << k
        while v:
            p = v.bit_length() - 1
            if p not in basis:
                basis[p] = (v, trace)
                break
            v ^= basis[p][0]
            trace ^= basis[p][1]
        if not v and obstruction is None and combine(tv, trace):
            obstruction = dict(
                terms=[list(monomials[i]) for i in range(72) if trace >> i & 1],
                source_image=gross.bitstring_of(combine(sv, trace)),
                target_image=gross.bitstring_of(combine(tv, trace)),
            )
    return dict(
        source_dimension=gross.rank_gf2(sv),
        target_dimension=gross.rank_gf2(tv),
        obstruction=obstruction,
    )


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def evaluate():
    xs, zs = gross.checks()
    lx, lz = gross.logical_basis()
    flip = gross.bits(gross.read_flip_literal())
    source, target = gross.syndrome(flip, lz), gross.bitstring_bits(gross.TARGET)
    code = gross.verify_code(flip, xs, zs, lx, lz, source)
    assert code["rank_x_ok"] and code["rank_z_ok"]
    assert all(v for v in code.values())
    tx, ty = translation(1, 0, lx, lz), translation(0, 1, lx, lz)
    relations = dict(
        x12=power(tx, 12) == IDENTITY,
        y6=power(ty, 6) == IDENTITY,
        xy=multiply(tx, ty) == multiply(ty, tx),
    )
    physical = {}
    for name, dx, dy, t in (("x", 1, 0, tx), ("y", 0, 1, ty)):
        checks_ok = set(move(v, dx, dy) for v in xs) == set(xs) and set(
            move(v, dx, dy) for v in zs
        ) == set(zs)
        # Check the quotient, not just the extracted 12x12 pairings.
        xb = eliminate(xs, 144)["rank"]
        quotient_ok = all(
            gross.rank_gf2(xs + [move(x, dx, dy) ^ combine(lx, act(t, 1 << j))]) == xb
            for j, x in enumerate(lx)
        )
        tz = transpose(gross.invert_matrix(t, W))
        z_ok = all(
            gross.rank_gf2(zs + [move(z, dx, dy) ^ combine(lz, act(tz, 1 << j))]) == 66
            for j, z in enumerate(lz)
        )
        physical[name] = dict(
            checks_preserved=checks_ok,
            x_quotient=quotient_ok,
            z_dual_quotient=z_ok,
            flip_action=gross.syndrome(move(flip, dx, dy), lz) == act(t, source),
        )
        assert all(physical[name].values())
    assert all(relations.values())
    eqs = equations(tx, ty)
    central = eliminate(eqs, 144)
    mapped_eqs = equations(tx, ty, source, target)
    mapped = eliminate(mapped_eqs, 144)
    # Check every nullspace generator against the original equations.
    assert all(
        all(not ((v & e).bit_count() & 1) for e in eqs) for v in central["nullspace"]
    )
    assert central["rank"] + len(central["nullspace"]) == 144
    certificate = None
    if mapped["conflict"] is not None:
        trace = mapped["conflict"]
        reduced = combine(mapped_eqs, trace)
        assert reduced == 1 << 144
        certificate = dict(
            equation_indices=[i for i in range(len(mapped_eqs)) if trace >> i & 1],
            xor_lhs_hex="0x0",
            xor_rhs=1,
        )
    modules = cyclic(tx, ty, source, target)
    reverse = cyclic(tx, ty, target, source)["obstruction"]
    modules["invertibility_obstruction"] = (
        None
        if reverse is None
        else dict(
            terms=reverse["terms"],
            source_image=reverse["target_image"],
            target_image=reverse["source_image"],
            implication="M p(T)s = p(T)t = 0 with p(T)s nonzero, so M is singular",
        )
    )
    assert (certificate is None) == (mapped["particular"] is not None)
    witness, rank_histogram = None, {}
    if certificate is None:
        # Exhaust the affine space, recording every singular solution rank.
        # A nonsingular member, if present, is checked against physical readout.
        base, null = mapped["particular"], mapped["nullspace"]
        for mask in range(1 << len(null)):
            value = base ^ combine(null, mask)
            m = [(value >> (12 * i)) & 4095 for i in range(12)]
            rank = gross.rank_gf2(m)
            rank_histogram[str(rank)] = rank_histogram.get(str(rank), 0) + 1
            assert act(m, source) == target
            assert all(multiply(m, t) == multiply(t, m) for t in (tx, ty))
            if rank != W:
                continue
            dual = transpose(gross.invert_matrix(m, W))
            new_z, new_x = [combine(lz, r) for r in m], [combine(lx, r) for r in dual]
            assert act(m, source) == target
            assert all(multiply(m, t) == multiply(t, m) for t in (tx, ty))
            assert gross.syndrome(flip, new_z) == target
            assert all(
                gross.joined_parity(new_x[i], new_z[j]) == (i == j)
                for i in range(W)
                for j in range(W)
            )
            assert all(not gross.joined_parity(x, z) for x in new_x for z in zs)
            assert all(not gross.joined_parity(z, x) for z in new_z for x in xs)
            witness = dict(
                M_rows=m, inverse_transpose_rows=dual, dual_and_flip_verified=True
            )
            break
    rows = [
        dict(
            metric="logical_bitstring_fixed_Bravyi_basis",
            paper=gross.TARGET,
            calculated=gross.bitstring_of(source),
            delta=(source ^ target).bit_count(),
            tolerance=0,
            source="2611.18504v2 Table I p6; flip p21; 2308.07915v2 Eq16 Table7",
        ),
        dict(
            metric="translation_preserving_mapping_exists_local",
            paper="NA",
            calculated=witness is not None,
            delta="NA",
            tolerance=0,
            source="local exact GF2 commutant diagnostic",
        ),
    ]
    result = dict(
        schema=1,
        status="diagnostic-only",
        paper_reproduced=False,
        source=gross.bitstring_of(source),
        target=gross.TARGET,
        hamming_distance=(source ^ target).bit_count(),
        convention="q=72*b+6*i+j; x:+i mod12; y:+j mod6; bit0 printed first; column syndromes",
        flip_weight=flip.bit_count(),
        gf2_verification=code,
        translation_rows=dict(x=tx, y=ty),
        group_relations=relations,
        physical_checks=physical,
        commutant=dict(
            variables=144,
            equations=len(eqs),
            rank=central["rank"],
            dimension=len(central["nullspace"]),
            basis_sha256=digest(central["nullspace"]),
        ),
        mapping=dict(
            equations=len(mapped_eqs),
            coefficient_rank=mapped["rank"],
            augmented_rank=mapped["rank"] + (certificate is not None),
            consistent=certificate is None,
            affine_dimension=(None if certificate else len(mapped["nullspace"])),
            affine_solution_count=(0 if certificate else 1 << len(mapped["nullspace"])),
            solution_rank_histogram=rank_histogram,
            invertible_mapping_exists=witness is not None,
            invertible_witness=witness,
            contradiction=certificate,
        ),
        cyclic_modules=modules,
        comparisons=rows,
        input_sha256={
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (Path(__file__), Path(gross.__file__), gross.SCRIPT)
        },
    )
    return result, rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    result, rows = evaluate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with args.output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(
        json.dumps(
            {
                k: result[k]
                for k in ("source", "target", "commutant", "mapping", "cyclic_modules")
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
