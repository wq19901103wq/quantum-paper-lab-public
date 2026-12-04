"""AAAI 2026 MMH 两阶段分配，与欧氏距离和、距离平方和在同输入上比较。

复用 assignment.py 和既有 smoke 输入；三组论文规模使用明确标注的本地随机
装载。输出指标 JSON 以及每条分配的压缩坐标，不运行全息网络或硬件。
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np

from assignment import occupancy_points, solve_assignment

ROOT = Path(__file__).resolve().parents[1]
METHODS = ('euclidean', 'sqeuclidean', 'mmh')


def build_cases(config, smoke, samples):
    """返回原文两点反例、原有 smoke 及三组尺度的完整输入，不丢弃失败初态。

    原文反例和 smoke 单位为任意长度/格点；论文规模组通过 scale 转成微米。
    每个场景的第 i 个初态单独使用 first_seed + 场景序号*1000 + i，修改
    样本数量不会改变之前的初态。完整 occupancy 和 seed 随结果保存。
    """
    cases = [dict(id='paper-two-point', scenario='paper-counterexample', unit='arbitrary',
                  atoms=[[0, 0], [1, 0]], targets=[[1, 10], [10, 0]], scale=1.)]
    cases += [dict(case, scenario='smoke', unit='grid', scale=1.) for case in smoke['cases']]
    for index, scenario in enumerate(config['scenarios']):
        n, target_width = scenario['source_width'], scenario['target_width']
        start = (n - target_width) // 2
        label = f'{n}x{n}-to-{target_width}x{target_width}'
        for sample in range(samples):
            seed = config['local_first_seed'] + index * 1000 + sample
            rng = np.random.default_rng(seed)
            state = (rng.random((n, n)) < config['local_loading_probability']).astype(int)
            cases.append(dict(id=f'{label}-{sample:02d}', scenario=label, unit='um',
                scale=config['lattice_spacing_um'], seed=seed, occupancy=state.tolist(),
                target=[start, start + target_width, start, start + target_width]))
    return cases


def summarize(records):
    """按场景和方法统计全部/已分配/原子不足数量，以及已分配样本的均值。

    距离单位继承场景；规划时间为秒。失败没有虚构零距离，也不移出分母。
    几何步数只对使用微米坐标的三组阵列统计，不与规划时间混用。
    """
    summaries = []
    for scenario in dict.fromkeys(row['scenario'] for row in records):
        for method in METHODS:
            selected = [r for r in records if r['scenario'] == scenario and r['method'] == method]
            assigned = [r for r in selected if r['status'] == 'assigned']
            row = dict(scenario=scenario, method=method, unit=selected[0]['unit'],
                       total=len(selected), assigned=len(assigned),
                       insufficient_atoms=sum(r['status'] == 'insufficient_atoms' for r in selected))
            for metric in ('max_distance', 'sum_distance', 'sum_squared_distance',
                           'assignment_seconds', 'geometric_steps'):
                values = [r[metric] for r in assigned if metric in r]
                if values:
                    row[f'mean_{metric}'] = float(np.mean(values))
            summaries.append(row)
    return summaries


def main():
    """运行三种目标；--samples-per-scenario 可用于先做小样本，默认每组 20 个。

    metrics.json 保存输入、全部结果和均值；assignments.npz 的每个 key 是
    (目标数, 2, 2) 数组，第二维依次为 source/target，坐标单位见对应记录。
    原子不足的行保留空 assignments。输出文件存在时拒绝覆盖。
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--config', type=Path, default=ROOT / 'configs/minimax.json')
    parser.add_argument('--suite', type=Path, default=ROOT / 'configs/smoke.json')
    parser.add_argument('--samples-per-scenario', type=int)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    samples = config['samples_per_scenario'] if args.samples_per_scenario is None else args.samples_per_scenario
    if samples < 1:
        parser.error('--samples-per-scenario must be positive')
    archive = args.output.with_name('assignments.npz')
    if args.output.exists() or archive.exists():
        parser.error('Choose a new output directory; previous results are retained')
    cases = build_cases(config, json.loads(args.suite.read_text()), samples)
    records, paths = [], {}
    for case in cases:
        if 'occupancy' in case:
            atoms, targets = occupancy_points(case)
        else:
            atoms, targets = np.asarray(case['atoms']), np.asarray(case['targets'])
        atoms, targets = atoms * case['scale'], targets * case['scale']
        for method in METHODS:
            print(f"{case['id']} / {method}: {len(atoms)} atoms / {len(targets)} targets", flush=True)
            row = dict(case=case['id'], scenario=case['scenario'], method=method,
                       unit=case['unit'], atoms=len(atoms), targets=len(targets),
                       **solve_assignment(atoms, targets, method))
            if row['status'] == 'assigned':
                key = f"{case['id']}__{method}"
                paths[key] = np.asarray([[pair['source'], pair['target']]
                                        for pair in row.pop('assignments')])
                row['assignment_archive'] = archive.name
                row['assignment_key'] = key
                if case['unit'] == 'um':
                    row['geometric_steps'] = math.ceil(row['max_distance'] / config['max_displacement_um_per_step'])
            records.append(row)
            print(f"  {row['status']}, {row.get('assignment_seconds', 0.):.3f} s", flush=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with archive.open('xb') as file:
        np.savez_compressed(file, **paths)
    result = dict(paper=config['paper'], paper_reproduced=False,
        scope='MMH assignment method; local inputs, no collision-free scheduling, hologram network or survival model',
        implementation='SciPy 1.13.1 maximum_bipartite_matching + linear_sum_assignment',
        methods=dict(euclidean='TDH: minimum sum of Euclidean distances (Definition 1)',
                     sqeuclidean='minimum sum of squared Euclidean distances',
                     mmh='minimum longest distance, then minimum squared-distance sum'),
        config=config, actual_samples_per_scenario=samples, inputs=cases,
        records=records, summary=summarize(records))
    with args.output.open('x') as file:
        json.dump(result, file, ensure_ascii=False, indent=2)
        file.write('\n')
    print(f'{len(cases)} inputs, {len(records)} assignment records retained.')


if __name__ == '__main__':
    main()
