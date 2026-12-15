#!/usr/bin/env python3
"""Exact gross-code torus-normalizer obstruction; Python standard library."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import lahiri_commutant as c

g = c.gross


def image(a, b, c_, d, i, j):
    return ((a * i + c_ * j) % 12, (b * i + d * j) % 6)


def automorphisms():
    """Homomorphism iff 6*c=0 mod12; injectivity is tested on all 72 elements."""
    for a in range(12):
        for b in range(6):
            for c_ in range(12):
                for d in range(6):
                    if (6 * c_) % 12:
                        continue
                    images = [
                        image(a, b, c_, d, i, j) for i in range(12) for j in range(6)
                    ]
                    if len(set(images)) == 72:
                        yield (a, b, c_, d), images


def orbit(matrices, v):
    return [c.act(m, v) for m in matrices]


def evaluate():
    xs, zs = g.checks()
    lx, lz = g.logical_basis()
    flip = g.bits(g.read_flip_literal())
    s, t = g.syndrome(flip, lz), g.bitstring_bits(g.TARGET)
    code = g.verify_code(flip, xs, zs, lx, lz, s)
    assert all(code.values())
    tx, ty = c.translation(1, 0, lx, lz), c.translation(0, 1, lx, lz)
    matrices = {
        (i, j): c.multiply(c.power(tx, i), c.power(ty, j))
        for i in range(12)
        for j in range(6)
    }
    assert c.power(tx, 12) == c.IDENTITY and c.power(ty, 6) == c.IDENTITY
    assert c.multiply(tx, ty) == c.multiply(ty, tx)
    # Independently extract every translation from physical logical operators.
    assert all(m == c.translation(i, j, lx, lz) for (i, j), m in matrices.items())
    assert all(
        set(c.move(v, i, j) for v in xs) == set(xs)
        and set(c.move(v, i, j) for v in zs) == set(zs)
        for i, j in matrices
    )
    source_orbit = orbit(matrices.values(), s)
    target_orbit = orbit(matrices.values(), t)
    ds, dt = g.rank_gf2(source_orbit), g.rank_gf2(target_orbit)
    histogram, parameters = {}, []
    for params, images in automorphisms():
        # R_i = T_{alpha(e_i)}; M T_i = R_i M implies M orbit(s)=orbit_R(t).
        renamed = [matrices[p] for p in images]
        pair = (ds, g.rank_gf2(orbit(renamed, t)))
        assert set(images) == set(matrices)
        assert pair[1] == dt
        if pair[0] == pair[1]:
            raise RuntimeError(
                "Dimension inconclusive; full intertwiner solving required"
            )
        key = "%d->%d" % pair
        histogram[key] = histogram.get(key, 0) + 1
        parameters.append(list(params))
    assert parameters
    rows = [
        dict(
            metric="logical_bitstring",
            paper=g.TARGET,
            calculated=g.bitstring_of(s),
            delta=(s ^ t).bit_count(),
            tolerance=0,
            source="2611.18504v2 Table I p6; flip p21",
        ),
        dict(
            metric="cyclic_submodule_dimension_local",
            paper="NA",
            calculated=f"{ds}->{dt}",
            delta=dt - ds,
            tolerance=0,
            source="local exact GF(2) diagnostic",
        ),
        dict(
            metric="invertible_normalizer_mapping_local",
            paper="NA",
            calculated=False,
            delta="NA",
            tolerance=0,
            source="all torus automorphisms; dimension obstruction",
        ),
    ]
    result = dict(
        status="diagnostic-only",
        paper_reproduced=False,
        source=g.bitstring_of(s),
        target=g.TARGET,
        hamming_distance=(s ^ t).bit_count(),
        flip_weight=flip.bit_count(),
        convention="q=72*b+6*i+j; bit0 printed first; column vectors",
        gf2_verification=code,
        translation_rows=dict(x=tx, y=ty),
        candidate_pairs=5184,
        homomorphism_pairs=2592,
        automorphism_count=len(parameters),
        automorphism_parameters_sha256=c.digest(parameters),
        dimension_histogram=histogram,
        source_orbit_rank=ds,
        target_orbit_rank=dt,
        source_orbit_rows=source_orbit,
        target_orbit_rows=target_orbit,
        invertible_mapping_exists=False,
        witness=None,
        criterion="Ms=t, MT_x=T_(a,b)M, MT_y=T_(c,d)M; invertible M preserves full cyclic submodule rank",
        physical_checks="all 72 translations preserve X/Z check sets; logical actions extracted independently",
        comparisons=rows,
        input_sha256={
            str(p.relative_to(g.QEC)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (Path(__file__), Path(c.__file__), Path(g.__file__), g.SCRIPT)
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
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(
        json.dumps(
            {
                k: result[k]
                for k in (
                    "automorphism_count",
                    "dimension_histogram",
                    "invertible_mapping_exists",
                )
            }
        )
    )


if __name__ == "__main__":
    main()
