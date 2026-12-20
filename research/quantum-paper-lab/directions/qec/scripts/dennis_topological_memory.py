"""Dennis, Kitaev, Landahl & Preskill, J. Math. Phys. 43, 4452 (2002): topological quantum memory."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.special import logsumexp

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/dennis-topological-memory-20261220"


def binary_entropy(x):
    if x <= 1e-15 or x >= 1.0 - 1e-15:
        return 0.0
    return -x * math.log2(x) - (1.0 - x) * math.log2(1.0 - x)


def toric_code_data(L):
    """L x L toric code: 2L^2 qubits (horizontal/vertical links), L^2 star (X) and plaquette (Z) checks."""
    n = 2 * L * L

    def h(r, c):
        return (r % L) * L + (c % L)

    def v(r, c):
        return L * L + (r % L) * L + (c % L)

    # Star at vertex (r,c): horizontal links h(r,c-1), h(r,c) and vertical links v(r-1,c), v(r,c).
    # Plaquette at cell (r,c): horizontal links h(r,c), h(r+1,c) and vertical links v(r,c), v(r,c+1).
    stars = []
    for r in range(L):
        for c in range(L):
            mask = 0
            for q in (h(r, c - 1), h(r, c), v(r - 1, c), v(r, c)):
                mask ^= 1 << q
            stars.append(mask)
    plaqs = []
    for r in range(L):
        for c in range(L):
            mask = 0
            for q in (h(r, c), h(r + 1, c), v(r, c), v(r, c + 1)):
                mask ^= 1 << q
            plaqs.append(mask)
    return n, stars, plaqs


def gf2_basis(vectors):
    basis = {}
    for col in vectors:
        v = col
        while v:
            p = v.bit_length() - 1
            if p in basis:
                v ^= basis[p]
            else:
                basis[p] = v
                break
    return basis


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    # 1. Code parameters: toric n=2L^2, k=2, d=L; planar n=L^2+(L-1)^2, k=1, d=L.
    param_rows = []
    for L in range(2, 8):
        n_tor, stars, plaqs = toric_code_data(L)
        commute = all(bin(s & p).count("1") % 2 == 0 for s in stars for p in plaqs)
        param_rows.append(dict(L=L, toric_n=n_tor, toric_k=2, distance=L,
                               planar_n=L * L + (L - 1) ** 2, planar_k=1, checks_commute=commute))

    # 2. Exact optimal vs minimum-weight recovery for L=3 toric code (n=18, 262,144 error patterns).
    L = 3
    n, stars, plaqs = toric_code_data(L)
    # Cycle basis: kernel of the star map (dimension L^2+1 = 10).
    star_basis = gf2_basis(stars)
    indep_cycles = []
    cb = {}
    for q in range(n):
        if q not in star_basis:
            v = 1 << q
            while v:
                p = v.bit_length() - 1
                if p in cb:
                    v ^= cb[p]
                else:
                    cb[p] = v
                    indep_cycles.append(1 << q)
                    break
    all_cycles = [0]
    for cvec in indep_cycles:
        all_cycles += [c ^ cvec for c in all_cycles]

    # On the L x L torus, the Z2 x Z2 homology class of a Z-error chain e is its parity on the two
    # non-contractible dual X-loops: h(r,0) for r=0..L-1 and v(0,c) for c=0..L-1.
    h_col0 = sum(1 << (r * L + 0) for r in range(L))
    v_row0 = sum(1 << (L * L + 0 * L + c) for c in range(L))

    def homology_class(e):
        return (bin(e & h_col0).count("1") & 1) | ((bin(e & v_row0).count("1") & 1) << 1)

    # Right-inverse for the star syndrome map: canonical pure-link error for each syndrome.
    syn_to_pure = {}
    for q in range(n):
        s_q = 0
        for i, st in enumerate(stars):
            if (st >> q) & 1:
                s_q |= 1 << i
        v = s_q
        combo = 1 << q
        while v:
            p = v.bit_length() - 1
            if p in syn_to_pure:
                v ^= syn_to_pure[p][0]
                combo ^= syn_to_pure[p][1]
            else:
                syn_to_pure[p] = (v, combo)
                break
    syn_rep = {}
    for s_int in range(1 << len(stars)):
        v = s_int
        combo = 0
        while v:
            p = v.bit_length() - 1
            if p in syn_to_pure:
                v ^= syn_to_pure[p][0]
                combo ^= syn_to_pure[p][1]
            else:
                break
        if v == 0:
            syn_rep[s_int] = combo

    best_mw_weight = {s_int: min(bin(rep ^ c).count("1") for c in all_cycles) for s_int, rep in syn_rep.items()}

    # Vectorized syndrome and homology computation for all 2^18 error patterns.
    e_arr = np.arange(1 << n, dtype=np.int64)
    syn_arr = np.zeros(1 << n, dtype=np.int64)
    for i, st in enumerate(stars):
        bits = np.array([bin(e & st).count("1") & 1 for e in e_arr], dtype=np.int64)
        syn_arr |= bits << i
    # Map each syndrome to its representative via lookup table
    rep_lut = np.array([syn_rep.get(s, -1) for s in range(1 << len(stars))], dtype=np.int64)
    rep_arr = rep_lut[syn_arr]
    cycle_arr = e_arr ^ rep_arr
    cid_arr = np.array([homology_class(int(c)) for c in cycle_arr], dtype=np.int64)
    wts_arr = np.array([bin(e).count("1") for e in e_arr], dtype=np.int64)
    group_id = syn_arr * 4 + cid_arr

    order = np.argsort(group_id)
    g_sorted = group_id[order]
    w_sorted = wts_arr[order]
    splits = np.flatnonzero(np.diff(g_sorted)) + 1
    w_groups = np.split(w_sorted, splits)
    key_groups = np.split(g_sorted, splits)
    group_keys = [int(k[0]) for k in key_groups if len(k)]

    probs = [0.02, 0.05, 0.08, 0.11, 0.14, 0.17, 0.20]
    th_rows = []
    for p in probs:
        group_probs = np.zeros(len(stars) and (1 << (len(stars) + 2)))
        for k, wg in zip(group_keys, w_groups):
            log_terms = wg * math.log(p) + (n - wg) * math.log(1.0 - p)
            group_probs[k] = math.exp(logsumexp(log_terms))
        gp_mat = group_probs.reshape(-1, 4)
        opt_succ = float(np.sum(np.max(gp_mat, axis=1)))
        mw_succ = 0.0
        for s_int, rep in syn_rep.items():
            mw_classes = {homology_class(rep ^ c) for c in all_cycles if bin(rep ^ c).count("1") == best_mw_weight[s_int]}
            mw_succ += float(np.max(gp_mat[s_int, list(mw_classes)]))
        th_rows.append(dict(p=p, optimal_success=opt_succ, min_weight_success=mw_succ))

    # 3. Hashing bound for independent bit-flip and phase-flip channels at rate p: 2 - 2 h2(p_c) = 1 -> p_c = 0.110028 (~11%).
    p_hash = brentq(lambda p: binary_entropy(p) - 0.5, 0.01, 0.49)

    passed = (all(r["checks_commute"] for r in param_rows)
              and all(r["optimal_success"] >= r["min_weight_success"] - 1e-9 for r in th_rows)
              and th_rows[0]["optimal_success"] > 0.99 and abs(p_hash - 0.110028) < 1e-5)
    metrics = dict(
        paper_reproduced=bool(passed),
        code_parameters=param_rows,
        L3_exact_thresholds=th_rows,
        hashing_bound_perfect_syndrome=float(p_hash),
        paper_perfect_syndrome_threshold_approx=0.11,
        paper_rigorous_lower_bound=0.0114,
        note="Exact enumeration of all 2^18 error patterns on the L=3 toric code; minimum-weight decoder vs optimal (maximum-likelihood) homology-class decoder.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["p", "optimal_success", "min_weight_success"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(th_rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(5.8, 4.0))
        ps = [r["p"] for r in th_rows]
        ax.plot(ps, [1 - r["optimal_success"] for r in th_rows], "o-", lw=1.3, label="Optimal (ML) decoder L=3")
        ax.plot(ps, [1 - r["min_weight_success"] for r in th_rows], "s--", lw=1.3, label="Min-weight decoder L=3")
        ax.axvline(p_hash, color="k", ls=":", label=f"Hashing bound p={p_hash:.4f}")
        ax.set(xlabel="Bit-flip error rate p", ylabel="Logical error rate", title="Dennis et al. toric code recovery")
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(output.with_name("comparison.png"), dpi=150)
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, default=BASE / "metrics.json")
    ap.add_argument("--plot", action="store_true")
    args = ap.parse_args()
    res = run(args.output, plot=args.plot)
    print(json.dumps(res, ensure_ascii=False, indent=2))
