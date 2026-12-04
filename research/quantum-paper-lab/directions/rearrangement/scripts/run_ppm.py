"""PPM 蒙特卡洛：论文条件（方形/矩形源阵列）与已归档 Tetris 同输入对照。

论文条件按 Optics Express 33, 50034 (2025) §2/§3：装载率 50% Bernoulli，
目标约占源阵列 40%；方形源边长 ceil(sqrt(N/0.4))，矩形源取 L 行、列数
ceil(N/0.4/L)。同输入对照直接读取 Tetris 归档的初态与目标，不重抽。
每点默认 100 个初态（论文 1,000），只作描述性拟合，不追调论文数字。
"""
import argparse
from collections import Counter
import gzip
import hashlib
import json
import os
from pathlib import Path
import time

import numpy as np

from ppm import InsufficientAtoms, UnreachableTarget, plan_ppm
from run_tetris import statistics

ROOT = Path(__file__).resolve().parents[1]
PAPER_FITS = dict(  # 原文拟合 a×N^b，用于并排展示，不重拟合原文点
    square_steps=dict(a=1.98, b=0.50, source='Fig.4(a) PPM'),
    square_displacement=dict(a=0.53, b=1.00, source='Fig.4(b) PPM'),
    rect_steps=dict(a=1.71, b=0.43, source='Fig.5(a) 矩形源'),
    rect_displacement=dict(a=0.58, b=0.98, source='Fig.5(b) 矩形源'))


def source_shape(dataset, size):
    """返回 (行数, 列数)；方形源占约 2.5N 格点，矩形源行数等于 L。"""
    if dataset == 'paper-square':
        side = int(np.ceil(np.sqrt(size * size / 0.4)))
        return side, side
    if dataset == 'paper-rect':
        return size, int(np.ceil(size / 0.4))
    raise ValueError(f'no generated source for dataset: {dataset}')


def generated_case(dataset, size, trial):
    """按论文条件生成一个初态；目标为 L×L 居中块，保留装载不足初态。"""
    rows, cols = source_shape(dataset, size)
    rng = np.random.default_rng(np.random.SeedSequence(
        [20261028, 0 if dataset == 'paper-square' else 1, size, trial]))
    occupied = rng.random((rows, cols)) < 0.5
    r0, c0 = (rows - size) // 2, (cols - size) // 2
    target = np.zeros((rows, cols), dtype=bool)
    target[r0:r0 + size, c0:c0 + size] = True
    return dict(geometry='compact', L=size, dataset=dataset, trial=trial,
                side=max(rows, cols), source_sites=np.argwhere(occupied).tolist(),
                target_sites=np.argwhere(target).tolist())


def archived_cases(source_path, source):
    """读取 Tetris 归档输入；PPM  reduced 匹配保持目标区内已填原子。"""
    cases_path = source_path.parent / source['cases_archive']
    meta = {row['case']: row for row in source['records']}
    with gzip.open(cases_path, 'rt', encoding='utf-8') as lines:
        for line in lines:
            case = json.loads(line)
            row = meta[case['case']]
            yield dict(geometry=row['geometry'], L=row['L'],
                       dataset=f"archived-{row['geometry']}", trial=row['trial'],
                       side=case['reservoir_side'],
                       source_sites=case['source_sites'],
                       target_sites=case['target_sites'])


def evaluate(case, cost_mode):
    """运行一次 PPM（含轨迹修正激活）；返回带状态与指标的输入副本。"""
    record = {key: case[key] for key in ('dataset', 'geometry', 'L', 'trial')}
    started = time.perf_counter()
    try:
        status, _, _, _, metrics = plan_ppm(
            case['source_sites'], case['target_sites'], case['side'],
            matching='reduced', cost_mode=cost_mode)
    except InsufficientAtoms as error:
        record.update(status='insufficient_atoms', reason=str(error))
        return record
    except UnreachableTarget as error:
        record.update(status='unreachable_target', reason=str(error))
        return record
    record.update(status=status, planning_seconds=time.perf_counter() - started,
                  **metrics)
    return record


def fit_scaling(records, dataset, field):
    """对该数据集五点拟合 log(指标)=a·log(N)+b，返回 a、b；只作描述。"""
    rows = {}
    for record in records:
        if record['dataset'] == dataset and record['status'] == 'assembled':
            rows.setdefault(record['L'], []).append(record[field])
    points = [(size * size, float(np.mean(values)))
              for size, values in sorted(rows.items()) if values and np.mean(values) > 0]
    if len(points) < 2:
        return None
    log_n, log_v = np.log(np.array(points).T)
    a, b = np.polyfit(log_n, log_v, 1)
    return dict(a=float(a), b=float(b), points=len(points))


