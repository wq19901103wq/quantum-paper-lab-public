"""六类现成优化器的独立带噪模拟；借用 400 次调用、10 次重复的预算尺度。

每个重复共享景观、噪声序列和算法种子。10/18D × 两档本地噪声是扩展扫描，
不等于原文 §4.3（仅 10D）的装置协议。每次运行保存压缩原始轨迹和实际调用数。
"""
import argparse
import gzip
import json
import time
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from optimization import BudgetExhausted, EI_PROFILE, run as run_adapter
from optimizer_benchmark import AtomNumberObjective, score_trace

METHODS = ('random', 'simplex', 'differential_evolution', 'cma_es',
           'particle_swarm', 'bayesian_ei')


def run_method(method, objective, seed):
    """调用共享适配器，仅捕获正常的预算耗尽；数值或边界错误直接暴露。"""
    try:
        run_adapter(method, objective, seed)
    except BudgetExhausted:
        pass
    return score_trace(objective)


def summarize(records):
    """在同一维数、噪声和方法内对独立景观重复计算均值及样本标准差。"""
    summaries = []
    keys = dict.fromkeys((r['dimension'], r['noise'], r['method']) for r in records)
    for dimension, noise, method in keys:
        rows = [r for r in records if
                (r['dimension'], r['noise'], r['method']) == (dimension, noise, method)]
        summary = dict(dimension=dimension, noise=noise, method=method, repeats=len(rows))
        for metric in ('observed_score', 'recommendation_score', 'elapsed_seconds', 'calls'):
            values = [r[metric] for r in rows]
            summary[metric + '_mean'] = float(np.mean(values))
            summary[metric + '_std'] = float(np.std(values, ddof=1)) if len(rows) > 1 else 0.
        # A stopped optimizer retains its last recommendation for the remaining budget.
        for curve in ('observed_curve', 'recommendation_curve'):
            padded = [r[curve] + [r[curve][-1]] * (r['budget'] - r['calls']) for r in rows]
            summary[curve + '_mean'] = np.mean(padded, axis=0).tolist()
        summaries.append(summary)
    return summaries


def main():
    """运行组合、保存每次原始轨迹，再汇总；拒绝覆盖已有结果和轨迹目录。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repeats', type=int, default=10)
    parser.add_argument('--budget', type=int, default=400)
    parser.add_argument('--seed', type=int, default=20261028)
    parser.add_argument('--methods', nargs='+', choices=METHODS, default=METHODS)
    parser.add_argument('--dimensions', nargs='+', type=int, default=[10, 18])
    parser.add_argument('--noise-levels', nargs='+', type=float, default=[0.02, 0.15])
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.repeats < 1 or args.budget < 1 or min(args.dimensions) < 1:
        parser.error('Repeats, budget and dimensions must be positive')
    if any(not np.isfinite(v) or v < 0 for v in args.noise_levels):
        parser.error('Noise levels must be finite and nonnegative')
    traces = args.output.parent / (args.output.stem + '-traces')
    if args.output.exists() or traces.exists():
        parser.error('Choose a new output location; previous results are retained')
    traces.mkdir(parents=True)
    started = time.perf_counter()
    records = []
    # Small GP matrices run faster without oversubscribing BLAS threads. The same
    # limit applies to all algorithms; wall time excludes gzip serialization.
    with threadpool_limits(limits=1):
        for dimension in args.dimensions:
            for noise in args.noise_levels:
                for repeat in range(args.repeats):
                    landscape_seed = args.seed + 1000 * repeat + dimension
                    algorithm_seed = args.seed + repeat + 911
                    for method in args.methods:
                        objective = AtomNumberObjective(landscape_seed, dimension,
                                                        args.budget, noise)
                        tick = time.perf_counter()
                        score = run_method(method, objective, algorithm_seed)
                        elapsed = time.perf_counter() - tick
                        name = f'd{dimension}-n{noise:g}-r{repeat:02d}-{method}.jsonl.gz'
                        with gzip.open(traces / name, 'xt') as out:
                            for row in objective.trace:
                                out.write(json.dumps(row, separators=(',', ':'), allow_nan=False) + '\n')
                        record = dict(dimension=dimension, noise=noise, repeat=repeat,
                            method=method, landscape_seed=landscape_seed, algorithm_seed=algorithm_seed,
                            budget=args.budget, calls=len(objective.trace), scale=objective.scale,
                            upper_bound_score=objective.upper_bound()/objective.scale,
                            elapsed_seconds=elapsed, trace_path=f'{traces.name}/{name}', **score)
                        records.append(record)
                        print(json.dumps({k:v for k,v in record.items()
                            if k not in ('observed_curve', 'recommendation_curve', 'recommendation')}), flush=True)
    summaries = summarize(records)
    # Complete curves can be reconstructed from raw observations; only mean
    # curves are duplicated in metrics.json to keep it small and reviewable.
    for record in records:
        record.pop('observed_curve')
        record.pop('recommendation_curve')
    result = dict(
        paper='https://arxiv.org/abs/2312.13397v1', paper_reproduced=False,
        scope='Independent synthetic noisy-objective comparison using existing optimization libraries',
        config=dict(methods=list(args.methods), dimensions=args.dimensions,
            noise_levels=args.noise_levels, repeats=args.repeats, budget=args.budget,
            seed=args.seed, bounds=[-3, 3], blas_threads=1, ei_profile=EI_PROFILE,
            objective='Three Gaussian peaks plus 0.15 baseline; additive Gaussian noise; scale 6e8',
            scoring='Noiseless value of the best-observed point / scale; first point wins ties'),
        records=records, summaries=summaries, elapsed_seconds=time.perf_counter() - started,
        limitations=[
            'Synthetic landscape, not a model or reproduction of the Rb molasses apparatus.',
            'Local noise std/scale 0.02 and 0.15 is not the paper measured fluctuation 5.6%/19.5%.',
            '18D noise sweep extends the paper protocol; each repeat changes the synthetic landscape.',
            'Local compact populations and EI computation profile differ from paper defaults.',
            'BayesianOptimization is the FMFN library, but this profile is not the paper FMFN version/config.',
            'LILDE, AX and commercial JCM are not implemented; no author LILDE source was verified.',
            'Best-observed-point recommendation is a shared scoring convention, not a native solver recommendation.',
            'Noiseless evaluation is post hoc only; envelope is an upper bound, not the known optimum.',
            'One fixed order on one machine; elapsed times are descriptive, not a controlled speed study.'])
    with args.output.open('x') as out:
        json.dump(result, out, ensure_ascii=False, indent=2, allow_nan=False)
        out.write('\n')


if __name__ == '__main__':
    main()
