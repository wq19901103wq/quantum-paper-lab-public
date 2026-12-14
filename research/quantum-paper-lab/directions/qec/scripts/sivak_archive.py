"""Recompute the bundled S8 trajectory and check the pinned user's project, read-only."""
import argparse
import csv
import json
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from paper_aligned import frequency as freq
from paper_aligned.cumulative import expected_edr, summarize_run
from paper_aligned.run import Policy, run_one
from paper_benchmark.model import fault_table

RESULTS = Path(__file__).resolve().parents[1]/'results'
SOURCE = RESULTS/'rl-qec-stim-20261213'
LEGACY = RESULTS/'qec-rl-steering-20261028'


def load(path):
    return json.loads(path.read_text())


def replay(tmp, directory):
    archived = load(directory/'epoch-0000.json')
    trial = {}
    for learner in (freq.FrequencyPolicy, Policy):
        path = tmp/learner.__name__
        run_one(path, 17, .01, components=freq._COMPONENTS, stop_after=1, policy_class=learner)
        first = load(path/'epoch-0000.json')
        for name in ('actions', 'candidate_edr', 'event_counts', 'reward'):
            np.testing.assert_array_equal(first[name], archived[name])
        trial[learner.__name__] = {name: float(np.max(np.abs(
            np.asarray(first['after'][name])-value))) for name, value in archived['after'].items()}
    return trial


def check_grid(tmp):
    outcomes = {}
    for entropy in freq.ENTROPIES:
        for seed in freq.SEEDS:
            # Only the reuse branch. Avoid starting any evaluation on a full private install.
            if (freq.ROOT/'reports/paper-cumulative-20261022/summary.json').exists():
                raise ValueError('Expect the public distribution without private reports')
            try:
                freq.execute_cell(tmp, 1000, entropy, seed)
            except (ValueError, FileNotFoundError) as exc:
                outcomes[f'{entropy:g}-{seed}'] = str(exc).replace(str(freq.ROOT)+'/', '')
    return outcomes


def memory_checks():
    model, sampler, decoder = freq._COMPONENTS
    draw = sampler.sample(model.base, 65536, 20261213, decode=decoder)
    failures = {}
    for basis in ('X', 'Z'):
        signatures = [sigs[basis] for _, _, _, sigs in fault_table()]
        det = np.zeros((len(signatures), 16), dtype=np.uint8)
        for j, (nodes, _) in enumerate(signatures):
            det[j, list(nodes)] = 1
        raw = [bit for _, bit in signatures]
        failures[basis] = int(np.count_nonzero(decoder.decode(det, basis) != raw))
    return dict(single_faults_per_basis=len(fault_table()), failures=failures,
                seed=20261213, packed_edr=draw['edr'], by_label=draw['by_label'],
                exact_edr=float(expected_edr(model.base, freq._FAST)), base=model.base[[0,17]].tolist())


def rescale(directory, run, metrics, paper_blocks):
    """Change only the realized deviations, retaining all pre-update means."""
    records = [load(p) for p in sorted(directory.glob('epoch-*.json'))]
    mu = np.array([r['before']['mu'] for r in records])[:, None, :]
    delta = np.array([r['actions'] for r in records]) - mu
    optimum = np.array([r['optimum'] for r in records])[:, None, None]
    model = freq._COMPONENTS[0]
    fixed, ideal = (run['edr'][m+'_expected'] for m in ('fixed', 'oracle'))
    k = metrics['paper']['sigma_geomean'] / metrics['github']['sigma_geomean']
    results = {}
    for name, factor in [('mean', 0.), ('original', 1.), ('entropy_ratio', k)]:
        p, capped = model.probabilities(mu + factor*delta, optimum)
        blocks = np.array([expected_edr(batch, freq._FAST).mean() for batch in np.split(p, 20)])
        events = blocks * run['detector_opportunities'] / len(records) / 1e6
        r = (fixed - blocks.mean()) / (fixed - ideal)
        if factor in (0., 1.):
            expected = run['normalized_improvement']['mean_expected' if not factor else 'sampled_expected']
            np.testing.assert_allclose(r, expected, rtol=0, atol=1e-12)
        results[name] = dict(scale=factor, r=r, million_events_per_epoch=events.mean(),
                             mae_to_stochastic_million=abs(events-paper_blocks).mean(), capped=capped)
    return results


