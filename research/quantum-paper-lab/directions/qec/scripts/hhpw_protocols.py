"""HHPW (arXiv:1703.07847v3, QIC 17, 2018): inner codes, prefactors, and uniform-angle runs."""
import argparse
from collections import Counter
import csv
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bravyi_kitaev as bk

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/"results/hhpw-protocols-20261219"
SOURCE_SHA = "5002e86e7c68457ec10e37ed7d1c5d1053033dfc9402b9ccc3ef926638c00adb"


def gf2_basis(rows):
    """Independent binary rows as Python ints (bit j = column j)."""
    basis = {}
    for row in rows:
        x = int(row)
        while x:
            p = x.bit_length() - 1
            if p in basis:
                x ^= basis[p]
            else:
                basis[p] = x
                break
    return [basis[p] for p in sorted(basis, reverse=True)]


def parse_rows(text):
    return [int(line.strip(), 2) for line in text.strip().splitlines() if line.strip()]


def dual_low_weight(stab_rows, n, max_w):
    """Count vectors in S^perp of each weight <= max_w via meet-in-the-middle (w<=6)."""
    from collections import defaultdict
    # Column signatures: x is in S^perp iff the columns of S on supp(x) sum to zero.
    sig = [sum(((row >> q) & 1) << i for i, row in enumerate(stab_rows))
           for q in range(n)]
    singles, pairs, triples = defaultdict(list), defaultdict(list), defaultdict(list)
    for a in range(n):
        singles[sig[a]].append(1 << a)
        for b in range(a+1, n):
            pairs[sig[a] ^ sig[b]].append((1 << a) | (1 << b))
            if max_w >= 5:
                for c in range(b+1, n):
                    triples[sig[a] ^ sig[b] ^ sig[c]].append((1 << a) | (1 << b) | (1 << c))
    found = set(singles.get(0, [])) | set(pairs.get(0, [])) | set(triples.get(0, []))
    for s, lst in pairs.items():
        if s in singles:
            found.update(p ^ q for p in lst for q in singles[s])
    if max_w >= 4:
        for s, lst in pairs.items():
            if s in pairs:
                found.update(p ^ q for i, p in enumerate(lst) for q in lst[i+1:])
    if max_w >= 5:
        for s, lst in triples.items():
            if s in pairs:
                found.update(t ^ p for t in lst for p in pairs[s])
    if max_w >= 6:
        for s, lst in triples.items():
            if s in triples:
                found.update(t ^ p for i, t in enumerate(lst) for p in lst[i+1:])
    counts = Counter()
    for mask in found:
        if mask:
            counts[mask.bit_count()] += 1
    return counts


def golay_23_weight7():
    """Weight-7 codewords of the cyclic [23,12,7] Golay code (odd coset of [[23,1,7]])."""
    g = (1 << 11) | (1 << 9) | (1 << 7) | (1 << 6) | (1 << 5) | (1 << 1) | 1
    counts = Counter()
    for m in range(1 << 12):
        p = 0
        for i in range(12):
            if (m >> i) & 1:
                p ^= g << i
        counts[p.bit_count()] += 1
    # Puncturing one coordinate of the extended Golay code gives odd-weight logical operators.
    # Every weight-7 word in the cyclic [23,12,7] code has odd weight and lies in S^perp \ S.
    return counts[7]


STEANE = parse_rows("""
0001111
0110011
1010101
""")
COLOR17 = parse_rows("""
11011010101000010
01100011001100110
00110110010011001
00010101000111110
00001110010011101
00000101000110000
00000011111011010
00000001010100001
""")
CODE21 = parse_rows("""
100000000011110110100
010000000001111011010
001000000110110011001
000100000011011001101
000010000001101100111
000001000110111000110
000000100101010010111
000000010100100111110
000000001100011101011
""")
HADAMARD16 = parse_rows("""
1111111111111111
1111111100000000
1111000011110000
1100110011001100
1010101010101010
""")


