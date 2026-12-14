"""Fujii & Nakajima, Fig. 5 middle. Simulate all heatmap knots at J/Δ = 1."""
import argparse
import json
from pathlib import Path

import numpy as np

from fujii_capacity_sweep import DELAYS, TAUS
from fujii_reservoir_capacity import (
    RCOND, SEED, VIRTUAL_NODES, direct_check, features, hamiltonian, targets, test_r2,
)

N = 20


def scores(readings, output):
    r2, rank = test_r2(readings.reshape(len(output), -1), output)
    result = {"rank": rank}
    for task, values in zip(DELAYS, np.split(r2, 2)):
        adjusted = values - values[-1]
        result[task] = {"total": float(adjusted.sum()), "delay_zero": float(adjusted[0]),
                        "raw_delay_500": float(values[-1])}
    return result


def simulate():
    trials = []
    for index in range(N):
        coupling_seed, input_seed = np.random.SeedSequence([SEED, index]).spawn(2)
        matrix, couplings = hamiltonian(np.random.default_rng(coupling_seed), False)
        bits = np.random.default_rng(input_seed).integers(2, size=5000, dtype=np.int64)
        output = targets(bits, DELAYS)
        rows = []
        for tau in TAUS:
            # All six V divide 50. Dynamics only depend on tau, not the observations.
            readings, trace_error = features(matrix, bits, 1000, False, tau, 50)
            row = {"tau": tau, "trace_error": trace_error}
            if index == 0:
                row["full_density_max_abs_error"] = direct_check(matrix, False, tau, 50)
            for v in VIRTUAL_NODES:
                stride = 50 // v
                row[f"V{v}"] = scores(readings[:, stride-1::stride], output)
            rows.append(row)
        trials.append({"index": index, "couplings": couplings, "rows": rows})
        print(f"Reservoir {index+1}/{N}", flush=True)
    return {"base_seed": SEED, "rcond": RCOND, "coupling_sum": "i < j",
            "sample_times": "v*tau/V, v=1..V", "washout_train_test": [1000, 3000, 1000],
            "capacity": "sum over d=0..500 of r2(d)-r2(500)", "trials": trials}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    path = parser.parse_args().output
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(simulate(), allow_nan=False, indent=2) + "\n")
