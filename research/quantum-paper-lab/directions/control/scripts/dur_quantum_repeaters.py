"""Dur, Briegel, Cirac & Zoller, Phys. Rev. A 59, 169 (1999): quantum repeaters based on entanglement purification."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/dur-quantum-repeaters-20261220"

RX90 = np.array([[1.0, -1.0j], [-1.0j, 1.0]]) / math.sqrt(2.0)
BELL = {
    "phi+": np.array([1.0, 0.0, 0.0, 1.0]) / math.sqrt(2.0),
    "psi-": np.array([0.0, 1.0, -1.0, 0.0]) / math.sqrt(2.0),
    "psi+": np.array([0.0, 1.0, 1.0, 0.0]) / math.sqrt(2.0),
    "phi-": np.array([1.0, 0.0, 0.0, -1.0]) / math.sqrt(2.0),
}


def werner(F):
    return (F * np.outer(BELL["phi+"], BELL["phi+"])
            + ((1.0 - F) / 3.0) * sum(np.outer(BELL[k], BELL[k]) for k in ("psi-", "psi+", "phi-")))


def bell_diag(A, B, C, D):
    return (A * np.outer(BELL["phi+"], BELL["phi+"]) + B * np.outer(BELL["psi-"], BELL["psi-"])
            + C * np.outer(BELL["psi+"], BELL["psi+"]) + D * np.outer(BELL["phi-"], BELL["phi-"]))


def bell_weights(rho):
    return np.array([float((BELL[k].conj() @ rho @ BELL[k]).real) for k in ("phi+", "psi-", "psi+", "phi-")])


def measure_pair_even(rho, eta):
    """Measure qubits 2,3 (the target copy) in computational basis; keep 00 or 11 with POVM Eq. (7).

    Returns (rho_kept, p_even)."""
    # Qubits 0,1 are the control copy (qubits 1,2 in paper); qubits 2,3 are measured (qubits 3,4).
    # POVM for each measured qubit: P0 = diag(eta, 1-eta), P1 = diag(1-eta, eta).
    # Probability of outcome bits (b2, b3) on rho, then trace out qubits 2,3.
    # Since we only keep (0,0) and (1,1) and sum them, effective weight for b2==b3 is eta^2+(1-eta)^2,
    # and for b2!=b3 is 2*eta*(1-eta), times the diagonal block in qubits 2,3.
    sub = np.zeros((4, 4), dtype=complex)
    p_even = 0.0
    for b2 in (0, 1):
        for b3 in (0, 1):
            if b2 != b3:
                w = 2.0 * eta * (1.0 - eta)
            else:
                w = eta * eta + (1.0 - eta) ** 2
            # Project qubits 2,3 onto |b2 b3>
            idx = []
            for r in range(16):
                if ((r >> 1) & 1) == b2 and (r & 1) == b3:
                    idx.append(r)
            block = rho[np.ix_(idx, idx)]
            sub += w * block
            p_even += w * float(np.trace(block).real)
    if p_even <= 0:
        return np.zeros((4, 4)), 0.0
    return sub / p_even, p_even


def purify_step_exact(rho, p2=1.0, eta=1.0, scheme="A"):
    """One bilateral purification step on two identical states."""
    rho = np.kron(rho, rho)
    if scheme == "B":
        # Opposite x rotations on Alice's and Bob's qubits (DEJMPS).
        local = np.kron(RX90, RX90.conj())
        rot = np.kron(local, local)
        rho = rot @ rho @ rot.conj().T
    # Bilateral CNOT: qubit 0 -> 2 (control copy -> target copy) and qubit 1 -> 3
    # Apply via index permutation
    perm = np.arange(16)
    for j in range(16):
        for q in (0, 1):
            if (j >> (3 - q)) & 1:
                perm[j] ^= 1 << (1 - q)
    rho = rho[perm, :][:, perm]
    # Bilateral CNOT (two local CNOTs of reliability p2) treated as a joint operation of reliability p2^2,
    # which reproduces Eq. (9)'s gate term (1-p2^2)/(8 p2^2) to machine precision.
    if p2 < 1.0:
        rho = p2 * p2 * rho + (1.0 - p2 * p2) * np.eye(16) / 16.0
    return measure_pair_even(rho, eta)


def dur_eq9(F, p2, eta):
    """Eq. (9): analytic Scheme A purification fidelity F'."""
    f2 = (1.0 - F) / 3.0
    even_m = eta * eta + (1.0 - eta) ** 2
    cross_m = 2.0 * eta * (1.0 - eta)
    gate = (1.0 - p2 * p2) / (8.0 * p2 * p2)
    num = (F * F + f2 * f2) * even_m + (F * f2 + f2 * f2) * cross_m + gate
    den = (F * F + (2.0 / 3.0) * F * (1.0 - F) + (5.0 / 9.0) * (1.0 - F) ** 2) * even_m + (F * f2 + f2 * f2) * (8.0 * eta * (1.0 - eta)) + 4.0 * gate
    return num / den, den


