#!/usr/bin/env python3
"""Exact CSS row-set automorphisms via three-color Tanner individualization."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path

import lahiri_automorphisms as affine
import lahiri_gross_basis as gross


def tanner(n, xs, zs):
    adjacency = [set() for _ in range(n + len(xs) + len(zs))]
    for v, row in enumerate(list(xs) + list(zs), n):
        for q in affine.indices(row):
            if q >= n:
                raise ValueError("Row outside physical register")
            adjacency[q].add(v)
            adjacency[v].add(q)
    return tuple(tuple(sorted(a)) for a in adjacency), (
        [0]*n + [1]*len(xs) + [2]*len(zs))


def refine(adj, left, right):
    """Joint palettes prevent unrelated source/target color IDs from matching."""
    while True:
        palette = {}
        output = []
        for colors in (left, right):
            signatures = [(colors[v], tuple(sorted(colors[w] for w in adj[v])))
                          for v in range(len(adj))]
            output.append([palette.setdefault(s, len(palette)) for s in signatures])
        a, b = output
        if Counter(a) != Counter(b):
            return None
        # Signatures retain old colors: unchanged class count means stability.
        if len(set(a)) == len(set(left)):
            return a, b
        left, right = a, b


def row_sets_preserved(perm, xs, zs):
    return (len(set(perm)) == len(perm) and
            all(Counter(affine.permute(r, perm) for r in rows) == Counter(rows)
                for rows in (xs, zs)))


def stabilizer(n, xs, zs, budget=20000):
    if budget < 1:
        raise ValueError("Node budget must be positive")
    adj, colors = tanner(n, xs, zs)
    left, right = colors[:], colors[:]
    left[0] = right[0] = 3
    found, nodes, cutoffs = [], 0, 0

    def visit(a, b):
        nonlocal nodes, cutoffs
        if nodes >= budget:
            cutoffs += 1
            return
        nodes += 1
        refined = refine(adj, a, b)
        if refined is None:
            return
        a, b = refined
        cells, targets = defaultdict(list), defaultdict(list)
        for q in range(n):
            cells[a[q]].append(q)
            targets[b[q]].append(q)
        choices = [(len(v), c) for c, v in cells.items() if len(v) > 1]
        if not choices:
            perm = tuple(targets[a[q]][0] for q in range(n))
            if not row_sets_preserved(perm, xs, zs):
                raise AssertionError("Refinement leaf violates original rows")
            found.append(perm)
            return
        _, color = min(choices)
        q = cells[color][0]
        fresh = max(max(a), max(b)) + 1
        for image in targets[color]:
            aa, bb = a[:], b[:]
            aa[q] = bb[image] = fresh
            visit(aa, bb)

    visit(left, right)
    return found, dict(nodes=nodes, budget=budget, cutoffs=cutoffs,
                       complete=cutoffs == 0)


def transversal(xs, zs):
    """The two previously found affine representatives, with 72 translations."""
    identity = tuple(range(72))
    other = tuple(gross.block(9*i+2*j, 2*i+3*j)
                  for i in range(12) for j in range(6))
    reps = [affine.physical_perm(identity),
            affine.physical_perm(other, 1, (8, 4))]
    out = []
    for rep in reps:
        for u in range(12):
            for v in range(6):
                t = affine.physical_perm(identity, global_shift=(u, v))
                out.append(tuple(t[q] for q in rep))
    if (len(set(out)) != 144 or len({p[0] for p in out}) != 144 or
            not all(row_sets_preserved(p, xs, zs) for p in out)):
        raise AssertionError("Affine transversal is not row-set transitive")
    return out


def evaluate(budget=20000):
    xs, zs = gross.checks()
    lx, lz = gross.logical_basis()
    flip = gross.bits(gross.read_flip_literal())
    source = gross.syndrome(flip, lz)
    target = gross.bitstring_bits(gross.TARGET)
    verification = gross.verify_code(flip, xs, zs, lx, lz, source)
    if not (verification["rank_x_ok"] and verification["rank_z_ok"] and
            all(verification[k] for k in verification
                if k not in ("rank_x_checks", "rank_z_checks", "flip_syndrome"))):
        raise AssertionError("Invalid code inputs")
    trans = transversal(xs, zs)
    adj, root_colors = tanner(144, xs, zs)
    root_colors[0] = 3
    root, _ = refine(adj, root_colors, root_colors)
    root_classes = Counter(root[:144])
    fixed, search = stabilizer(144, xs, zs, budget)
    search["root_physical_color_classes"] = len(root_classes)
    search["root_largest_physical_class"] = max(root_classes.values())
    # Identity is always a certified member, even if budget ends before a leaf.
    fixed = sorted(set(fixed) | {tuple(range(144))})
    histogram, target_words, witnesses = Counter(), set(), {}
    xb = affine.row_basis(xs)
    target_support = 0
    for i in affine.indices(target):
        target_support ^= lx[i]
    mixed = 0
    for h in fixed:
        for t in trans:
            p = tuple(t[h[q]] for q in range(144))
            if not row_sets_preserved(p, xs, zs):
                raise AssertionError("Coset product violates row sets")
            columns = affine.action(p, lx, lz)
            moved = affine.permute(flip, p)
            word = gross.syndrome(moved, lz)
            if (word != affine.act(columns, source) or
                    (not affine.remainder(moved ^ target_support, xb)) != (word == target)):
                raise AssertionError("Physical, logical and quotient mismatch")
            histogram[word] += 1
            target_words.add(affine.act(columns, target))
            witnesses.setdefault(word, dict(permutation=list(p),
                                             flip_support=list(affine.indices(moved))))
            mixed += len({p[q]//72 for q in range(72)}) > 1
    rows = [
        dict(metric="identity_logical_bitstring", paper=gross.TARGET,
             calculated=gross.bitstring_of(source), delta=(source ^ target).bit_count(),
             tolerance=0, source="2611.18504v2 Table I p6"),
        dict(metric="best_fixed_basis_hamming_local_extension", paper=0,
             calculated=min((w ^ target).bit_count() for w in histogram),
             delta=min((w ^ target).bit_count() for w in histogram), tolerance=0,
             source="local row-set automorphism diagnostic"),
    ]
    result = dict(
        scope="arbitrary physical permutations preserving X and Z original row multisets",
        paper_url="https://arxiv.org/pdf/2611.18504v2#page=6",
        flip_url="https://arxiv.org/pdf/2611.18504v2#page=21",
        logical_basis_url="https://arxiv.org/pdf/2308.07915v2",
        paper_reproduced=False, fixed_basis=True, posthoc_basis_change=False,
        source=gross.bitstring_of(source), target=gross.TARGET,
        gf2_verification=verification, search=search,
        transversal_size=144, certified_affine_group_lower_bound=144,
        stabilizer_found=len(fixed), group_order_lower_bound=144*len(fixed),
        group_order=144*len(fixed) if search["complete"] else None,
        orbit_complete=search["complete"], source_orbit_size=len(histogram),
        target_orbit_size=len(target_words), exact_matches=histogram[target],
        minimum_hamming=rows[1]["calculated"], block_mixing_permutations=mixed,
        target_reachable=True if target in histogram else (
            False if search["complete"] else None),
        stabilizer_permutations=[list(p) for p in fixed],
        target_readouts=[gross.bitstring_of(w) for w in sorted(target_words)],
        readouts=[dict(bitstring=gross.bitstring_of(w), count=histogram[w],
                       hamming=(w ^ target).bit_count(), representative=witnesses[w])
                  for w in sorted(histogram)],
        comparisons=rows,
        input_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in (Path(__file__), Path(affine.__file__),
                                Path(gross.__file__), gross.SCRIPT)},
        limitations=["Excludes row-space-only automorphisms and X/Z exchange",
                     "Author ordered logical basis unavailable",
                     "Budget-truncated mapping set need not be a subgroup",
                     "No circuit resource or fault-tolerance reproduction"])
    return result, rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node-budget", type=int, default=20000)
    args = parser.parse_args(argv)
    if args.node_budget < 1:
        parser.error("--node-budget must be positive")
    result, rows = evaluate(args.node_budget)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n",
                           encoding="utf-8")
    with args.output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({k: result[k] for k in (
        "search", "stabilizer_found", "group_order", "group_order_lower_bound",
        "source_orbit_size", "target_orbit_size", "exact_matches",
        "minimum_hamming", "block_mixing_permutations", "target_reachable")}))


if __name__ == "__main__":
    main()
