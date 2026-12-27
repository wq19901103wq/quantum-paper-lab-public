"""Wise et al. stretched-spectrum calibration diagnostic (arXiv:2005.01144v1).

Reuses Eq. (1)-(3), the prior run's grids and an 8,500-spectrum test
budget. No neural-network training or parameter fitting is performed.
"""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

from wise_spectrum_lstm import (SEED, TEST_PER_CLASS as N, T2_RANGE, T_GRID as T,
                               W_INT as W, W_OUT as WO, W_T, hahn_filter)

P_RANGE = (0.8, 1.0)
ARCHIVE = Path(__file__).resolve().parents[1] / "results/wise-spectrum-20261227"


def kernel():
    return np.asarray([W_T * hahn_filter(W, t) / W**2 / (2 * math.pi) for t in T])


def crossing_t2(chi):
    out = np.empty(len(chi))
    for i, row in enumerate(chi):
        j = next((i for i, v in enumerate(row) if v >= 1.0), len(T))
        if j == 0:
            out[i] = T[0]
        elif j == len(T):
            out[i] = T[-1]
        else:
            out[i] = T[j-1] + (1-row[j-1]) * (T[j]-T[j-1]) / (row[j]-row[j-1])
    return out


def delta_spectrum(chi):
    w0 = math.pi / T
    s0 = math.pi * chi / T
    return np.asarray([np.exp(np.interp(np.log(WO), np.log(w0[::-1]),
                                         np.log(row[::-1])))
                       for row in s0])


def run():
    # Match the original test split and per-spectrum draw order.
    rng = np.random.default_rng(np.random.SeedSequence([SEED, 3]))
    t2, p = np.array([(rng.uniform(*T2_RANGE), rng.uniform(*P_RANGE)) for _ in range(N)]).T
    with (ARCHIVE / "test_errors.csv").open() as source:
        prior = np.array([float(row["delta_error"]) for row in csv.DictReader(source)
                          if row["class"] == "stretched"])
    original_t2, original_errors = [], []
    k = kernel()
    errors, measured, slopes = [], [], []

    for start in range(0, N, 128):
        stop = min(start + 128, N)
        ps = p[start:stop]
        # Eq. (3) applied to C=exp[-(t/T2)^p]:
        # S_delta = pi^p T2^-p omega^(1-p); only shape matters before
        # forward-model amplitude calibration.
        shape = W[None, :] ** (1.0 - ps[:, None])
        raw = shape @ k.T
        at_t2 = np.asarray([np.interp(t2[q], T, raw[j])
                            for j, q in enumerate(range(start, stop))])
        before = (math.pi / t2[start:stop])**ps
        old_chi = raw * before[:, None]
        original_t2.extend(crossing_t2(old_chi))
        old_target = WO[None, :]**(1 - ps[:, None]) * before[:, None]
        original_errors.extend(np.mean(np.abs(delta_spectrum(old_chi) / old_target - 1), axis=1) * 100)
        amp = 1.0 / at_t2
        chi = raw * amp[:, None]
        measured.extend(crossing_t2(chi))
        pred = delta_spectrum(chi)
        target = (WO[None, :] ** (1.0 - ps[:, None])) * amp[:, None]
        errors.extend(np.mean(np.abs(pred / target - 1), axis=1) * 100)
        slopes.extend(np.polyfit(np.log(WO), np.log(row), 1)[0]
                      for row in target)

    errors, measured, slopes = map(np.asarray, (errors, measured, slopes))
    mean, sd = float(errors.mean()), float(errors.std())
    paper_mean, paper_sd = 17.6, 12.2
    prior_mean, prior_sd = float(prior.mean()), float(prior.std())
    original_t2 = np.array(original_t2)
    if prior.shape != errors.shape:
        raise ValueError("Incomplete archived stretched-spectrum test split")
    outside = (measured < 120e-6) | (measured > 600e-6)
    return {
        "paper": "arXiv:2005.01144v1",
        "scope": "stretched class only; Eq. (1)-(3), prior grids, 8500 spectra; no retraining",
        "seed": SEED,
        "n": N,
        "ranges": {"input_T2_us": [120, 600], "p": list(P_RANGE),
                   "T_us": [3, 900], "omega_rad_s": [float(W[0]), float(W[-1])],
                   "spectrum_grid_rad_s": [float(WO[0]), float(WO[-1])]},
        "analytic": {
            "S_delta": "pi^p * T2^(-p) * omega^(1-p)",
            "log_slope_range": [float(slopes.min()), float(slopes.max())],
            "direction": "nondecreasing for 0.8<=p<=1; flat only at p=1",
        },
        "paired_test": {
            "seed_sequence": [SEED, 3],
            "original_T2_us_range": [float(original_t2.min()*1e6), float(original_t2.max()*1e6)],
            "original_outside": int(((original_t2 < T2_RANGE[0]) | (original_t2 > T2_RANGE[1])).sum()),
            "max_abs_replay_minus_archive_pp": float(max(abs(prior - original_errors))),
            "max_abs_calibrated_minus_replay_pp": float(max(abs(errors - original_errors))),
            "max_abs_T2_interpolation_error_us": float(max(abs(measured-t2))*1e6),
        },
        "t2_calibrated": {
            "measured_T2_us_min": float(measured.min() * 1e6),
            "measured_T2_us_median": float(np.median(measured) * 1e6),
            "measured_T2_us_max": float(measured.max() * 1e6),
            "outside_120_600_count": int(outside.sum()),
            "outside_120_600_rate": float(outside.mean()),
            "delta_mape_percent_mean": mean,
            "delta_mape_percent_sd": sd,
            "delta_mape_percent_min": float(errors.min()),
            "delta_mape_percent_max": float(errors.max()),
        },
        "comparison": {
            "paper_table_I_stretched_delta_mean_sd_percent": [paper_mean, paper_sd],
            "new_minus_paper_mean_sd_percentage_points": [mean-paper_mean, sd-paper_sd],
            "prior_run_delta_mean_sd_percent": [prior_mean, prior_sd],
            "new_minus_prior_mean_sd_percentage_points": [mean-prior_mean, sd-prior_sd],
        },
        "interpretation": "forward-T2 normalization fixes the T2 range but leaves relative spectral error essentially unchanged; this diagnostic does not identify the paper's unexplained training-spectrum recipe",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    result = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