def code4_prefactor():
    """Exact 16-dim evaluation of all C(18,2)=153 double-fault events for protocol 4."""
    from itertools import combinations
    I = np.eye(2)
    X = I[::-1]
    Z = np.diag([1.0, -1.0])
    H = (X + Z) / math.sqrt(2)

    def P(word):
        out = np.array([[1.0]])
        for c in word:
            out = np.kron(out, {"I": I, "X": X, "Y": X @ Z, "Z": Z}[c])
        return out

    J = np.eye(16)
    A = (P("XXII") + P("IZZI")) / math.sqrt(2)
    B = (P("ZZII") + P("IXXI")) / math.sqrt(2)
    V = np.kron(np.kron(H, H), np.kron(H, H))
    Q = (J + P("XXXX")) @ (J + P("ZZZZ")) / 4
    R = [(Q @ (J + i*A) @ (J + j*B) / 4) for i in (1, -1) for j in (1, -1)]
    v = np.linalg.eigh(R[0])[1][:, -1]
    E = [P("I"*k + "Y" + "I"*(3-k)) for k in range(4)]
    bad_total = 0.0
    for faults in combinations(range(18), 2):
        v0 = v.copy()
        for k in faults:
            if k < 2:
                v0 = [P("XYZI"), P("ZYXI")][k] @ v0

        def layer(start):
            a = J
            for k in faults:
                if start <= k < start + 8:
                    a = E[(k-start) % 4] @ a
            return a

        a = layer(2)
        b = layer(10)
        sign = (-1)**sum(2 <= k < 6 or 10 <= k < 14 for k in faults)
        w = b @ (A @ a + sign * V @ A @ a @ V) @ v0 / 2
        bad_total += float(sum(w @ r @ w for r in R[1:]))
    return round(bad_total)


def h_code16_prefactors():
    """Weight-4 logical classes of the [16,5,8] Hadamard CSS code for protocols 16 and 20."""
    S = HADAMARD16
    pairs = [(1, 2), (3, 4), (1, 3), (2, 4), (1, 4), (2, 3)]
    L = [S[i] & S[j] for i, j in pairs]

    def logical_class(x):
        a = sum(((x & l).bit_count() & 1) << i for i, l in enumerate(L))
        return ((a >> 0) & 3, (a >> 2) & 3, (a >> 4) & 3)

    w4 = [x for x in range(1 << 16)
          if x.bit_count() == 4 and all(((x & s).bit_count() & 1) == 0 for s in S)]
    D = Counter(logical_class(x) for x in w4)
    assert len(w4) == 140 and len(D) == 35 and set(D.values()) == {4}

    def bad_weight(v, j):
        good, passed = Fraction(1), Fraction(1)
        for i, x in enumerate(v):
            good *= [1, Fraction(1, 4), Fraction(1, 4), 0][x]
            if i > j and x in (1, 2):
                passed *= Fraction(1, 2)
        return passed - good

    stages = [int(8 * sum(count * bad_weight(v, j) for v, count in D.items()))
              for j in range(3)]
    front = 3 * 12**2 + 6 * 12 * 32
    c16 = front + 2 * sum(stages)
    # Protocol 20 adds two logical operators as stabilizers (inferred choice for [[16,2,4]]).
    S20 = S + [L[2], L[4]]
    D20 = Counter(sum(((x & L[i]).bit_count() & 1) << i for i in (0, 1))
                  for x in range(1 << 16) if x.bit_count() <= 4
                  and all(((x & s).bit_count() & 1) == 0 for s in S20))
    c20 = int(front + 3 * 2 * 8 * ((D20[1] + D20[2]) * Fraction(3, 4) + D20[3]))
    return dict(weight4=140, classes=35, stages=stages, c16=c16, c20=c20)


