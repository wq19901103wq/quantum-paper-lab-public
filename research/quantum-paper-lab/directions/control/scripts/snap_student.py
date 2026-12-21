"""Reconstruct the Table 2 teacher and the Table 3 SNAP student on the archived labels."""
import argparse
import json
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parents[1] / 'results/qudit-snap-learning-10000-20261102'
SEED = 20261102
STUDENT = (8,)*6 + (16,)*3
TEACHER = (134, 24)


def count(widths, output=32):
    """计算单输入全连接网络的参数总数，逐层计入偏置。"""
    return sum((i+1)*j for i, j in zip((1, *widths), (*widths, output)))


def train_controls(out):
    """训练五专家教师、表 3 学生与同宽基线，保存测试角和新随机角的逐项误差。"""
    from qudit_snap import Config
    import jax
    import jax.numpy as jnp
    from qudit_snap_learning import PulseNetwork
    from qudit_snap_distill import train, evaluation
    from qudit_snap_search_finetune import fine_tune

    config = Config(**json.loads((DATA/'run.json').read_text())['physical_config'])
    with np.load(DATA/'dataset.npz') as data:
        angles, labels = data['angles'], data['smoothed']
        tr, dev, test = (data[k] for k in ('train', 'dev', 'test'))
    holdout = np.random.default_rng(20261221).uniform(-np.pi, np.pi, 1000)
    result = {}
    out.mkdir(parents=True, exist_ok=True)

    def fit(name, widths, x, y, ti, vi, model=None):
        """按验证 MSE 选轮，检查教师或学生的实际参数总数。"""
        model, p, c, s, loss = train(widths, jnp.array(x[ti, None]/np.pi), jnp.array(y[ti]),
            jnp.array(x[vi, None]/np.pi), jnp.array(y[vi]), SEED, 50, 32, model=model)
        size = sum(a.size for a in jax.tree_util.tree_leaves(p))
        if size != (21580 if name == 'teacher' else 1608):
            raise ValueError(size)
        result[name] = dict(parameters=size, normalized_dev_mse=float(loss))
        return model, p, c, s

    def score(name, model, p, c, s):
        """将网络输出还原到脉冲系数，传播后按保留泄漏的迹不保真度计分。"""
        samples = {}
        for split, xs in [('test', angles[test]), ('holdout', holdout)]:
            theta, summary, arrays = evaluation(model, p, c, s, xs, config)
            result[name][split] = summary['squared_trace_infidelity']
            samples[split] = arrays['squared_trace_infidelity']
            if name == 'mlp_before' and split == 'test':
                result[name]['test_mse'] = float(np.mean((theta-labels[test])**2))
        np.savez_compressed(out/(name+'.npz'), **samples)
        print(name, result[name]['test'], flush=True)

    teacher = PulseNetwork(TEACHER, 'moe', 5, selector_widths=(5,))
    teacher, p, c, s = fit('teacher', TEACHER, angles, labels, tr, dev, teacher)
    def checkpoint(step, params):
        """保留第 25、30 轮结果，仅用预定的第 25 轮生成蒸馏数据。"""
        if step not in (25, 30):
            return
        name = f'teacher_{step}'
        result[name] = {}
        score(name, teacher, params, c, s)
        if step == 25:
            xs = np.linspace(-np.pi, np.pi, 10000, endpoint=False)
            ys = np.asarray(teacher.apply(params, jnp.array(xs[:, None]/np.pi))*s+c)
            order = np.random.default_rng(SEED).permutation(len(xs))
            model, student, center, scale = fit('kd', STUDENT, xs, ys, order[:8000], order[8000:9000])
            score('kd', model, student, center, scale)
            layers = student['params']['regressor']
            weights = {f'w{2*i+j}': layers[f'Dense_{i}'][key] for i in range(len(STUDENT)+1)
                       for j, key in enumerate(('kernel', 'bias'))}
            np.savez_compressed(out/'distilled.npz', angles=xs, targets=ys, order=order,
                                center=center, scale=scale, **weights)
    _, result['teacher']['rounds'] = fine_tune(teacher, p, c, s, config, SEED, 30, 25, 512,
                                               on_round=checkpoint)
    mlp, p, c, s = fit('mlp_before', STUDENT, angles, labels, tr, dev)
    score('mlp_before', mlp, p, c, s)
    p, history = fine_tune(mlp, p, c, s, config, SEED, 10, 25, 512)
    result['mlp_10'] = dict(rounds=history)
    score('mlp_10', mlp, p, c, s)
    (out/'training.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')


def compare_sizes(out):
    """Reuse both equal-parameter baselines on the same 1000 test angles."""
    import csv
    from qudit_snap import Config
    import jax.numpy as jnp
    from qudit_snap_distill import train, evaluation
    from snap_table import widths

    config = Config(**json.loads((DATA/'run.json').read_text())['physical_config'])
    with np.load(out/'distilled.npz') as d:
        x, y, order = d['angles'], d['targets'], d['order']
    with np.load(DATA/'dataset.npz') as d:
        test, angles = d['test'], d['angles']
    with (DATA.parent/'snap-table-20261215/predictions.csv').open() as f:
        records = list(csv.DictReader(f))
    tr, dev = order[:8000], order[8000:9000]
    for size in (514, 4308):
        ab = widths(size)
        m, p, c, s, loss = train(ab, jnp.array(x[tr,None]/np.pi), jnp.array(y[tr]),
                                 jnp.array(x[dev,None]/np.pi), jnp.array(y[dev]), SEED, 50, 32)
        ref = [r for r in records if r['model'] == f'mlp_{size}']
        np.testing.assert_array_equal(test, [int(r['index']) for r in ref])
        np.testing.assert_allclose(angles[test], [float(r['angle_rad']) for r in ref], atol=1e-14, rtol=0)
        _, _, raw = evaluation(m, p, c, s, angles[test], config)
        kd = raw['squared_trace_infidelity']
        base = np.array([float(r['after_error']) for r in ref])
        np.savez_compressed(out/f'kd_{size}.npz', kd=kd, baseline=base, dev_mse=loss)
        print(size, kd.mean(), base.mean(), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--sizes-only', action='store_true', help='Use existing local teacher outputs')
    args = parser.parse_args()
    if not args.sizes_only:
        train_controls(args.output)
    compare_sizes(args.output)
