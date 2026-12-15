"""Replay fixed ED8a detector batches and decode each shot twice."""
import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import ed8a_rounds as base

OLD = base.QEC_DIR / 'results/ed8a-rounds-20261215/metrics.json'


def sample(old, cache=None):
    import numpy as np
    import pymatching
    import stim
    d, n = old['distance'], old['rounds']
    src = base.DEFAULT_RESULTS
    replay = 'sampling_summary' in old
    if replay:
        text = (src / 'circuits' / f'd{d}-r{n}.stim').read_text()
    else:
        from neutral_atom_rounds import memory_circuit
        text = str(memory_circuit(d, n))
    tracked = base.load_tracked_hashes(src / 'records.jsonl')
    if not base.circuit_sha256_text(text) == tracked[d, n] == old['circuit_sha256']:
        raise ValueError('circuit mismatch')
    if cache:
        path = cache / f'd{d}-n{n}.json'
        signature = dict(versions=base.versions(), circuit=tracked[d, n],
                         seed=base.seed_for(d, n), shots=base.SHOTS_PER_POINT,
                         batch=base.BATCH, replay=replay,
                         source=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
        if path.exists():
            saved = json.loads(path.read_text())
            if signature != saved['signature']:
                raise ValueError('cache from another configuration')
            return saved['point']
    circuit = stim.Circuit(text)
    if circuit.num_observables != 1:
        raise ValueError('expected one logical observable')
    dem = circuit.detector_error_model(decompose_errors=True)
    plain, corr = [pymatching.Matching.from_detector_error_model(
        dem, enable_correlations=flag) for flag in (False, True)]
    seed = base.seed_for(d, n)
    if not replay:
        raw = pymatching.Matching.from_detector_error_model(circuit.detector_error_model())
        raw_errors = 0
    sampler = circuit.compile_detector_sampler(seed=seed)
    dh, oh = hashlib.sha256(), hashlib.sha256()
    table = np.zeros(4, dtype=np.int64)
    for _ in range(0, base.SHOTS_PER_POINT, base.BATCH):
        dets, obs = sampler.sample(base.BATCH, separate_observables=True)
        dh.update(dets.tobytes())
        oh.update(obs.tobytes())
        a = plain.decode_batch(dets) != obs
        b = corr.decode_batch(dets, enable_correlations=True) != obs
        if not replay:
            raw_errors += int(np.count_nonzero(raw.decode_batch(dets) != obs))
        table += np.bincount((a + 2*b).ravel(), minlength=4)
    summary = dict(seed=seed, batch=base.BATCH, shots=base.SHOTS_PER_POINT,
                   detector_sha256=dh.hexdigest(), observable_sha256=oh.hexdigest())
    if replay and (summary != old['sampling_summary'] or table[1]+table[3] != old['standard']['errors']):
        raise ValueError(f'non-identical replay at d={d}, rounds={n}')
    print(d, n, table.tolist(), flush=True)
    row = dict(distance=d, rounds=n, circuit_sha256=tracked[d, n],
                sampling_summary=summary, cells=table.tolist())
    if not replay:
        row['undecomposed'] = raw_errors
    if cache:
        temp = path.with_suffix('.tmp')
        temp.write_text(json.dumps(dict(signature=signature, point=row)))
        temp.replace(path)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--extend', action='store_true', help='only sample missing rounds')
    parser.add_argument('--cache', type=Path, help='optional per-point recovery directory')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output already exists')
    if args.cache:
        args.cache.mkdir(parents=True, exist_ok=True)
    records = json.loads(OLD.read_text())['records']
    if args.extend:
        original = (base.DEFAULT_RESULTS / 'records.jsonl').read_text().splitlines()
        records = [r for r in map(json.loads, original) if r['rounds'] not in base.GRID_ROUNDS]
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        ordered = sorted(records, key=lambda r: -r['rounds']*r['distance']**2)
        rows = list(pool.map(sample, ordered, [args.cache]*len(ordered)))
    rows.sort(key=lambda r: (r['distance'], r['rounds']))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as stream:
        json.dump(dict(versions=base.versions(), records=rows), stream, indent=2)
        stream.write('\n')


if __name__ == '__main__':
    main()
