"""Schuld 等表 II 的配对干涉仿真与随机划分下的误判下界。"""
import argparse
import csv
import hashlib
import json
from math import comb, log10
from pathlib import Path

import numpy as np

ARCHIVE = Path(__file__).resolve().parents[1]/'results/schuld-iris-20261223'
IRIS_SHA = '3636c70f5c04c5c60d467d8a1436b364c93f751830d8092a15c5f721fdc19ad9'
SEED, REPEATS = 20261223, 1000
MODES = ('linear', 'map_first', 'copy_state')
PAPER = {'linear': (.07, .003, .50), 'quadratic': (0., 0., .50)}
TOLERANCE = (.005, .0005, .005)


def iris():
    """读 UCI 原始第 51 至 150 行，前后两组分别为 versicolor 与 virginica。"""
    path = ARCHIVE/'iris23.csv'
    if hashlib.sha256(path.read_bytes()).hexdigest() != IRIS_SHA:
        raise ValueError('unexpected Iris data or ordering')
    return np.loadtxt(path, delimiter=',', skiprows=1, usecols=(1, 2, 3, 4))


def tensor(x):
    """保留全部有序交叉项，第二个寄存器的索引变化最快。"""
    return (x[:, :, None]*x[:, None, :]).reshape(len(x), -1)


def encode(x, fit, mode):
    """只在指定样本上拟合逐列标准化参数，再将每个输入归一化。"""
    raw = tensor(x) if mode == 'map_first' else x
    sample = raw[fit]
    std = sample.std(axis=0)
    if np.any(std == 0) or mode not in MODES:
        raise ValueError('undefined feature scaling or mode')
    z = (raw-sample.mean(axis=0))/std
    lengths = np.linalg.norm(z, axis=1, keepdims=True)
    if np.any(lengths == 0):
        raise ValueError('cannot encode zero vector')
    unit = z/lengths
    return tensor(unit) if mode == 'copy_state' else unit


def probabilities(v, train, test):
    """直接对 Hadamard 后辅助位为零的振幅求模方，逐类求和。"""
    a, b = v[test], v[train]
    plus = a[:, None, :] + b[None, :, :]
    weights = np.sum(plus**2, axis=2)/(4*len(train))
    check = (1+a@b.T)/(2*len(train))
    joint = np.stack([weights[:, train < 50].sum(1), weights[:, train >= 50].sum(1)], axis=1)
    by_class = check @ np.column_stack([train < 50, train >= 50])
    diff = np.abs(joint-by_class).max()
    if (not np.isfinite(joint).all() or diff >= 1e-12 or np.any(joint.sum(1) > 1+1e-12)
            or np.any(np.abs(joint[:, 0]-joint[:, 1]) < 1e-12)):
        raise ValueError('invalid interference probability or tie')
    return joint, float(diff)


def forced(weights, labels, n_test):
    """固定测试构成，求样本入选测试时所有可行训练集中的最佳正确类优势。"""
    sizes = np.bincount(labels, minlength=2)
    train = sizes-np.asarray(n_test)
    if np.any(train < 0) or min(n_test) < 0 or train.sum() == 0:
        raise ValueError('invalid split sizes')
    failures = [[], []]
    for i, c in enumerate(labels):
        if not n_test[c]:
            continue
        own = np.sort(weights[i, (labels == c) & (np.arange(len(labels)) != i)])[::-1]
        other = np.sort(weights[i, labels != c])
        best = (own[:train[c]].sum()-other[:train[1-c]].sum())/train.sum()
        if best < -1e-12:
            failures[c].append(i)
    return failures


