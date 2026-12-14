"""Duan & Kimble (2003), PRL 90 253601. Exact counts in the equal-path model."""

import argparse
import csv
import json
from fractions import Fraction
from math import comb, factorial, perm
from pathlib import Path

import numpy as np

from duan_pair import pair
from duan_dicke import state_rows, TOL

# Page 3: N, M, efficiency, p_en, tolerance, mean trials, tolerance, time (ms).
EXAMPLES = [
    (10, 50, "0.70", 0.018, 0.0005, 56, 0.5, 1),
    (5, 10, "0.20", 0.00019, 0.000005, 5400, 50, 20),
]


def distinct_counts(n, m):
    """Count assignments of labelled photons to distinct h and v paths."""
    if n < 1 or m < 1:
        raise ValueError("positive atom and pulse counts required")
    counts = [1]
    for t in range(n):
        new = [0] * (t + 2)
        for k, count in enumerate(counts):
            new[k + 1] += count * max(0, m - k)
            new[k] += count * max(0, m - (t - k))
        counts = new
    return counts


def probabilities(n, m, eta):
    """Printed model and direct counts; probabilities include losses unless noted."""
    eta = Fraction(str(eta))
    if not 0 <= eta <= 1:
        raise ValueError("invalid efficiency")
    counts = distinct_counts(n, m)
    denom = (2 * m) ** n
    si = Fraction(perm(2 * m, n), denom)
    succ = si * eta**n
    printed = [succ * Fraction(comb(n, k), 2**n) for k in range(n + 1)]
    direct = [eta**n * Fraction(c, denom) for c in counts]
    for k, count in enumerate(counts):
        if count != factorial(n) * comb(m, k) * comb(m, n - k):
            raise ArithmeticError("fixed-polarization counts disagree")
    return counts, si, succ, printed, direct


def examples():
    results, paths = [], []
    for n, m, eta, ref, dp, trials, dt, ms in EXAMPLES:
        counts, si, succ, printed, direct = probabilities(n, m, eta)
        p = succ * (1 - Fraction(2, 2**n))
        q = sum(direct[1:-1])
        for k, (a, b) in enumerate(zip(printed, direct)):
            paths.append(
                dict(
                    n=n,
                    m=m,
                    eta=eta,
                    k=k,
                    assignments=counts[k],
                    printed_joint=float(a),
                    counted_joint=float(b),
                    delta=float(b - a),
                    match=abs(b - a) <= TOL,
                    printed_cond=float(a / succ),
                    counted_cond=float(b / sum(direct)),
                )
            )
        row = dict(
            n=n,
            m=m,
            eta=eta,
            printed_si=float(si),
            counted_si=sum(counts) / (2 * m) ** n,
            printed_success=float(succ),
            counted_success=float(sum(direct)),
            printed_en=float(p),
            counted_en=float(q),
            delta_en=float(q - p),
            match_en=abs(q - p) <= TOL,
            reported_en=ref,
            tol_en=dp,
            reported_trials=trials,
            tol_trials=dt,
            reported_ms=ms,
        )
        for name, value in [("printed", p), ("counted", q)]:
            row[name + "_en_delta_vs_text"] = float(value) - ref
            row[name + "_en_ok"] = abs(float(value) - ref) <= dp
            row[name + "_trials"] = float(1 / value)
            row[name + "_trials_delta_vs_text"] = float(1 / value) - trials
            row[name + "_trials_ok"] = abs(float(1 / value) - trials) <= dt
            row[name + "_implied_pulse_ns"] = float(ms * 10**6 * value / m)
        results.append(row)
    return results, paths


def pair_rows():
    rows = []
    for g1 in (0.5, 1.0, 2.0):
        for eta in (1.0, 0.7, 0.2):
            r = pair(1, g1, eta)
            expected = 2 * (g1 * eta / (1 + g1**2)) ** 2
            for outcome in r["outcomes"]:
                rows.append(
                    dict(
                        g0=1,
                        g1=g1,
                        eta=eta,
                        expected=expected,
                        total=r["total"],
                        delta=r["total"] - expected,
                        single=r["single"],
                        four_fidelity=r["four_fidelity"],
                        **outcome,
                    )
                )
    return rows


