"""Paired readout-history ablation for the local GHZ4 recovery protocol."""
import argparse
import json
import math
import random
from pathlib import Path
from statistics import stdev

from ghz_feedback import (
    DT, GAMMA, PAPER, SCHEDULE, eigenvalues, posterior, rotate, summary, trajectory,
)

SEED = 2026121511
N = 20_000
WINDOWS = (1, 2, 4, 8)
FIXED_MASK = 1
SPECTRA = tuple(tuple(eigenvalues(alpha)) for alpha in SCHEDULE)
Y_SIGNS = tuple((-1)**mask.bit_count() for mask in range(8))
PREPARED = rotate([1.] + [0.]*15, (math.pi/(4*DT),)*4)
# From results/ghz-feedback-20261215/metrics.json, cases.feedback.
ARCHIVED_MEAN = 0.5610999999984956
ARCHIVED_COUNTS = [2444, 2467, 2436, 2544, 2562, 2502, 2506, 2539]
MEAN_TOLERANCE = 1e-12


def coherence_after_prefix(prefix_length):
    """Average each omitted diagonal measurement over all its readouts."""
    return tuple(
        math.exp(-GAMMA*DT*sum(
            (centers[mask] - centers[15-mask])**2 for centers in SPECTRA[:prefix_length]
        ))
        for mask in range(8)
    )


PREFIX_COHERENCE = tuple(coherence_after_prefix(k) for k in range(len(SPECTRA)))


def recovery_scores(amplitudes, coherence):
    """GHZ+ overlap after each mask, retaining the phase of each Y flip."""
    return tuple(
        ((1+factor)*(a+sign*b)**2 + (1-factor)*(a-sign*b)**2)/4
        for a, b, sign, factor in zip(amplitudes[:8], reversed(amplitudes[8:]), Y_SIGNS, coherence)
    )


def suffix_scores(readouts):
    """Conditional mean fidelity from the chronological suffix alone."""
    if len(readouts) not in WINDOWS or any(not math.isfinite(r) for r in readouts):
        raise ValueError("provide the last 1, 2, 4 or 8 finite informative readouts")
    missing = len(SPECTRA) - len(readouts)
    # Omitted measurements preserve the diagonal of the prepared state.
    # Filtering that diagonal via amplitudes leaves the omitted dephasing factor intact.
    amplitudes = PREPARED
    for centers, readout in zip(SPECTRA[missing:], readouts):
        amplitudes = posterior(amplitudes, centers, readout)
    return recovery_scores(amplitudes, PREFIX_COHERENCE[missing])


def suffix_mask(readouts):
    scores = suffix_scores(readouts)
    return max(range(8), key=scores.__getitem__)


def paired_difference(traces, full):
    differences = [row["fidelity"] - ref["fidelity"] for row, ref in zip(traces, full)]
    mean = sum(differences)/len(differences)
    se = stdev(differences)/math.sqrt(len(differences))
    return dict(mean_pp=100*mean, se_pp=100*se,
                ci95_pp=[100*(mean-1.96*se), 100*(mean+1.96*se)],
                lower=sum(d < 0 for d in differences), higher=sum(d > 0 for d in differences),
                different_mask_count=sum(row["mask"] != ref["mask"]
                                         for row, ref in zip(traces, full)))


def run(n=N):
    if n < 2:
        raise ValueError("at least two trajectories")
    rng = random.Random(SEED)
    cases = {f"last_{k}": [] for k in WINDOWS}
    cases["fixed_flip"] = []
    legacy_mask_mismatches = 0
    max_legacy_fidelity_difference = 0.
    for _ in range(n):
        # The legacy sampler also consumes the final zero-strength draw, keeping
        # the random stream identical. Its chosen action cannot affect the suffix.
        old = trajectory(rng)
        records = old["records"]
        chosen = {f"last_{k}": suffix_mask(records[-k:]) for k in WINDOWS}
        chosen["fixed_flip"] = FIXED_MASK

        # Full-record state is used only by the evaluator. For that conditioned
        # pure state the two rotations give signed amplitudes and the zero
        # measurement between them is the identity.
        state = PREPARED
        for centers, readout in zip(SPECTRA, records):
            state = posterior(state, centers, readout)
        scores = recovery_scores(state, PREFIX_COHERENCE[0])
        norm_error = abs(sum(x*x for x in state) - 1)
        for name, mask in chosen.items():
            cases[name].append(dict(mask=mask, fidelity=scores[mask], norm_error=norm_error))
        legacy_mask_mismatches += chosen["last_8"] != old["mask"]
        max_legacy_fidelity_difference = max(
            max_legacy_fidelity_difference, abs(scores[chosen["last_8"]] - old["fidelity"])
        )

    full = cases["last_8"]
    results = {name: dict(summary(rows), paired_vs_last_8=paired_difference(rows, full))
               for name, rows in cases.items()}
    archive = None
    if n == N:
        delta = results["last_8"]["fidelity"] - ARCHIVED_MEAN
        counts_match = results["last_8"]["mask_counts"] == ARCHIVED_COUNTS
        archive = dict(mean=ARCHIVED_MEAN, delta=delta, tolerance=MEAN_TOLERANCE,
                       mask_counts_match=counts_match,
                       matches=abs(delta) <= MEAN_TOLERANCE and counts_match)
    return dict(paper_reproduced=False, paper_fidelity=PAPER, seed=SEED, n=n,
                dt=DT, gamma=GAMMA, steps=10, alpha_schedule=SCHEDULE, training_updates=0,
                fixed_mask=FIXED_MASK, windows=WINDOWS, cases=results,
                archived_full_history=archive, legacy_mask_mismatches=legacy_mask_mismatches,
                max_legacy_fidelity_difference=max_legacy_fidelity_difference)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    data = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
