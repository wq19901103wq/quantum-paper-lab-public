"""Dennis, Kitaev, Landahl & Preskill, J. Math. Phys. 43, 4452 (2002): topological quantum memory."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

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
        commute = all((s & p).bit_count() % 2 == 0 for s in stars for p in plaqs)
        k_tor = n_tor - len(gf2_basis(stars)) - len(gf2_basis(plaqs))
        param_rows.append(dict(L=L, toric_n=n_tor, toric_k=k_tor, distance=L,
                               planar_n=L * L + (L - 1) ** 2, planar_k=1, checks_commute=commute))

    # 2. Exact optimal vs minimum-weight recovery for L=3 toric code (n=18, 262,144 error patterns).
    L = 3
    n, stars, _ = toric_code_data(L)
    errors = range(1 << n)
    syndromes = np.zeros(len(errors), dtype=np.int64)
    for vertex, star in enumerate(stars):
        parity = np.fromiter(((error & star).bit_count() & 1 for error in errors),
                             dtype=np.int64, count=len(errors))
        syndromes |= parity << vertex

    # For equal syndromes, the XOR of two chains is closed. Equal cut
    # parities then imply trivial relative homology. Choosing a reference
    # chain would only permute the four labels within that syndrome.
    horizontal = sum(1 << (r * L) for r in range(L))
    vertical = sum(1 << (L * L + c) for c in range(L))
    classes = np.fromiter(
        (((error & horizontal).bit_count() & 1) | (((error & vertical).bit_count() & 1) << 1)
         for error in errors), dtype=np.int64, count=len(errors))
    weights = np.fromiter((error.bit_count() for error in errors),
                          dtype=np.int64, count=len(errors))
    counts = np.bincount((4 * syndromes + classes) * (n + 1) + weights,
                         minlength=(1 << len(stars)) * 4 * (n + 1))
    counts = counts.reshape(-1, 4, n + 1)
    w = np.arange(n + 1)
    class_min = np.min(np.where(counts > 0, w, n + 1), axis=2)
    min_weight_classes = class_min == class_min.min(axis=1, keepdims=True)

    th_rows = []
    probability_mass_errors = []
    for p in (0.02, 0.05, 0.08, 0.11, 0.14, 0.17, 0.20):
        class_probs = counts @ (p**w * (1 - p)**(n - w))
        probability_mass_errors.append(abs(float(class_probs.sum()) - 1))
        opt_succ = float(class_probs.max(axis=1).sum())
        # Retain the best posterior tie-break among minimum-weight classes.
        mw_succ = float(np.where(min_weight_classes, class_probs, 0).max(axis=1).sum())
        th_rows.append(dict(p=p, optimal_success=opt_succ, min_weight_success=mw_succ))

    # h2 is strictly increasing on [0, 0.5]; bisect the zero of 1 - 2 h2(p).
    lo, hi = 0.0, 0.5
    for _ in range(50):
        mid = (lo + hi) / 2
        if binary_entropy(mid) < 0.5:
            lo = mid
        else:
            hi = mid
    p_hash = (lo + hi) / 2

    p_low = th_rows[0]["p"]
    low_weight_mass = (1 - p_low)**n + n * p_low * (1 - p_low)**(n - 1)
    metrics = dict(
        paper_reproduced=False,
        code_parameters=param_rows,
        L3_exact_thresholds=th_rows,
        hashing_bound_perfect_syndrome=float(p_hash),
        paper_perfect_syndrome_threshold_approx=0.11,
        paper_rigorous_lower_bound=0.0114,
        local_checks=dict(
            source="https://arxiv.org/pdf/quant-ph/0110143v1#page=18",
            toric_rank_and_commutation=all(
                r["toric_k"] == 2 and r["checks_commute"] for r in param_rows),
            error_patterns=int(counts.sum()),
            syndromes=int(np.count_nonzero(counts.any(axis=(1, 2)))),
            max_probability_mass_error=max(probability_mass_errors),
            zero_and_single_error_probability_at_p_0_02=low_weight_mass,
            min_weight_covers_zero_and_single_error_mass=(
                th_rows[0]["min_weight_success"] >= low_weight_mass - 1e-12),
            optimal_at_least_min_weight=all(
                r["optimal_success"] >= r["min_weight_success"] - 1e-9 for r in th_rows),
            hashing_bound_delta_from_paper_approx=float(p_hash - 0.11),
        ),
        note=("Local L=3 torus enumeration with perfect syndrome and posterior tie-breaking "
              "among minimum-weight classes. The planar parameters and distance are formula "
              "references. The hashing root alone does not establish a decoding threshold. "
              "Paper phase diagrams and the rigorous lower-bound derivation were not reproduced."),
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
        ax.set(xlabel="Bit-flip error rate p", ylabel="Logical error rate", title="Local L=3 toric code recovery")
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
