"""Fig. 5c. Are differences between paired training seeds resolved by the counts?"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.stats import chi2

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'.deps/sivak-match'))

from sivak_endpoints import OUTPUT as ENDPOINTS
from sivak_scaling import write_csv
from sivak_size_analysis import TIMES, fit
from sivak_static import per_cycle
from sivak_windows import DISTANCES, RUNS, aligned, estimates, observations, paper_data

OUT = ENDPOINTS.parent/'rl-qec-dispersion-20261214'
SEED = 20261214
WINDOWS = {'full': TIMES > 0, 'omit_220': TIMES > 220, 'omit_330': TIMES < 330}


def paired(a):
    """Average A and B for each of the four independent seeds."""
    return a.reshape(2, 4).mean(axis=0)


def speeds(k, n, h, total, d):
    """Fit 100γ using all 12 centres. The last axis includes both outside epochs."""
    q = (per_cycle(h/total)/per_cycle(k/n))**(2/(d+1))
    return fit(q[..., None, :], WINDOWS['full'], 'caption')[..., 0]


def components(k, n, h, total, d):
    """Delta method at fixed centres. Only the ideal count is shared."""
    def slopes(count, ideal):
        """Vary failure counts with the original shot budgets held fixed."""
        return speeds(count, n, ideal, total, d)

    step = np.eye(k.shape[-1])[:, None, :]*.05
    grad = (slopes(k+step, h)-slopes(k-step, h))/.1
    variance = (grad.T**2*k*(1-k/n)).sum(-1)
    shift = (slopes(k, h+.05)-slopes(k, h-.05))/.1*np.sqrt(h*(1-h/total))
    v = paired(variance)/2  # variance of the mean of independent policy measurements
    a = paired(shift)
    y = paired(slopes(k, h))
    cov = np.diag(v) + np.outer(a, a)
    # Three contrasts to seed 4, with no restriction on the amplitude of the gaps.
    contrast = np.eye(4)[:3]-np.eye(4)[3]
    delta = contrast @ y
    q = delta @ np.linalg.solve(contrast @ cov @ contrast.T, delta)
    return dict(d=d, **{f'r{i+1}': x for i, x in enumerate(y)}, mean=y.mean(),
                observed_sd=y.std(ddof=1), measurement_sd=np.sqrt(v.mean()+a.var(ddof=1)),
                spread_policy_var=v.mean(), spread_ideal_var=a.var(ddof=1),
                mean_policy_var=v.mean()/4, mean_ideal_var=a.mean()**2,
                speed_chi2=q, speed_p=chi2.sf(q, 3))


def redistribute(rng, k, n, draws):
    """For each sensitivity and time, condition on total failures across four seeds."""
    failures = k.sum(axis=1)
    remaining = n.sum(axis=1)
    cells = []
    for budget in n[:, :-1, :].transpose(1, 0, 2):
        count = rng.hypergeometric(failures, remaining-failures, budget,
                                   size=(draws, *budget.shape))
        cells.append(count)
        failures = failures-count
        remaining = remaining-budget
    return np.stack([*cells, failures], axis=2)


def conditional(k, n, h, total, d, paper, draws=50_000):
    """Whole-curve equality within A/B. Condition also on passing the original screen."""
    rng = np.random.default_rng(SEED+d)
    hits, trials = (a.reshape(2, 4, -1) for a in (k, n))
    prob = hits.sum(1, keepdims=True)/trials.sum(1, keepdims=True)
    expected = trials*prob

    def stats(a):
        """Pearson statistic across both environments and spread of the four paired rates."""
        pearson = ((a-expected)**2/(expected*(1-prob))).sum((-1, -2, -3))
        rates = speeds(a, trials, h, total, d).mean(axis=-2)
        return pearson, rates.std(axis=-1, ddof=1)

    obs = stats(hits)
    valid, tail = 0, np.zeros(2, dtype=int)
    for start in range(0, draws, 500):
        size = min(500, draws-start)
        a = redistribute(rng, hits, trials, size)
        counts = a.reshape(size, len(RUNS), 1, -1)
        _, _, mask = aligned((counts, n[:, None], np.array([h]), np.array([total])),
                             paper[None], (d,))
        keep = mask.all(axis=(-3, -2, -1))
        valid += int(keep.sum())
        if keep.any():
            tail += [np.count_nonzero(x >= ref) for x, ref in zip(stats(a[keep]), obs)]
    if not valid:
        raise ValueError('No complete conditional windows')
    return dict(d=d, seed=SEED+d, draws=draws, complete=valid, pearson=obs[0],
                curve_tail=int(tail[0]), curve_p=(tail[0]+1)/(valid+1),
                observed_sd=obs[1], sd_tail=int(tail[1]), sd_p=(tail[1]+1)/(valid+1))


def change(values):
    """Percent change from d=13 to d=15 along the final distance axis."""
    return 100*(values[..., -1]/values[..., -2]-1)


def omissions(rows):
    """Drop both sensitivity runs of one seed at just one of the two distances."""
    means = np.array([row['mean'] for row in rows])
    for j in (1, 2):
        r = rows[j]
        for i in range(1, 5):
            subset = means.copy()
            subset[j] = (4*means[j]-r[f'r{i}'])/3
            yield dict(omitted_d=r['d'], omitted_seed=i, d13=subset[1], d15=subset[2],
                       change_pct=change(subset), shift_pp=change(subset)-change(means))


def contrast_errors(rows):
    """Propagate independent distance means into the percent change, by error source."""
    a, b = rows[-2:]
    dr = 100/a['mean']
    dl = -dr*b['mean']/a['mean']
    v = {key: dl**2*a[key]+dr**2*b[key] for key in ('mean_ideal_var', 'mean_policy_var')}
    return dict(ideal_se_pp=np.sqrt(v['mean_ideal_var']), policy_se_pp=np.sqrt(v['mean_policy_var']),
                combined_se_pp=np.sqrt(sum(v.values())), ideal_share=v['mean_ideal_var']/sum(v.values()))


def paired_windows(obs, paper, draws=10_000):
    """Same binomial draws as the endpoint study. Subtract within each draw."""
    rng = np.random.default_rng(SEED)
    k, n, h, total = obs
    samples, accepted = [], []
    for start in range(0, draws, 250):
        size = min(250, draws-start)
        hits = rng.binomial(n, k/n, (size, *k.shape))
        ideal = rng.binomial(total, h/total, (size, len(h)))
        q, _, mask = aligned((hits, n, ideal, total), paper, DISTANCES)
        accepted.append(mask[:, 0, 0, :])
        batch = np.full((size, len(WINDOWS)), np.nan)
        for j, window in enumerate(WINDOWS.values()):
            selected = mask & window
            keep = selected.sum(axis=(-3, -2, -1)) >= 5
            slopes = fit(q[keep, 1:], selected[keep], 'caption')[..., :-1]
            batch[keep, j] = change(((slopes[:, :4]+slopes[:, 4:])/2).mean(axis=1))
        samples.append(batch)
    data, centres = np.concatenate(samples), np.concatenate(accepted)
    # The original interval only requires the main window to pass. Compare shifts
    # on the common subset where all three windows have at least five centres.
    for group, keep in [('primary', np.isfinite(data[:, 0])),
                        ('reselected', np.isfinite(data).all(axis=1)), ('complete', centres.all(axis=1))]:
        x = data[keep]
        if not len(x):
            raise ValueError(f'No valid draws for {group}')
        for j, label in enumerate(('full',) if group == 'primary' else WINDOWS):
            lo, mid, hi = np.quantile(x[:, j], [.025, .5, .975])
            left, centre, right = np.quantile(x[:, j]-x[:, 0], [.025, .5, .975])
            # In some draws the shared screen has already removed the endpoint.
            missing = int((~centres[keep][:, ~WINDOWS[label]]).sum())
            yield dict(group=group, window=label, draws=draws, retained=len(x), low_pct=lo,
                       median_pct=mid, high_pct=hi, shift_low_pp=left, shift_median_pp=centre,
                       shift_high_pp=right, endpoint_already_missing=missing,
                       opposite_sign=int((x[:, j]*x[:, 0] < 0).sum()))


def plot(rows, omitted, main, path):
    """Show measurement and observed spread alongside all eight leave-one-out results."""
    import matplotlib.pyplot as plt
    from matplotlib.font_manager import get_font_names

    font = next((f for f in ('PingFang SC', 'Noto Sans CJK SC', 'Hiragino Sans GB',
                             'Microsoft YaHei') if f in get_font_names()), 'sans-serif')
    ink, muted, blue, teal, gold = '#152f45', '#496376', '#296596', '#008374', '#a55409'
    plt.rcParams.update({'font.family': font, 'text.color': ink, 'axes.labelcolor': muted,
                         'xtick.color': muted, 'ytick.color': muted, 'axes.unicode_minus': False})
    fig, (left, right) = plt.subplots(1, 2, figsize=(12.6, 6.1), width_ratios=(1, 1.18))
    fig.subplots_adjust(left=.071, right=.977, top=.73, bottom=.2, wspace=.36)
    fig.text(.04, .91, '图 5c    现有测量能分清训练种子之间的差别吗？', fontsize=19, weight=600)
    fig.text(.04, .838, '第 220–330 轮，按式 (8) 拟合。每个码距有 4 个独立训练种子，'
             '每个种子先在两套门灵敏度下取平均。', fontsize=12, color=muted)
    for ax in (left, right):
        ax.set_axisbelow(True)
        ax.tick_params(length=0, pad=6)
        ax.spines[:].set_visible(False)
    left.set_title('种子间的学习速度标准差', loc='left', pad=13, weight=600)
    left.grid(axis='y', color='#e4eaef')
    x = np.arange(len(rows))
    left.set_xticks(x, [f"码距 {r['d']}" for r in rows])
    left.set_ylim(0, .083)
    for offset, key, label, color in [(-.18, 'observed_sd', '实际观测', blue),
                                      (.18, 'measurement_sd', '仅测量波动的估计', teal)]:
        bars = left.bar(x+offset, [r[key] for r in rows], .33, label=label, color=color)
        left.bar_label(bars, fmt='%.3f', padding=4, fontsize=10)
    left.legend(loc='upper left', ncol=2, frameon=False, handlelength=1)
    right.set_title('码距 13 增至 15 时的速度变化（%）', loc='left', pad=13, weight=600)
    right.axvline(0, color=muted, linewidth=1)
    right.grid(axis='x', color='#e4eaef')
    right.set_xlim(-6.5, 4.35)
    right.set_ylim(9.65, -.65)
    right.axhspan(1.5, 5.5, color='#eef4f8', zorder=-2)
    labels = ['原图重算', '本地全部']+[f"码距 {r['omitted_d']} 去掉种子 {r['omitted_seed']}" for r in omitted]
    right.set_yticks(range(len(labels)), labels)
    for j, v in enumerate([main['paper_pct'], main['local_pct'], *[r['change_pct'] for r in omitted]]):
        color = [ink, blue][j] if j < 2 else (teal if j < 6 else gold)
        right.plot(v, j, 'D' if j < 2 else 'o', color=color, ms=6)
        right.text(v+.23, j, f'{v:+.2f}', va='center', color=color, fontsize=10)
    fig.text(.04, .065, '左图使用 100γ 的单位，按固定轮次估算测量方差后开方。'
             '右图每次只在一个码距去掉一对训练，其余数据保持不变。', fontsize=11, color=muted)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def analyze(output, path=ENDPOINTS/'counts.csv'):
    """Recompute the paper comparison and its diagnostics from pooled counts."""
    obs = observations(path)
    paper, scatter = paper_data(DISTANCES)
    q, _, mask = aligned(obs, paper, DISTANCES)
    if not mask.all():
        raise ValueError('Expected twelve common centres')
    results = {}
    for method in ('caption', 'reciprocal', 'log_gap'):
        fitset = estimates(q, mask, method, scatter)
        ref, local = fitset['reference'], fitset['all']
        results[method] = dict(paper=ref.tolist(), local=local.tolist(),
                               difference=(local-ref).tolist(), paper_pct=change(ref),
                               local_pct=change(local), delta_pp=change(local)-change(ref))
    k, n, h, total = obs
    rows, tests = [], []
    for j, d in enumerate(DISTANCES):
        args = k[:, j], n[:, j], h[j], total[j], d
        rows.append(components(*args))
        tests.append(conditional(*args, paper[j]))
    summary = dict(distances=DISTANCES, centres=TIMES.tolist(), fits=results,
                   measurement=contrast_errors(rows), resampling_seed=SEED,
                   new_training=0, new_memory_shots=0, paper_reproduced=False)
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output/'seeds.csv', rows)
    write_csv(output/'conditional.csv', tests)
    omitted = list(omissions(rows))
    write_csv(output/'omit.csv', omitted)
    write_csv(output/'windows.csv', list(paired_windows(obs, paper)))
    plot(rows, omitted, results['caption'], output/'dispersion.png')
    (output/'metrics.json').write_text(json.dumps(summary, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUT)
    path = parser.parse_args().output
    analyze(path.parent if path.name == 'metrics.json' else path)
