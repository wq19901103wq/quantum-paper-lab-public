"""读取已归档 Tetris 计划，换算顺序串行与 Tetris 时间并拟合规模标度。

不调用上游规划器或 SciPy 分配器，不重抽输入；失败输入保留原有状态。
时间模型与常数见 tetris_timing.py；拟合只描述本地五点，不代表原文 Fig.6
的复现。
"""
import argparse
from collections import Counter
import gzip
import hashlib
import json
import math
import os
from pathlib import Path

import numpy as np

from run_tetris import statistics
from tetris_timing import case_timing

ROOT = Path(__file__).resolve().parents[1]
MODEL_DEFAULTS = dict(site_time_us=30., transfer_us=35., cam_latency_us=835.,
                      pixel_row_transfer_us=37.1, pixel_rows_per_atom_row=3)


def fit_scaling(rows, field):
    """对每几何五点拟合 log(时间秒) = a log(N) + b，返回斜率 a 与点数。

    少于两个非正值时返回 None；这是五点描述性拟合，没有论文式不确定度。
    """
    points = [(r['target_atoms'], r[field]['mean']) for r in rows
              if r[field] is not None and r[field]['mean'] is not None]
    points = [(n, v) for n, v in points if n > 0 and v > 0]
    if len(points) < 2:
        return None
    log_n, log_t = np.log(np.array(points).T)
    return float(np.polyfit(log_n, log_t, 1)[0]), len(points)


def summarize(records):
    """逐几何/规模汇总时间对照；未规划输入留在分母及失败状态中。"""
    rows = []
    for geometry, size in dict.fromkeys((r['geometry'], r['L']) for r in records):
        group = [r for r in records if (r['geometry'], r['L']) == (geometry, size)]
        evaluated = [r for r in group if r['status'] == 'evaluated']
        row = dict(geometry=geometry, L=size, inputs=len(group), evaluated=len(evaluated),
                   status_counts=dict(Counter(r['status'] for r in group)),
                   target_atoms=evaluated[0]['target_atoms'] if evaluated else None)
        for field in ('sequential_serial_s', 'sequential_total_est_s', 'tetris_travel_s',
                      'tetris_total_est_s', 'starting_overhead_s',
                      'moving_batches', 'sequential_moved_atoms',
                      'speedup_travel', 'speedup_total'):
            row[field] = statistics([r[field] for r in evaluated if r[field] is not None])
        rows.append(row)
    return rows


def main():
    """读取源归档，按论文 §III 常数换算时间，保存逐输入与汇总结果。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'results/tetris-20261027/metrics.json')
    for name, default in MODEL_DEFAULTS.items():
        parser.add_argument(f'--{name.replace("_", "-")}', type=float, default=default)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    params = {name: getattr(args, name) for name in MODEL_DEFAULTS}
    if not all(math.isfinite(v) and v > 0 for v in params.values()):
        parser.error('timing constants must be positive and finite')
    archive = args.output.with_name('timing.jsonl.gz')
    if args.output.exists() or archive.exists():
        parser.error('Choose a new output directory; previous results are retained')
    source_bytes = args.source.read_bytes()
    source = json.loads(source_bytes)
    cases_path = args.source.parent / source['cases_archive']
    old_records = {row['case']: row for row in source['records']}
    records = []
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(cases_path, 'rt', encoding='utf-8') as inputs, gzip.open(archive, 'xt', encoding='utf-8') as out:
        for line in inputs:
            case = json.loads(line)
            old = old_records[case['case']]
            row = {field: old[field] for field in ('case', 'geometry', 'L', 'trial', 'source_atoms',
                                                   'target_atoms', 'archive_line')}
            if case['tetris']['status'] == 'planned':
                row.update(status='evaluated', **case_timing(case, **params))
            else:
                row.update(status=case['tetris']['status'], reason=case['tetris']['reason'])
            records.append(row)
            out.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + '\n')
    summary = summarize(records)
    scaling = {geometry: {'total': fit_scaling([r for r in summary if r['geometry'] == geometry],
                                                'tetris_total_est_s'),
                          'travel': fit_scaling([r for r in summary if r['geometry'] == geometry],
                                                'tetris_travel_s')}
               for geometry in dict.fromkeys(r['geometry'] for r in summary)}
    result = dict(paper=source['paper'],
        paper_version='arXiv:2210.10364v2 (2023-05-12), III 30 us/site, 35 us transfer, '
                      'tau_cam 835(5) us, 37.1(1) us per pixel row; Fig.6 total-time scaling',
        paper_reproduced=False,
        scope='Timing comparison of saved Tetris plans vs sequential serial moves under paper constants',
        source=dict(metrics_path=os.path.relpath(args.source, args.output.parent),
            metrics_sha256=hashlib.sha256(source_bytes).hexdigest(),
            cases_path=os.path.relpath(cases_path, args.output.parent),
            cases_sha256=hashlib.sha256(cases_path.read_bytes()).hexdigest(), upstream=source['upstream']),
        model=dict(unit='seconds', **params,
            time_source='arXiv:2210.10364v2 III; starting overhead is an upper-style sum without pipeline overlap'),
        limitations=['Timing is a software conversion of saved plans, not FPGA measurement.',
            'Starting overhead sums camera latency and pixel-row transfers; decoder/algorithm/waveform overlap and small terms are not modeled.',
            'One 35 us transfer per moving batch is a local single-sided convention.',
            'Speedup denominators use the same-input SciPy assignment; the sequential baseline has no collision scheduling.',
            'No atom loss, tweezer ramp waveform or hardware success probability is inferred.'],
        scaling=scaling, timing_archive=archive.name,
        timing_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
        records=records, summary=summary)
    with args.output.open('x') as out:
        json.dump(result, out, ensure_ascii=False, indent=2, allow_nan=False)
        out.write('\n')
    for row in summary:
        print(json.dumps(row, ensure_ascii=False))
    print(json.dumps({'scaling': scaling}, ensure_ascii=False))


if __name__ == '__main__':
    main()
