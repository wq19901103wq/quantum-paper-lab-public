"""AGP (arXiv:quant-ph/0504218v3, QIC 6, 2006), Sec. V.C: Steane CNOT 1-exRec malignant pairs."""
import argparse
from collections import Counter
from itertools import combinations
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/"results/agp-threshold-20261219"
SOURCE_SHA = "87a715c4eb067bb53384e4531af8df19cd314b0bd2c2423e932f44efa5cb6aa8"

# Steane encoder from encoded_0.eps: 7 preps (wire 5 delayed one step), 9 CNOTs, 2 rests = 18 locations.
ENCODER_LAYERS = (
    ((0, 2), (1, 6), (3, 5)),
    ((0, 4), (1, 5), (3, 6)),
    ((0, 6), (1, 2), (3, 4)),
)
PAPER_ALPHA = (
    (64,),
    (624, 630),
    (160, 468, 96),
    (160, 468, 0, 96),
    (192, 546, 0, 288, 168),
    (192, 546, 288, 0, 0, 168),
    (2560, 5924, 1888, 1888, 2288, 2288, 13245),
)
PAPER_ALPHA_DEPOL = (
    (7.1,),
    (138.7, 350.0),
    (35.6, 208.0, 42.7),
    (35.6, 208.0, 0.0, 42.7),
    (42.7, 242.7, 0.0, 128.0, 74.7),
    (42.7, 242.7, 128.0, 0.0, 0.0, 74.7),
    (287.3, 1462.4, 423.8, 423.8, 512.0, 512.0, 1517.2),
)


def par(x):
    return x.bit_count() & 1


def syn(m):
    return par(m & 85) | (par(m & 102) << 1) | (par(m & 120) << 2)


FIX = []
for m in range(128):
    s = syn(m)
    FIX.append(next(c for c in range(128) if syn(c) == s and (c.bit_count() == 1 or (s == 0 and c == 0))))
BAD = [par(m ^ FIX[m]) for m in range(128)]


def build_ops():
    """Return the 575 locations of the CNOT 1-exRec as (type, block, qubit, block2, qubit2)."""
    ops = []

    def op(k, a, i, b=None, j=None):
        ops.append((k, a, i, b, j))

    def trans(a, b):
        for i in range(7):
            op(7, a, i, b, i)

    def ec(e):
        d = e % 2
        for p in range(2):
            a = 2 + 4*e + 2*p
            v = a + 1
            for u in (a, v):
                for i in range(7):
                    if i != 4:
                        op(3 + ((i in (0, 1, 3)) ^ p), u, i)
                for l, layer in enumerate(ENCODER_LAYERS):
                    if l == 0:
                        op(3 + p, u, 4)
                    for i, j in layer:
                        if p:
                            i, j = j, i
                        op(7, u, i, u, j)
                    if l:
                        op(1, u, (None, 2, 5)[l])
            if p:
                trans(v, a)
            else:
                trans(a, v)
            for i in range(7):
                op(6 - p, v, i)
                op(2, a, i)
        # Control and target blocks use opposite syndrome-extraction orders.
        for p in (d, 1 - d):
            a = 2 + 4*e + 2*p
            if p:
                trans(d, a)
            else:
                trans(a, d)
            for i in range(7):
                op(5 + p, a, i)

    ec(0)
    ec(1)
    trans(0, 1)
    ec(2)
    ec(3)
    assert len(ops) == 575
    return ops


OPS = build_ops()


def trace(idx, z, f):
    k, a, i, b, j = OPS[idx]
    w = [0] * 18
    if f & 1:
        w[a] ^= 1 << i
    if f & 2:
        w[b] ^= 1 << j
    for k2, a2, i2, b2, j2 in OPS[idx+1:]:
        if k2 == 7:
            if z:
                w[a2] ^= ((w[b2] >> j2) & 1) << i2
            else:
                w[b2] ^= ((w[a2] >> i2) & 1) << j2
    flag = 0
    for e in range(4):
        v = w[3 + 4*e + 2*z]
        flag |= (syn(v) + 8*par(v)) << (4*e)
    c, t = z, 1 - z

    def read(e):
        return w[2 + 4*e + 2*(1 - z)]

    return (flag, read(c), read(t), read(2 + c), read(2 + t), w[c], w[t])


def effects(idx, z):
    k = OPS[idx][0]
    if k in ((3, 6) if z else (4, 5)):
        return ()
    return tuple(trace(idx, z, f) for f in range(1, 4 if k == 7 else 2))


