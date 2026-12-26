"""Post hoc last-action intervention at two adjacent -0.33 replacement grid points."""
import argparse
import csv
import json
import random

import numpy as np

from pathlib import Path
from mot import MOT
from mot_limits import replay, write
from mot_slow import ROOT, OUT, folder

CENTERS = (87000, 88000)


def windows():
    return {e: c for c in CENTERS for e in range(c-16, c+16)}


def load_rows(directory):
    selected = windows()
    with (directory/'deployment.jsonl').open() as f:
        return {e: json.loads(line) for e, line in enumerate(f, 30001) if e in selected}


def extract(directory, out):
    """Advance the original random stream using the actions that actually loaded atoms."""
    import torch
    saved = torch.load(ROOT/'mot-fig5a-init-20261224/checkpoint.pt', map_location='cpu', weights_only=False)
    rng = random.Random()
    rng.setstate(saved['environment_rng'])
    actions = np.load(directory/'replay/actions.npy', mmap_mode='r')[:, :, 0]
    selected, samples = windows(), {}
    with (directory/'deployment.jsonl').open() as f:
        for e, line in enumerate(f, 30001):
            if e > max(selected):
                break
            row = json.loads(line)
            rng.random()
            rng.random()
            if row['episode'] != e or row['random_offset_MHz'] != rng.uniform(-5, 10):
                raise ValueError('Random stream mismatch')
            a = actions[e-1].astype(float)
            count = np.count_nonzero(row['total_offset_MHz']-50*a.clip(0, 1) < -2.5)
            noise = [rng.gauss(1, .2) for _ in range(count)]
            if e in selected:
                samples[str(e)] = [a.tolist(), noise]
    write(out/'cooling_inputs.json', samples)


def run(source, directory, inputs, out):
    """Reproduce three logged observables before changing only action 25."""
    env = MOT(source/'exp_MOT_dataset/FluoImgs7_results', None)
    env.observe = lambda: None
    rows = load_rows(directory)
    reference = load_rows(folder('replace', 0., '20261226'))
    stored = json.loads((inputs/'cooling_inputs.json').read_text())
    results = []
    for e, center in windows().items():
        row = rows[e]
        offset = row['total_offset_MHz']
        a, g = stored[str(e)]
        if offset >= -2.5 or len(a) != 25 or len(g) != 25 or row['episode'] != e or reference[e]['episode'] != e:
            raise ValueError('Invalid episode')
        original = replay(env, offset, a, g)
        error = float(np.max(abs(original-[row['N'], row['T'], row['reward']])))
        if not error <= 1e-9:
            raise ValueError('Original action replay mismatch')
        changed = replay(env, offset, a[:-1]+[1.], g)
        results.append([center, e, offset, -50*np.clip(a[-1], 0, 1), *original, *changed,
                        reference[e]['reward'], error])
    with (out/'cooling.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow('center episode offset_MHz last_MHz N T reward fixed_N fixed_T fixed_reward zero error'.split())
        w.writerows(results)
    for c in CENTERS:
        v = np.array([r for r in results if r[0] == c])
        print(c, 'last command range', v[:,3].min(), v[:,3].max(), 'means', v[:,4:].mean(0),
              'ratios', v[:,[6,9]].mean(0)/v[:,10].mean(), 'max error', v[:,-1].max())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--extract', action='store_true', help='requires trusted local training files')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    directory = folder('replace', -.33, '20261226')
    if args.extract:
        extract(directory, args.out)
    run(args.source, directory, args.out if args.extract else OUT, args.out)
