"""Additional d=3 check for the same five fits. Sum all detector and observable patterns."""

import argparse
import json
from pathlib import Path
import numpy as np
from repetition_neural import MAIN, fit_model, matcher, memory, metrics, predict, sample, split


def distribution(p):
    c = memory(3, p)
    n = c.num_detectors
    index = np.arange(2 ** (n + 1))
    mass = np.zeros(len(index))
    mass[0] = 1.0
    for term in c.detector_error_model(flatten_loops=True, decompose_errors=False):
        if term.type != 'error':
            continue
        mask = 0
        for target in term.targets_copy():
            if target.is_relative_detector_id():
                mask ^= 1 << target.val
            else:
                assert target.is_logical_observable_id() and target.val == 0
                mask ^= 1 << n
        (q,) = term.args_copy()
        mass = (1 - q) * mass + q * mass[index ^ mask]
    joint = mass.reshape(2, -1)
    assert abs(joint.sum() - 1) < 1e-12
    # Last data qubit participates in one two-qubit gate per round.
    assert abs(joint[1].sum() - (1 - (1 - 16 * p / 15) ** 5) / 2) < 1e-12
    x = ((index[: 2**n, None] >> np.arange(n)) & 1).astype(bool)
    return x, joint


def check(records):
    all_x, joint = distribution(0.05)

    def error(pred):
        return float(100 * joint[1 - np.asarray(pred, dtype=int), np.arange(len(all_x))].sum())

    mw = matcher(3, 0.05).decode_batch(all_x)[:, 0]
    rows = []
    for row in records:
        if row['family'] != 'distance' or row['d'] != 3:
            continue
        x, y = sample(3, 0.05, 5000, row['stim_seed'])
        fit, val, test = split(y, row['split_seed'])
        rates = {}
        for name in MAIN:
            net, info = fit_model(name, 3, x, y, fit, val, row['fit'][name]['init'])
            assert info == row['fit'][name], 'Training trajectory differs from reference'
            probs = predict(net, x[test])
            scored = metrics(y[test], probs > info['threshold'], probs)
            assert all(v == row['scores'][name][k] for k, v in scored.items())
            rates[name] = error(predict(net, all_x) > info['threshold'])
        rows.append(dict(seed=row['seed'], ler_percent=rates))
    assert sorted(r['seed'] for r in rows) == list(range(5))
    return dict(
        detector_patterns=len(all_x),
        joint_mass=float(joint.sum()),
        majority_percent=100 * float(joint[1].sum()),
        bayes_percent=100 * float(joint.min(axis=0).sum()),
        mwpm_percent=error(mw),
        fits=rows,
    )


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    res = check(json.loads(args.archive.read_text())['runs'])
    args.output.write_text(json.dumps(res, indent=2) + '\n')
