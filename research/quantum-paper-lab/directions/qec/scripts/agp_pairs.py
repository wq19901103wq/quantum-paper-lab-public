"""AGP v3, Sec. 8.2–8.3. Count fault pairs conditioned on the circuit checks."""

from collections import Counter, defaultdict
from itertools import combinations, product
from functools import lru_cache
import argparse
import csv
import json
import math
from pathlib import Path

import agp_threshold as old


def triangle():
    return [[0] * (i + 1) for i in range(7)]


def cell(m, a, b, value):
    m[max(a, b) - 1][min(a, b) - 1] += value


def total(m, skip=0):
    return sum(sum(row[skip:]) for row in m)


def bad(a, b):
    """Both decoded outputs of one CSS component, in propagation order."""
    f, p = old.FIX, old.BAD
    x = f[a[1] ^ b[1]]
    y = f[a[2] ^ b[2]] ^ x
    return (p[a[5] ^ b[5] ^ x ^ f[a[3] ^ b[3] ^ x]], p[a[6] ^ b[6] ^ y ^ f[a[4] ^ b[4] ^ y]])


def cnot():
    """Integer weights in units of 1/225. Require equal verifier flags on each axis."""
    buckets = defaultdict(list)
    for i, op in enumerate(old.OPS):
        for _, x, z in old.pauli_options(i):
            buckets[x[0], z[0]].append((i, op[0], x, z))
    adv = set()
    weights = [triangle() for _ in range(4)]
    for group in buckets.values():
        for (i, a, u, v), (j, b, s, t) in combinations(group, 2):
            if i == j or (j < 284 and i // 142 == j // 142):
                continue
            raw = (1 if a == 7 else 5) * (1 if b == 7 else 5)
            fixed = raw << (int(3 <= a <= 6) + int(3 <= b <= 6))
            # The old test mixed target Z data with the control correction.
            if old.output_bad(u, s, v, t):
                cell(weights[0], a, b, raw)
                cell(weights[1], a, b, fixed)
            x, z = bad(u, s), bad(v, t)
            if not any(x) and not any(z):
                continue
            adv.add((i, j))
            cell(weights[2], a, b, raw)
            cell(weights[3], a, b, fixed)
    alpha = triangle()
    for i, j in adv:
        cell(alpha, old.OPS[i][0], old.OPS[j][0], 1)
    return alpha, weights


def final_ec():
    """Target-order Fig. 13 EC plus final waits. CNOT frame propagated without recovery."""
    # Read the same target 1-EC as in Fig. 11. The verifier is checked in full,
    # the two syndrome readouts modulo the classical code only.
    ops = old.OPS[142:284] + [(2, 1, i, None, None) for i in range(7)]

    def effect(i, axis, pattern):
        _, a, j, b, k = ops[i]
        masks = [0] * 10
        if pattern & 1:
            masks[a] ^= 1 << j
        if pattern & 2:
            masks[b] ^= 1 << k
        for kind, a, j, b, k in ops[i + 1 :]:
            if kind == 7:
                if axis:
                    a, j, b, k = b, k, a, j
                masks[b] ^= ((masks[a] >> j) & 1) << k
        verify = masks[7 + 2 * axis]
        read = masks[8 - 2 * axis]
        return (old.syn(verify), old.par(verify), old.syn(read)), masks[1]

    groups = defaultdict(list)
    for i, (kind, *_) in enumerate(ops):
        x = [0] if kind in (4, 5) else range(4 if kind == 7 else 2)
        z = [0] if kind in (3, 6) else range(4 if kind == 7 else 2)
        for u, v in product(x, z):
            if not u and not v:
                continue
            a, b = effect(i, 0, u)
            c, d = effect(i, 1, v)
            groups[a, c].append((i, b, d))
    return ops, groups


def cat():
    """Fig. 14 as drawn top to bottom; verifier 7, data block 8..14."""
    ops = [(3 if j != 3 else 4, j) for j in range(8)]
    for pairs, rests in [
        ([(3, 4)], []),
        ([(3, 2), (4, 5)], []),
        ([(2, 1), (5, 6)], [3, 4]),
        ([(1, 0), (6, 7)], [2, 3, 4, 5]),
        ([(0, 7)], [1, 2, 3, 4, 5, 6]),
    ]:
        ops.extend((7, a, b) for a, b in pairs)
        ops.extend((1, j) for j in rests)
    ops.append((6, 7))
    ops.extend((2, j) for j in range(7))
    ops.extend((7, j, j + 8) for j in range(7))
    ops.extend((5, j) for j in range(7))
    return ops


def cat_effects(ops, i):
    """Verification bit, parity flip and data errors just before the final T dagger."""
    k, *wires = ops[i]
    choices = (1,) if k in (3, 6) else (2,) if k in (4, 5) else range(4)
    for pattern in product(choices, repeat=len(wires)):
        if not any(pattern):
            continue
        x, z = [0] * 15, [0] * 15
        for j, e in zip(wires, pattern):
            x[j], z[j] = e & 1, e >> 1
        for g, a, *target in ops[i + 1 :]:
            if g == 7:
                (b,) = target
                x[b] ^= x[a]
                z[a] ^= z[b]
        yield (
            x[7],
            sum(z[:7]) % 2,
            sum(x[8 + j] << j for j in range(7)),
            sum(z[8 + j] << j for j in range(7)),
        )


@lru_cache(None)
def weight(x, z):
    """Distance from identity modulo the X and Z stabilizer supports of Steane."""
    return min(((x ^ a) | (z ^ b)).bit_count() for a in STAB for b in STAB)


STAB = [i for i in range(128) if not old.syn(i) and not old.par(i)]


def final_pairs():
    ops, groups = final_ec()
    out = triangle()
    seen = set()
    assert all(weight(x, z) <= 1 for _, x, z in groups[((0, 0, 0),) * 2])
    for group in groups.values():
        for (i, x, z), (j, y, t) in combinations(group, 2):
            if i != j and (i, j) not in seen and weight(x ^ y, z ^ t) > 1:
                cell(out, ops[i][0], ops[j][0], 1)
                seen.add((i, j))
    return out, Counter(a[0] for a in ops)


def harmful(x, z):
    """Sec. 8.2: allow any extra Z subset on the X support through T dagger."""
    if old.syn(x):
        return False
    add = x
    while True:
        if not old.syn(z ^ add) and (old.par(x) or old.par(z ^ add)):
            return True
        if not add:
            return False
        add = (add - 1) & x


def quotient(x):
    # X on the whole cat fixes it before coupling. Equivalently, after
    # the cat readout, the data is an eigenstate of transversal X.
    return x if x.bit_count() <= 3 else x ^ 127


def cat_pairs():
    ops = cat()
    effects = [set(cat_effects(ops, i)) for i in range(len(ops))]
    flips = []
    for i, row in enumerate(effects):
        accepted = {(b, quotient(x), z) for f, b, x, z in row if not f}
        assert all((x | z).bit_count() <= 1 for _, x, z in accepted)
        # The intact first EC rejects every nontrivial one-site data error.
        if (1, 0, 0) in accepted:
            flips.append(i)
        else:
            assert not accepted
    across = triangle()
    for i, j in product(flips, repeat=2):
        cell(across, ops[i][0], ops[j][0], 1)

    same, raw = triangle(), triangle()
    examples = []
    for i, j in combinations(range(len(ops)), 2):
        # The other round is ideal. Verification and parity must both agree.
        states = {
            (x ^ y, z ^ t)
            for (a, b, x, z), (c, d, y, t) in product(effects[i], effects[j])
            if a == c and b == d
        }
        if any(harmful(x, z) for x, z in states):
            cell(raw, ops[i][0], ops[j][0], 1)
        witnesses = sorted((x, z) for x, z in states if harmful(quotient(x), z))
        if witnesses:
            cell(same, ops[i][0], ops[j][0], 1)
            examples.append(dict(first=i, second=j, x=witnesses[0][0], z=witnesses[0][1]))
    return across, same, total(raw), examples, Counter(ops[i][0] for i in flips)


def auxiliary():
    later, kinds = final_pairs()
    across, same, raw, examples, flips = cat_pairs()
    terms = (later, across, same)
    beta = [[sum(m[i][j] for m in terms) for j in range(i + 1)] for i in range(7)]
    first = 18 + 50 + 56 + 142
    size = first + 50 + 56 + sum(kinds.values())
    # Mutually exclusive partition: first half, last EC (including final
    # waits), T gadgets in the second half, or a second cat location.
    candidates = math.comb(149, 2) + math.comb(50, 2) + 50 * 50
    parts = dict(
        first_half=math.comb(first, 2),
        one_final=(size - 149) * 149,
        second_t=56 * (first + 50) + math.comb(56, 2),
        first_other=(first - 50) * 50,
        candidates=candidates,
    )
    assert sum(parts.values()) == math.comb(size, 2)
    return beta, dict(
        locations=size,
        partitions=parts,
        final_ec=later,
        across=across,
        last_cat=same,
        last_cat_without_quotient=raw,
        sign_flip_locations=flips,
        last_cat_witnesses=examples,
    )


def projection():
    """Optional coherent check of the unchanged and two residual X masks, z=0."""
    import cmath

    root = cmath.exp(0.25j * math.pi)
    phase = [cmath.exp(0.25j * math.pi * i.bit_count()) for i in range(128)]

    def vector(sign):
        vec = [0j] * 128
        for i in STAB:
            vec[i], vec[i ^ 127] = 0.25, sign * root / 4
        return vec

    def overlap(u, v):
        return abs(sum(a.conjugate() * b for a, b in zip(u, v))) ** 2

    results = []
    for x, sign in product((0, 7, 97, 127), (1, -1)):
        v = vector(sign)
        out = [phase[i].conjugate() * phase[i ^ x] * v[i ^ x] for i in range(128)]
        results.append(dict(x=x, sign=sign, same=overlap(v, out), wrong=overlap(vector(-sign), out)))
    return results


PAPER_BETA = (
    (144,),
    (168, 133),
    (0, 0, 2),
    (24, 14, 0, 1),
    (168, 98, 0, 14, 49),
    (0, 0, 1, 0, 0, 0),
    (360, 462, 8, 30, 210, 2, 442),
)


def thresholds(alpha, dep, beta):
    rows = []
    for case, m, skip, n, c, k, a, ap, app, eps in (
        ("CNOT", alpha, 0, 575, 50, 8, 35235, 36108, 36511, 2.739e-5),
        ("no_rest", alpha, 2, 487, 46, 8, 22701, 23515, 23887, 4.186e-5),
        ("A_pi4", beta, 0, 521, 521, 1, 2330, 6144, 6713, None),
        ("depol", dep, 0, 575, 50, 8, 7183, 10256, 10665, 9.376e-5),
        ("depol_no_rest", dep, 2, 487, 46, 8, 3880, 6725, 7105, 1.407e-4),
    ):
        A = total(m, skip) / (225 if m is dep else 1)
        B = math.comb(n, 3)
        first, second, rate = old.threshold(A, B, c, k)
        rows.append(
            dict(
                case=case,
                locations=n,
                A=A,
                paper_A=a,
                delta_A=A - a,
                B=B,
                C=c,
                power=k,
                first=first,
                paper_first=ap,
                delta_first=first - ap,
                match_first=round(first) == ap,
                second=second,
                paper_second=app,
                delta_second=second - app,
                match_second=round(second) == app,
                rate=rate,
                paper_rate=eps,
                delta_rate=rate - eps if eps else None,
                from_printed=1 / app if eps else None,
                printed_matches=float(format(1 / app, ".4g")) == eps if eps else None,
                old_rate_match=abs(rate - eps) < 1e-9 if eps else None,
            )
        )
    return rows


def direct_bound(row, p):
    """Eqs. (29), (33)-(34), (37), (40) before relaxing the input rate to 1/A'."""
    from fractions import Fraction

    e = Fraction(p)
    ratio = e * (int(row["A"]) + row["B"] * e) / (1 - row["C"] * e) ** row["power"]
    return dict(case=row["case"], input=p, next_over_input=float(ratio), contracts=ratio < 1)


def write(path, rows):
    with path.open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(output):
    output.parent.mkdir(parents=True, exist_ok=True)
    alpha, weights = cnot()
    beta, details = auxiliary()
    matrices = []
    for name, data, factor, target in (
        ("alpha", alpha, 1, old.PAPER_ALPHA),
        ("beta", beta, 1, PAPER_BETA),
        ("depol", weights[3], 225, old.PAPER_ALPHA_DEPOL),
    ):
        for i, row in enumerate(data):
            for j, x in enumerate(row):
                y = target[i][j]
                matrices.append(
                    dict(
                        matrix=name,
                        row=i + 1,
                        col=j + 1,
                        numerator=x,
                        denominator=factor,
                        value=x / factor,
                        paper=y,
                        delta=x / factor - y,
                        matches=round(x / factor, 1) == y if factor > 1 else x == y,
                        original_test=abs(x / factor - y) <= 0.051 if factor > 1 else x == y,
                    )
                )
    rates = thresholds(alpha, weights[3], beta)
    checks = [direct_bound(r, p) for r in (rates[0], rates[2]) for p in ("0.00002730", "0.00002739")]
    checks.append(direct_bound(rates[1], "0.00004186"))
    summary = dict(
        paper_id="arxiv:quant-ph/0504218",
        auxiliary=details,
        projection=projection(),
        direct=checks,
        full_matrix_matches=dict(Counter(r["matrix"] for r in matrices if r["matches"])),
        signed_gap_eq36=rates[0]["delta_rate"],
        theorem3_margin=rates[0]["rate"] - 2.73e-5,
        depolarizing_ratio=rates[3]["rate"] / rates[0]["rate"],
        all_pairs_ratio=math.comb(575, 2) * rates[0]["rate"],
        ablation={
            key: dict(all=total(m) / 225, no_rest=total(m, 2) / 225)
            for key, m in zip(("legacy", "weight_only", "outputs_only", "both"), weights)
        },
    )
    write(output.with_name("matrices.csv"), matrices)
    write(output.with_name("thresholds.csv"), rates)
    output.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True, type=Path)
    print(run(p.parse_args().output)["full_matrix_matches"])