def plot(paths, filename):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    for ax, (n, m, eta, *_) in zip(axes, EXAMPLES):
        rows = [r for r in paths if r["n"] == n]
        for dx, field, label, color in [
            (-0.2, "printed_cond", "Paper (binomial)", "#45759e"),
            (0.2, "counted_cond", "Distinct paths", "#d4753d"),
        ]:
            ax.bar(
                [r["k"] + dx for r in rows],
                [100 * r[field] for r in rows],
                width=0.4,
                label=label,
                color=color,
            )
        ax.set(
            xticks=range(n + 1),
            xlabel="Horizontal clicks k",
            title=f"N = {n},  M = {m},  efficiency = {eta}",
            ylim=(0, 40),
        )
        ax.spines[["right", "top"]].set_visible(False)
    axes[0].set_ylabel("Probability given N clicks (%)")
    axes[0].legend(loc="upper left", fontsize=9, frameon=False)
    fig.tight_layout()
    fig.savefig(filename, dpi=160)
    plt.close(fig)


def packet(scale):
    """Page 2, kappa=1, illustrative slow envelope shared by both modes."""
    t = np.linspace(0.0, 500.0, 5001)
    omega = scale * np.sin(np.pi * t / t[-1]) ** 2
    sin_theta = omega / np.sqrt(2 * scale**2 + omega**2)
    f = sin_theta**2
    integral = np.r_[0.0, np.cumsum(np.diff(t) * (f[1:] + f[:-1]) / 2)]
    return sin_theta * np.exp(-integral / 2)


def summarize(pairs, states, rows, paths):
    pair_error = max(abs(r["delta"]) for r in pairs)
    pair_state_error = max(
        abs(1 - r[k]) for r in pairs for k in ("four_fidelity", "fidelity")
    )
    split_error = max(abs(r["total"] - 4 * r["probability"]) for r in pairs)
    state_error = max(
        abs(1 - r[k])
        for r in states
        for k in ("fidelity", "printed0", "printed1", "corrected0", "corrected1")
    )
    norm_error = max(r["norm_error"] for r in states)
    total_error = max(
        abs(r["printed_" + k] - r["counted_" + k])
        for r in rows
        for k in ("si", "success")
    )
    phase_checks = [
        r[k]
        for r in states
        if r["kind"] == "complex"
        for k in ("physical0", "physical1")
    ]
    checks = {
        "two_cavities": max(pair_error, pair_state_error, split_error) <= TOL,
        "collective_states": max(state_error, norm_error) <= TOL,
        "same_phase_complex_targets": all(abs(1 - x) <= TOL for x in phase_checks),
        "distinct_paths_and_success": total_error <= TOL,
        "joint_by_polarization": all(r["match"] for r in paths),
        "entanglement_probability": all(r["match_en"] for r in rows),
        "text_examples": all(
            r[method + "_" + k + "_ok"]
            for r in rows
            for method in ("printed", "counted")
            for k in ("en", "trials")
        ),
    }
    return dict(
        paper_reproduced=all(checks.values()),
        checks=checks,
        tolerance=TOL,
        pair_settings=len(pairs) // 4,
        readouts=len(pairs),
        max_pair_error=pair_error,
        max_pair_state_error=pair_state_error,
        max_split_error=split_error,
        states=len(states),
        max_state_error=state_error,
        max_norm_error=norm_error,
        complex_same_phase_tests=len(phase_checks),
        complex_same_phase_pass=sum(abs(1 - x) <= TOL for x in phase_checks),
        min_complex_same_phase_fidelity=min(phase_checks),
        max_success_error=total_error,
        joint_cases=len(paths),
        joint_pass=sum(r["match"] for r in paths),
        max_joint_error=max(abs(r["delta"]) for r in paths),
        examples=rows,
        supplemental_packet_max_difference=float(
            np.max(abs(packet(1.0) - packet(0.37)))
        ),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, required=True, help="path for metrics.json"
    )
    output = parser.parse_args().output
    output.parent.mkdir(parents=True, exist_ok=True)
    pairs, states = pair_rows(), state_rows()
    rows, paths = examples()
    for name, data in [
        ("pair", pairs),
        ("states", states),
        ("examples", rows),
        ("paths", paths),
    ]:
        with output.with_name(name + ".csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(data)
    plot(paths, output.with_name("comparison.png"))
    metrics = summarize(pairs, states, rows, paths)
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
