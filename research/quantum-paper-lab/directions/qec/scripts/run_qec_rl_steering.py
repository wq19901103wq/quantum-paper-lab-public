"""RL 控制量子纠错的 Qiskit 漂移对照（固定熵系数）。

按图 S8 预算复用一组历史轨迹，其他五组采用同一损失实现。
用 qec-rl-lab 独立环境运行 --cell PERIOD SEED，最后用 --collect。
--output 指定新目录内的汇总文件，新轨迹放在同级 runs/。
仅汇总探测事件及归一化收益。一个熵系数不能确定图 5a 的临界频率。
"""
import argparse
import hashlib
import json
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'third_party/qec-rl-lab'
sys.path.insert(0, str(LAB))
sys.path.insert(0, str(LAB / 'src'))

PERIODS = (1000, 150, 75)
SEEDS = (17, 29)
ENTROPY = 0.01


def trajectory(output, period, seed, train=False):
    """只读随仓轨迹。新组沿用历史损失，汇总时禁止隐式重训。"""
    from paper_aligned import frequency as freq
    freq.validate_archive(LAB)
    bundled = (period, seed) == (1000, 17)
    name = f'period{period}-seed{seed}'
    directory = (LAB / 'examples/recordings/paper_aligned_runs/entropy0.01-seed17'
                 if bundled else output.parent / 'runs' / name)
    complete = directory / 'complete.json'
    if train and not bundled and not complete.exists():
        freq.run_one(directory, seed, ENTROPY, replace(freq.Config(), period=period),
                     policy_class=freq.FrequencyPolicy)
    if not complete.is_file():
        raise FileNotFoundError(complete)
    meta = json.loads((directory / 'metadata.json').read_text())
    freq.validate_metadata(meta, period, ENTROPY, seed)
    # The upstream validator assumes *all* period-1000 cells are historical.
    if period == 1000 and not bundled:
        override = meta.get('policy_override', {})
        digest = hashlib.sha256((LAB / 'paper_aligned/frequency_policy.py').read_bytes()).hexdigest()
        if override.get('name') != 'FrequencyPolicy' or override.get('sha256') != digest:
            raise ValueError(f'{name} does not use the pinned historical policy')
    return name, directory


def run_single_cell(output, period, seed):
    """在独立进程中运行或复用一组，打印累计收益。"""
    from paper_aligned.cumulative import summarize_run
    from paper_benchmark.model import FastMemory
    name, directory = trajectory(output, period, seed, train=True)
    summary, _, _ = summarize_run(directory, FastMemory())
    improvement = summary['normalized_improvement']['sampled_observed']
    print(json.dumps(dict(cell=name, normalized_improvement=improvement,
                          edr=summary['edr']['sampled_observed'],
                          train_qec_cycles=summary['train_qec_cycles'])), flush=True)


def collect(output):
    """收集 6 个 cell（含随仓冻结运行）的汇总并写出 metrics.json。"""
    from paper_aligned.cumulative import summarize_run
    from paper_benchmark.model import FastMemory
    started = time.perf_counter()
    runs = dict(trajectory(output, period, seed) for period in PERIODS for seed in SEEDS)
    memory = FastMemory()
    cells = {name: summarize_run(directory, memory)[0] for name, directory in runs.items()}
    result = dict(
        paper='https://arxiv.org/abs/2511.08493',
        paper_version='Nature 655, 879-884 (2026), Fig 5a real-time steering '
                      'critical drift frequency ~1/150 epochs',
        paper_reproduced=False,
        scope='Formal drift-frequency comparison using the integrated '
              'qec-rl-lab (pinned third_party) at the disclosed full budget',
        lab_revision='third_party/qec-rl-lab at 1be3efa',
        policy='Historical losses via FrequencyPolicy for all new trajectories',
        grid=dict(periods=list(PERIODS), seeds=list(SEEDS), entropy=ENTROPY,
                  epochs=1000, candidates=50, cycles_per_candidate=36000,
                  budget_cycles_per_run=1_800_000_000),
        primary_metric='normalized_improvement of sampled observed events: '
                       '(sampled - fixed) / (oracle - fixed); >0 means RL '
                       'steering beats the fixed policy (paper Fig 5a level 0)',
        cells={name: dict(normalized_improvement=cell['normalized_improvement'],
                          edr=cell['edr'],
                          relative_reduction=cell['relative_reduction_vs_fixed'],
                          train_qec_cycles=cell['train_qec_cycles'])
               for name, cell in sorted(cells.items())},
        per_run_records='runs',
        bundled='period1000-seed17 from qec-rl-lab/examples/recordings',
        interpretation='Periods 1000, 150 and 75 correspond to frequencies '
                       'below, near and above the simulated Fig. 5a threshold. '
                       'Each result describes only the tested entropy coefficient.',
        elapsed_seconds=time.perf_counter() - started,
        limitations=['Independent Qiskit d=3 reconstruction with a quadratic '
                     'control landscape. A single entropy coefficient cannot '
                     'locate the threshold over the full Stim response surface.'])
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x') as out:
        json.dump(result, out, ensure_ascii=False, indent=2, allow_nan=False)
        out.write('\n')
    print(json.dumps({'status': 'done',
                      'elapsed': result['elapsed_seconds']}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cell', type=int, nargs=2, metavar=('PERIOD', 'SEED'),
                        help='运行单个 (周期, seed) cell 后退出（独立进程模式）')
    parser.add_argument('--collect', action='store_true',
                        help='收集全部 cell 写出 metrics.json')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if bool(args.cell) == args.collect:
        parser.error('Specify exactly one of --cell PERIOD SEED or --collect')
    if args.output.resolve().is_relative_to(ROOT / 'results/qec-rl-steering-20261028'):
        parser.error('Choose a new directory outside the historical archive')
    if args.output.exists():
        parser.error('Choose a new output file; previous results are retained')
    if args.cell:
        if args.cell[0] not in PERIODS or args.cell[1] not in SEEDS:
            parser.error(f'Expected period in {PERIODS} and seed in {SEEDS}')
        run_single_cell(args.output, *args.cell)
    else:
        collect(args.output)


if __name__ == '__main__':
    main()