def protocol_table():
    """Compute exact leading-order coefficients C for all nine protocols."""
    steane_w3 = dual_low_weight(STEANE, 7, 3)[3]
    color_w5 = dual_low_weight(COLOR17, 17, 5)[5]
    code21_w5 = dual_low_weight(CODE21, 21, 5)[5]
    golay_w7 = golay_23_weight7()
    bk_sums = bk.weight_sums(bk.fifteen_to_one())
    # Leading cubic coefficient of BK 15-to-1 conditional output error.
    bk_c3 = int(round(bk.distill(bk_sums, 1e-5)[1] / 1e-15))
    c4 = code4_prefactor()
    c7 = steane_w3 * 4 + 7
    c15 = bk_c3
    c16_info = h_code16_prefactors()
    c16, c20 = c16_info["c16"], c16_info["c20"]
    c17 = color_w5 * 16 + c7 * 17
    c21 = code21_w5 * 16 + 3 * c7 * 21
    c22 = 4 * code21_w5 * 16 + 4 * code21_w5
    c23 = golay_w7 * 64 + 23 * c17
    rows = [
        # label, d, nT_per_out, n_out, computed_C, paper_C
        ("4", 2, 9, 2, c4, 45),
        ("7", 3, 15, 1, c7, 35),
        ("15", 3, 15, 1, c15, 35),
        ("16", 4, 41, 6, c16, 7300),
        ("17", 5, 49, 1, c17, 1400),
        ("20", 4, 41, 6, c20, 3900),
        ("21", 5, 29, 3, c21, 2500),
        ("22", 5, 43, 4, c22, 1400),
        ("23", 7, 95, 1, c23, 49000),
    ]
    out = []
    for label, d, nt, nout, c, paper_c in rows:
        # Paper reports prefactors to two significant digits.
        rounded = float(f"{c:.2g}")
        out.append(dict(protocol=label, paper_d=d, paper_nT_per_out=nt, paper_n_out=nout,
                        computed_C=c, paper_C=paper_c, rounded_C=rounded,
                        delta=rounded-paper_c, passed=(rounded == paper_c)))
    meta = dict(steane_w3=steane_w3, color_w5=color_w5, code21_w5=code21_w5,
                golay_w7=golay_w7, bk_c3=bk_c3, **c16_info)
    return out, meta


def logical_states(S, n):
    words = [0]
    for s in S:
        words += [w ^ s for w in words]
    idx0 = np.array(words, dtype=np.int64)
    idx1 = idx0 ^ ((1 << n) - 1)
    psi0 = np.zeros(1 << n, dtype=np.complex128)
    psi0[idx0] = 1.0 / math.sqrt(len(idx0))
    psi1 = np.zeros(1 << n, dtype=np.complex128)
    psi1[idx1] = 1.0 / math.sqrt(len(idx1))
    return psi0, psi1, idx0


def simulate_steane_batch(theta, batch, rng):
    """Pure-state simulation of the Steane H-measurement with uniform-angle T gates."""
    S, n = STEANE, 7
    N = n + 1
    psi0, psi1, idx0 = logical_states(S, n)
    x1 = rng.uniform(-theta, theta, size=(batch, n))
    x2 = rng.uniform(-theta, theta, size=(batch, n))
    u = rng.uniform(-theta, theta, size=(batch, 1))
    state = np.cos(math.pi/8 + u/2)*psi0[None, :] + np.sin(math.pi/8 + u/2)*psi1[None, :]
    state = (np.concatenate([state, state], axis=1) / math.sqrt(2)).reshape(batch, 1 << N)
    # H = T Z T^dagger with T = R_Y(pi/4): apply T^dagger, then CZ, then T.
    for layer, xs in ((0, x1), (1, x2)):
        for q in range(n):
            ang = (-math.pi/4 if layer == 0 else math.pi/4) + xs[:, q]
            c, s = np.cos(ang/2), np.sin(ang/2)
            st = state.reshape(batch, 1 << (N-1-q), 2, 1 << q)
            a, b = st[:, :, 0, :].copy(), st[:, :, 1, :].copy()
            st[:, :, 0, :] = c[:, None, None]*a - s[:, None, None]*b
            st[:, :, 1, :] = s[:, None, None]*a + c[:, None, None]*b
            state = st.reshape(batch, 1 << N)
            if layer == 0:
                st = state.reshape(batch, 2, 1 << (N-2-q), 2, 1 << q)
                st[:, 1, :, 1, :] *= -1
                state = st.reshape(batch, 1 << N)
    st = state.reshape(batch, 2, 1 << n)
    proj = (st[:, 0, :] + st[:, 1, :]) / math.sqrt(2)
    words = [0]
    for s in S:
        words += [w ^ s for w in words]
    arange = np.arange(1 << n, dtype=np.int64)
    out = proj.copy()
    for w in words[1:]:
        out += proj[:, arange ^ w]
    out /= len(words)
    c0 = out[:, idx0].sum(axis=1) / math.sqrt(len(idx0))
    c1 = out[:, idx0 ^ ((1 << n)-1)].sum(axis=1) / math.sqrt(len(idx0))
    acc = np.sum(np.abs(out)**2, axis=1)
    c0 /= np.sqrt(acc)
    c1 /= np.sqrt(acc)
    c, s = math.cos(math.pi/8), math.sin(math.pi/8)
    fid = np.abs(c*c0 + s*c1)**2
    return 1.0 - fid, acc


