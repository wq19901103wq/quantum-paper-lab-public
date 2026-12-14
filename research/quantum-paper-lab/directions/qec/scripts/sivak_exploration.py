"""Compare all S8a/b settings, reusing the seed-17 primary trajectories."""
import argparse
import csv
from pathlib import Path

import numpy as np

from sivak_stim import (DIAGNOSTICS, ERS, REFERENCE, diagnose, improvement, paper_curves,
                        trajectory, within_tolerance)


def summarize(directory, primary=REFERENCE.parent):
    paper = paper_curves()
    trace = np.genfromtxt(primary/'diagnostics/s8b_trace.csv', delimiter=',', names=True)
    rows, curves = [], {}
    for er, ref in paper.items():
        target = improvement(ref)
        entropy = trace[trace['er'] == er]
        if not np.array_equal(entropy['start_epoch'], np.arange(25,1000,25)):
            raise ValueError('Incomplete S8b trace')
        curves['paper', er] = (target, entropy['mean_entropy'], ref['mean']-ref['optimal'])
        for name, params in DIAGNOSTICS.items():
            folder = primary if name == 'primary' else directory/name
            a = trajectory(folder/f'T1000_ER{er}.csv')
            r, mean = improvement(a), improvement(a, 'mean')
            binned = a['stochastic'].reshape(20,50).mean(1)/1e6
            mae = np.abs(binned-ref['stochastic']).mean()
            h = a['entropy'][25:].reshape(39,25).mean(1)
            curves[name, er] = (r, h, (a['mean']-a['optimal']).reshape(20,50).mean(1)/1e6)
            rows.append(dict(setting=name, er=er, mu_lr=params.get('mu_lr',.03),
                             sigma_lr=params.get('sigma_lr',.01), beta=er/10*params.get('beta_scale',1),
                             paper_r=target, r=r, delta_r=r-target, mae_million=mae,
                             within_tolerance=within_tolerance(r,target,mae),
                             r_mean=mean, cost=mean-r, r_mean_first=improvement(a[:500],'mean'),
                             r_mean_last=improvement(a[500:],'mean'), entropy_25_49=h[0],
                             entropy_final_100=h[-4:].mean(),
                             entropy_mae=np.abs(h-entropy['mean_entropy']).mean(),
                             reduction_vs_fixed=1-a['stochastic'].sum()/a['fixed'].sum()))
    with (directory/'summary.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    return curves


def plot(curves, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    family = next((f for f in ('PingFang SC', 'Noto Sans CJK SC', 'Microsoft YaHei', 'SimHei')
                   if f in font_manager.get_font_names()), None)
    if family:
        plt.rcParams['font.family'] = ['DejaVu Sans',family]
    fig = plt.figure(figsize=(11,7.7))
    grid = fig.add_gridspec(2,2, top=.82, bottom=.13, left=.09, right=.98, wspace=.24, hspace=.53)
    gain, entropy, lag = fig.add_subplot(grid[0,:]), fig.add_subplot(grid[1,0]), fig.add_subplot(grid[1,1])
    fig.suptitle('探索强度怎样影响纠错收益' if family else 'Exploration and real-time steering',
                 fontsize=19, y=.975)
    labels = (['论文读图', '主扫描', '加快 σ 更新', '熵权重减半', '两项同时改', '减慢 μ 更新'] if family else
              ['Paper', 'Primary', 'Faster sigma', 'Half weight', 'Both', 'Slower mean'])
    colors = ['#151c2e','#0073a1','#c06414','#00836d','#9656a2','#c12d51']
    for j, (name, label, color) in enumerate(zip(['paper',*DIAGNOSTICS], labels, colors)):
        gains = [curves[name, er][0] for er in ERS]
        bars = gain.bar(np.arange(3)+(j-2.5)*.14, gains, width=.128, color=color, label=label)
        gain.bar_label(bars, fmt='%.3f', padding=2, fontsize=8)
        _, h, err = curves[name, .001]
        style = dict(color=color, lw=2.2 if not j else 1.7, ls='--' if not j else '-',
                     zorder=6 if not j else 4)
        entropy.plot(np.arange(37.5,1000,25), h, **style)
        lag.plot(np.arange(25,1000,50), err*100, **style)
    fig.legend(loc='upper center', ncol=6, frameon=False, bbox_to_anchor=(.5,.925))
    gain.axhline(0, color='#334155', lw=1)
    gain.set_xticks(range(3), ['强  0.1','中  0.01','弱  0.001'] if family else ['0.1','0.01','0.001'])
    gain.margins(y=.16)
    gain.set_ylabel('累计净收益 r' if family else 'Net gain r')
    gain.set_title('三档探索的实际收益，正值优于固定校准' if family else 'Net gain over fixed calibration',loc='left')
    entropy.set_title('弱探索下的策略熵，越低表示探索范围越窄' if family else 'Weak exploration · policy entropy',loc='left')
    entropy.set_ylabel('平均微分熵' if family else 'Mean entropy')
    lag.set_title('弱探索下均值策略比理想策略多出的探测事件' if family else 'Weak exploration · mean minus ideal',loc='left')
    lag.set_ylabel('万次 / 轮' if family else '10,000 events / epoch')
    for ax in (gain,entropy,lag):
        ax.grid(axis='y', alpha=.18)
        ax.set_axisbelow(True)
        ax.spines[['top','right']].set_visible(False)
        if ax != gain:
            ax.set_xlim(0,1000)
            ax.set_xlabel('训练轮次' if family else 'Epoch')
    fig.text(.5,.025, '漂移周期 1000 轮，采样种子 17。下排虚线来自图 S8b 和 S8a，左图每 25 轮平均，右图每 50 轮平均。'
             if family else 'Period 1000, seed 17. Dashed curves from S8b and S8a, averaged over 25 and 50 epochs.', ha='center')
    fig.savefig(path, dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--train', action='store_true', help='Run the twelve extra cells in a fresh directory')
    args = parser.parse_args()
    if args.train:
        diagnose(args.directory)
    plot(summarize(args.directory), args.directory/'exploration.png')
