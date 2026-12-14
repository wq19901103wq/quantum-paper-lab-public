"""Extra, independent whole-memory decoding for the closest local structures in Fig. 5c."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import sha256

import numpy as np

from sivak_scaling import write_csv
from sivak_size import RESULT, SIZE
from sivak_speed import late_shots
from sivak_static import per_cycle
from sivak_threshold import sampler

OUTPUT = SIZE.parent/'rl-qec-precision-20261214'
BLOCKS = {11: 8, 13: 9, 15: 10}
EPOCHS = (210, 220, 330, 340, 230, 250, 270, 290, 310)


def plan():
    for d in reversed(BLOCKS):
        base = 400_000_000+100_000*d
        for j in range(BLOCKS[d]):
            yield d, 0, -1, base+j, late_shots(d, 340)
        for t in EPOCHS:
            for r in range(1, 5):
                yield d, r, t, base+10_000*r+t, late_shots(d, t)


def snapshot(d, r, t):
    src = RESULT if r <= 2 else SIZE
    rep = 1 if r == 0 else 1+(r-1)%2
    return src/f'r{rep}'/f'P30_d{d}'/f'rates_{t}.npy'


def cached(job, folder, source=None):
    d, r, t, seed, shots = job
    # A hex digest beginning with e.g. "6e931" can look like an overflowing float.
    row = np.genfromtxt(folder/f'{seed}.csv', delimiter=',', names=True, dtype=None,
                        converters={'digest': str}, encoding='utf-8').view(np.recarray)
    path = source or snapshot(d, r, t)
    if (row.shape or (row.d, row.P, row.run, row.epoch, row.seed, row.shots) !=
            (d, 30, r, t, seed, shots) or not 0 <= row.failures < shots/2
            or row.ler != per_cycle(row.failures/shots)
            or (path.exists() and row.digest != sha256(path.read_bytes()).hexdigest())):
        raise ValueError(f'Incompatible measurement for {job}')
    return row


def measure(job, folder, source=None):
    d, r, t, seed, shots = job
    path = folder/f'{seed}.csv'
    if path.exists():
        cached(job, folder, source)
        return
    source = source or snapshot(d, r, t)
    row = sampler(d).measure(np.load(source), t, seed, shots=shots)
    tmp = path.with_suffix('.tmp')
    write_csv(tmp, [dict(row, run=r, digest=sha256(source.read_bytes()).hexdigest())])
    tmp.replace(path)
    cached(job, folder, source)


def simulate(workers):
    from sivak_size_analysis import paired_observations, verify_rates
    paired_observations()
    verify_rates(RESULT, 100)
    verify_rates(SIZE, 200)
    jobs = list(plan())
    folder = OUTPUT/'blocks'
    folder.mkdir(exist_ok=True, parents=True)
    with ProcessPoolExecutor(workers) as pool:
        tasks = [pool.submit(measure, job, folder) for job in jobs]
        for i, task in enumerate(as_completed(tasks), 1):
            task.result()
            if i % 5 == 0:
                print(f'{i}/{len(tasks)} blocks ready', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=10)
    simulate(parser.parse_args().workers)