def write_table(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(output, samples=20000, seed=20261219):
    output.parent.mkdir(parents=True, exist_ok=True)
    table, meta = protocol_table()
    write_table(output.with_name("comparison.csv"), table)
    rng = np.random.default_rng(seed)
    mc_rows = []
    for theta in (0.15, 0.20, 0.30, 0.40):
        eps = 0.5 - math.sin(theta)/(2*theta)
        err, acc = simulate_steane_batch(theta, samples, rng)
        mean_err = float(np.mean(err))
        se = float(np.std(err, ddof=1)/math.sqrt(samples))
        lead = 35 * eps**3
        mc_rows.append(dict(protocol="7", theta=theta, epsilon_in=eps,
                            epsilon_out=mean_err, std_error=se, samples=samples,
                            acceptance=float(np.mean(acc)),
                            leading_term=lead, through_fourth=lead + 105 * eps**4, ratio_to_leading=mean_err/lead))
    write_table(output.with_name("monte_carlo.csv"), mc_rows)
    # Diagnostic only. Neither asymptotic expansion is an exact finite-angle prediction.
    within_3se = all(abs(r["epsilon_out"] - r["through_fourth"]) <= 3 * r["std_error"]
                     for r in mc_rows)
    result = dict(
        paper_id="arxiv:1703.07847",
        inner_codes=meta,
        protocols=table,
        all_prefactors_match=all(r["passed"] for r in table),
        steane_monte_carlo=mc_rows,
        monte_carlo_consistent=within_3se,
        paper_reproduced=False,  # resources are transcriptions, code 20 is inferred
    )
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    return result


def plot(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    with path.with_name("comparison.csv").open() as f:
        table = list(csv.DictReader(f))
    with path.with_name("monte_carlo.csv").open() as f:
        mc = list(csv.DictReader(f))
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.2), layout="constrained")
    ink, red, blue = "#202f42", "#b93d22", "#107e77"
    ax = axes[0]
    labels = [r["protocol"] for r in table]
    comp = [int(r["computed_C"]) for r in table]
    pap = [int(r["paper_C"]) for r in table]
    x = np.arange(len(table))
    ax.bar(x-0.18, comp, width=0.36, color=red, label="Exact enumeration")
    ax.bar(x+0.18, pap, width=0.36, color=ink, label="Paper (2 sig. figs)")
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_xlabel("Protocol (inner code)")
    ax.set_ylabel("Leading prefactor C")
    ax.set_title("Nine protocols: ε_out = C ε_in^d")
    ax.legend(frameon=False, fontsize=9)
    ax.spines[["right", "top"]].set_visible(False)

    ax = axes[1]
    th = [float(r["epsilon_in"]) for r in mc]
    err = [float(r["epsilon_out"]) for r in mc]
    se = [float(r["std_error"]) for r in mc]
    lead = [float(r["leading_term"]) for r in mc]
    e_grid = np.linspace(min(th)*0.85, max(th)*1.05, 100)
    ax.plot(e_grid, 35 + 105*e_grid + 378*e_grid**2, "--", color=blue, label="35 + 105ε + 378ε² (BK polynomial)")
    ax.axhline(35, ls=":", color=ink, label="35 (leading prefactor)")
    ratios = [e/t**3 for e, t in zip(err, th)]
    rel_se = [3*s/t**3 for s, t in zip(se, th)]
    ax.errorbar(th, ratios, yerr=rel_se, fmt="o", color=red, capsize=4, label="Steane pure-state MC (±3 SE)")
    ax.set_xlabel("Input error ε_in = 1/2 − sin(θ)/(2θ)")
    ax.set_ylabel("Output error ε_out / ε_in³")
    ax.set_title("Uniform-angle simulation: ratio to ε_in³")
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    ax.spines[["right", "top"]].set_visible(False)
    fig.savefig(path.with_name("comparison.png"), dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=20000)
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    run(args.output, args.samples)
    if args.plot:
        plot(args.output)
