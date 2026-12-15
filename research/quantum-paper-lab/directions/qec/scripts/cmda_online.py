"""Causal sliding-window reweighting for Varma & Sundari, Tables 1 and 2."""
import argparse
from collections import deque
import csv
import json
import math
from pathlib import Path

import numpy as np
import pymatching

import cmda_drift as drift

ARCHIVE = Path(__file__).resolve().parents[1]/'results/cmda-drift-20261215/metrics.json'
# Published LER and 95% half widths, percentage points.
PAPER = {
    'stationary': ((1.14,.03), (1.14,.03)),
    'gradual_moderate': ((1.31,.03), (1.30,.04)),
    'gradual_severe': ((2.37,.05), (2.39,.05)),
    'sudden_moderate': ((1.83,.09), (1.81,.08)),
    'sudden_severe': ((3.44,.29), (3.27,.28)),
    'heterogeneous': ((1.13,.09), (1.12,.09)),
}
AGENTS = ('fixed', 'online')


def estimates(correlations, i, j, boundary):
    """Unshrunk probabilities from empirical E[det_i det_j]; diagonal gives marginals."""
    rates = correlations.diagonal()
    pair = correlations[i,j]
    denominator = 1 - 2*(rates[i]+rates[j]) + 4*pair
    if np.any(denominator <= 0):
        raise ArithmeticError('invalid pair parity')
    inside = .5 - np.sqrt(np.maximum(0, .25 - (pair-rates[i]*rates[j])/denominator))
    product = np.ones(len(rates))
    for ends in (i,j):
        np.multiply.at(product, ends, 1-2*np.clip(inside,0,.5))
    if np.any(product[boundary] <= 0):
        raise ArithmeticError('invalid boundary product')
    outside = .5+(rates[boundary]-.5)/product[boundary]
    return inside, outside


class Tracker:
    def __init__(self, nominal):
        self.edges = nominal.edges()
        self.internal = np.array([b is not None for a,b,d in self.edges])
        self.i, self.j = np.array([(a,b) for a,b,d in self.edges if b is not None]).T
        self.boundary = np.array([a for a,b,d in self.edges if b is None], dtype=int)
        self.prior = np.array([d['error_probability'] for a,b,d in self.edges])
        if not np.all((self.prior > 0) & (self.prior < .5)):
            raise ValueError('invalid prior')
        self.window = deque()
        self.counts = np.zeros((nominal.num_detectors,)*2, dtype=np.int64)

    def observe(self, events):
        if events.shape != (100, len(self.counts)):
            raise ValueError('expected one complete detector block')
        x = events.astype(np.int64)
        if len(self.window) == 20:
            self.counts -= self.window.popleft()
        self.window.append(x.T @ x)
        self.counts += self.window[-1]

    def probabilities(self):
        if len(self.window) != 20:
            raise ValueError('incomplete history')
        inside, outside = estimates(self.counts/2000, self.i, self.j, self.boundary)
        raw = np.empty_like(self.prior)
        raw[self.internal], raw[~self.internal] = inside, outside
        posterior = (2*np.clip(raw,0,.5)+self.prior)/3
        return posterior, int(np.count_nonzero((raw<0)|(raw>.5)))

    def matcher(self):
        probabilities, clips = self.probabilities()
        graph = pymatching.Matching()
        for (i,j,data), p in zip(self.edges, probabilities):
            args = dict(fault_ids=data['fault_ids'], weight=math.log((1-p)/p), error_probability=p)
            if j is None:
                graph.add_boundary_edge(i, **args)
            else:
                graph.add_edge(i, j, **args)
        return graph, clips


def shifts(schedule, errors):
    """Treat a transition at the start of the scored stream as left-censored."""
    starts = [j for j in range(1,len(schedule)) if schedule[j] != schedule[j-1]]
    values = []
    for lo, hi in zip(starts, starts[1:]+[len(schedule)]):
        if hi-lo > 12:
            values.append(sum(errors[lo:lo+12])-12*sum(errors[lo+12:hi])/(hi-lo-12))
    return values


def stream(name, seed, nominal, circuit, reference):
    qubits = drift.physical_qubits(circuit)
    schedule = drift.build_sudden_schedule(seed, 320, qubits)
    mods = ([drift.nominal_modifier]*320 if name == 'stationary' else
            drift.build_block_scalers(name, seed, 20, 300, qubits, schedule))
    tracker = Tracker(nominal)
    counts = {k: [] for k in AGENTS}
    clipped = 0
    for b, mod in enumerate(mods):
        if b >= 20:
            matcher, count = tracker.matcher()
            clipped += count
        det, obs = drift._sample_block(drift.scale_circuit(circuit, mod), drift.block_seed(seed,b), 100)
        if b >= 20:
            counts['fixed'].append(drift._decode_block(nominal, det, obs))
            counts['online'].append(drift._decode_block(matcher, det, obs))
        tracker.observe(det)
    if name != 'stationary':
        old = reference[name]['records'][seed]
        if old['seed'] != seed or counts['fixed'] != old['block_errors']:
            raise ValueError(f'input stream changed: {name} / {seed}')
    result = dict(seed=seed, block_errors=counts, clips=clipped)
    if name == 'sudden_severe':
        result['excess'] = {k: shifts(schedule[20:], counts[k]) for k in AGENTS}
    return result


def simulate():
    reference = json.loads(ARCHIVE.read_text())['conditions']
    circuit = drift.DEFAULT_CIRCUIT.read_text()
    nominal, _ = drift._build_matcher(circuit)
    data = {}
    for name in PAPER:
        data[name] = [stream(name, seed, nominal, circuit, reference) for seed in range(10)]
        print(name, flush=True)
    return data


def summarize(data):
    rows, extra = [], {}
    for k, agent in enumerate(AGENTS):
        rates = []
        for name, values in PAPER.items():
            errs = [sum(r['block_errors'][agent]) for r in data[name]]
            scores = [e/300 for e in errs]
            if name != 'stationary':
                rates.append(scores)
            rows.append(dict(table=1, agent=agent, condition=name, paper=values[k][0],
                             paper_half=values[k][1], **drift.summarize_rates(scores,*values[k],errors_per_seed=errs)))
        paper = [(2.02,.05), (1.98,.06)][k]
        rows.append(dict(table=2, agent=agent, condition='nonstationary', paper=paper[0],
                         paper_half=paper[1], **drift.summarize_rates(np.mean(rates,axis=0).tolist(),
                         *paper, scored_windows_per_seed=150000)))
        x = np.array([v for r in data['sudden_severe'] for v in r['excess'][agent]])
        boot = np.random.default_rng(34218).choice(x, (10000,len(x))).mean(1)
        extra[agent] = dict(shifts=len(x), paper_shifts=90, paper_mean=[0.,1.8][k],
                            paper_ci=[[-1.2,1.3],[.6,3.1]][k], mean=float(x.mean()),
                            bootstrap_ci=np.quantile(boot,[.025,.975]).tolist(),
                            delta=float(x.mean())-[0.,1.8][k])
    return rows, extra


def main(output):
    data = simulate()
    rows, extra = summarize(data)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.with_name('comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    result = dict(paper_reproduced=False, method='causal reweighted MWPM', scored=1800000,
                  warmup=120000, fixed_blocks_verified=15000, rates=rows, excess=extra, streams=data)
    output.write_text(json.dumps(result, allow_nan=False, separators=(',',':'))+'\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    main(ap.parse_args().output)
