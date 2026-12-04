"""ED8a matching-graph diagnostic for d5/d7 and d7/d9 at four and twenty rounds.

Reuses the formal circuits and the fixed 50,000-shot diagnostic seed scheme.
Only d=7/9 are sampled here; d=3/5 come from the saved diagnostic arrays, so
the three adjacent-distance ratios can be compared under the same decoder
setting. This is a diagnostic, not a replacement for the formal run.
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pymatching
import stim

from decoder_metrics import logical_error_counts
from neutral_atom_rounds import lepr


def ratio_stats(a, b):
    """Adjacent-distance ratio and first-order 95% interval from shot counts."""
    pa, pb = a['errors'] / a['shots'], b['errors'] / b['shots']
    ga, gb = lepr(pa, a['rounds']), lepr(pb, b['rounds'])
    dga = (1 - 2 * pa) ** (1 / a['rounds'] - 1) / a['rounds']
    dgb = (1 - 2 * pb) ** (1 / b['rounds'] - 1) / b['rounds']
    va = (dga ** 2) * pa * (1 - pa) / a['shots']
    vb = (dgb ** 2) * pb * (1 - pb) / b['shots']
    relative = (va / ga ** 2 + vb / gb ** 2) ** .5
    return dict(ratio=ga / gb, standard_error=ga / gb * relative,
                lower=ga / gb - 1.96 * ga / gb * relative,
                upper=ga / gb + 1.96 * ga / gb * relative)


def decrease(r4, r20):
    value = 1 - r20['ratio'] / r4['ratio']
    relative = ((r20['standard_error'] / r20['ratio']) ** 2
                + (r4['standard_error'] / r4['ratio']) ** 2) ** .5
    return dict(value=value, standard_error=(r20['ratio'] / r4['ratio']) * relative,
                lower=value - 1.96 * (r20['ratio'] / r4['ratio']) * relative,
                upper=value + 1.96 * (r20['ratio'] / r4['ratio']) * relative)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--results', type=Path, required=True)
    parser.add_argument('--diagnostics', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--shots', type=int, default=50000)
    parser.add_argument('--batch', type=int, default=100000)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output must not exist')
    args.output.mkdir(parents=True)
    started = time.perf_counter()
    saved = json.loads((args.diagnostics / 'diagnostics.json').read_text())
    points = {}
    for row in saved['diagnostics']:
        standard, alt = row['counts']['errors'], row['undecomposed_sensitivity']['counts']['errors']
        points[(row['distance'], row['rounds'])] = dict(
            shots=row['shots'], seed=row['seed'], rounds=row['rounds'],
            standard=dict(shots=row['shots'], errors=standard, rounds=row['rounds']),
            undecomposed=dict(shots=row['shots'], errors=alt, rounds=row['rounds']))

    rows = []
    for d in (7, 9):
        for n in (4, 20):
            circuit = stim.Circuit.from_file(args.results / 'circuits' / f'd{d}-r{n}.stim')
            seed, shots = 2026110200 + 100 * d + n, args.shots
            raw = circuit.detector_error_model()
            standard = pymatching.Matching.from_detector_error_model(
                circuit.detector_error_model(decompose_errors=True))
            undecomposed = pymatching.Matching.from_detector_error_model(raw)
            sampler = circuit.compile_detector_sampler(seed=seed)
            errors = alt_errors = changed = 0
            detector_hash = hashlib.sha256()
            observable_hash = hashlib.sha256()
            for offset in range(0, shots, args.batch):
                dets, obs = sampler.sample(min(args.batch, shots - offset), separate_observables=True)
                detector_hash.update(dets.tobytes())
                observable_hash.update(obs.tobytes())
                predicted = standard.decode_batch(dets)
                alt = undecomposed.decode_batch(dets)
                errors += logical_error_counts(predicted, obs)['errors']
                alt_errors += logical_error_counts(alt, obs)['errors']
                changed += int(np.count_nonzero(predicted != alt))
            points[(d, n)] = dict(
                shots=shots, seed=seed, rounds=n,
                standard=dict(shots=shots, errors=errors, rounds=n),
                undecomposed=dict(shots=shots, errors=alt_errors, rounds=n))
            row = dict(distance=d, rounds=n, shots=shots, seed=seed,
                       standard_errors=errors, undecomposed_errors=alt_errors,
                       changed_predictions=changed,
                       standard_lepr=lepr(errors / shots, n),
                       undecomposed_lepr=lepr(alt_errors / shots, n))
            rows.append(row)
            np.savez_compressed(args.output / f'd{d}-r{n}.npz', shots=shots, seed=seed,
                                standard_errors=errors, undecomposed_errors=alt_errors,
                                changed_predictions=changed,
                                detector_sha256=detector_hash.hexdigest(),
                                observable_sha256=observable_hash.hexdigest())
            print(f"d{d} r{n}: standard={row['standard_errors']} undecomposed={row['undecomposed_errors']}",
                  flush=True)

    ratios = {}
    for label, (d, d2) in {'d3/d5': (3, 5), 'd5/d7': (5, 7), 'd7/d9': (7, 9)}.items():
        pair = {}
        for setting in ('standard', 'undecomposed'):
            r4 = ratio_stats(points[(d, 4)][setting], points[(d2, 4)][setting])
            r20 = ratio_stats(points[(d, 20)][setting], points[(d2, 20)][setting])
            pair[setting] = dict(r4=r4, r20=r20, decrease=decrease(r4, r20))
        ratios[label] = pair

    result = dict(
        scope=f'ED8a matching-graph diagnostic at d=3/5/7/9 endpoints; {args.shots} independent shots per new point',
        command=sys.argv,
        versions=dict(stim=stim.__version__, pymatching=pymatching.__version__, numpy=np.__version__),
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        parent_metrics_sha256=hashlib.sha256((args.results / 'metrics.json').read_bytes()).hexdigest(),
        reused_diagnostic_points=6, new_diagnostic_noisy_shots=4 * args.shots,
        points={f'd{d}-r{n}': {k: v for k, v in point.items() if k != 'rounds'}
                for (d, n), point in sorted(points.items()) if d in (7, 9)},
        rows=rows, ratios=ratios, elapsed_seconds=time.perf_counter() - started,
        limitations='Independent diagnostic shots; d=3/5 reuse the earlier six-point run. '
                    'Not a replacement for the formal decomposed-MWPM result, and matching the '
                    'figure by a decoder known to ignore hyperedges is not evidence of the author setting.')
    (args.output / 'diagnostics.json').write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