def fails(a, b):
    if a[0] != b[0]:
        return False
    x = FIX[a[1] ^ b[1]]
    y = FIX[a[2] ^ b[2]] ^ x
    return bool(BAD[a[5] ^ b[5] ^ x ^ FIX[a[3] ^ b[3] ^ x]]
                or BAD[a[6] ^ b[6] ^ y ^ FIX[a[4] ^ b[4] ^ y]])


EFFECTS = [[effects(i, z) for i in range(575)] for z in range(2)]
ZERO = (0,) * 7
assert not any(fails(a, ZERO) for e in EFFECTS for row in e for a in row)


def threshold(A, B, C, power=8):
    """Eqs. (better-threshold) and Sec. V.C: A', A'' and epsilon_0 = 1/A''."""
    Apr = 0.5 * (A + math.sqrt(A*A + 4*B))
    App = Apr / (1 - C/Apr)**power
    return Apr, App, 1.0/App


def enumerate_adversarial(storage=True):
    ids = [i for i, o in enumerate(OPS) if storage or o[0] > 2]
    M = [[0]*(i+1) for i in range(7)]
    for i, j in combinations(ids, 2):
        if i // 142 == j // 142 and j < 284:
            continue
        if any(fails(a, b) for e in EFFECTS for a in e[i] for b in e[j]):
            r, c = sorted((OPS[i][0]-1, OPS[j][0]-1))
            M[c][r] += 1
    return M, len(ids)


def pauli_options(idx):
    """Yield (prob_weight, x_trace, z_trace) for non-identity Pauli faults at a location."""
    k = OPS[idx][0]
    if k == 7:
        for fx in range(4):
            for fz in range(4):
                if fx or fz:
                    tx = EFFECTS[0][idx][fx-1] if fx else ZERO
                    tz = EFFECTS[1][idx][fz-1] if fz else ZERO
                    yield 1.0/15.0, tx, tz
    else:
        # Single-qubit Pauli faults X, Y, Z. Prep and measurement faults act only on one axis.
        tx = EFFECTS[0][idx][0] if EFFECTS[0][idx] else None
        tz = EFFECTS[1][idx][0] if EFFECTS[1][idx] else None
        for wx, wz in ((1, 0), (1, 1), (0, 1)):
            if (wx and not tx) or (wz and not tz):
                continue
            if OPS[idx][0] in (3, 4, 5, 6) and wx and wz:
                continue
            yield 1.0/3.0, (tx if wx else ZERO), (tz if wz else ZERO)


def output_bad(x1, x2, z1, z2):
    xx = FIX[x1[1] ^ x2[1]]
    xy = FIX[x1[2] ^ x2[2]] ^ xx
    zx = FIX[z1[1] ^ z2[1]]
    zy = FIX[z1[2] ^ z2[2]] ^ zx
    return bool(BAD[x1[5] ^ x2[5] ^ xx ^ FIX[x1[3] ^ x2[3] ^ xx]]
                or BAD[z1[5] ^ z2[5] ^ zy ^ FIX[z1[3] ^ z2[3] ^ zy]])


def enumerate_depolarizing(storage=True):
    ids = [i for i, o in enumerate(OPS) if storage or o[0] > 2]
    opts = {i: list(pauli_options(i)) for i in ids}
    M = [[0.0]*(i+1) for i in range(7)]
    for i, j in combinations(ids, 2):
        if i // 142 == j // 142 and j < 284:
            continue
        prob = 0.0
        for wi, xi, zi in opts[i]:
            for wj, xj, zj in opts[j]:
                if not (xi[0] ^ xj[0]) and not (zi[0] ^ zj[0]) and output_bad(xi, xj, zi, zj):
                    prob += wi*wj
        if prob:
            r, c = sorted((OPS[i][0]-1, OPS[j][0]-1))
            M[c][r] += prob
    return M, len(ids)