def split_bounds(v, mode):
    """按实际构成概率汇总，排除任何含必错样本的零误判划分。"""
    weights = (1+v@v.T)/2
    labels = (np.arange(100) >= 50).astype(int)
    rows = []
    for k in range(21):
        a, b = forced(weights, labels, (k, 20-k))
        total = comb(50, k)*comb(50, 20-k)
        avoid = comb(50-len(a), k)*comb(50-len(b), 20-k)
        rows.append(dict(mode=mode, test_2=k, test_3=20-k, splits=total, avoiding_forced=avoid,
                         min_expected_wrong=(k*len(a)+(20-k)*len(b))/50,
                         forced_2=' '.join(str(i+51) for i in a),
                         forced_3=' '.join(str(i+51) for i in b)))
    if sum(r['splits'] for r in rows) != comb(100, 20):
        raise ValueError('missing test compositions')
    result = {}
    for scheme, group in [('random', rows), ('balanced', [rows[10]])]:
        count = sum(r['splits'] for r in group)
        q = sum(r['avoiding_forced'] for r in group)/count
        result[scheme] = dict(mean_error_lower=sum(r['min_expected_wrong']*r['splits'] for r in group)/(20*count),
                              perfect_once_upper=q, log10_perfect_1000_upper=REPEATS*log10(q) if q else None)
    return result, rows


def splits(balanced):
    """每次划分供所有输入表示和拟合范围共用。"""
    rng = np.random.default_rng(SEED)
    for _ in range(REPEATS):
        if balanced:
            a, b = rng.permutation(50), rng.permutation(50)+50
            yield np.r_[a[:40], b[:40]], np.r_[a[40:], b[40:]]
        else:
            order = rng.permutation(100)
            yield order[:80], order[80:]


def summarize(bad, base, acceptance, mode):
    """按划分计算总体方差。区分平均误差的印刷容差和正文零错误。"""
    rates = bad.mean(axis=1)
    value = np.array([rates.mean(), rates.var(), acceptance.mean()])
    delta = value-np.array(PAPER['linear' if mode == 'linear' else 'quadratic'])
    return dict(error=float(value[0]), variance=float(value[1]), p_acc=float(value[2]),
                delta=delta.tolist(), within=(abs(delta) <= TOLERANCE).tolist(),
                wrong=int(bad.sum()), perfect_splits=int((rates == 0).sum()),
                corrected=int((base & ~bad).sum()), introduced=int((~base & bad).sum()),
                shared_wrong=int((base & bad).sum()))


def run(output):
    """输出逐次配对结果、各类构成的必错清单及汇总。"""
    x = iris()
    fixed = {m: encode(x, slice(None), m) for m in MODES}
    bounds, rows = {}, []
    for m, v in fixed.items():
        bounds[m], table = split_bounds(v, m)
        rows.extend(table)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.with_name('bounds.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    results = {}
    largest_diff = 0.
    with output.with_name('splits.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['scheme','split','uci_test_rows','fit','mode','wrong_rows','p_acc'])
        for scheme in ('random', 'balanced'):
            bad = np.empty((2, 3, REPEATS, 20), dtype=bool)
            acc = np.empty(bad.shape[:-1])
            for i, (train, test) in enumerate(splits(scheme == 'balanced')):
                ids = ' '.join(map(str, test+51))
                for j, fit in enumerate(('all', 'train')):
                    for k, mode in enumerate(MODES):
                        v = fixed[mode] if fit == 'all' else encode(x, train, mode)
                        joint, diff = probabilities(v, train, test)
                        largest_diff = max(largest_diff, diff)
                        errors = joint.argmax(axis=1) != (test >= 50)
                        bad[j,k,i] = errors
                        acc[j,k,i] = joint.sum(axis=1).mean()
                        writer.writerow([scheme, i, ids, fit, mode, ' '.join(map(str, test[errors]+51)),
                                         f'{acc[j,k,i]:.10f}'])
            results[scheme] = {fit: {m: summarize(bad[j,k], bad[j,0], acc[j,k], m)
                                     for k,m in enumerate(MODES)} for j,fit in enumerate(('all','train'))}
    main = results['random']['all']
    data = dict(seed=SEED, repeats=REPEATS, test_size=20, paper=PAPER, tolerance=TOLERANCE,
                max_class_joint_difference=largest_diff, results=results,
                bounds_for_fixed_features=bounds,
                map_first_zero_errors=main['map_first']['wrong'] == 0,
                map_first_improved=main['map_first']['wrong'] < main['linear']['wrong'])
    output.write_text(json.dumps(data, indent=2, allow_nan=False)+'\n')
    return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    run(parser.parse_args().output)
