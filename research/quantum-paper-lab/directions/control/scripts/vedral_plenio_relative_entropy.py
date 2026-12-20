"""Vedral & Plenio, Phys. Rev. A 57, 1619 (1998): entanglement measures and purification procedures."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/vedral-plenio-relative-entropy-20261220"

BELL_PHI_P = np.array([1.0, 0.0, 0.0, 1.0]) / math.sqrt(2.0)
BELL_PSI_M = np.array([0.0, 1.0, -1.0, 0.0]) / math.sqrt(2.0)


def xlogx(x):
    return float(x * math.log(x)) if x > 1e-15 else 0.0


def rel_entropy(rho, sigma):
    """Quantum relative entropy S(rho || sigma) = Tr rho (ln rho - ln sigma) in nats."""
    ev_r = np.linalg.eigvalsh(rho)
    ev_s, vec_s = np.linalg.eigh(sigma)
    weights = np.diag(vec_s.conj().T @ rho @ vec_s).real
    support = ev_s > 1e-15
    if np.sum(weights[~support]) > 1e-15:
        return math.inf
    return sum(xlogx(x) for x in ev_r) - float(weights[support] @ np.log(ev_s[support]))


def example_1(lam):
    """Eqs. (54)-(56)."""
    phi = np.outer(BELL_PHI_P, BELL_PHI_P)
    ket01 = np.array([0.0, 1.0, 0.0, 0.0])
    sig = lam * phi + (1.0 - lam) * np.outer(ket01, ket01)
    a = (lam / 2.0) * (1.0 - lam / 2.0)
    b = (lam / 2.0) * (1.0 - lam / 2.0)
    c = (1.0 - lam / 2.0) ** 2
    d = 0.25 * lam * lam
    e = (1.0 - lam / 2.0) * (lam / 2.0)
    rho = np.array([[a, 0.0, 0.0, b], [0.0, c, 0.0, 0.0],
                    [0.0, 0.0, d, 0.0], [b, 0.0, 0.0, e]])
    er = (lam - 2.0) * math.log(1.0 - lam / 2.0) + (1.0 - lam) * math.log(1.0 - lam)
    return sig, rho, er


def example_2(lam):
    """Eqs. (59)-(62)."""
    phi = np.outer(BELL_PHI_P, BELL_PHI_P)
    ket00 = np.array([1.0, 0.0, 0.0, 0.0])
    sig = lam * phi + (1.0 - lam) * np.outer(ket00, ket00)
    rho = np.diag([1.0 - lam / 2.0, 0.0, 0.0, lam / 2.0])
    disc = math.hypot(1.0 - lam, lam)
    er = xlogx((1.0 + disc) / 2) + xlogx((1.0 - disc) / 2)
    er -= xlogx(1.0 - lam / 2) + xlogx(lam / 2)
    return sig, rho, er


def example_3(A, B):
    """Eqs. (63)-(66)."""
    sig = np.array([[A, 0.0, 0.0, B], [0.0, 0.0, 0.0, 0.0],
                    [0.0, 0.0, 0.0, 0.0], [np.conj(B), 0.0, 0.0, 1.0 - A]])
    rho = np.diag([A, 0.0, 0.0, 1.0 - A])
    e_disc = math.sqrt(max(0.0, 1.0 - 4.0 * (A * (1.0 - A) - abs(B) ** 2)))
    e_p, e_m = 0.5 * (1.0 + e_disc), 0.5 * (1.0 - e_disc)
    er = xlogx(e_p) + xlogx(e_m) - xlogx(A) - xlogx(1.0 - A)
    return sig, rho, er


def example_4(A, B):
    """Eqs. (67)-(72)."""
    sig = np.array([[A, 0.0, 0.0, B], [0.0, 1.0 - 2.0 * A, 0.0, 0.0],
                    [0.0, 0.0, 0.0, 0.0], [np.conj(B), 0.0, 0.0, A]])
    E = (1.0 - 2.0 * A) * (1.0 - A) ** 2 / ((1.0 - A) ** 2 - B * B)
    C = 1.0 - A - E
    D = (1.0 - 2.0 * A) * (1.0 - A) / ((1.0 - A) ** 2 - B * B) * B
    rho = np.array([[C, 0.0, 0.0, D], [0.0, E, 0.0, 0.0],
                    [0.0, 0.0, 1.0 - 2.0 * C - E, 0.0], [D, 0.0, 0.0, C]])
    return sig, rho


def example_4_er(sig, rho):
    """Evaluate the commuting 00–11 blocks in their common ± basis."""
    pairs = [(sig[0, 0] + sign * sig[0, 3], rho[0, 0] + sign * rho[0, 3])
             for sign in (1, -1)]
    pairs.append((sig[1, 1], rho[1, 1]))
    return sum(xlogx(p) - p * math.log(q) for p, q in pairs if p > 0)


def werner_er(f):
    """Eq. (73): relative entropy of entanglement of a Werner state (nats)."""
    if f <= 0.5:
        return 0.0
    return math.log(2.0) + xlogx(f) + xlogx(1.0 - f)


def wootters_eof(f):
    """Wootters entanglement of formation for a Werner state with singlet fidelity F (in bits)."""
    concurrence = max(0.0, 2.0 * f - 1.0)
    x = 0.5 * (1.0 + math.sqrt(max(0.0, 1.0 - concurrence * concurrence)))
    return -xlogx(x) / math.log(2.0) - xlogx(1.0 - x) / math.log(2.0)


def numerical_er_minimize(sig, rho_init, maxiter=400):
    """Search real PPT X states from generic starts, independent of rho_init."""
    def unpack(p):
        c, e, f, d = p
        g = 1.0 - c - e - f
        return np.array([[c, 0, 0, d], [0, e, 0, 0], [0, 0, f, 0], [d, 0, 0, g]])

    def slacks(p):
        c, e, f, d = p
        g = 1.0 - c - e - f
        return np.array([g, c * g - d * d, e * f - d * d])

    def objective(p):
        # Evaluate trial steps even when SLSQP briefly leaves the feasible set.
        values, vectors = np.linalg.eigh(unpack(p))
        weights = np.diag(vectors.T @ sig @ vectors).real
        return entropy_term - float(weights @ np.log(np.maximum(values, 1e-12)))

    entropy_term = sum(xlogx(x) for x in np.linalg.eigvalsh(sig))
    best = (math.inf, None)
    starts = ([0.25, 0.25, 0.25, 0.0], [0.3, 0.2, 0.2, 0.1],
              [0.55, 1e-6, 1e-6, 0.0])
    for start in starts:
        res = minimize(objective, start, method="SLSQP",
                       bounds=[(0, 1)] * 3 + [(-0.5, 0.5)],
                       constraints={"type": "ineq", "fun": slacks},
                       options={"maxiter": maxiter, "ftol": 1e-12})
        if not res.success or min(slacks(res.x)) < -1e-10:
            continue
        rho = unpack(res.x)
        ppt = rho.reshape(2, 2, 2, 2).transpose(0, 3, 2, 1).reshape(4, 4)
        floor = min(np.linalg.eigvalsh(rho)[0], np.linalg.eigvalsh(ppt)[0], 0.0)
        rho = (rho - floor * np.eye(4)) / (1 - 4 * floor)
        value = rel_entropy(sig, rho)
        if value < best[0]:
            best = value, rho
    # Boundary face of the PPT set. With both middle populations zero,
    # positivity forces d=0. Optimize the remaining diagonal weight.
    if sig[1, 1] == sig[2, 2] == 0:
        from scipy.optimize import minimize_scalar
        def face(x):
            return rel_entropy(sig, np.diag([x, 0, 0, 1 - x]))
        res = minimize_scalar(face, bounds=(0, 1), method="bounded")
        if res.success and res.fun < best[0]:
            return res.fun, np.diag([res.x, 0, 0, 1 - res.x])
    return best


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. Pure states (Eqs. 42, 45-46)
    pure_rows = []
    for alpha in (0.2, 0.4, 1.0 / math.sqrt(2.0), 0.9):
        a2 = alpha * alpha
        er_pure = -xlogx(a2) - xlogx(1.0 - a2)
        eb_pure = 4.0 * a2 * (1.0 - a2)
        pure_rows.append(dict(alpha=alpha, er_nats=er_pure, eb=eb_pure))
        ket = np.array([alpha, 0, 0, math.sqrt(1 - a2)])
        numeric = rel_entropy(np.outer(ket, ket), np.diag([a2, 0, 0, 1-a2]))
        rows.append(dict(section="pure", param=alpha, er_analytic=er_pure,
                         er_numeric=numeric, diff=abs(er_pure - numeric)))

    # 2. Examples 1-4: closed-form E_R vs numerical minimization over separable states
    ex_results = {}
    for lam in (0.3, 0.6, 0.9):
        for name, fn in (("ex1", example_1), ("ex2", example_2)):
            sig, rho0, er_ana = fn(lam)
            er_num, rho_opt = numerical_er_minimize(sig, rho0)
            ex_results[f"{name}_lam={lam}"] = dict(analytic_nats=er_ana, numeric_nats=er_num, diff=abs(er_ana - er_num))
            rows.append(dict(section=name, param=lam, er_analytic=er_ana, er_numeric=er_num, diff=abs(er_ana - er_num)))
    for A, B in ((0.6, 0.2), (0.7, 0.25)):
        sig, rho0, er_ana = example_3(A, B)
        er_num, _ = numerical_er_minimize(sig, rho0)
        ex_results[f"ex3_A={A}"] = dict(analytic_nats=er_ana, numeric_nats=er_num, diff=abs(er_ana - er_num))
        rows.append(dict(section="ex3", param=A, er_analytic=er_ana, er_numeric=er_num, diff=abs(er_ana - er_num)))
    for A4, B4 in ((0.3, 0.1), (0.4, 0.15)):
        sig4, rho4 = example_4(A4, B4)
        er4_ana = example_4_er(sig4, rho4)
        er4_num, _ = numerical_er_minimize(sig4, rho4)
        ex_results[f"ex4_A={A4}"] = dict(analytic_nats=er4_ana, numeric_nats=er4_num, diff=abs(er4_ana - er4_num))
        rows.append(dict(section="ex4", param=A4, er_analytic=er4_ana, er_numeric=er4_num, diff=abs(er4_ana - er4_num)))

    # 3. Fig. 2: Werner states E_F (bits) vs E_R (bits), plus lower-bound check
    fig2 = []
    for f in np.linspace(0.4, 1.0, 61):
        er_b = werner_er(float(f)) / math.log(2.0)
        ef_b = wootters_eof(float(f))
        fig2.append(dict(f=float(f), er_bits=er_b, ef_bits=ef_b, gap_bits=ef_b - er_b))

    # 4. Separable states have E_R ~ 0
    sep_state = np.diag([0.4, 0.0, 0.0, 0.6])
    er_sep, _ = numerical_er_minimize(sep_state, sep_state)

    max_ex_diff = max(v["diff"] for v in ex_results.values())
    fig2_passed = all(
        r["gap_bits"] > 0 if 0.5 < r["f"] < 1 else abs(r["gap_bits"]) <= 1e-10
        for r in fig2
    )
    metrics = dict(
        paper_reproduced=False,
        local_checks=dict(fig2_strict_gap=fig2_passed,
                          pure_inequality=all(r["eb"] <= r["er_nats"] / math.log(2.0) + 1e-12
                                              for r in pure_rows),
                          examples_within_tolerance=bool(max_ex_diff <= 1e-5),
                          separable_example=bool(abs(er_sep) <= 1e-6)),
        pending=["General two-qubit PPT optimization outside the real X-state family"],
        pure_states=pure_rows,
        examples=ex_results,
        max_example_diff_nats=max_ex_diff,
        separable_er_nats=er_sep,
        fig2_werner=fig2,
        note="Figure 2 uses Bell-state fidelity F. Examples 1–4 use three generic SLSQP starts in the real PPT X-state family. Analytic values use corrected spectra for Eqs. (62) and (66).",
    )
    for record in [metrics, *ex_results.values(), *rows]:
        for key, value in record.items():
            if isinstance(value, float) and not math.isfinite(value):
                record[key] = None
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["section", "param", "er_analytic", "er_numeric", "diff"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        fs = [r["f"] for r in fig2]
        ax1.plot(fs, [r["ef_bits"] for r in fig2], "-", label="E_F (Wootters)")
        ax1.plot(fs, [r["er_bits"] for r in fig2], "--", label="Eq. (73) lower bound")
        ax1.axvline(0.5, color="gray", ls=":", label="F=0.5 (PPT boundary)")
        ax1.set(xlabel="Werner fidelity F", ylabel="Entanglement (ebits)", title="Fig. 2: E_F vs E_R for Werner states")
        ax1.legend(fontsize=8)
        names = list(ex_results.keys())
        vals_ana = [ex_results[k]["analytic_nats"] for k in names]
        vals_num = [ex_results[k]["numeric_nats"] for k in names]
        vals_num = [np.nan if value is None else value for value in vals_num]
        x = np.arange(len(names))
        ax2.bar(x - 0.18, vals_ana, width=0.36, label="Closed form")
        ax2.bar(x + 0.18, vals_num, width=0.36, label="Separable minimization")
        ax2.set_xticks(x)
        ax2.set_xticklabels([k.replace("_", "\n") for k in names], fontsize=6.5)
        ax2.set(ylabel="E_R (nats)", title="Examples 1-4: closed form vs numerical")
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
