"""从归档指标绘制推荐点的无噪声得分曲线；不重跑搜索、不拟合数据。"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def main():
    """读取 metrics.json，输出同名 PNG/PDF；曲线为重复均值而非最优 oracle。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('metrics', type=Path)
    parser.add_argument('--output', type=Path, required=True, help='New path stem, without suffix')
    args = parser.parse_args()
    targets = [args.output.with_suffix(suffix) for suffix in ('.png', '.pdf')]
    if any(path.exists() for path in targets):
        parser.error('Choose a fresh output stem')
    data = json.loads(args.metrics.read_text())
    dims, noises = data['config']['dimensions'], data['config']['noise_levels']
    names = dict(random='Random', simplex='Nelder–Mead',
                 differential_evolution='DE', cma_es='CMA-ES',
                 particle_swarm='PSO', bayesian_ei='Library EI (local profile)')
    fig, axes = plt.subplots(len(dims), len(noises), figsize=(11, 7),
                             sharex=True, sharey=True, squeeze=False)
    for i, dimension in enumerate(dims):
        for j, noise in enumerate(noises):
            ax = axes[i, j]
            for row in data['summaries']:
                if (row['dimension'], row['noise']) != (dimension, noise):
                    continue
                curve = row['recommendation_curve_mean']
                ax.plot(range(1, len(curve)+1), curve, linewidth=1.7,
                        label=names[row['method']])
            ax.set_title(f'{dimension} dimensions · noise std / scale = {noise:g}')
            ax.grid(alpha=0.2)
            ax.spines[['top', 'right']].set_visible(False)
            if i == len(dims)-1:
                ax.set_xlabel('Objective evaluations (initialization included)')
            if j == 0:
                ax.set_ylabel('True recommendation score\n(N / scale)')
    handles, labels = axes[0, 0].get_legend_handles_labels()
    repeats = data['config']['repeats']
    fig.suptitle(f'Independent synthetic benchmark · mean of {repeats} landscapes', fontsize=15, y=0.99)
    fig.legend(handles, labels, loc='upper center', bbox_to_anchor=(0.5, 0.95),
               ncol=3, frameon=False)
    fig.text(0.5, 0.01, 'Selection uses noisy observations; true scores are evaluated only afterward. '
             'Not a cold-atom experiment reproduction.', ha='center', fontsize=9)
    fig.tight_layout(rect=(0, 0.035, 1, 0.86))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    for path in targets:
        fig.savefig(path, dpi=180)
    plt.close(fig)


if __name__ == '__main__':
    main()