def dur_fixed_points(p2, eta):
    """Eq. (11): F_min, F_max."""
    disc = 10.0 - 9.0 / (p2 * p2) + 64 * eta ** 4 - 128 * eta ** 3 + 116 * eta ** 2 - 52 * eta - 36 * eta * (eta - 1) / (p2 * p2)
    if disc < 0 or eta == 0.5:
        return None, None
    sq = math.sqrt(disc)
    den = 16 * eta * (eta - 1) + 4.0
    base = 8 * eta * (eta - 1) + 3.0
    return (base - sq) / den, (base + sq) / den


def purification_rounds(rho, p2, eta, target, scheme):
    """Return the final state and physical postselection probabilities, or None on failure."""
    probabilities = []
    for _ in range(51):
        fidelity = bell_weights(rho)[0]
        if fidelity >= target:
            return rho, probabilities
        if len(probabilities) == 50:
            break
        if scheme == "A":
            fidelity, denominator = dur_eq9(fidelity, p2, eta)
            probability = float(p2**2 * denominator)
            rho = werner(fidelity)
        else:
            rho, probability = purify_step_exact(rho, p2, eta, scheme)
        probabilities.append(probability)
    return rho, None


def resources_scheme_ab(p2, eta, F_start, F_target=0.96, scheme="A"):
    """Eq. (10): expected inputs per successful output at the first target crossing."""
    rho, probabilities = purification_rounds(werner(F_start), p2, eta, F_target, scheme)
    cost = None if probabilities is None else math.prod(2 / p for p in probabilities)
    return cost, float(bell_weights(rho)[0])


def swapping_fidelity(F, N, p1=1.0, p2=1.0, eta=1.0):
    """Eq. (19): fidelity after connecting N Werner pairs in series."""
    return 0.25 * (1.0 + 3.0 * ((p1 * p2) ** (N - 1)) * (((4.0 * eta - 1.0) / 3.0) ** (N - 1)) * (((4.0 * F - 1.0) / 3.0) ** N))


def swap_pair(left, right, p1, p2, eta):
    """Project the middle qubits onto Bell outcomes and correct the end pair."""
    joined = np.kron(left, right).reshape(2, 4, 2, 2, 4, 2)
    identity = np.eye(2)
    x = np.array([[0, 1], [1, 0]])
    z = np.diag([1, -1])
    corrections = [np.kron(identity, op) for op in (identity, x @ z, x, z)]
    state = np.zeros((4, 4), dtype=complex)
    for actual, bell in enumerate(BELL.values()):
        ends = np.einsum("m,amibnj,n->aibj", bell, joined, bell).reshape(4, 4)
        for reported, correction in enumerate(corrections):
            weight = eta if actual == reported else (1 - eta) / 3
            state += weight * (correction @ ends @ correction.conj().T)
    return p1 * p2 * state + (1 - p1 * p2) * np.eye(4) / 4


def simulate_swapping(F, N, p1=1.0, p2=1.0, eta=1.0):
    elementary = rho = werner(F)
    for _ in range(N - 1):
        rho = swap_pair(rho, elementary, p1, p2, eta)
    return float(bell_weights(rho)[0])


def nested_ab(n_levels, p2, eta, target, scheme):
    """Parallel scheme with a fixed target and the actual output state at each level."""
    rho = werner(target)
    levels = []
    for level in range(1, n_levels + 1):
        joined = swap_pair(rho, rho, p2, p2, eta)
        if scheme == "A":
            joined = werner(bell_weights(joined)[0])
        rho, probabilities = purification_rounds(joined, p2, eta, target, scheme)
        levels.append(dict(level=level, connected_fidelity=float(bell_weights(joined)[0]),
                           output_fidelity=float(bell_weights(rho)[0]), probabilities=probabilities))
        if probabilities is None:
            return None, None, levels
    resource = math.prod(2 / p for row in levels for p in row["probabilities"])
    return resource, max(len(row["probabilities"]) for row in levels), levels