def compare(directory, output):
    run, epochs, _ = summarize_run(directory, freq._FAST)
    old = load(LEGACY/'metrics.json')['cells']['period1000-seed17']
    np.testing.assert_allclose(run['normalized_improvement']['sampled_observed'],
                               old['normalized_improvement']['sampled_observed'], atol=1e-12, rtol=0)
    ref = np.genfromtxt(SOURCE/'s8_reference.csv', names=True, dtype=None, encoding='utf8',
                        delimiter=',').view(np.recarray)
    ref = ref[ref.er == .01]
    rows, values = [], {}
    for method, column in [('optimal','oracle_expected'), ('fixed','fixed_expected'),
                           ('mean','mean_expected'), ('stochastic','sampled_observed')]:
        blocks = ref[ref.policy == method]
        np.testing.assert_array_equal(blocks.start_epoch, np.arange(0, 1000, 50))
        actual = np.array([r[column+'_events'] for r in epochs]).reshape(20, 50).mean(1)/1e6
        for t, paper, local in zip(blocks.start_epoch, blocks.million, actual):
            rows.append(dict(policy=method, start_epoch=t, paper_million=paper,
                             github_million=local, delta_million=local-paper))
        values[method] = dict(paper=blocks.million.mean(), github=actual.mean(),
                              delta=(actual-blocks.million).mean(), mae=abs(actual-blocks.million).mean())
    with (output/'s8.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    entropy = np.genfromtxt(SOURCE/'s8b_entropy.csv', names=True, delimiter=',')
    sigma = np.array([load(directory/f'epoch-{e:04d}.json')['before']['sigma']
                      for e in range(900, 1000)])
    metrics = {}
    for k, h in [('paper', entropy['mean_entropy'][entropy['er'] == .01].item()),
                 ('github', np.log(sigma).mean()+.5*np.log(2*np.pi*np.e))]:
        fixed, optimal, mean, stochastic = (row[k] for row in
            (values['fixed'], values['optimal'], values['mean'], values['stochastic']))
        metrics[k] = dict(r=(fixed-stochastic)/(fixed-optimal), mean_r=(fixed-mean)/(fixed-optimal),
                          cost=(stochastic-mean)/(fixed-optimal), entropy_last100=h,
                          sigma_geomean=np.exp(h-.5*np.log(2*np.pi*np.e)))
    replayed = rescale(directory, run, metrics, ref[ref.policy == 'stochastic'].million)
    return dict(cycles=run['train_qec_cycles'], million_events_per_epoch=values, metrics=metrics,
                frozen_trajectory=replayed,
                r_expected_given_actions=run['normalized_improvement']['sampled_expected'])


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output', type=Path)
    args = ap.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    freq.initialize_worker()
    with TemporaryDirectory() as sandbox:
        tmp = Path(sandbox)
        directory = freq.run_directory(tmp, 1000, .01, 17)
        report = compare(directory, args.output)
        report['frequency_reuse_errors'] = check_grid(tmp)
        report['first_update_max_abs_diff'] = replay(tmp, directory)
        report['memory'] = memory_checks()
        report['versions'] = {p: version(p) for p in ('numpy','torch','qiskit','qiskit-aer','pymatching')}
        report['policy_sha256'] = {p.parent.name: load(p)['source']['src/qec_rl/policy.py']
                                  for p in [directory/'metadata.json',
                                            *sorted(LEGACY.glob('runs/*/metadata.json'))]}
        (args.output/'archive.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
