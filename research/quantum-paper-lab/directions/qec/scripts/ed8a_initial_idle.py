"""Separate timing diagnostic for the first ancilla reset in ED8a."""
import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import ed8a_rounds as base


def add_initial_idle(circuit, distance):
    import stim
    data = [q for q, xy in circuit.get_final_qubit_coordinates().items()
            if all(int(t) % 2 for t in xy[:2])]
    out = stim.Circuit()
    inserted = False
    for op in circuit:
        out.append(op)
        if not inserted and op.name == 'DEPOLARIZE1':
            if (len(data) != distance**2 or op.gate_args_copy() != [.006] or
                    not set(data) <= {t.value for t in op.targets_copy()}):
                raise ValueError('initialization noise changed')
            out.append('DEPOLARIZE1', data, .006)
            inserted = True
    if not inserted:
        raise ValueError('no reset channel')
    return out


def sample(key):
    from neutral_atom_rounds import memory_circuit
    import numpy as np
    import pymatching
    d, n = key
    c = memory_circuit(d, n)
    old = base.load_tracked_hashes(base.DEFAULT_RESULTS/'records.jsonl')
    if base.circuit_sha256_text(str(c)) != old[key]:
        raise ValueError('unrecognized circuit')
    changed = add_initial_idle(c, d)
    seed = 2026121600+100*d+n+10000
    sampler = changed.compile_detector_sampler(seed=seed)
    plain = pymatching.Matching.from_detector_error_model(
        changed.detector_error_model(decompose_errors=True))
    shots = 1_000_000 if n == 1 else base.SHOTS_PER_POINT
    counts = 0
    digest = hashlib.sha256()
    for _ in range(0, shots, base.BATCH):
        det, obs = sampler.sample(base.BATCH, separate_observables=True)
        digest.update(det.tobytes())
        digest.update(obs.tobytes())
        counts += int(np.count_nonzero(plain.decode_batch(det) != obs))
    print(d, n, counts, flush=True)
    return dict(distance=d, rounds=n, seed=seed, shots=shots, errors=counts,
                circuit_sha256=base.circuit_sha256_text(str(changed)), sample_sha256=digest.hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output already exists')
    grid = [(d, n) for n in (20, 4, 1) for d in reversed(base.GRID_DISTANCES)]
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        rows = list(pool.map(sample, grid))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as out:
        json.dump(dict(records=rows, versions=base.versions()), out, indent=2)
        out.write('\n')
