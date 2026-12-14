"""Post-hoc check of the starting regime without any policy updates."""
import argparse
from pathlib import Path
import numpy as np

from sivak_static import Memory
from sivak_scaling import DISTANCES, read, write_csv


def check_dem(env, initial, training):
    """Recompute only x, holding the noisy circuits and their controls fixed."""
    for row in training[training.epoch <= 0]:
        rates = env.model.get_error(0, initial) if row.epoch == 0 else env.model.irreducible_error
        c = env.noisy(rates)
        values = []
        for split in (False, True):
            dem = c.detector_error_model(decompose_errors=split).flattened()
            ps = [i.args_copy()[0] for i in dem if i.type == 'error']
            values.append((len(ps), np.mean(ps)))
        (n, x), (m, y) = values
        if x != row.physical:
            raise ValueError(f'Cannot reproduce DEM mean for d={env.d} epoch={row.epoch}')
        yield dict(d=env.d, epoch=row.epoch, mechanisms=n, x=x, decomposed_mechanisms=m,
                   decomposed_x=y, ratio=x/y)


def scan(folder, dem_output=None):
    rows = []
    for d in DISTANCES:
        env = Memory(d, 30)
        key = 1_000_000*d+30_000*30
        initial = np.random.default_rng(key).uniform(-2, 2, env.model.n_params)
        training = read(folder/f'P30_d{d}', 'evaluation')
        if dem_output:
            rows.extend(check_dem(env, initial, training))
            continue
        for pct in (130, 125, 120, 115, 110, 105, 100, 90, 80, 70, 60):
            if pct == 100:
                row = training[training.epoch == 0][0]
                sample = dict(zip(training.dtype.names, row))
            else:
                rates = env.model.get_error(0, (pct/100)*initial)
                sample = env.measure(rates, pct, key+28_000+pct)
            sample.pop('epoch')
            rows.append(dict(alpha=pct/100, reused_start=int(pct == 100), **sample))
        write_csv(folder/'scan.csv', rows)
        print('d', d, 'done', flush=True)
    if dem_output:
        write_csv(dem_output, rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--dem-only', type=Path, help='Write DEM comparisons only. No sampling.')
    args = parser.parse_args()
    scan(args.folder, args.dem_only)
