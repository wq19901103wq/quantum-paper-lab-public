"""Bennett, Bernstein, Popescu & Schumacher, PRA 53, 2046 (1996): concentrating partial entanglement by local operations."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.special import gammaln

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/bennett-entanglement-concentration-20261220"


def entropy_ebits(c2):
    """Eq. (4): E = -c^2 log2(c^2) - s^2 log2(s^2)."""
    if c2 <= 0.0 or c2 >= 1.0:
        return 0.0
    return float(-c2 * math.log2(c2) - (1.0 - c2) * math.log2(1.0 - c2))


def binomial_probs(n, c2):
    """Eq. (6): p_k = C(n,k) (cos^2 theta)^(n-k) (sin^2 theta)^k."""
    k = np.arange(n + 1)
    logp = gammaln(n + 1) - gammaln(k + 1) - gammaln(n - k + 1) + (n - k) * math.log(max(c2, 1e-300)) + k * math.log(max(1.0 - c2, 1e-300))
    return np.exp(logp)


def schmidt_yield(n, c2):
    """Eq. (8) divided by n: per-pair yield of concentrated ebits, (1/n) sum_k p_k log2 C(n,k)."""
    p = binomial_probs(n, c2)
    k = np.arange(n + 1)
    logdim = gammaln(n + 1) - gammaln(k + 1) - gammaln(n - k + 1)
    return float(np.sum(p * logdim) / (n * math.log(2.0)))


def procrustean_yield(c2):
    """Procrustean filter M = diag(tan(theta), 1) on the larger component: yield = 2 min(c^2, s^2)."""
    return float(2.0 * min(c2, 1.0 - c2))


def simulate_schmidt_projection(n, theta):
    """Explicit 2^n-pair statevector projection onto Hamming weight k; verify Eq. (6) and max-entangled residual."""
    c, s = math.cos(theta), math.sin(theta)
    # 2n spins: Alice (0..n-1), Bob (n..2n-1)
    state = np.zeros(1 << (2 * n), dtype=complex)
    for bits in range(1 << n):
        k = bin(bits).count("1")
        amp = (c ** (n - k)) * (s ** k)
        state[(bits << n) | bits] = amp
    out = []
    for k in range(n + 1):
        mask = 0
        for b in range(n):
            # positions with Hamming weight k on Alice side
            pass
        proj = np.zeros_like(state)
        for bits in range(1 << n):
            if bin(bits).count("1") == k:
                proj[(bits << n) | bits] = state[(bits << n) | bits]
        prob = float(np.sum(np.abs(proj) ** 2))
        if prob > 1e-12:
            vec = proj / math.sqrt(prob)
            # Bob's reduced density matrix in the weight-k subspace
            bob_idx = [i for i in range(1 << n) if bin(i).count("1") == k]
            sub = vec.reshape(1 << n, 1 << n)
            rho_b_full = sub.conj().T @ sub
            rho_b = rho_b_full[np.ix_(bob_idx, bob_idx)]
            eig = np.linalg.eigvalsh(rho_b)
            max_eig = float(np.max(eig))
            min_eig = float(np.min(eig))
            out.append(dict(k=k, prob=prob, dim=len(bob_idx), residual_max_eig=max_eig, residual_min_eig=min_eig))
    return out


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. Eq. (6)-(8) explicit statevector check for n=2, 4 at theta=pi/8 (cos^2=0.853553)
    theta = math.pi / 8
    c2 = math.cos(theta) ** 2
    max_prob_err = 0.0
    max_flat_err = 0.0
    for n in (2, 4):
        res = simulate_schmidt_projection(n, theta)
        p_ana = binomial_probs(n, c2)
        for item in res:
            max_prob_err = max(max_prob_err, abs(item["prob"] - p_ana[item["k"]]))
            max_flat_err = max(max_flat_err, abs(item["residual_max_eig"] - 1.0 / item["dim"]),
                               abs(item["residual_min_eig"] - 1.0 / item["dim"]))
            rows.append(dict(section="statevector", n=n, c2=c2, k=item["k"], val1=item["prob"], val2=p_ana[item["k"]], val3=item["residual_max_eig"]))

    # 2. Figure 1 grid: yield vs cos^2(theta) for n=2,4,8,32, ideal n*E/n and Procrustean
    c2_grid = np.linspace(0.0, 1.0, 201)
    fig1_curves = {}
    for n in (2, 4, 8, 32):
        fig1_curves[str(n)] = [schmidt_yield(n, float(x)) for x in c2_grid]
    ideal = [entropy_ebits(float(x)) for x in c2_grid]
    proc = [procrustean_yield(float(x)) for x in c2_grid]
    for i, x in enumerate(c2_grid):
        rows.append(dict(section="fig1", n=0, c2=float(x), k=0, val1=ideal[i], val2=proc[i], val3=fig1_curves["8"][i]))

    # Check Fig. 1 peak values at c^2 = 0.5 against the figure readings
    # (read from the printed Fig. 1 of PRA 53, 2046 (1996): n=2: 0.25, n=4: 0.492, n=8: 0.685, n=32: 0.881)
    peaks = {str(n): schmidt_yield(n, 0.5) for n in (2, 4, 8, 32)}
    fig1_peak_readings = {"2": 0.25, "4": 0.492, "8": 0.685, "32": 0.881}
    peak_reading_err = {k: abs(peaks[k] - v) for k, v in fig1_peak_readings.items()}

    # Fig. 1 structural claim: "for n < 5 Schmidt projection is absolutely less efficient than
    # the Procrustean method", i.e. the Schmidt n=2,4 curves stay below the Procrustean Lambda
    # curve everywhere, while n=8 (and n=32) cross it near the edges.
    proc_grid = np.array([procrustean_yield(float(x)) for x in c2_grid])
    below = {}
    crossings = {}
    for n in (2, 4, 8, 32):
        diff = np.array(fig1_curves[str(n)]) - proc_grid
        below[str(n)] = bool(np.all(diff <= 1e-9))
        # Crossing count robust to tangential touches and denormal underflow at the boundaries:
        # threshold tiny diffs to zero, drop zeros, then count sign changes in the compressed
        # sequence (a [-,0,+] pass counts once; a [-,0,-] touch counts zero).
        sign = np.sign(np.where(np.abs(diff) < 1e-9, 0.0, diff)).astype(int)
        nonzero = sign[sign != 0]
        n_cross = int(np.sum(nonzero[1:] * nonzero[:-1] < 0)) if len(nonzero) > 1 else 0
        crossings[str(n)] = n_cross

    # 3. Procrustean density-matrix verification: M = diag(tan(theta), 1) on |psi> = c|01> - s|10>
    max_proc_fid_err = 0.0
    for c2v in (0.55, 0.65, 0.75, 0.85, 0.95):
        th = math.acos(math.sqrt(c2v))
        c, s = math.cos(th), math.sin(th)
        psi = np.array([0, c, -s, 0], dtype=complex)
        M = np.diag([s / c, 1.0])
        out = np.kron(M, np.eye(2)) @ psi
        succ = float(np.vdot(out, out).real)
        norm_out = out / math.sqrt(succ)
        singlet = np.array([0, 1, -1, 0], dtype=complex) / math.sqrt(2)
        fid = float(abs(np.vdot(singlet, norm_out)) ** 2)
        max_proc_fid_err = max(max_proc_fid_err, abs(succ - procrustean_yield(c2v)), abs(fid - 1.0))
        rows.append(dict(section="procrustean", n=1, c2=c2v, k=0, val1=succ, val2=procrustean_yield(c2v), val3=fid))

    ordering_ok = all(entropy_ebits(x) + 1e-12 >= schmidt_yield(32, x) + 1e-12 >= schmidt_yield(8, x) + 1e-12
                      >= schmidt_yield(4, x) + 1e-12 >= schmidt_yield(2, x) for x in c2_grid)
    # Fig. 1 readings tolerance: 0.01 absolute (line thickness + reading precision)
    passed = (max_prob_err < 1e-12 and max_flat_err < 1e-12 and max_proc_fid_err < 1e-12
              and all(e < 0.01 for e in peak_reading_err.values()) and ordering_ok
              and below["2"] and below["4"] and crossings["2"] == 0 and crossings["4"] == 0
              and not below["8"] and crossings["8"] == 2
              and not below["32"] and crossings["32"] == 2)
    metrics = dict(
        paper_reproduced=bool(passed),
        statevector_prob_max_err=max_prob_err,
        residual_maximally_entangled_max_err=max_flat_err,
        procrustean_max_err=max_proc_fid_err,
        fig1_peak_yields_at_half=peaks,
        fig1_peak_readings=fig1_peak_readings,
        fig1_peak_reading_abs_err=peak_reading_err,
        fig1_schmidt_below_procrustean_everywhere=below,
        fig1_procrustean_crossing_count=crossings,
        yield_ordering_e_ge_n32_ge_n8_ge_n4_ge_n2=ordering_ok,
        note="All entropies in base-2 ebits. Schmidt projection yields maximally entangled states of dimension C(n,k) with probability C(n,k)c^{2(n-k)}s^{2k}; per-pair yield (1/n) sum p_k log2 C(n,k) reproduces Fig. 1 (n=2,4,8,32). Procrustean filter gives 2 min(c^2,s^2) with unit output fidelity.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n")
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["section", "n", "c2", "k", "val1", "val2", "val3"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        ax1.plot(c2_grid, ideal, "k-", label="Asymptotic E = H_2(cos^2 theta)")
        ax1.plot(c2_grid, fig1_curves["32"], "-", label="Schmidt projection n=32")
        ax1.plot(c2_grid, fig1_curves["8"], "-", label="n=8")
        ax1.plot(c2_grid, fig1_curves["4"], "-", label="n=4")
        ax1.plot(c2_grid, fig1_curves["2"], "-", label="n=2")
        ax1.plot(c2_grid, proc, "k--", label="Procrustean (1 pair)")
        ax1.set(xlabel="cos^2 theta", ylabel="Yield per input pair (ebits)", title="Bennett et al. Fig. 1: entanglement concentration")
        ax1.set_ylim(0, 1.03)
        ax1.legend(fontsize=7.5)
        ns = np.array([2, 4, 8, 16, 32, 64, 128, 256])
        losses = [1.0 - schmidt_yield(int(n), 0.5) for n in ns]
        ax2.semilogx(ns, losses, "o-", label="1 - yield at c^2=0.5")
        ax2.semilogx(ns, 0.5 * np.log2(ns) / ns, "s--", label="0.5 log2(n) / n")
        ax2.set(xlabel="n (pairs)", ylabel="Asymptotic deficit", title="Eq. (8): yield approaches E - O(log n / n)")
        ax2.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(output.with_name("comparison.png"), dpi=150)
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, default=BASE / "metrics.json")
    ap.add_argument("--plot", action="store_true")
    args = ap.parse_args()
    print(json.dumps(run(args.output, plot=args.plot), ensure_ascii=False, indent=2))