def table_checks(computed, times, paper):
    checks = {}
    for scheme, expected in paper.items():
        checks[scheme] = {}
        for key, reference in expected.items():
            resource = key.startswith("R_")
            value = (computed if resource else times)[scheme][key]
            difference = None if value is None else value - reference
            relative = None if difference is None else abs(difference) / reference
            tolerance = 0.02 if resource else 0.15
            checks[scheme][key] = dict(
                computed=value, paper=reference, difference=difference, relative_error=relative,
                tolerance=tolerance, passed=relative is not None and bool(relative <= tolerance),
            )
    return checks


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. Eq. (9) vs exact 4-qubit density matrix for Scheme A
    max_diff_A = 0.0
    max_diff_probability = 0.0
    for p2, eta in ((1.0, 1.0), (0.97, 1.0), (0.995, 0.995)):
        for F in (0.65, 0.8, 0.96):
            f_eq, denominator = dur_eq9(F, p2, eta)
            rho_exact, p_even = purify_step_exact(werner(F), p2, eta, scheme="A")
            f_ex = float(bell_weights(rho_exact)[0])
            max_diff_A = max(max_diff_A, abs(f_eq - f_ex))
            max_diff_probability = max(max_diff_probability, abs(p_even - p2**2 * denominator))
            rows.append(dict(section="scheme_A", p2=p2, eta=eta, F=F, F_prime_eq9=f_eq, F_prime_exact=f_ex))

    # 2. Fixed points and thresholds (Eqs. 11-12)
    fp_rows = []
    for p2, eta in ((1.0, 1.0), (0.97, 1.0), (0.995, 0.995)):
        fmin, fmax = dur_fixed_points(p2, eta)
        fp_rows.append(dict(p2=p2, eta=eta, F_min=fmin, F_max=fmax))
        # Check that iteration converges to F_max from F=0.96
        F_it = 0.96
        for _ in range(300):
            F_it = dur_eq9(F_it, p2, eta)[0]
        fp_rows[-1]["iter_converged"] = F_it
        fp_rows[-1]["circuit_residuals"] = [
            float(bell_weights(purify_step_exact(werner(f), p2, eta)[0])[0] - f)
            for f in (fmin, fmax)
        ]
    # Ideal readout: at the merger F=3/4, bracket the zero gain using the circuit.
    low, high = 0.9, 1.0
    for _ in range(45):
        middle = (low + high) / 2
        rho, _ = purify_step_exact(werner(0.75), middle)
        if bell_weights(rho)[0] > 0.75:
            high = middle
        else:
            low = middle
    p2_thresh = (low + high) / 2

    # 3. Swapping Eq. (19) vs exact recursion
    max_diff_swap = max(abs(swapping_fidelity(0.96, N, 0.995, 0.995, 0.995) - simulate_swapping(0.96, N, 0.995, 0.995, 0.995))
                        for N in (2, 4, 8, 16))

    # 4. Page 12: per-segment resources and Eq. (26) A/B timing estimates.
    p2 = eta = 0.995
    target = 0.96
    tau_pair, tau_op, tau_class = 3.2e-4, 1e-5, 3.3e-5
    res = {scheme: {} for scheme in "ABC"}
    times = {scheme: {} for scheme in "ABC"}
    traces = {scheme: {} for scheme in "AB"}
    kmax = {}
    for segments in (128, 1024):
        levels = segments.bit_length() - 1  # L=2
        for scheme in "AB":
            resource, rounds, trace = nested_ab(levels, p2, eta, target, scheme)
            res[scheme][f"R_{segments}"] = resource
            traces[scheme][str(segments)] = trace
            kmax[scheme] = rounds
            times[scheme][f"t_{segments}"] = None if rounds is None else (
                tau_pair + levels * (3 + 3 * rounds) * tau_op
                + (segments - 1) * (2 + rounds) * tau_class
            )
        # Eq. (21): one extra slot for the elementary pair.
        res["C"][f"eq21_R_{segments}"] = 1 + levels
        res["C"][f"R_{segments}"] = res["C"][f"eq21_R_{segments}"] - 1
        times["C"][f"t_{segments}"] = None

    paper_table = {
        "A": {"R_128": 1.58e9, "t_128": 3.88e-2, "R_1024": 9.01e12, "t_1024": 0.298},
        "B": {"R_128": 329.0, "t_128": 1.34e-2, "R_1024": 4118.0, "t_1024": 0.103},
        "C": {"R_128": 7.0, "t_128": 0.77, "R_1024": 10.0, "t_1024": 15.69},
    }

    checks = table_checks(res, times, paper_table)
    # Figure 13 candidate points. Keep unreachable targets out of the resource curve.
    fig13 = []
    for F in np.linspace(0.90, 0.988, 45):
        connected = swapping_fidelity(float(F), 2, p2, p2, eta)
        m_a, _ = resources_scheme_ab(p2, eta, connected, F, "A")
        m_b, _ = resources_scheme_ab(p2, eta, connected, F, "B")
        fig13.append(dict(F=float(F), M_A=m_a, M_B=m_b))

    table_passed = all(cell["passed"] for cells in checks.values() for cell in cells.values())
    coverage = dict(page12_monte_carlo_times=False, fig12_curve_compared=False,
                    fig13_curve_compared=False)
    local_checks = dict(
        eq9_fidelity=max_diff_A <= 1e-12,
        eq9_success_probability=max_diff_probability <= 1e-12,
        eq19_swapping=max_diff_swap <= 1e-12,
        eq11_fixed_points=all(abs(error) <= 1e-12 for row in fp_rows
                              for error in row["circuit_residuals"]),
        eq12_threshold=abs(p2_thresh - 0.95) <= 0.005,
    )
    metrics = dict(
        paper_reproduced=table_passed and all(local_checks.values()) and all(coverage.values()),
        scheme_A_eq9_vs_exact_max_diff=max_diff_A,
        scheme_A_success_probability_max_diff=max_diff_probability,
        swapping_eq19_vs_exact_max_diff=max_diff_swap,
        fixed_points=fp_rows,
        purification_gate_threshold_p2=p2_thresh,
        nested_repeater_F0_096_p_0995=dict(computed=res, computed_times=times, paper=paper_table,
                                           kmax_A=kmax['A'], kmax_B=kmax['B'],
                                           checks=checks, traces=traces, all_cells_within_tolerance=table_passed,
                                           source='arXiv:quant-ph/9808065v1, p. 12'),
        coverage=coverage,
        local_checks=local_checks,
        fig13_resources=fig13,
        note=("A/B times are Eq. (26) estimates. C times require the sequential Monte Carlo schedule. "
              "The C resource comparison uses nesting slots, with the elementary slot counted separately. "
              "The plots show computed curves without reference digitization."),
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["section", "p2", "eta", "F", "F_prime_eq9", "F_prime_exact"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        Fs = np.linspace(0.5, 1.0, 200)
        for p2v, etav, col in ((1.0, 1.0, "#1f77b4"), (0.97, 1.0, "#2ca02c"), (0.995, 0.995, "#d62728")):
            ax1.plot(Fs, [dur_eq9(f, p2v, etav)[0] for f in Fs], color=col, label=f"F' (p2={p2v}, eta={etav})")
            fmin, fmax = dur_fixed_points(p2v, etav)
            if fmin is not None:
                ax1.axhline(fmax, color=col, ls=":", lw=0.8)
        ax1.plot(Fs, Fs, "k--", lw=0.8)
        ax1.set(xlabel="Input Werner fidelity F", ylabel="Output fidelity F'", title="Scheme A map (Fig. 12 candidate)")
        ax1.legend(fontsize=7.5)
        f13 = [r["F"] for r in fig13]
        ax2.semilogy(f13, [r["M_A"] for r in fig13], "o-", ms=3, label="Scheme A (nested loop)")
        ax2.semilogy(f13, [r["M_B"] for r in fig13], "s--", ms=3, label="Scheme B (nested loop)")
        ax2.set(xlabel="Working fidelity F", ylabel="Average pairs M per loop", title="Resources per loop (Fig. 13 candidate)")
        ax2.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(output.with_name("comparison.png"), dpi=150)
        plt.close(fig)
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, default=BASE / "metrics.json")
    ap.add_argument("--plot", action="store_true")
    args = ap.parse_args()
    res = run(args.output, plot=args.plot)
    print(json.dumps(res, ensure_ascii=False, indent=2))
