"""Reproduce the nominal-prior Union-Find row in Varma & Sundari, Table 1."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from ldpc import UnionFindDecoder

import cmda_drift as drift
import cmda_online as online

ARCHIVE = Path(__file__).resolve().parents[1]/'results/cmda-online-20261215/metrics.json'
# LER (percent per window), half-width (percentage points).
PAPER = dict(stationary=(1.40,.03), gradual_moderate=(1.57,.05), gradual_severe=(2.82,.08),
             sudden_moderate=(2.19,.11), sudden_severe=(4.22,.38), heterogeneous=(1.35,.08))
# Method, growth setting, add redundant boundary checks.
CASES = (("peeling", 0, True), ("peeling", 1, True),
         ("matrix", 0, False), ("matrix", 0, True))


def boundary_rows(h):
    """One redundant syndrome parity per connected component with open ends."""
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import connected_components

    n, labels = connected_components(csr_matrix(h @ h.T), directed=False)
    parities = (labels == np.arange(n)[:, None]).astype(np.uint8)
    return parities[np.any((parities @ h) % 2, axis=1)]


class Peeling:
    def __init__(self, graph):
        edges = graph.edges()
        self.h = np.zeros((graph.num_detectors, len(edges)), dtype=np.uint8)
        self.logical = np.zeros(len(edges), dtype=np.uint8)
        self.llr = np.empty(len(edges))
        for k, (i, j, edge) in enumerate(edges):
            self.h[i, k] = 1
            if j is not None:
                self.h[j, k] = 1
            if edge['fault_ids'] - {0}:
                raise ValueError('expected a single logical observable')
            self.logical[k] = 0 in edge['fault_ids']
            self.llr[k] = edge['weight']
        # 2.4.1 accepts only str, then casts to bool. Only the empty string selects peeling.
        self.boundary = boundary_rows(self.h)
        self.augmented = np.vstack([self.h, self.boundary @ self.h % 2])
        if not np.all(self.augmented.sum(axis=0) == 2):
            raise ValueError('expected graph edges')
        self.solvers = [UnionFindDecoder(self.augmented if padded else self.h,
                                         uf_method="" if method == "peeling" else "peeling")
                        for method, _, padded in CASES]
        self.cache = {}

    def predict(self, events):
        """One deterministic correction per distinct syndrome, repeated in sample order."""
        if events.shape[1] != self.h.shape[0]:
            raise ValueError('wrong number of detectors')
        predictions = np.empty((len(events), len(CASES)), dtype=np.uint8)
        for i, syndrome in enumerate(events.astype(np.uint8, copy=False)):
            key = syndrome.tobytes()
            if key not in self.cache:
                outputs = []
                padded = np.concatenate([syndrome, self.boundary @ syndrome % 2])
                for solver, (_, step, extend) in zip(self.solvers, CASES):
                    correction = solver.decode(padded if extend else syndrome, llrs=self.llr,
                                               bits_per_step=step)
                    if not np.array_equal((self.h @ correction) % 2, syndrome):
                        raise ArithmeticError('correction fails parity check')
                    outputs.append(int((self.logical @ correction) % 2))
                self.cache[key] = outputs
            predictions[i] = self.cache[key]
        return predictions


def stream(name, seed, matcher, peeling, circuit, previous):
    qubits = drift.physical_qubits(circuit)
    schedule = drift.build_sudden_schedule(seed, 320, qubits)
    mods = ([drift.nominal_modifier]*320 if name == 'stationary' else
            drift.build_block_scalers(name, seed, 20, 300, qubits, schedule))
    if previous['seed'] != seed or len(mods) != 320 or len(previous['block_errors']['fixed']) != 300:
        raise ValueError('stream mismatch')
    # Low bit is the fixed MWPM error. Subsequent bits follow CASES.
    weights = 2 << np.arange(len(CASES))
    histogram = np.zeros(2**(len(CASES)+1), dtype=np.int64)
    for b, mod in enumerate(mods):
        det, obs = drift._sample_block(drift.scale_circuit(circuit, mod), drift.block_seed(seed,b), 100)
        if b < 20:
            continue  # fixed priors have no warm-up state
        fixed = matcher.decode_batch(det)[:,0] != obs[:,0]
        if int(fixed.sum()) != previous['block_errors']['fixed'][b-20]:
            raise ValueError(f'MWPM block changed: {name}/{seed}/{b}')
        uf = peeling.predict(det) != obs
        histogram += np.bincount(fixed + uf @ weights, minlength=len(histogram))
    return histogram.tolist()


def summarize(name, samples):
    h = np.asarray(samples)
    if h.shape != (10, 2**(len(CASES)+1)) or not np.all(h.sum(axis=1) == 30000):
        raise ValueError('incomplete scoring windows')
    flags = np.arange(h.shape[1])
    fixed = flags & 1 != 0
    for i, (method, step, extended) in enumerate(CASES):
        failed = flags & (2 << i) != 0
        errors = h[:,failed].sum(axis=1)
        mean, half = PAPER[name]
        yield dict(condition=name, method=method, redundant_checks=extended,
                   bits_per_step=step, paper=mean, paper_half=half,
                   **drift.summarize_rates((errors/300).tolist(),mean,half,errors_per_seed=errors),
                   fixed_errors=int(h[:,fixed].sum()), uf_only=int(h[:,failed & ~fixed].sum()),
                   fixed_only=int(h[:,~failed & fixed].sum()),
                   delta_vs_fixed_pp=int(errors.sum()-h[:,fixed].sum())/3000)


def local_rates(values, geometric):
    arithmetic = drift.per_qubit_modifier(values)

    def rates(gate, targets, after_h):
        if gate != 'DEPOLARIZE2' or not geometric:
            return arithmetic(gate, targets, after_h)
        return [math.sqrt(values[a]*values[b]) for a,b in zip(targets[::2], targets[1::2])]
    return rates


def inputs(name, seed, qubits, geometric, centered):
    if name == 'heterogeneous':
        sigma = drift.PAPER[name]['sigma']
        scale = math.exp(-sigma**2/2) if centered else 1.
        for block in drift.build_hetero_schedule(seed, 320, qubits):
            yield local_rates({q:scale*x for q,x in block}, geometric)
    else:
        sched = drift.build_sudden_schedule(seed, 320, qubits)
        mods = drift.build_block_scalers(name, seed, 20, 300, qubits, sched)
        for mod, (mode, hot) in zip(mods, sched):
            if mode == 3:
                scale = drift.PAPER[name]['hot_mult']
                mod = local_rates({q:scale if q in hot else 1. for q in qubits}, geometric)
            yield mod


def noise_comparison(nominal, peeling, circuit):
    qubits = drift.physical_qubits(circuit)
    settings = [(name, True, False) for name in (*drift.SUDDEN_CONDITIONS, 'heterogeneous')]
    settings += [('heterogeneous', geometric, True) for geometric in (False, True)]
    rows = []
    for name, geometric, centered in sorted(settings):
        counts = np.zeros((10,4), dtype=int)
        for seed in range(10):
            tracker = online.Tracker(nominal)
            for b, mod in enumerate(inputs(name, seed, qubits, geometric, centered)):
                det, obs = drift._sample_block(drift.scale_circuit(circuit,mod), drift.block_seed(seed,b), 100)
                if b >= 20:
                    matching, _ = tracker.matcher()
                    counts[seed,0] += drift._decode_block(nominal,det,obs)
                    counts[seed,1] += drift._decode_block(matching,det,obs)
                    counts[seed,2:] += (peeling.predict(det)[:,[0,2]] != obs).sum(axis=0)
                tracker.observe(det)
        targets = (*online.PAPER[name], PAPER[name], PAPER[name])
        for i, label in enumerate(('fixed','online','peeling','matrix')):
            errs = counts[:,i].tolist()
            rows.append(dict(condition=name, geometric=geometric, centered=centered, method=label,
                             paper=targets[i][0], paper_half=targets[i][1], errors_by_seed=errs,
                             **drift.summarize_rates([e/300 for e in errs],*targets[i],errors_per_seed=errs)))
        print(name, geometric, centered, counts.sum(axis=0).tolist(), flush=True)
    return rows


def main(output):
    circuit = drift.DEFAULT_CIRCUIT.read_text()
    matcher, _ = drift._build_matcher(circuit)
    peeling = Peeling(matcher)
    reference = json.loads(ARCHIVE.read_text())['streams']
    single = Peeling(matcher)
    single_errors = (single.predict(single.h.T) != single.logical[:,None]).sum(axis=0)
    histograms, rows = {}, []
    for name in PAPER:
        samples = [stream(name, seed, matcher, peeling, circuit, reference[name][seed])
                   for seed in range(10)]
        histograms[name] = samples
        rows.extend(summarize(name, samples))
        print(name, [r['total_errors'] for r in rows[-len(CASES):]], flush=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    result = dict(paper_reproduced=False, method='Union-Find peeling', primary_bits_per_step=0,
                  detectors=matcher.num_detectors, edges=matcher.num_edges, seeds=list(range(10)),
                  scored=1800000, warmup=120000, fixed_blocks_verified=18000,
                  boundary_rows=len(peeling.boundary), distinct_syndromes=len(peeling.cache), rates=rows, histograms=histograms,
                  cases=CASES, single_edge_errors=single_errors.tolist(),
                  histogram_index='low bit MWPM error, bits 1 to 4 follow cases')
    result['additional_noise_windows'] = 1500000
    result['noise_comparison'] = noise_comparison(matcher, peeling, circuit)
    with output.with_name('noise.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(result['noise_comparison'][0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['noise_comparison'])
    output.write_text(json.dumps(result, allow_nan=False, indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    main(parser.parse_args().output)
