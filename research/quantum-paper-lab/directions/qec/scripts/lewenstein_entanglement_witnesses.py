"""Lewenstein, Kraus, Cirac & Horodecki, PRA 62, 052310 (2000): optimization of entanglement witnesses."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/lewenstein-entanglement-witnesses-20261220"

SX = np.array([[0, 1], [1, 0]], dtype=complex)
I4 = np.eye(4)


def horodecki_rho_b(b):
    """Eq. (23): 2x4 edge PPT entangled state for 0<b<1 (separable at b=0,1)."""
    rho = np.zeros((8, 8), dtype=complex)
    for i in range(4):
        rho[i, i] = b
        rho[4 + i, 4 + i] = b
    rho[0, 5] = rho[5, 0] = b
    rho[1, 6] = rho[6, 1] = b
    rho[2, 7] = rho[7, 2] = b
    rho[4, 4] = rho[7, 7] = (1.0 + b) / 2.0
    rho[4, 7] = rho[7, 4] = math.sqrt(max(0.0, 1.0 - b * b)) / 2.0
    return rho / (7.0 * b + 1.0)


def tilde_rho_b(b):
    """Eq. (24): V_B rho_b V_B^dagger with V_B = (1/sqrt2)[(I+i*sx)_{03} + (I+i*sx)_{12}]."""
    i2 = np.eye(2)
    vb = np.zeros((4, 4), dtype=complex)
    vb[np.ix_([0, 3], [0, 3])] = (i2 + 1j * SX) / math.sqrt(2.0)
    vb[np.ix_([1, 2], [1, 2])] = (i2 + 1j * SX) / math.sqrt(2.0)
    rho = horodecki_rho_b(b)
    return np.kron(I4[:2, :2], vb) @ rho @ np.kron(I4[:2, :2], vb).conj().T


def partial_transpose_b(rho, d_a=2, d_b=4):
    return rho.reshape(d_a, d_b, d_a, d_b).transpose(0, 3, 2, 1).reshape(d_a * d_b, d_a * d_b)


def als_product_min(W, n_restarts=12, n_iter=60, seed=0):
    """Alternating least squares to approximate inf_{|e,f>} <e,f| W |e,f> over unit product vectors."""
    rng = np.random.default_rng(seed)
    best = 1e9
    d_a, d_b = 2, 4
    for _ in range(n_restarts):
        e = rng.normal(size=d_a) + 1j * rng.normal(size=d_a)
        f = rng.normal(size=d_b) + 1j * rng.normal(size=d_b)
        e /= np.linalg.norm(e); f /= np.linalg.norm(f)
        for _ in range(n_iter):
            # Minimize f^dag W_e f where W_e = <e| W |e> (4x4 Hermitian)
            We = np.einsum("a,abcd,c->bd", e.conj(), W.reshape(2, 4, 2, 4), e)
            ev, vec = np.linalg.eigh(We)
            f = vec[:, 0]
            Wf = np.einsum("b,abcd,d->ac", f.conj(), W.reshape(2, 4, 2, 4), f)
            eve, vece = np.linalg.eigh(Wf)
            e = vece[:, 0]
        val = float((np.kron(e, f).conj() @ W @ np.kron(e, f)).real)
        best = min(best, val)
    return best


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. Eq. (23)-(24): rho_b and tilde_rho_b positivity and PPT property for b in [0,1]
    ppt_rows = []
    for b in (0.0, 0.2, 0.5, 0.8, 1.0):
        rho = horodecki_rho_b(b)
        trho = tilde_rho_b(b)
        min_eig = float(np.min(np.linalg.eigvalsh(rho)))
        min_pt = float(np.min(np.linalg.eigvalsh(partial_transpose_b(rho))))
        min_trho = float(np.min(np.linalg.eigvalsh(trho)))
        min_trho_pt = float(np.min(np.linalg.eigvalsh(partial_transpose_b(trho))))
        sym_diff = float(np.max(np.abs(partial_transpose_b(trho) - trho)))
        ppt_rows.append(dict(b=b, min_eig=min_eig, min_pt=min_pt, min_trho=min_trho, min_trho_pt=min_trho_pt,
                             tilde_sym_err=sym_diff))
        rows.append(dict(section="ppt_family", b=b, min_eig=min_eig, min_pt=min_pt, eps1=None))

    # 2. Lemma 6: W_b = P1 + P1^T, epsilon_1 > 0, W_1 = W_b - epsilon_1 I detects tilde_rho_b
    w_rows = []
    for b in (0.2, 0.5, 0.8):
        trho = tilde_rho_b(b)
        ev, vec = np.linalg.eigh(trho)
        P1 = (vec[:, ev < 1e-9] @ vec[:, ev < 1e-9].conj().T).astype(complex)
        trho_pt = partial_transpose_b(trho)
        ev_q, vec_q = np.linalg.eigh(trho_pt)
        Q1 = (vec_q[:, ev_q < 1e-9] @ vec_q[:, ev_q < 1e-9].conj().T).astype(complex)
        Wb = (P1 + partial_transpose_b(Q1)) / float(np.trace(P1 + Q1).real)
        eps1 = als_product_min(Wb, n_restarts=200, n_iter=100, seed=42)
        W1 = (Wb - eps1 * np.eye(8)) / (1.0 - 8 * eps1)
        det_val = float(np.trace(W1 @ trho).real)
        # 5000 random separable product states
        rng = np.random.default_rng(99)
        min_sep = 1e9
        for _ in range(5000):
            e = rng.normal(size=2) + 1j * rng.normal(size=2); e /= np.linalg.norm(e)
            f = rng.normal(size=4) + 1j * rng.normal(size=4); f /= np.linalg.norm(f)
            v = np.kron(e, f)
            min_sep = min(min_sep, float((v.conj() @ W1 @ v).real))
        w_rows.append(dict(b=b, eps1=eps1, W1_detects=det_val, min_sep_sample=min_sep,
                           trace_W1=float(np.trace(W1).real), min_eig_W1=float(np.linalg.eigvalsh(W1)[0])))
        rows.append(dict(section="witness", b=b, min_eig=w_rows[-1]["min_eig_W1"], min_pt=None, eps1=eps1))

    max_ppt_viol = max(0., max(-r[k] for r in ppt_rows for k in ("min_eig", "min_pt", "min_trho", "min_trho_pt")))
    min_w1_sep = min(r["min_sep_sample"] for r in w_rows)
    all_detect = all(r["W1_detects"] < -1e-4 for r in w_rows)
    max_sym_err = max(r["tilde_sym_err"] for r in ppt_rows)
    passed = (max_ppt_viol < 1e-10 and max_sym_err < 1e-12 and all(r["eps1"] > 1e-4 for r in w_rows)
              and min_w1_sep >= -1e-6 and all_detect and all(r["min_eig_W1"] < 0 and abs(r["trace_W1"] - 1) < 1e-12 for r in w_rows))
    metrics = dict(
        paper_reproduced=False,
        local_checks_passed=bool(passed),
        ppt_family=ppt_rows,
        max_ppt_violation=max_ppt_viol,
        tilde_rho_symmetry_max_err=max_sym_err,
        witness_construction=w_rows,
        min_separable_expectation=min_w1_sep,
        pending=["Subsequent optimization and optimality", "Positive map construction"],
        note="First witness only. Epsilon is a numerical upper bound on the product minimum. Random samples cannot certify block positivity or optimality.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["section", "b", "min_eig", "min_pt", "eps1"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        bs = np.linspace(0.0, 1.0, 101)
        min_eigs = [float(np.min(np.linalg.eigvalsh(horodecki_rho_b(float(b))))) for b in bs]
        min_pts = [float(np.min(np.linalg.eigvalsh(partial_transpose_b(horodecki_rho_b(float(b)))))) for b in bs]
        ax1.plot(bs, min_eigs, "-", label="min eig(rho_b)")
        ax1.plot(bs, min_pts, "--", label="min eig(rho_b^T_B)")
        ax1.axhline(0.0, color="black", lw=0.8)
        ax1.set(xlabel="b", ylabel="Minimum eigenvalue", title="Lewenstein Fig.: edge PPTES family (Eq. 23)")
        ax1.legend(fontsize=8)
        ax2.plot([r["b"] for r in w_rows], [r["eps1"] for r in w_rows], "o-", label="estimated epsilon_1")
        ax2.plot([r["b"] for r in w_rows], [-r["W1_detects"] for r in w_rows], "s--", label="-Tr(W_1 tilde_rho_b) > 0")
        ax2.set(xlabel="b", ylabel="Value", title="Lemma 6: non-decomposable witness detection")
        ax2.legend(fontsize=8)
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
