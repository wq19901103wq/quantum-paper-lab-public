"""直接分析已归档 Tetris 计划：连续间距、多余原子阻挡与仅运动段时间。

不重抽输入，不调用上游规划器或 SciPy 分配器。保留全部输入和原有失败状态，
输出逐批身份/时间/间距与两种清除条件的比较；旧计划和结果保持原样。
"""
import argparse
from collections import Counter
import gzip
import hashlib
import json
import math
import os
from pathlib import Path

from run_tetris import statistics
from tetris_transport import analyze_transport

ROOT = Path(__file__).resolve().parents[1]


def summarize(records):
    """逐几何/规模汇总两种条件；未规划输入仍留在分母及失败状态中。"""
    rows = []
    for geometry, size in dict.fromkeys((r['geometry'], r['L']) for r in records):
        group = [r for r in records if (r['geometry'], r['L']) == (geometry, size)]
        evaluated = [r for r in group if r['status'] == 'evaluated']
        row = dict(geometry=geometry, L=size, inputs=len(group), evaluated=len(evaluated),
                   status_counts=dict(Counter(r['status'] for r in group)))
        for field in ('selected_zero_clearance', 'retained_surplus_zero_clearance',
                      'precleared_geometry_ok', 'retained_surplus_geometry_ok'):
            row[field] = sum(r[field] for r in evaluated)
        for field in ('selected_minimum_clearance_grid', 'surplus_minimum_clearance_grid',
                      'surplus_atoms', 'contact_surplus_atoms', 'below_clearance_surplus_atoms',
                      'travel_only_us'):
            row[field] = statistics([r[field] for r in evaluated if r[field] is not None])
        rows.append(row)
    return rows


def main():
    """读取源 metrics 与逐输入计划，在新目录保存后处理结果、源哈希及模型条件。

    --minimum-clearance 单位为格点；--site-time-us 只换算运动段时间，绝不是
    重排总时间。固定归档中每行计划与 case 对应，结果通过 archive_line 引用。
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'results/tetris-20261027/metrics.json')
    parser.add_argument('--minimum-clearance', type=float, default=1.)
    parser.add_argument('--site-time-us', type=float, default=30.)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not all(math.isfinite(v) and v > 0 for v in (args.minimum_clearance, args.site_time_us)):
        parser.error('clearance and travel time must be positive and finite')
    archive = args.output.with_name('transport.jsonl.gz')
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
                measured, detail = analyze_transport(case, args.minimum_clearance, args.site_time_us)
                row.update(measured)
            else:
                row.update(status=case['tetris']['status'], reason=case['tetris']['reason'])
                detail = {}
            records.append(row)
            out.write(json.dumps(dict(**row, transport=detail), ensure_ascii=False, allow_nan=False) + '\n')
            if len(records) % 100 == 0:
                print(f'{len(records)} archived inputs analyzed; no planner called', flush=True)
    result = dict(paper=source['paper'],
        paper_version='arXiv:2210.10364v2 (2023-05-12), II.3 batch ordering and III adjacent-site travel time',
        paper_reproduced=False,
        scope='Continuous batch geometry on saved Tetris plans under retained and precleared surplus conditions',
        source=dict(metrics_path=os.path.relpath(args.source, args.output.parent),
            metrics_sha256=hashlib.sha256(source_bytes).hexdigest(),
            cases_path=os.path.relpath(cases_path, args.output.parent),
            cases_sha256=hashlib.sha256(cases_path.read_bytes()).hexdigest(), upstream=source['upstream']),
        model=dict(unit='lattice spacing', minimum_clearance_grid=args.minimum_clearance,
            motion='sequential batches; synchronous linear interpolation within each batch; others stationary',
            surplus_conditions=['retained at initial sites', 'assumed removed before all transport'],
            preclear_duration_us=None, site_time_us=args.site_time_us,
            time_source='arXiv:2210.10364v2 III, 30 us between adjacent sites; travel component only',
            numerical_tolerance_squared_grid=1e-12),
        limitations=['Preclear is an explicit software assumption, not a physical removal implementation.',
            'Retained-surplus paths continue counterfactually after contact; no collision response or atom loss.',
            'One-grid clearance is a local geometric criterion, not an experimentally calibrated collision radius.',
            'Travel time excludes transfer ramps (paper 35 us), clearing, imaging, pipeline, DDS and DAC overheads.',
            'No MMH survival coefficients, hardware waveform or physical success probability are inferred.'],
        transport_archive=archive.name, transport_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
        records=records, summary=summarize(records))
    with args.output.open('x') as out:
        json.dump(result, out, ensure_ascii=False, indent=2, allow_nan=False)
        out.write('\n')
    for row in result['summary']:
        print(json.dumps(row, ensure_ascii=False))


if __name__ == '__main__':
    main()
