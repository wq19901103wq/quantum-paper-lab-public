#!/usr/bin/env python3
"""GF(2) symplectic diagnosis of the BDSW Fig.18 / Eq.(77),(78) discrepancy.

Reuses the Figure 18 gate sequence, the Eq.(77)/(78) matrix and Table 3 from
bdsw_five.py (no gate search).  An error on a Bell pair is a two-bit label
(phase, amplitude); the five pairs give a ten-bit affine map y = M x + b.
A map induced by a Clifford-type circuit must preserve the per-pair
symplectic form  Lambda = blockdiag([[0,1],[1,0]], ...) on GF(2)^10, i.e.
M^T Lambda M = Lambda.  This script checks that condition, enumerates the
violating column pairs, searches every symplectic coordinate rename, rebuilds
the affine map from Table 3 alone, and enumerates minimum-edit-distance
single- and double-cell flips of the original matrix.  The unmodified
Eq.(77)/(78) matrix is always kept as the control.

Python 3 standard library only, offline.  Output parent directories are
created; records go to --output and comparison.csv beside it (LF endings).
"""
import argparse
import csv
import itertools
import json
from pathlib import Path

import bdsw_five as b

N = 10
PAIRS = 5


def symplectic_form():
    """Per-pair (phase, amplitude) symplectic form on GF(2)^10."""
    lam = [[0] * N for _ in range(N)]
    for p in range(PAIRS):
        lam[2 * p][2 * p + 1] = lam[2 * p + 1][2 * p] = 1
    return lam


def matmul(a, bm):
    return [[sum(a[i][k] & bm[k][j] for k in range(N)) & 1 for j in range(N)]
            for i in range(N)]


def transpose(a):
    return [[a[j][i] for j in range(N)] for i in range(N)]


def is_symplectic(mat, lam):
    return matmul(transpose(mat), matmul(lam, mat)) == lam


def affine(mat, x, offset):
    """Eq.(69) affine map, column-vector label convention, GF(2)."""
    return tuple((sum(mat[i][j] & x[j] for j in range(N)) + offset[i]) & 1
                 for i in range(N))


def measurement(y):
    """Four measured amplitude bits (pairs 2-5)."""
    return tuple(y[i] for i in (3, 5, 7, 9))


def single_errors():
    yield (0,) * N
    for p in range(PAIRS):
        for err in ((0, 1), (1, 0), (1, 1)):
            yield (0,) * (2 * p) + err + (0,) * (2 * (4 - p))


def recovery_numbers(mat, offset):
    lookup = {}
    for x in single_errors():
        y = affine(mat, x, offset)
        lookup.setdefault(measurement(y), set()).add(y[:2])
    recovered = sum(1 for x in single_errors()
                    if len(lookup[measurement(affine(mat, x, offset))]) == 1)
    return dict(unique_syndromes=len(lookup),
                ambiguous_syndromes=sum(len(v) > 1 for v in lookup.values()),
                recovered=recovered)


def recoverable(mat, offset):
    rec = recovery_numbers(mat, offset)
    return rec["unique_syndromes"] == 16 and rec["recovered"] == 16


def table3_inputs():
    return [(tuple(map(int, r["initial"])), tuple(map(int, r["final"])))
            for r in b.references()]


def t3match(mat, offset, cases):
    return all(affine(mat, x, offset) == f for x, f in cases)


def circuit_matrix():
    zero = tuple(b.circuit(0))
    return [[b.circuit(1 << (9 - j))[i] ^ zero[i] for j in range(N)]
            for i in range(N)]


def reconstruct_table3():
    """Rebuild the affine map from Table 3 alone (no-error + 15 single errors)."""
    offset, = (list(f) for x, f in table3_inputs() if not any(x))
    cols = [None] * N
    for x, f in table3_inputs():
        if sum(x) == 1:
            col = next(i for i in range(N) if x[i])
            cols[col] = [(f[k] ^ offset[k]) for k in range(N)]
    mat = [[cols[j][i] for j in range(N)] for i in range(N)]
    consistent = all(affine(mat, x, offset) == f for x, f in table3_inputs())
    return mat, offset, consistent


def symplectic_permutations():
    """Coordinate renames preserving Lambda: pair permutation x orientation."""
    pairs = [[2 * i, 2 * i + 1] for i in range(PAIRS)]
    for pair_perm in itertools.permutations(range(PAIRS)):
        for orient in itertools.product((0, 1), repeat=PAIRS):
            p = [0] * N
            for src, dst in enumerate(pair_perm):
                sp, dp = pairs[src], pairs[dst]
                if orient[src] == 0:
                    p[dp[0]] = sp[0]
                    p[dp[1]] = sp[1]
                else:
                    p[dp[0]] = sp[1]
                    p[dp[1]] = sp[0]
            yield p


