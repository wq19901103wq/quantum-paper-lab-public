"""Stationary MWPM diagnostic for IJCET_17_05_007 Table 1, not CMDA.

Uses published d=3 / three rounds / p=.004 and 10 x 30,000 scored windows.
The exact gate/idle circuit is unpublished: Stim generated noise sites are a
declared reconstruction, not a known match. Do not tune p to match Table 1.
"""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import sys
import time

import numpy as np
import pymatching
from scipy.stats import t
import stim

from decoder_metrics import logical_error_counts, wilson


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    p = .004
    circuit = stim.Circuit.generated('surface_code:rotated_memory_z', distance=3, rounds=3,
        after_clifford_depolarization=p, before_round_data_depolarization=p,
        before_measure_flip_probability=p, after_reset_flip_probability=p)
    dem = circuit.detector_error_model(decompose_errors=True)
    (args.output/'circuit.stim').write_text(str(circuit)+'\n')
    (args.output/'detector_error_model.dem').write_text(str(dem)+'\n')
    matching = pymatching.Matching.from_detector_error_model(dem)
    # Zero-noise reference checks label conventions, not the noise-site mapping.
    zero = stim.Circuit.generated('surface_code:rotated_memory_z', distance=3, rounds=3)
    zdet, zobs = zero.compile_detector_sampler(seed=0).sample(128, separate_observables=True)
    assert not zdet.any() and not zobs.any() and not matching.decode_batch(zdet).any()
    records = []
    for seed in range(10):
        begin = time.perf_counter()
        dets, obs = circuit.compile_detector_sampler(seed=seed).sample(32000, separate_observables=True)
        sampling_seconds = time.perf_counter()-begin
        begin = time.perf_counter()
        predictions = matching.decode_batch(dets[2000:])
        decode_seconds = time.perf_counter()-begin
        counts = logical_error_counts(predictions, obs[2000:])
        errors = counts['errors']
        error_flags = np.any(predictions != obs[2000:], axis=1)
        # Scored window IDs are 2000..31999. Original warmup retained in archive.
        np.savez_compressed(args.output/f'seed-{seed}.npz', detectors=dets, observables=obs,
                            scored_predictions=predictions, scored_errors=error_flags)
        record = dict(seed=seed, warmup=2000, scored_windows=30000, logical_errors=errors,
            logical_error_rate=errors/30000, ler_percent=100*errors/30000,
            wilson95=wilson(errors, 30000), no_decoder_errors=counts['uncorrected'],
            block_errors=error_flags.reshape(300,100).sum(axis=1).tolist(),
            sampling_seconds=sampling_seconds, decode_batch_seconds=decode_seconds,
            decode_amortized_us=1e6*decode_seconds/30000,
            sample_sha256=hashlib.sha256(dets.tobytes()+obs.tobytes()).hexdigest())
        records.append(record)
        print(json.dumps(record | {'block_errors':'saved in metrics.json'}), flush=True)
    percentages = np.array([r['ler_percent'] for r in records])
    mean = float(percentages.mean())
    half = float(t.ppf(.975,9)*percentages.std(ddof=1)/np.sqrt(10))
    summary = dict(mean_ler_percent=mean, t95_interval_percent=[mean-half,mean+half],
        errors=sum(r['logical_errors'] for r in records), scored_windows=300000,
        paper_stationary_mwpm_percent=1.14, paper_t95_interval_percent=[1.11,1.17],
        difference_percentage_points=mean-1.14,
        interpretation='same headline parameters; exact author noise circuit not available')
    metrics = dict(paper='doi:10.34218/ijcet_17_05_007', paper_reproduced=False,
        scope='Stationary baseline reconstruction only; no CMDA, adaptation, or neural training',
        protocol=dict(distance=3, rounds_per_window=3, p0=p, warmup_windows=2000,
            scored_windows_per_seed=30000, seeds=list(range(10)), selection_seeds_used=False,
            training_budget=0, selection_rule='report all ten predefined seeds; no fitting to paper',
            noise_mapping='Stim generated four noise arguments at p0; before-round data depolarization is not per-idle instruction noise',
            blocks='100 independent memory windows; stationary noise unchanged between blocks'),
        metric_definitions=dict(logical_error_rate='per three-round window, not per round',
            t95_interval_percent='mean ± t(.975,9) sample SD/sqrt(10); percentage units',
            decode_amortized_us='decode_batch wall time / 30000; not single-window latency'),
        versions=dict(python=platform.python_version(),stim=stim.__version__,pymatching=pymatching.__version__),
        circuit_sha256=hashlib.sha256(str(circuit).encode()).hexdigest(),
        records=records, summary=summary, total_wall_seconds=time.perf_counter()-started,
        limitations=['Author simulator/code/per-seed outputs not found in publisher resources.',
            'Exact idle placement, schedule and circuit boundary noise unspecified.',
            'Only stationary MWPM; five drift conditions, other baselines and CMDA unimplemented.',
            'Warmup is discarded for fixed MWPM; no hidden estimator state was synthesized.'])
    (args.output/'metrics.json').write_text(json.dumps(metrics, indent=2)+'\n')
    (args.output/'run.json').write_text(json.dumps(dict(status='passed',exit_code=0,
        command=[sys.executable,*sys.argv],scope=metrics['scope'],paper_reproduced=False,
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),indent=2)+'\n')
    print(json.dumps(summary),flush=True)


if __name__ == '__main__':
    main()