def write_table(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(output):
    output.parent.mkdir(parents=True, exist_ok=True)
    adv, n_adv = enumerate_adversarial(True)
    nore, n_nore = enumerate_adversarial(False)
    dep, _ = enumerate_depolarizing(True)
    dep_nore, _ = enumerate_depolarizing(False)

    sum_adv = sum(map(sum, adv))
    sum_nore = sum(map(sum, nore))
    sum_dep = sum(map(sum, dep))
    sum_dep_nore = sum(map(sum, dep_nore))
    adv_match = all(adv[i][j] == PAPER_ALPHA[i][j] for i in range(7) for j in range(i+1))
    nore_match = all(nore[i][j] == (0 if i < 2 or j < 2 else PAPER_ALPHA[i][j])
                     for i in range(7) for j in range(i+1))
    dep_match = all(abs(dep[i][j] - PAPER_ALPHA_DEPOL[i][j]) <= 0.051
                    for i in range(7) for j in range(i+1))

    cases = [
        ("cnot_adversarial", sum_adv, math.comb(n_adv, 3), 50, 8, 36108, 36511, 2.739e-5),
        ("cnot_no_storage", sum_nore, math.comb(n_nore, 3), 46, 8, 23515, 23887, 4.186e-5),
        ("cnot_depolarizing", sum_dep, math.comb(n_adv, 3), 50, 8, 10256, 10665, 9.376e-5),
        ("cnot_depolarizing_no_storage", sum_dep_nore, math.comb(n_nore, 3), 46, 8, 6725, 7105, 1.407e-4),
        ("t_prep_adversarial", 2330, math.comb(521, 3), 521, 1, 6144, 6713, 1.4896e-4),
    ]
    rows = []
    for name, A, B, C, pw, paper_ap, paper_app, paper_eps in cases:
        Apr, App, eps0 = threshold(A, B, C, pw)
        rows.append(dict(case=name, locations=n_adv if "no_storage" not in name else n_nore,
                         A=A, B=B, C=C, A_prime=Apr, A_double_prime=App, epsilon_0=eps0,
                         paper_A_prime=paper_ap, paper_A_double_prime=paper_app,
                         paper_epsilon_0=paper_eps,
                         delta_epsilon_0=eps0-paper_eps))
    write_table(output.with_name("comparison.csv"), rows)
    matrix_rows = []
    for i in range(7):
        for j in range(i+1):
            matrix_rows.append(dict(kind="adversarial", row=i+1, col=j+1,
                                    computed=adv[i][j], paper=PAPER_ALPHA[i][j],
                                    delta=adv[i][j]-PAPER_ALPHA[i][j]))
            matrix_rows.append(dict(kind="depolarizing", row=i+1, col=j+1,
                                    computed=dep[i][j], paper=PAPER_ALPHA_DEPOL[i][j],
                                    delta=dep[i][j]-PAPER_ALPHA_DEPOL[i][j]))
    write_table(output.with_name("matrices.csv"), matrix_rows)
    result = dict(
        paper_id="arxiv:quant-ph/0504218",
        locations=dict(encoder=18, ec=142, exrec=n_adv, exrec_no_storage=n_nore,
                       B_cnot=math.comb(n_adv, 3), B_cnot_no_storage=math.comb(n_nore, 3)),
        adversarial_matrix=adv, depolarizing_matrix=dep,
        A_adversarial=sum_adv, A_no_storage=sum_nore,
        A_depolarizing=sum_dep, A_depolarizing_no_storage=sum_dep_nore,
        adversarial_exact_match=adv_match and nore_match,
        depolarizing_match=dep_match,
        thresholds=rows,
        paper_reproduced=adv_match and nore_match and dep_match,
    )
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    return result


def plot(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    with path.with_name("matrices.csv").open() as f:
        rows = list(csv.DictReader(f))
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.2), layout="constrained")
    ink, red, blue = "#202f42", "#b93d22", "#107e77"
    for ax, kind, title in ((axes[0], "adversarial", "Adversarial noise (exact integers)"),
                            (axes[1], "depolarizing", "Depolarizing noise (weighted)")):
        sub = [r for r in rows if r["kind"] == kind]
        comp = [float(r["computed"]) for r in sub]
        pap = [float(r["paper"]) for r in sub]
        x = np.arange(len(sub))
        ax.bar(x-0.18, comp, width=0.36, color=red, label="This work")
        ax.bar(x+0.18, pap, width=0.36, color=ink, label="AGP Sec. V.C")
        ax.set_yscale("log")
        ax.set_xticks(x[::2])
        ax.set_xticklabels([f"{r['row']}{r['col']}" for r in sub[::2]], fontsize=8)
        ax.set_xlabel(r"Location types $(i,j)$")
        ax.set_ylabel(r"$\alpha_{ij}$")
        ax.set_title(title, fontsize=10.5)
        ax.legend(frameon=False, fontsize=9)
        ax.spines[["right", "top"]].set_visible(False)
    fig.savefig(path.with_name("comparison.png"), dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    run(args.output)
    if args.plot:
        plot(args.output)