def permutation_matrix(p):
    perm = [[0] * N for _ in range(N)]
    for i in range(N):
        perm[i][p[i]] = 1
    return perm


def is_permutation_matrix(a):
    return (all(sum(row) == 1 for row in a)
            and all(sum(a[i][j] for i in range(N)) == 1 for j in range(N)))


def matrix_inverse(a):
    aug = [row[:] + [1 if i == j else 0 for j in range(N)]
           for i, row in enumerate(a)]
    for c in range(N):
        pivot = next(i for i in range(c, N) if aug[i][c])
        aug[c], aug[pivot] = aug[pivot], aug[c]
        for i in range(N):
            if i != c and aug[i][c]:
                aug[i] = [x ^ y for x, y in zip(aug[i], aug[c])]
    return [row[N:] for row in aug]


def coordinate_rename_search(paper, table3):
    """Same-side / domain / codomain renames and conjugation to Table 3."""
    lam = symplectic_form()
    result = dict(permutations_tested=0, within_pair_repairs=0,
                  same_side_repairs=0, domain_repairs=0, codomain_repairs=0,
                  two_sided_symplectic=0, conjugate_to_table3=0)
    inv_paper = matrix_inverse(paper)
    gram = matmul(transpose(paper), matmul(lam, paper))
    for p in symplectic_permutations():
        result["permutations_tested"] += 1
        pos = permutation_matrix(p)
        same = matmul(pos, matmul(paper, transpose(pos)))
        dom = matmul(paper, transpose(pos))
        cod = matmul(pos, paper)
        if is_symplectic(same, lam):
            result["same_side_repairs"] += 1
        if is_symplectic(dom, lam):
            result["domain_repairs"] += 1
        if is_symplectic(cod, lam):
            result["codomain_repairs"] += 1
        within = all(p[2 * i] in (2 * i, 2 * i + 1) for i in range(PAIRS))
        if within and is_symplectic(same, lam):
            result["within_pair_repairs"] += 1
        # Two independent renames: P M Q^T symplectic  <=>  Q (M^T L M) Q^T = L.
        if matmul(pos, matmul(gram, transpose(pos))) == lam:
            result["two_sided_symplectic"] += 1
        # Stronger target: P M Q^T equals the Table 3 / circuit matrix
        # (implies symplectic).  Q^T = M^-1 P^T table3, so Q must be a perm.
        a = matmul(inv_paper, matmul(transpose(pos), table3))
        if is_permutation_matrix(a) and is_symplectic(transpose(a), lam):
            result["conjugate_to_table3"] += 1
    return result


def full_1024_check(mat, offset, label):
    labels = [tuple(map(int, f"{v:010b}")) for v in range(1024)]
    outputs = [affine(mat, x, offset) for x in labels]
    return dict(implementation=label, unique_outputs=len(set(outputs)),
                agrees_with_circuit=sum(y == tuple(b.circuit(x))
                                        for x, y in zip(labels, outputs)))


