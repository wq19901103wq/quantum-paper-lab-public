"""Murao, Plenio, Popescu, Vedral & Knight, PRL 80, 4079 (1998): multi-particle entanglement purification."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from functools import lru_cache
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/murao-multiparticle-purification-20261220"


def ghz_plus(n):
    psi = np.zeros(1 << n)
    psi[0] = 1.0 / math.sqrt(2.0)
    psi[-1] = 1.0 / math.sqrt(2.0)
    return psi


@lru_cache(None)
def hadamard_kron(n):
    h = np.array([[1.0, 1.0], [1.0, -1.0]]) / math.sqrt(2.0)
    out = np.array([[1.0]])
    for _ in range(n):
        out = np.kron(out, h)
    return out


def project_target(rho, keep):
    # After bilateral CNOT a measured target k came from i XOR k for source i.
    indices = np.arange(len(rho))
    return rho * sum(rho[np.ix_(indices ^ k, indices ^ k)] for k in keep)


def step_p1(rho, n):
    """Protocol P1: H on both copies, bilateral CNOT, keep even parity of target copy, H on control copy."""
    h_n = hadamard_kron(n)
    h_rho = h_n @ rho @ h_n.conj().T
    sub = project_target(h_rho, [k for k in range(1 << n) if k.bit_count() % 2 == 0])
    p_succ = float(np.trace(sub).real)
    if p_succ <= 0:
        return np.zeros((d, d)), 0.0
    sub = sub / p_succ
    sub = h_n @ sub @ h_n.conj().T
    return sub, p_succ


def step_p2(rho, n):
    """Protocol P2: bilateral CNOT, keep target copy in 00..0 or 11..1 (all target bits in same state)."""
    sub = project_target(rho, [0, (1 << n) - 1])
    p_succ = float(np.trace(sub).real)
    if p_succ <= 0:
        return np.zeros((d, d)), 0.0
    return sub / p_succ, p_succ


def fidelity_plus(rho, n):
    psi = ghz_plus(n)
    return float((psi.conj() @ rho @ psi).real)


def werner_type(n, f):
    d = 1 << n
    x = (f * d - 1.0) / (d - 1.0)
    return x * np.outer(ghz_plus(n), ghz_plus(n)) + (1.0 - x) / d * np.eye(d)


def reduced_fidelity(n, f):
    x = ((1 << n) * f - 1) / ((1 << n) - 1)
    return x + (1 - x) / 4


def indirect_threshold(n):
    return brentq(lambda f: reduced_fidelity(n, f) - 0.5, 0, 1)


def efficiency(f, direct, max_steps=100):
    # P_J counts surviving controls, not pairs consumed. A failed trajectory
    # has no yield at the requested target fidelity.
    survival = 1.
    if direct:
        state = werner_type(3, f)
    else:
        a = reduced_fidelity(3, f)
        b = c = d = (1 - a) / 3
        if a <= 0.5:
            return 0.
    for j in range(max_steps + 1):
        if (fidelity_plus(state, 3) if direct else a) >= 1 - 1e-7:
            return survival if direct else survival / 2
        if j == max_steps:
            break
        if direct:
            state, prob = (step_p1 if j % 2 == 0 else step_p2)(state, 3)
        else:
            # Deutsch et al. (ref. 13), Bell populations in order of their Eq. 7.
            prob = (a + b)**2 + (c + d)**2
            a, b, c, d = (a*a + b*b)/prob, 2*c*d/prob, (c*c + d*d)/prob, 2*a*b/prob
        survival *= prob
    return 0.


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. Pairing-state binary mixture (Eq. 3): exact density matrix vs closed form f' = f^2/(2f^2-2f+1).
    pairing_max_diff = 0.0
    for f in (0.3, 0.5, 0.7, 0.9):
        psi_p = ghz_plus(3)
        psi_m = np.zeros(8)
        psi_m[0], psi_m[-1] = 1.0 / math.sqrt(2.0), -1.0 / math.sqrt(2.0)
        rho = f * np.outer(psi_p, psi_p) + (1.0 - f) * np.outer(psi_m, psi_m)
        rho1, _ = step_p1(rho, 3)
        f_num = fidelity_plus(rho1, 3)
        f_ana = f * f / (2.0 * f * f - 2.0 * f + 1.0)
        pairing_max_diff = max(pairing_max_diff, abs(f_num - f_ana))

    # 2. P2-only purification for states without |phi^-> component: threshold f > 2^{-(N-1)}.
    p2_thresholds = {}
    for n in (2, 3, 4):
        d = 1 << n
        pm = np.zeros(d); pm[0], pm[-1] = 1.0 / math.sqrt(2.0), -1.0 / math.sqrt(2.0)
        def no_pairing_state(f):
            w = (1.0 - f) / (d - 2.0)
            pp_proj = np.outer(ghz_plus(n), ghz_plus(n))
            return f * pp_proj + w * (np.eye(d) - pp_proj - np.outer(pm, pm))
        thr = 2.0 ** (-(n - 1))
        f_hi, f_lo = thr + 1e-4, thr - 1e-4
        p2_thresholds[str(n)] = dict(threshold=thr, improves_above=fidelity_plus(step_p2(no_pairing_state(f_hi), n)[0], n) > f_hi,
                                     degrades_below=fidelity_plus(step_p2(no_pairing_state(f_lo), n)[0], n) < f_lo)

    # 3. Table I: two-particle-route analytic thresholds vs P1+P2 numerical thresholds.
    table1 = []
    paper_a = {2: 0.5395, 3: 0.4073, 4: 0.313, 5: 0.245, 6: 0.20}
    for n in (2, 3, 4, 5, 6):
        f_ind = indirect_threshold(n)
        # Basin boundary of convergence to f -> 1 under iterated P1+P2 (without intermediate twirl).
        def reaches_one(f0):
            rho = werner_type(n, f0)
            for _ in range(n_iter):
                if fidelity_plus(rho, n) >= 1 - 1e-7:
                    return True
                r1, _ = step_p1(rho, n)
                rho, _ = step_p2(r1, n)
            return fidelity_plus(rho, n) >= 1 - 1e-7
        lo, hi = 1. / (1 << n), 1.
        n_bisect = 24
        n_iter = 50
        for _ in range(n_bisect):
            mid = 0.5 * (lo + hi)
            if reaches_one(mid):
                hi = mid
            else:
                lo = mid
        f_num_thr = hi
        table1.append(dict(n=n, paper_A=paper_a[n], computed_A=f_num_thr, paper_B={2: 1/2, 3: 5/12, 4: 3/8, 5: 17/48, 6: 11/32}[n],
                           computed_B=f_ind))
        rows.append(dict(section="table1", n=n, fidelity=f_num_thr, f_indirect=f_ind,
                         basin_diff=f_num_thr - paper_a[n]))

    with (BASE / "fig2_reference.csv").open() as f:
        fig2 = []
        for row in csv.DictReader(f):
            f0 = float(row["f"])
            fig2.append(dict(f0=f0, eff_direct=efficiency(f0, True),
                             eff_indirect=efficiency(f0, False),
                             paper_direct=float(row["direct"]), paper_indirect=float(row["indirect"])))
    max_error = {k: max(abs(pt["eff_" + k] - pt["paper_" + k]) for pt in fig2)
                 for k in ("direct", "indirect")}
    checks = dict(
        table_a=all(format(r["computed_A"], ".2g") == format(r["paper_A"], ".2g") for r in table1),
        table_b=all(abs(r["computed_B"] - r["paper_B"]) <= 1e-12 for r in table1),
        pairing=pairing_max_diff <= 1e-12,
        p2=all(v["improves_above"] and v["degrades_below"] for v in p2_thresholds.values()),
        figure2=len(fig2) == 20 and max(max_error.values()) <= 0.01,
    )
    metrics = dict(
        paper_reproduced=False, checks=checks, fig2_max_abs_error=max_error,
        pairing_recurrence_max_diff=pairing_max_diff,
        p2_thresholds=p2_thresholds,
        table1=table1,
        fig2=fig2,
        note="Table I A uses the original two significant digit check. N-1 for pure states is a resource count, not an independent simulation.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["section", "n", "fidelity", "f_indirect", "basin_diff"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        ns = [r["n"] for r in table1]
        ax1.plot(ns, [r["paper_A"] for r in table1], "o-", label="Table I A: direct P1+P2")
        ax1.plot(ns, [r["paper_B"] for r in table1], "s--", label="Table I B: via 2-particle")
        ax1.scatter(ns, [r["computed_A"] for r in table1], marker="x", label="Computed direct")
        ax1.set(xlabel="N (particles)", ylabel="Minimum fidelity f", title="Murao et al. Table I thresholds")
        ax1.legend(fontsize=8)
        f0s = [r["f0"] for r in fig2]
        ax2.plot(f0s, [r["eff_direct"] for r in fig2], "o-", label="Direct P1+P2 (N=3)")
        ax2.plot(f0s, [r["eff_indirect"] for r in fig2], "s--", label="Via 2-particle (N=3)")
        for route in ("direct", "indirect"):
            ax2.scatter(f0s, [r["paper_" + route] for r in fig2], marker="x", label="Fig. 2 " + route)
        ax2.set(xlabel="Initial fidelity f", ylabel="Normalized efficiency", title="Fig. 2: efficiency to 1e-7 accuracy")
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
