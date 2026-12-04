"""RL 控制量子纠错的正式对照实验（arXiv:2511.08493 Fig 5a 口径）。

用归入的 qec-rl-lab（third_party，钉版本）组件跑漂移频率对照网格：
周期 {1000, 150, 75}（覆盖论文 ~1/150 epoch 临界频率两侧）、熵 0.01、
seed {17, 29}，共 6 个 1000-epoch 全文预算运行；每个运行按
cumulative.summarize_run 计算归一化改进（采样观测事件相对固定基线与
oracle 的比值）与 LER。输出 runs/ 下为实验室原生记录，metrics.json
为汇总与论文临界频率结论的对照。

须用实验室 venv 解释器运行（依赖 qiskit/torch/numpy2，与本方向 .venv
不兼容）：

third_party/qec-rl-lab/.venv/bin/python scripts/run_qec_rl_steering.py \
  --output results/qec-rl-steering-20261028/metrics.json
"""
import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'third_party/qec-rl-lab'
sys.path.insert(0, str(LAB))

PERIODS = (1000, 150, 75)
SEEDS = (17, 29)
ENTROPY = 0.01


def run_cell(period, seed):
    """单个 (周期, seed) 的全文预算运行 + 汇总；返回 (名称, 汇总)。"""
    from paper_aligned.cumulative import summarize_run
    from paper_aligned.run import Config, run_one
    from paper_benchmark.model import FastMemory
    bundled = LAB / 'examples/recordings/paper_aligned_runs' \
        / f'entropy{ENTROPY:g}-seed{seed}'
    if period == 1000 and bundled.exists():
        output = bundled  # 随仓冻结的全文预算运行，直接复用
    else:
        output = ROOT / 'results/qec-rl-steering-20261028' / 'runs' \
            / f'period{period}-seed{seed}'
        config = replace(Config(), period=period)
        run_one(output, seed=seed, entropy=ENTROPY, config=config)
    summary, curves, manifest = summarize_run(output, FastMemory())
    return f'period{period}-seed{seed}', output, summary


def run_single_cell(period, seed):
    """单 cell 模式：独立进程运行（规避 spawn 子进程中 Aer/OMP 崩溃）。"""
    name, output, summary = run_cell(period, seed)
    improvement = summary['normalized_improvement']['sampled_observed']
    print(json.dumps(dict(cell=name, normalized_improvement=improvement,
                          edr=summary['edr']['sampled_observed'],
                          train_qec_cycles=summary['train_qec_cycles'])), flush=True)


def collect(output):
    """收集 6 个 cell（含随仓冻结运行）的汇总并写出 metrics.json。"""
    from paper_aligned.cumulative import summarize_run
    from paper_benchmark.model import FastMemory
    started = time.perf_counter()
    cells = {}
    for period in PERIODS:
        for seed in SEEDS:
            bundled = LAB / 'examples/recordings/paper_aligned_runs' \
                / f'entropy{ENTROPY:g}-seed{seed}'
            directory = bundled if (period == 1000 and bundled.exists()) else \
                ROOT / 'results/qec-rl-steering-20261028/runs' / f'period{period}-seed{seed}'
            summary, curves, manifest = summarize_run(directory, FastMemory())
            cells[f'period{period}-seed{seed}'] = summary
    result = dict(
        paper='https://arxiv.org/abs/2511.08493',
        paper_version='Nature 655, 879-884 (2026), Fig 5a real-time steering '
                      'critical drift frequency ~1/150 epochs',
        paper_reproduced=False,
        scope='Formal drift-frequency comparison using the integrated '
              'qec-rl-lab (pinned third_party) at the disclosed full budget',
        lab_revision='submodule third_party/qec-rl-lab pinned at 1be3efa',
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
        per_run_records='results/qec-rl-steering-20261028/runs',
        interpretation='Periods 1000 and 150 sit below, 75 above the reported '
                       '~1/150 critical frequency: improvement should be '
                       'positive for the former and collapse for the latter.',
        elapsed_seconds=time.perf_counter() - started,
        limitations=['Independent lab model (Qiskit d=3 reconstruction, '
                     'quadratic control landscape), not the Willow device; '
                     'EDR/LER absolute values are not comparable to the '
                     'experiment, only the critical-frequency behavior.'])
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
    if args.cell:
        run_single_cell(*args.cell)
        return
    if not args.collect:
        parser.error('Specify --cell PERIOD SEED or --collect')
    if args.output.exists():
        parser.error('Choose a new output file; previous results are retained')
    collect(args.output)


if __name__ == '__main__':
    main()