def evaluate():
    lam = symplectic_form()
    offset = list(b.OFFSET)
    paper = [list(map(int, row)) for row in b.MATRIX]
    circuit = circuit_matrix()
    recon, recon_offset, recon_consistent = reconstruct_table3()

    if recon_offset != offset or tuple(offset) != tuple(b.circuit(0)):
        raise ValueError("affine offsets disagree")
    gram = matmul(transpose(paper), matmul(lam, paper))
    violating = [dict(column_i=i + 1, column_j=j + 1,
                      expected=lam[i][j], actual=gram[i][j])
                 for i in range(N) for j in range(i, N)
                 if gram[i][j] != lam[i][j]]
    diff = [[i + 1, j + 1, paper[i][j], recon[i][j]]
            for i in range(N) for j in range(N) if paper[i][j] != recon[i][j]]
    columns = sorted({p["column_i"] for p in violating}
                     | {p["column_j"] for p in violating})

    renames = coordinate_rename_search(paper, recon)

    cases = table3_inputs()
    cells = [(i, j) for i in range(N) for j in range(N)]
    single = dict(symplectic=[], recoverable=[], table3=[])
    for (i, j) in cells:
        m = [row[:] for row in paper]
        m[i][j] ^= 1
        if is_symplectic(m, lam):
            single["symplectic"].append([i + 1, j + 1])
        if recoverable(m, offset):
            single["recoverable"].append([i + 1, j + 1])
        if t3match(m, offset, cases):
            single["table3"].append([i + 1, j + 1])

    double = dict(symplectic=[], recoverable=[], table3=[], all_three=[],
                  only_symplectic=[], only_recoverable=[])
    for pair in itertools.combinations(cells, 2):
        m = [row[:] for row in paper]
        for (i, j) in pair:
            m[i][j] ^= 1
        rec_ok = recoverable(m, offset)
        sp = is_symplectic(m, lam)
        t3 = t3match(m, offset, cases)
        cell_pair = [[i + 1, j + 1] for (i, j) in pair]
        if sp:
            double["symplectic"].append(cell_pair)
        if rec_ok:
            double["recoverable"].append(cell_pair)
        if t3:
            double["table3"].append(cell_pair)
        if sp and rec_ok and t3:
            double["all_three"].append(cell_pair)
        if sp and not rec_ok and not t3:
            double["only_symplectic"].append(cell_pair)
        if rec_ok and not sp and not t3:
            double["only_recoverable"].append(cell_pair)

    single_82 = [row[:] for row in paper]
    single_82[7][1] ^= 1
    double_82_92 = [row[:] for row in paper]
    double_82_92[7][1] ^= 1
    double_82_92[8][1] ^= 1

    checks = [full_1024_check(paper, offset, "paper_control"),
              full_1024_check(single_82, offset, "single_flip_82"),
              full_1024_check(double_82_92, offset, "double_flip_82_92"),
              full_1024_check(recon, offset, "table3_reconstruction")]

    implementations = [("paper_control", paper), ("figure18", circuit),
                       ("table3_reconstruction", recon),
                       ("single_flip_82", single_82),
                       ("double_flip_82_92", double_82_92)]
    rows = []
    for ref in b.references():
        x = tuple(map(int, ref["initial"]))
        for name, mat in implementations:
            y = affine(mat, x, offset)
            rows.append(dict(i=ref["i"], implementation=name, initial=ref["initial"],
                             expected_final=ref["final"], actual_final="".join(map(str, y)),
                             expected_measurement=ref["measurement"],
                             actual_measurement="".join(map(str, measurement(y))),
                             final_match="".join(map(str, y)) == ref["final"],
                             measurement_match="".join(map(str, measurement(y)))
                             == ref["measurement"]))

    result = dict(
        scope="quant-ph/9604024v2, Figure 18, Table 3, Eqs. (77)-(78): "
              "GF(2) symplectic physical-implementability diagnosis",
        paper_reproduced=False, training_steps=0, inputs=1024,
        model="y = M x + b on ten-bit Bell labels (five pairs of phase, amplitude); "
              "Lambda = blockdiag([[0,1],[1,0]]); a Clifford-type map must satisfy "
              "M^T Lambda M = Lambda",
        control=dict(
            table3_matches=sum(r["final_match"] and r["measurement_match"]
                               for r in rows if r["implementation"] == "paper_control"),
            recovery=recovery_numbers(paper, offset),
            unique_outputs=checks[0]["unique_outputs"],
            agrees_with_circuit=checks[0]["agrees_with_circuit"]),
        symplectic_check=dict(
            paper_symplectic=is_symplectic(paper, lam), circuit_symplectic=is_symplectic(circuit, lam),
            table3_symplectic=is_symplectic(recon, lam),
            paper_mtlm_diagonal=[gram[i][i] for i in range(N)],
            violating_column_pairs=violating, violating_columns=columns),
        coordinate_rename=renames,
        table3_reconstruction=dict(
            offset="".join(map(str, recon_offset)),
            linear_consistent=recon_consistent,
            differs_from_paper=[dict(row=r[0], column=r[1], paper=r[2], reconstructed=r[3])
                                for r in diff],
            equals_circuit=recon == circuit,
            symplectic=is_symplectic(recon, lam)),
        min_edit_repairs=dict(
            single_flip=dict(symplectic=single["symplectic"],
                             recoverable=single["recoverable"], table3=single["table3"]),
            double_flip=dict(symplectic_count=len(double["symplectic"]),
                             recoverable_count=len(double["recoverable"]),
                             table3_count=len(double["table3"]),
                             only_symplectic_count=len(double["only_symplectic"]),
                             only_recoverable_count=len(double["only_recoverable"]),
                             only_recoverable=double["only_recoverable"],
                             all_three=double["all_three"])),
        full_1024_checks=checks,
        table3_matches_by_implementation={
            name: sum(r["final_match"] and r["measurement_match"]
                      for r in rows if r["implementation"] == name)
            for name, _ in implementations})
    return result, rows


def run(output):
    result, rows = evaluate()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    with output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.output), indent=2, ensure_ascii=False))
