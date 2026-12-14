"""Fig. 5c with shared ideal and frozen-policy endpoint remeasurements."""
import argparse
from pathlib import Path
import sys

import numpy as np

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'.deps/sivak-match'))

from sivak_endpoints import OUTPUT, plan
from sivak_matched_analysis import D, EXTENDED, RUNS, analyze_panels, count_rows, matched_panels
from sivak_precision import cached
from sivak_scaling import write_csv
from sivak_size_analysis import fit
from sivak_static import per_cycle
from sivak_windows import windows


def endpoint_panels(original, jobs, folder):
    """Count each shared ideal block once, each policy block in its own cell."""
    jobs = list(jobs)
    if len({job[3] for job, _ in jobs}) != len(jobs) or set(jobs) != set(plan()):
        raise ValueError('Missing, repeated or unexpected measurement')
    k, n, floor, total = original
    hits, trials = np.zeros_like(k), np.zeros_like(k)
    ideal, shots = np.zeros_like(floor), np.zeros_like(total)
    for job, path in jobs:
        if not path.is_file():
            raise FileNotFoundError(path)
        d, run, t, _, size = job
        row = cached(job, folder, path)
        j = D.index(d)
        if run == 0:
            ideal[j] += row.failures
            shots[j] += size
        else:
            cell = run-1, j, EXTENDED.index(t)
            hits[cell] += row.failures
            trials[cell] += size
    if not np.all(trials == trials[0]):
        raise ValueError('Unequal budgets across policies')
    policy = k+hits, n+trials[0]
    reference = floor+ideal, total+shots
    return dict(original=original, ideal_only=(k, n, *reference),
                policy_only=(*policy, floor, total), pooled=(*policy, *reference))


def leverage(original):
    """Delta method for the original 12-centre fit, conditional on the ideal."""
    k, n, floor, total = original
    ref = per_cycle(floor/total)[None, :, None]
    power = 2/(np.asarray(D)[:, None]+1)

    def slopes(counts):
        q = (ref/per_cycle(counts/n))**power
        return fit(q, np.ones(len(EXTENDED)-2, bool), 'caption')[..., :-1]

    # Each fitted slope uses only its own trajectory. Perturb all runs in parallel.
    variance = np.empty_like(n, dtype=float)
    for i in range(len(EXTENDED)):
        step = np.zeros_like(k, dtype=float)
        step[..., i] = .05
        derivative = (slopes(k+step)-slopes(k-step))/.1
        count = k[..., i]
        variance[:, i] = (count*(1-count/n[:, i])*derivative**2).sum(0)/len(RUNS)**2
    share = variance/variance.sum(1, keepdims=True)
    return [dict(d=d, epoch=t, variance=variance[j, i], share=share[j, i])
            for j, d in enumerate(D) for i, t in enumerate(EXTENDED)]


def analyze(folder, blocks=OUTPUT/'blocks'):
    original = matched_panels()['pooled']
    data = endpoint_panels(original, plan(), blocks)
    pooled = data['pooled']
    costs = dict(training=0, ideal=int((pooled[3]-original[3]).sum()),
                 policy=len(RUNS)*int((pooled[1]-original[1]).sum()))
    analyze_panels(folder, data, 0, costs, count_rows({'pooled': pooled}))
    write_csv(folder/'leverage.csv', leverage(original))
    write_csv(folder/'windows.csv', windows(folder/'counts.csv'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    parser.add_argument('--blocks', type=Path, default=OUTPUT/'blocks',
                        help='Directory of 96 measurement CSVs, defaults to the archived blocks')
    args = parser.parse_args()
    output = args.output
    analyze(output.parent if output.name == 'metrics.json' else output, args.blocks)
