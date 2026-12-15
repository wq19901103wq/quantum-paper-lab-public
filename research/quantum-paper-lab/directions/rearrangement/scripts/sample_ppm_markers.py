"""Extend the previous fixed Li Fig. 5 simulation to all plotted target sizes."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
from pathlib import Path
import ppm_budget as budget

SIZES = (10, 14, 17, 20, 22, 25, 27, 28, 30)
FIELDS = ('dataset', 'L', 'trial', 'input_sha256', 'status', *budget.FIELDS)


def init():
    # Extend only the input-size guard of the previous simulator in each worker.
    budget.SIZES = SIZES


def sample(output, workers):
    tasks = [(d, L, t) for L in reversed(SIZES) for d in budget.DATASETS for t in range(1000)]
    with ProcessPoolExecutor(workers, initializer=init) as pool:
        rows = list(pool.map(budget.evaluate, tasks, chunksize=16))
    budget.validate(rows, sizes=SIZES)
    for row in rows:
        if row['status'] not in ('assembled','insufficient_atoms'):
            raise ValueError(row)
    with gzip.GzipFile(filename='', fileobj=output, mode='wb', mtime=0) as out:
        for r in sorted(rows, key=budget.key):
            out.write((budget.packed({k:r.get(k) for k in FIELDS})+'\n').encode())


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    with args.output.open('xb') as stream:
        sample(stream, args.workers)
