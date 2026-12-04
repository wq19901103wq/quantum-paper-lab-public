"""一次有边界的 Tetris 蒙特卡洛：复用第三方规划和 SciPy 分配，不追调论文数字。

两种几何各五个 L、每点 100 个无条件 Bernoulli(0.5) 初态。论文 Fig.3 的
每点 10000 次与作者随机种子未复用；本地拟合只描述当前小样本和尺度范围。
完整坐标、选中/忽略原子、移动批次及独立分配存入 cases.jsonl.gz。
"""
import argparse
from collections import Counter
import gzip
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from assignment import occupancy_points, solve_assignment
from tetris import evaluate_tetris, load_core

SEED = 20261027
SIZES = (4, 8, 16, 24, 32)
TRIALS = 100


def make_case(geometry, size, trial):
    """生成 Fig.3 尺寸与装载率下的本地输入，不重抽数量不足的初态。

    compact 边长 ceil(sqrt(2)*L+1)，staggered 边长 L+1。矩形目标用共用
    occupancy_points 构建；staggered 取该 L×L 区内相对坐标和为偶数的点。
    目标起点 floor((边长-L)/2) 是本地约定。每个输入的 RNG 独立，增删规模
    不会改变其他输入；NumPy SeedSequence 的四项熵随结果归档。
    """
    side = math.ceil(math.sqrt(2) * size + 1) if geometry == 'compact' else size + 1
    offset = (side - size) // 2
    entropy = [SEED, 0 if geometry == 'compact' else 1, size, trial]
    rng = np.random.default_rng(entropy)
    case = dict(occupancy=(rng.random((side, side)) < .5).astype(int),
                target=[offset, offset + size, offset, offset + size])
    sources, targets = occupancy_points(case)
    if geometry == 'staggered':
        targets = targets[(targets[:, 0] + targets[:, 1] - 2 * offset) % 2 == 0]
    return sources, targets, dict(reservoir_side=side, target_offset=offset, seed_entropy=entropy)


def statistics(values):
    """返回样本数、均值和样本标准差；没有数据用 null，不伪造零结果。"""
    return dict(n=len(values), mean=float(np.mean(values)) if values else None,
                std=float(np.std(values, ddof=1)) if len(values) > 1 else None)


def summarize(records):
    """按几何与 L 汇总，两个算法的主对照严格使用 Tetris 成功的同一子集。

    另存所有可分配初态的 SciPy 距离统计，防止 Tetris 失败样本在报告中消失。
    Tetris 位移是并行批次最大值之和，SciPy 是顺序欧氏距离和；无硬件时间比。
    """
    summary = []
    for geometry in ('compact', 'staggered'):
        for size in SIZES:
            group = [r for r in records if (r['geometry'], r['L']) == (geometry, size)]
            paired = [r for r in group if r['tetris']['status'] == 'planned']
            assigned = [r for r in group if r['sequential']['status'] == 'assigned']
            row = dict(geometry=geometry, L=size, target_atoms=group[0]['target_atoms'],
                       reservoir_side=group[0]['reservoir_side'], inputs=len(group),
                       status_counts=dict(Counter(r['tetris']['status'] for r in group)),
                       paired_inputs=len(paired))
            for field in ('parallel_displacements', 'moving_batches', 'plan_batches',
                          'ignored_atoms', 'planning_seconds'):
                row[f'tetris_{field}'] = statistics([r['tetris'][field] for r in paired])
            row['sequential_distance_paired'] = statistics([r['sequential']['sum_distance'] for r in paired])
            row['sequential_distance_all_assigned'] = statistics([r['sequential']['sum_distance'] for r in assigned])
            summary.append(row)
    return summary


def describe_scaling(summary):
    """在每几何五点上拟合 log(mean distance) 对 log(目标原子数) 的斜率。

    不是对论文点的再拟合，没有论文误差范围或同等采样；不以斜率接近程度判定
    复现。顺序对照与 Tetris 使用同一成功子集，单位均为相邻格点距离。
    """
    fits = []
    for geometry in ('compact', 'staggered'):
        rows = [r for r in summary if r['geometry'] == geometry and r['paired_inputs']]
        for field in ('tetris_parallel_displacements', 'sequential_distance_paired'):
            points = [r for r in rows if r[field]['mean'] > 0]
            if len(points) >= 2:
                slope, intercept = np.polyfit(np.log([r['target_atoms'] for r in points]),
                                             np.log([r[field]['mean'] for r in points]), 1)
                fits.append(dict(geometry=geometry, metric=field, points=len(points),
                                 exponent=float(slope), log_intercept=float(intercept)))
    return fits


