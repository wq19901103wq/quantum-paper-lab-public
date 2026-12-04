"""Stim surface-memory circuits and PyMatching; compare actual logical observables."""
import argparse
import hashlib
import json
from pathlib import Path
import time
import numpy as np
import pymatching
import stim
from decoder_metrics import logical_error_counts, wilson


def main():
    """用 Stim 生成 d=3/5 的电路级表面码样本，调用 PyMatching 并核对真实逻辑量。

    每点 2048 shots、轮数=码距；报告每实验逻辑错误率及 Wilson 95% 区间。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    records = []
    for distance in (3, 5):
        for probability in (0., .001, .005, .01):
            circuit = stim.Circuit.generated("surface_code:rotated_memory_z", distance=distance,
                rounds=distance, after_clifford_depolarization=probability,
                before_round_data_depolarization=probability,
                before_measure_flip_probability=probability,
                after_reset_flip_probability=probability)
            dets, observables = circuit.compile_detector_sampler(seed=20261027).sample(2048, separate_observables=True)
            matching = pymatching.Matching.from_detector_error_model(circuit.detector_error_model(decompose_errors=True))
            started = time.perf_counter()
            predictions = matching.decode_batch(dets)
            elapsed = time.perf_counter()-started
            assert predictions.shape == observables.shape
            counts = logical_error_counts(predictions, observables)
            errors, uncorrected = counts["errors"], counts["uncorrected"]
            if probability == 0:
                assert errors == uncorrected == 0 and not dets.any()
            records.append(dict(distance=distance, rounds=distance, physical_error_probability=probability,
                shots=2048, seed=20261027, logical_errors=errors, no_decoder_errors=uncorrected,
                logical_error_rate=errors/2048, wilson95=wilson(errors, 2048),
                decode_batch_seconds=elapsed,
                circuit_sha256=hashlib.sha256(str(circuit).encode()).hexdigest(),
                sample_sha256=hashlib.sha256(dets.tobytes()+observables.tobytes()).hexdigest()))
    with args.output.open("x") as stream:
        json.dump(dict(scope="generic circuit-level surface-code MWPM baseline; not a neural-paper reproduction",
                       noise="independent depolarization and reset/measurement flips", records=records), stream, indent=2)
    print(f"{len(records)} circuit settings checked; logical errors compare predicted and sampled observables.")


if __name__ == "__main__":
    main()