def summarize(records):
    """逐 (数据集, 几何, L) 汇总；失败保留在分母与状态计数中。"""
    rows = []
    for dataset, geometry, size in dict.fromkeys(
            (r['dataset'], r['geometry'], r['L']) for r in records):
        group = [r for r in records
                 if (r['dataset'], r['geometry'], r['L']) == (dataset, geometry, size)]
        done = [r for r in group if r['status'] == 'assembled']
        row = dict(dataset=dataset, geometry=geometry, L=size, inputs=len(group),
                   assembled=len(done), status_counts=dict(Counter(r['status'] for r in group)))
        for field in ('steps', 'total_displacement', 'parallel_displacement',
                      'longest_path', 'planning_seconds'):
            row[field] = statistics([r[field] for r in done if r.get(field) is not None])
        rows.append(row)
    return rows


def main():
    """一次运行覆盖论文条件两组与同输入对照；结果与输入分别压缩归档。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sizes', type=int, nargs='+', default=[4, 8, 16, 24, 32])
    parser.add_argument('--trials', type=int, default=100)
    parser.add_argument('--tetris-source', type=Path,
                        default=ROOT / 'results/tetris-20261027/metrics.json')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    archive = args.output.with_name('cases.jsonl.gz')
    if args.output.exists() or archive.exists():
        parser.error('Choose a new output directory; previous results are retained')
    cases = [generated_case(dataset, size, trial)
             for dataset in ('paper-square', 'paper-rect')
             for size in args.sizes for trial in range(args.trials)]
    tetris_bytes = args.tetris_source.read_bytes()
    tetris_source = json.loads(tetris_bytes)
    cases.extend(archived_cases(args.tetris_source, tetris_source))
    records = []
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(archive, 'xt', encoding='utf-8') as out:
        for case in cases:
            record = evaluate(case, 'rect' if case['dataset'] == 'paper-rect'
                              else 'penalty')
            record['target_atoms'] = len(case['target_sites'])
            records.append(record)
            out.write(json.dumps(dict(case=case, record=record),
                                 ensure_ascii=False, allow_nan=False) + '\n')
            if len(records) % 500 == 0:
                print(f'{len(records)} inputs evaluated', flush=True)
    result = dict(paper='https://doi.org/10.1364/OE.578094',
        paper_version='Optics Express 33, 50034 (2025), §2 PPM algorithm and §3 simulations',
        paper_reproduced=False,
        scope='PPM reference implementation: paper-condition square/rect sources and '
              'same-input comparison on archived Tetris inputs',
        model=dict(loading=0.5, target_source_site_ratio=0.4,
            matching='reduced', cost_modes=dict(paper_square='penalty', paper_rect='rect',
                                                archived='penalty'),
            scheduling='one line per step; same-direction order preserving; '
                       'opposite-direction disjoint intervals; deadlock recovery by '
                       'path replanning, target exchange, and blocker activation'),
        source=dict(tetris_metrics_path=os.path.relpath(args.tetris_source, args.output.parent),
            tetris_metrics_sha256=hashlib.sha256(tetris_bytes).hexdigest()),
        limitations=['Reference implementation; author PPM code and raw inputs not available.',
            'Scheduling details (split order, line order, exchange choice) are local conventions.',
            'Surplus atoms stay as stationary obstacles; removal and its cost are not modeled.',
            'No continuous waveform, atom loss or hardware timing; metrics are lattice counts.',
            '100 trials per point locally vs 1000 in the paper; fits are descriptive only.'],
        cases_archive=archive.name,
        cases_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
        paper_fits=PAPER_FITS,
        fits={key: fit_scaling(records, dataset, field) for key, dataset, field in (
            ('square_steps', 'paper-square', 'steps'),
            ('square_displacement', 'paper-square', 'total_displacement'),
            ('rect_steps', 'paper-rect', 'steps'),
            ('rect_displacement', 'paper-rect', 'total_displacement'))},
        records=records, summary=summarize(records))
    with args.output.open('x') as out:
        json.dump(result, out, ensure_ascii=False, indent=2, allow_nan=False)
        out.write('\n')
    for row in result['summary']:
        print(json.dumps(row, ensure_ascii=False))
    print(json.dumps({'fits': result['fits']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
