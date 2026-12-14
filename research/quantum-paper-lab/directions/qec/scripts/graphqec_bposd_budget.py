"""Re-evaluate archived BB72 BP+OSD points using their published shot counts and rank seeds."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
import time

import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--upstream', type=Path, required=True)
    parser.add_argument('--author-csv', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--rates', type=float, nargs='+', required=True)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--seed', type=int, help='Override the initial rank seed for sensitivity analysis')
    args = parser.parse_args()
    sys.path.insert(0, str(args.upstream.resolve()))
    from graphqec.qecc import get_code
    from graphqec.decoder.bposd import BPOSD
    from graphqec.benchmark.utils import get_lfr
    import ldpc
    import stim

    config_path = args.upstream / 'configs/benchmark/bposd_acc/BB72.json'
    config = json.loads(config_path.read_text())
    with args.author_csv.open() as stream:
        published = {float(row['p']): row for row in csv.DictReader(stream)
                     if row['profile'] == '[[72,12,6]]' and row['decoder'] == 'BPOSD' and int(row['rmax']) == 5}
    code = get_code(config['code']['code_type'], profile_name=config['code']['profile_name'], check_basis=config['code']['check_basis'])
    if args.seed is not None:
        config['dataset']['seed'] = args.seed
    base_seed = config['dataset']['seed']
    ranks = config['distributed']['ntasks_per_node']
    cycles = config['dataset']['rmax_range']
    chunk = config['metrics']['chunk_size']
    args.output.mkdir(parents=True, exist_ok=True)
    def save(name, obj):
        (args.output/name).write_text(json.dumps(obj, indent=2, allow_nan=False)+'\n')
    run = dict(command=sys.argv, status='running', paper_reproduced=False,
               commit=subprocess.check_output(['git','-C',str(args.upstream),'rev-parse','HEAD'],text=True).strip(),
               config=config, source_csv_sha256=hashlib.sha256(args.author_csv.read_bytes()).hexdigest(),
               python=platform.python_version(), stim=stim.__version__, ldpc=ldpc.__version__, numpy=np.__version__,
               scope='Published fixed shot counts, sequential rank chunks using rank seeds, no distributed timing or neural training.')
    save('run.json', run)
    records = []
    for p in args.rates:
        ref = published[p]
        budget = int(ref['sampled shots'])
        if budget != ranks*chunk:
            raise ValueError('Only published one-chunk-per-rank points have a known rank allocation')
        dem = code.get_dem(cycles, physical_error_rate=p)
        per_rank = []
        for rank in range(ranks):
            sampler = dem.compile_sampler(seed=base_seed+rank)
            syndrome, obs, _ = sampler.sample(chunk)
            decoder = BPOSD(dem, max_iter=config['decoder']['max_iter'], osd_order=config['decoder']['osd_order'],
                            n_process=args.workers)
            start = time.perf_counter()
            try:
                prediction = decoder.decode(syndrome, batch_size=config['metrics']['batch_size'])
            finally:
                if decoder._pool is not None:
                    decoder._pool.close()
                    decoder._pool.join()
            assert prediction.shape == obs.shape == (chunk, 12)
            hist = np.bincount(np.sum(prediction != obs, axis=1), minlength=13)
            per_rank.append(dict(seed=base_seed+rank, wrong_bits_histogram=hist.tolist(),
                                 decode_wall_seconds=time.perf_counter()-start))
            print(f'p={p} rank={rank} shots={chunk} block failures={chunk-hist[0]}', flush=True)
        hist = np.sum([x['wrong_bits_histogram'] for x in per_rank], axis=0)
        failed_bits = int(hist @ np.arange(13))
        failed_blocks = int(budget-hist[0])
        assert failed_blocks >= config['metrics']['num_fails_required']
        measured = float(get_lfr(failed_bits/(12*budget),cycles))
        ref_rate = float(ref['Logical Failure Rate'])
        records.append(dict(p=p, shots=budget, author_shots=budget, ranks=per_rank, failed_qubits=failed_bits,
                            author_failed_qubits=int(ref['failed qubits']), failed_shots=failed_blocks,
                            author_failed_shots=int(ref['failed shots']), per_round=measured,
                            author_per_round=ref_rate, difference=measured-ref_rate))
        save('metrics.json', dict(records=records))
    run['status']='passed'
    save('run.json',run)


if __name__ == '__main__':
    main()
