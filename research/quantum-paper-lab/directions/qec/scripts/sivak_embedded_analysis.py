"""Compare translated local neighbourhoods separately from whole-memory Fig. 5c."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.sparse import csr_matrix

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'.deps/sivak-match'))

from sivak_dispersion import change
from sivak_embedded import OUT, RUNS, EXTENDED, base_seed, measurement, source, target
from sivak_endpoints import OUTPUT as ENDPOINTS
from sivak_precision import cached
from sivak_regions import mapping, matched_region
from sivak_scaling import detector_gates, read, write_csv
from sivak_seeds_analysis import D, TIMES, aligned, centre_rows, decoder_checks, estimates, paper_data
from sivak_static import BATCH, CYCLES, EPOCHS, SHOTS
from sivak_stim import dependencies
from sivak_windows import METHODS, observations


def load_counts(root=OUT):
    """The two old shared references and all d15 policy counts are reused once."""
    k, n, h, total = observations(ENDPOINTS/'counts.csv')
    k, n = k[:, 1:].copy(), n[:, 1:].copy()
    for i, run in enumerate(RUNS):
        for j, t in enumerate(EXTENDED):
            row = cached(measurement(run, t), root/'blocks', target(run, root)/f'rates_{t}.npy')
            k[i, 0, j], n[i, 0, j] = row.failures, row.shots
    return k, n, h[1:], total[1:]


def rates(d, root=OUT):
    """Require the same training streams, all 500 updates and every late snapshot."""
    rows = []
    for run in RUNS:
        folder = target(run, root) if d == 13 else source(run)
        job, log = read(folder, 'completed'), read(folder, 'training')
        key = base_seed(int(run[1]), 15)
        width = 6*d*d - 4*d - 1
        if ((job.d, job.P, job.controls, job.epochs, job.candidates, job.shots, job.cycles,
             job.seed) != (d, 30, width*30, 500, 40, 4096, 10, key)
                or not np.array_equal(log.epoch, np.arange(500))
                or not np.array_equal(log.seed, key+40*log.epoch)
                or log.baseline[0] != np.load(folder/'baseline.npy').mean()):
            raise ValueError(f'Inconsistent training log {folder}')
        rows.append([np.load(folder/f'rates_{t}.npy') for t in (-1, 0, *EXTENDED)])
    result = np.asarray(rows)
    if (result.shape != (8, 16, width) or not np.all(np.isfinite(result))
            or not np.all(result[:, 0] == result[0, 0])
            or not np.all(result[:, 1:] >= result[:, :1])):
        raise ValueError('Incompatible rates')
    return result


def expected(d, values, rewards):
    """Exact marginal detector probabilities, averaged in each training reward."""
    circuit, noise, _ = dependencies()
    ideal = circuit.surface_code_XZZX(d, 10, 'X')
    locations, detectors, gates = {}, [], []
    group = np.full(ideal.num_detectors, -1, dtype=int)
    for i, xy, affected in detector_gates(d, ideal, noise):
        group[i] = locations.setdefault(xy, len(locations))
        detectors.extend([i]*len(affected))
        gates.extend(affected)  # duplicate indices count independent occurrences
    if min(group) < 0 or len(locations) != d*d-1:
        raise ValueError('Incomplete detector grouping')
    incidence = csr_matrix((np.ones(len(gates)), (detectors, gates)),
                           shape=(ideal.num_detectors, values.shape[-1]))
    scale = np.where(np.arange(values.shape[-1]) < ideal.num_qubits, 4/3, 16/15)
    log_parity = np.log1p(-scale*values).reshape(-1, len(scale))
    probabilities = -.5*np.expm1(incidence @ log_parity.T)
    average = np.stack([probabilities[group == j].mean(axis=0) for j in rewards], axis=-1)
    return average.reshape(*values.shape[:-1], len(rewards))


def decay(gap):
    """Percent of remaining local excess removed per epoch (not logical gamma)."""
    if gap.shape[-1] != len(EXTENDED) or not np.all(gap > 0):
        raise ValueError('Expected 14 positive residuals')
    x, y = gap[..., 1:-1], 5*(gap[..., :-2]-gap[..., 2:])
    return (x*y).sum(-1)/(x*x).sum(-1)


def summaries(label, pairs):
    if pairs.shape != (8, 2):
        raise ValueError('Expected 8 matched pairs')
    by_seed = (pairs[:4]+pairs[4:])/2
    def summary(name, v):
        return dict(metric=label, source=name, d13=v[0], d15=v[1], change_pct=change(v))
    yield summary('all', by_seed.mean(0))
    yield summary('A', pairs[:4].mean(0))
    yield summary('B', pairs[4:].mean(0))
    for i, v in enumerate(by_seed):
        yield summary(f'r{i+1}', v)
        yield summary(f'omit_r{i+1}', np.delete(by_seed, i, axis=0).mean(0))
    for name, v in zip(RUNS, pairs):
        yield summary(name, v)


def local(output, root=OUT):
    ids = mapping()
    depth, rewards, inputs = matched_region()
    keep = np.flatnonzero(depth)
    gates = np.column_stack((keep, ids[keep]))
    write_csv(output/'channels.csv', [dict(d13=i, d15=j, depth=depth[i]) for i,j in enumerate(ids)])
    write_csv(output/'rewards.csv', [dict(d13=a, d15=b) for a,b in rewards])
    a, b = (rates(d, root) for d in D)
    if not np.array_equal(a[:, :2], b[:, :2, ids]):
        raise ValueError('Floor or initial rate differs in the embedding')
    curves = {'gate': np.stack([v[..., ix] for v, ix in zip((a,b), gates.T)], axis=1),
              'detector': np.stack([expected(d, v, ix)
                                    for d, v, ix in zip(D, (a,b), rewards.T)], axis=1)}
    # Post-training control: change the circuit while holding all input rates fixed.
    replay = expected(13, b[:, 2:, ids], rewards[:, 0])
    observed = curves['detector'][:, :, 2:]
    replay_diff = np.abs(replay-observed[:, 1]).max()
    if not replay_diff <= 1e-14:
        raise ValueError('Same rates produced different matched reward probabilities')
    # At each checkpoint hold the surrounding inputs common, then switch only
    # the matched gates. Repeat with the other circuit's surrounding trajectory.
    projected = b[..., ids]
    for d, background, donor in ((13, a, projected), (15, projected, a)):
        mixed = background.copy()
        mixed[..., keep] = donor[..., keep]
        cross = expected(13, mixed, rewards[:, 0])
        own = curves['detector'][:, 0 if d == 13 else 1]
        order = (own, cross) if d == 13 else (cross, own)
        curves[f'detector_background{d}'] = np.stack(order, axis=1)
    start = np.array([[np.load(folder/'baseline.npy')[ix] for folder, ix in
                       zip((target(run, root), source(run)), rewards.T)] for run in RUNS])
    delta = np.abs(start[:, 0]-start[:, 1])
    stats = dict(mapped=len(ids), gates=len(gates), one_qubit=int((keep < 2*13**2-1).sum()),
                 controls=30*len(gates), rewards=len(rewards), input_gates=inputs,
                 at_least_depth=[int((depth >= i).sum()) for i in range(1, depth.max()+1)],
                 replay_pairs=replay.size, replay_max_abs_diff=float(replay_diff),
                 trained_mean_abs_diff=float(np.abs(observed[:, 0]-observed[:, 1]).mean()),
                 baseline_mean_abs_diff=float(delta.mean()), baseline_max_abs_diff=float(delta.max()))
    traces, rows = [], []
    for label, values in curves.items():
        diff = np.abs(values[:,0,:2]-values[:,1,:2]).max()
        if diff > 1e-14:
            raise ValueError(f'Inconsistent starting conditions: {label}')
        stats[label+'_max_abs_start_diff'] = float(diff)
        gap = (values[:,:,1:]-values[:,:,:1]).mean(-1)
        rows.extend(summaries(label, decay(gap[:,:,1:])))
        for i, run in enumerate(RUNS):
            for k, t in enumerate((0, *EXTENDED)):
                traces.append(dict(metric=label, run=run, epoch=t,
                                   d13=gap[i,0,k], d15=gap[i,1,k]))
    # Exploratory only. Each deeper set is nested inside the primary one.
    for level in range(2, depth.max()+1):
        values = curves['gate'][..., depth[keep] >= level]
        gap = (values[:, :, 2:]-values[:, :, :1]).mean(-1)
        rows.extend(summaries(f'gate_depth{level}', decay(gap)))
    write_csv(output/'local.csv', traces)
    return stats, rows


def logical(output, obs):
    paper, scatter = paper_data()
    q, ok, mask = aligned(obs, paper)
    if mask.sum() < 5:
        raise ValueError('Fewer than five common centres')
    write_csv(output/'centres.csv', list(centre_rows(q, ok, mask, scatter)))
    rows = []
    for method, label in METHODS.items():
        result = estimates(q, mask, method, scatter)
        ref = result['reference']
        rows.append(dict(metric=label, source='paper', d13=ref[0], d15=ref[1],
                         change_pct=change(ref)))
        rows.extend(summaries(label, np.array([result[run] for run in RUNS])))
    # As in the earlier endpoint study, check whether a single end drives the sign.
    for t in (220, 330):
        subset = mask & (TIMES != t)
        if subset.sum() == mask.sum() or subset.sum() < 5:
            continue
        result = estimates(q, subset, 'caption', scatter)
        for name, key in [('paper', 'reference'), ('all', 'all')]:
            v = result[key]
            rows.append(dict(metric=f'eq8_omit_{t}', source=name, d13=v[0], d15=v[1],
                             change_pct=change(v)))
    bands, draws = decoder_checks(obs, paper, scatter)
    write_csv(output/'measurement.csv', [r for r in bands if r['source'] == 'all'])
    return dict(centres=TIMES[mask.ravel()].tolist(), measurement=draws,
                d13_new_shots=int(obs[1][:,0].sum())), rows


def analyze(output, root=OUT):
    output.mkdir(exist_ok=True, parents=True)
    stats, rows = local(output, root)
    whole, fits = logical(output, load_counts(root))
    rows.extend(fits)
    write_csv(output/'speeds.csv', rows)
    data = dict(paper_reproduced=False, distances=D, reused_runs=len(RUNS), new_runs=len(RUNS),
                independent_training_keys=4, sensitivity_fields=2, cycles=CYCLES,
                new_training_shots=len(RUNS)*EPOCHS*BATCH*SHOTS,
                new_baseline_shots=len(RUNS)*BATCH*SHOTS, local=stats, logical=whole,
                speeds=[r for r in rows if r['source'] in ('paper','all')])
    (output/'metrics.json').write_text(json.dumps(data, indent=2, allow_nan=False)+'\n')
    from sivak_embedded_plot import plot
    plot(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUT)
    parser.add_argument('--input', type=Path, default=OUT, help='Projected d13 runs and blocks')
    args = parser.parse_args()
    path = args.output
    analyze(path.parent if path.name == 'metrics.json' else path, args.input)