def main():
    """加载固定上游，运行一次预定实验，归档全部输入与失败原因到新目录。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--upstream', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    archive = args.output.with_name('cases.jsonl.gz')
    if args.output.exists() or archive.exists():
        parser.error('Choose a new output directory; previous results are retained')
    core = load_core(args.upstream)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    records = []
    with gzip.open(archive, 'xt', encoding='utf-8') as file:
        for geometry in ('compact', 'staggered'):
            for size in SIZES:
                for trial in range(TRIALS):
                    sources, targets, config = make_case(geometry, size, trial)
                    case_id = f'{geometry}-L{size}-{trial:03d}'
                    measured, plan = evaluate_tetris(core, sources, targets)
                    sequential = solve_assignment(sources, targets, 'euclidean')
                    pairs = sequential.pop('assignments')
                    record = dict(case=case_id, geometry=geometry, L=size, trial=trial,
                                  source_atoms=len(sources), target_atoms=len(targets), **config,
                                  tetris=measured, sequential=sequential, archive_line=len(records) + 1)
                    records.append(record)
                    file.write(json.dumps(dict(case=case_id, reservoir_side=config['reservoir_side'],
                        source_sites=sources.tolist(), target_sites=targets.tolist(),
                        tetris=measured, tetris_plan=plan, sequential_assignments=pairs),
                        ensure_ascii=False, allow_nan=False) + '\n')
                print(f'{geometry} L={size}: {TRIALS} inputs retained', flush=True)
    summary = summarize(records)
    result = dict(paper='https://doi.org/10.1103/PhysRevApplied.19.054032',
        paper_version='arXiv:2210.10364v2, 2023-05-12, II.3 and Fig.3', paper_reproduced=False,
        scope='Third-party Tetris discrete selected-atom plans and independent SciPy sequential distance comparison',
        upstream=dict(repository='https://github.com/tim4431/aod_vs_ripa',
                      commit='659a4de322a66cb072fe46df3c7ac2c5fb3f8e9a',
                      core_path='src/scheduler/tetris/core.py', license='MIT', author_code=False),
        config=dict(seed=SEED, sizes=SIZES, trials_per_point=TRIALS, loading_probability=.5,
                    input_distribution='unconditional independent Bernoulli; failures retained',
                    compact_reservoir='ceil(sqrt(2)*L+1)', staggered_reservoir='L+1',
                    target_offset='floor((reservoir_side-L)/2)',
                    staggered_target='even relative (row+col) within the L by L target region',
                    allow_extra_atoms=True, include_noop_moves=True),
        metric_definitions=dict(parallel_displacements='sum of largest displacement per parallel batch; lattice units',
            sequential_distance='minimum sum of Euclidean distances; SciPy Jonker-Volgenant, no collision schedule',
            comparison_population='same Tetris-success subset; all-assignable SciPy summary also retained',
            std='sample standard deviation, ddof=1; not standard error',
            planning_seconds='planner call wall time only; not FPGA or physical transport time'),
        limitations=['Third-party implementation; author code, seeds and raw Fig.3 data are not confirmed.',
            '100 trials per point versus paper 10000; local target anchoring and checkerboard parity.',
            'Upstream selects leftmost atoms when a row has surplus and ignores remaining unselected atoms.',
            'Replay contains selected atoms only; no removal cost, continuous collisions, loss or hardware.',
            'Descriptive scaling fit over these five sizes only; no reproduction claim.'],
        cases_archive=archive.name, cases_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
        records=records, summary=summary, descriptive_scaling=describe_scaling(summary))
    with args.output.open('x') as file:
        json.dump(result, file, ensure_ascii=False, indent=2, allow_nan=False)
        file.write('\n')
    print(json.dumps(dict(inputs=len(records),
        status_counts=dict(Counter(r['tetris']['status'] for r in records)),
        descriptive_scaling=result['descriptive_scaling']), ensure_ascii=False))


if __name__ == '__main__':
    main()
