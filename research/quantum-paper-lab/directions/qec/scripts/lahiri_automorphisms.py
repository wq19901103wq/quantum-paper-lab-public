#!/usr/bin/env python3
"""Fixed-basis gross-code affine automorphisms; Python standard library only."""
import argparse
from collections import Counter
import csv
import hashlib
from itertools import product
import json
from pathlib import Path

import lahiri_gross_basis as gross


def row_basis(rows):
    basis = {}
    for row in rows:
        while row:
            p = row.bit_length() - 1
            if p in basis:
                row ^= basis[p]
            else:
                basis[p] = row
                break
    return basis


def remainder(row, basis):
    for p in sorted(basis, reverse=True):
        if row >> p & 1:
            row ^= basis[p]
    return row


def indices(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def permute(mask, perm):
    return gross.bits(perm[q] for q in indices(mask))


def linear_maps():
    """All automorphisms of Z12 x Z6, not GL(2,Z12)."""
    for a, b, c, d in product(range(12), range(0, 12, 2), range(6), range(6)):
        perm = tuple(gross.block(a*i+b*j, c*i+d*j)
                     for i, j in product(range(12), range(6)))
        if len(set(perm)) == 72:
            yield (a, b, c, d), perm


def physical_perm(linear, swap=0, relative=(0, 0), global_shift=(0, 0)):
    out = []
    for k in range(2):
        for q in linear:
            i, j = divmod(q, 6)
            out.append(72*(k ^ swap) + gross.block(
                i + k*relative[0] + global_shift[0],
                j + k*relative[1] + global_shift[1]))
    return tuple(out)


def preserves(perm, rows, basis):
    return all(not remainder(permute(row, perm), basis) for row in rows)


def action(perm, lx, lz):
    # Columns: fixed output logical bits for each fixed input logical X.
    return [gross.syndrome(permute(x, perm), lz) for x in lx]


def act(columns, word):
    out = 0
    for q in indices(word):
        out ^= columns[q]
    return out


def enumerate_legal(xs, zs):
    xb, zb = row_basis(xs), row_basis(zs)
    legal, count = [], 0
    for matrix, linear in linear_maps():
        count += 1
        for swap, u, v in product(range(2), range(12), range(6)):
            perm = physical_perm(linear, swap, (u, v))
            # The first row rejects most candidates cheaply. Full row-space
            # inclusion plus invertibility proves equality, for both CSS types.
            if (preserves(perm, xs, xb) and preserves(perm, zs, zb)):
                legal.append((matrix, swap, (u, v), perm))
    return count, legal


def evaluate():
    xs, zs = gross.checks()
    lx, lz = gross.logical_basis()
    flip = gross.bits(gross.read_flip_literal())
    source = gross.syndrome(flip, lz)
    target = gross.bitstring_bits(gross.TARGET)
    verification = gross.verify_code(flip, xs, zs, lx, lz, source)
    if not all(v for k, v in verification.items() if k != "flip_syndrome"):
        raise ValueError("Invalid imported gross code")
    count, legal = enumerate_legal(xs, zs)
    identity = tuple(range(72))
    translations = []
    for u, v in product(range(12), range(6)):
        perm = physical_perm(identity, global_shift=(u, v))
        if not (preserves(perm, xs, row_basis(xs)) and
                preserves(perm, zs, row_basis(zs))):
            raise ValueError("Global translation does not preserve code")
        translations.append((u, v, perm, action(perm, lx, lz)))

    # Necessary orbit test first, on logical cosets; no physical-flip search yet.
    records, source_orbit, target_orbit = [], set(), set()
    for matrix, swap, relative, perm in legal:
        columns = action(perm, lx, lz)
        if gross.rank_gf2(columns) != 12:
            raise ValueError("Singular induced logical action")
        records.append(dict(matrix=list(matrix), swap=swap,
                            relative=list(relative), logical_columns=columns))
        for _, _, _, tc in translations:
            source_orbit.add(act(tc, act(columns, source)))
            target_orbit.add(act(tc, act(columns, target)))
    same_orbit = target in source_orbit
    if same_orbit != (source in target_orbit) or (
            same_orbit and source_orbit != target_orbit):
        raise ValueError("Orbit consistency failed")

    # Independent direct physical support check with fixed readout.
    histogram, witnesses = Counter(), {}
    exact = 0
    target_support = 0
    for i in indices(target):
        target_support ^= lx[i]
    xb = row_basis(xs)
    quotient_agrees = True
    for record, (_, _, _, perm) in zip(records, legal):
        moved = permute(flip, perm)
        observed = set()
        hits = []
        for u, v, tp, tc in translations:
            direct = permute(moved, tp)
            word = gross.syndrome(direct, lz)
            expected = act(tc, act(record["logical_columns"], source))
            if word != expected:
                raise ValueError("Physical and quotient actions disagree")
            quotient_agrees &= (not remainder(direct ^ target_support, xb)) == (word == target)
            histogram[word] += 1
            observed.add(word)
            witnesses.setdefault(word, dict(matrix=record["matrix"], swap=record["swap"],
                                           relative=record["relative"], global_shift=[u, v],
                                           flip_support=list(indices(direct))))
            if word == target:
                exact += 1
                hits.append([u, v])
        record["distinct_readouts"] = len(observed)
        record["target_global_shifts"] = hits
    if not quotient_agrees or set(histogram) != source_orbit:
        raise ValueError("Quotient or orbit mismatch")
    minimum = min((w ^ target).bit_count() for w in histogram)
    rows = [
        dict(metric="logical_bitstring_identity", paper=gross.TARGET,
             calculated=gross.bitstring_of(source), delta=(source ^ target).bit_count(),
             tolerance=0, source="2611.18504v2 Table I p6"),
        dict(metric="best_fixed_basis_hamming_local_extension", paper=0,
             calculated=minimum, delta=minimum, tolerance=0,
             source="local affine diagnostic; not original-paper conditions"),
    ]
    inputs = {}
    for path in (Path(__file__), Path(gross.__file__), gross.SCRIPT):
        inputs[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    result = dict(
        scope="common-linear affine CSS automorphisms of two Z12 x Z6 blocks",
        paper_url="https://arxiv.org/pdf/2611.18504v2#page=6",
        flip_url="https://arxiv.org/pdf/2611.18504v2#page=21",
        logical_basis_url="https://arxiv.org/pdf/2308.07915v2",
        paper_reproduced=False, status="diagnostic-only", input_sha256=inputs,
        gf2_verification=verification, source=gross.bitstring_of(source),
        target=gross.TARGET, fixed_basis=True, posthoc_logical_basis_change=False,
        invertible_linear_maps=count, normalized_candidates=count*2*72,
        legal_normalized_count=len(legal), global_translation_factor=72,
        full_legal_count=len(legal)*72, exact_physical_matches=exact,
        minimum_hamming=minimum,
        orbit_test=dict(performed_before_physical_scan=True, same_orbit=same_orbit,
                        source_size=len(source_orbit), target_size=len(target_orbit),
                        source_orbit=[gross.bitstring_of(w) for w in sorted(source_orbit)],
                        target_orbit=[gross.bitstring_of(w) for w in sorted(target_orbit)]),
        physical_quotient_agreement=quotient_agrees,
        legal_normalized_maps=records,
        global_translations=[dict(shift=[u, v], logical_columns=tc)
                             for u, v, _, tc in translations],
        readouts=[dict(bitstring=gross.bitstring_of(w), count=histogram[w],
                       hamming=(w ^ target).bit_count(), representative=witnesses[w])
                  for w in sorted(histogram)],
        comparisons=rows,
        limitations=["common linear part only; no arbitrary qubit permutations",
                     "physical-map changes are local extensions, not paper reproduction",
                     "author's full ordered logical operators remain unavailable"])
    return result, rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    result, rows = evaluate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n",
                           encoding="utf-8")
    with args.output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, lineterminator="\n", fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({k: result[k] for k in (
        "invertible_linear_maps", "normalized_candidates", "legal_normalized_count",
        "full_legal_count", "exact_physical_matches", "minimum_hamming",
        )}))
    print(json.dumps(result["orbit_test"], ensure_ascii=False))


if __name__ == "__main__":
    main()
