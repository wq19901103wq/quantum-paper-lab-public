"""复用已归档分配，补算三种方法的同步直线间距与论文损耗预测，不重新匹配。

默认读取 minimax-20261027；只处理单位为 μm 的规模组，smoke/任意单位反例
保留在原结果中，不把格点误当微米。新目录保存汇总、逐原子指标和源文件哈希。
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path

import numpy as np

from transport_metrics import linear_transport_metrics

ROOT = Path(__file__).resolve().parents[1]


def summarize(records):
    """按场景/方法统计总数、已评估数和指标均值；保留未分配样本的状态计数。"""
    summaries = []
    for scenario, method in dict.fromkeys((r['scenario'], r['method']) for r in records):
        group = [r for r in records if (r['scenario'], r['method']) == (scenario, method)]
        measured = [r for r in group if r['status'] == 'evaluated']
        row = dict(scenario=scenario, method=method, total=len(group), evaluated=len(measured),
                   status_counts=dict(Counter(r['status'] for r in group)))
        for field in ('max_distance_um', 'geometric_steps', 'mean_minimum_clearance_um',
                      'minimum_clearance_um', 'zero_clearance_atoms', 'expected_survivors',
                      'predicted_survival_percent'):
            values = [r[field] for r in measured if r[field] is not None]
            if values:
                row[f'mean_{field}'] = float(np.mean(values))
        summaries.append(row)
    return summaries


def main():
    """读取 --source metrics.json 与同目录坐标；输出到新目录，拒绝覆盖历史。

    源结果的晶格间距与位移上限直接复用。逐原子数组为 (目标数, 5)，各列
    含义写在 per_atom_columns；行顺序与原 assignments.npz 完全一致。
    原子不足等未分配状态仍写入新记录，不生成虚构运动或零损耗结果。
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'results/minimax-20261027/metrics.json')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    archive = args.output.with_name('per_atom.npz')
    if args.output.exists() or archive.exists():
        parser.error('Choose a new output directory; previous results are retained')
    source_bytes = args.source.read_bytes()
    source = json.loads(source_bytes)
    config = source['config']
    records, arrays, inputs = [], {}, {}
    archive_path = args.source.with_name('assignments.npz')
    columns = ['distance_um', 'minimum_clearance_um', 'moving_survival',
               'crossing_survival', 'predicted_survival']
    with np.load(archive_path, allow_pickle=False) as assignments:
        for old in source['records']:
            if old['unit'] != 'um':
                continue
            row = {field: old[field] for field in ('case', 'scenario', 'method', 'atoms', 'targets', 'status')}
            if old['status'] == 'assigned':
                key = old['assignment_key']
                points = assignments[key]
                metrics, per_atom = linear_transport_metrics(points[:, 0], points[:, 1],
                    lattice_spacing_um=config['lattice_spacing_um'],
                    max_step_um=config['max_displacement_um_per_step'])
                row.update(metrics, status='evaluated', source_assignment_key=key, per_atom_key=key)
                arrays[key] = np.column_stack([per_atom[field] for field in columns])
            records.append(row)
            inputs[old['case']] = None
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with archive.open('xb') as file:
        np.savez_compressed(file, **arrays)
    result = dict(paper=source['paper'], paper_version='AAAI 2026, pp.27488,27490–27491; Table 1',
        paper_reproduced=False,
        scope='Continuous synchronous linear transport and paper survival prediction on saved local assignments',
        source=dict(metrics_path=os.path.relpath(args.source, args.output.parent),
                    metrics_sha256=hashlib.sha256(source_bytes).hexdigest(),
                    assignments_path=os.path.relpath(archive_path, args.output.parent),
                    assignments_sha256=hashlib.sha256(archive_path.read_bytes()).hexdigest()),
        source_config=config, input_cases=list(inputs),
        excluded_source_records=dict(non_um=sum(r['unit'] != 'um' for r in source['records'])),
        model=dict(lattice_spacing_um=config['lattice_spacing_um'],
                   max_displacement_um_per_step=config['max_displacement_um_per_step'],
                   beta_times_a_squared=.0076, gamma_times_a_squared=80.,
                   steps='ceil(dmax / max_displacement); zero displacement means zero steps',
                   clearance='continuous minimum over shared normalized time [0,1]',
                   population='selected atoms only; unselected atoms are not modeled',
                   survival='sum of individual survival probabilities; not whole-array success probability'),
        assumptions=['Local Bernoulli(0.75) inputs and rectangular selection are not confirmed author settings.',
                     'Synchronous linear motion follows the theory; author clearance sampling code is unavailable.',
                     'Table 1 does not resolve the TDH distance-vs-squared-distance objective ambiguity.',
                     'No acceleration, hologram generation or measured hardware survival.'],
        per_atom_archive=archive.name, per_atom_columns=columns,
        records=records, summary=summarize(records))
    with args.output.open('x') as file:
        json.dump(result, file, ensure_ascii=False, indent=2, allow_nan=False)
        file.write('\n')
    print(f'{len(inputs)} saved inputs, {len(records)} records; no assignment solver called.')
    for row in result['summary']:
        print(json.dumps(row, ensure_ascii=False))


if __name__ == '__main__':
    main()
