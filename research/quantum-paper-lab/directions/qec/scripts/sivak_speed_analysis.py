"""Fig. 5c at fixed P=30. Compare matched epochs across distances and seeds."""
import argparse
import json
from pathlib import Path
import warnings

import numpy as np

from sivak_scaling import DATA, DISTANCES, read, write_csv
from sivak_speed import EXTENDED, LATE, RESULT, base_seed, late_shots, reuse_late
from sivak_static import BATCH, CYCLES, EPOCHS, SHOTS, per_cycle
from sivak_static_analysis import MIN_COUNT, speed_points
from sivak_threshold import OUTPUT, WINDOW, WINDOW_SHOTS
from sivak_threshold_analysis import extra_samples

DS = np.asarray(DISTANCES)
CENTRES = np.asarray(WINDOW)[1:-1]
AXES = ('caption', 'reciprocal')
PILOT = OUTPUT/'pilot'


def observations(source, repeats=3, *, late=False, extend=False, paired_offset=None, early_only=False):
    """One floor per distance, one count per (replicate, distance, time)."""
    pilot = {d: read(PILOT/f'P30_d{d}', 'evaluation') for d in DISTANCES}
    floor = extra_samples(OUTPUT, {d: a[0] for d, a in pilot.items()})
    # Frozen policies are local checkpoints. The fits only need the CSVs.
    snapshots = any(PILOT.glob('P30_d*/*.npy')) or any(source.glob('r*/P30_d*/*.npy'))
    if not snapshots:
        warnings.warn('CSV-only replay: baseline and ideal gate arrays cannot be checked')
    late = late or extend
    epochs = EXTENDED if extend else LATE if late else WINDOW
    if early_only:
        if late:
            raise ValueError('Early and late windows cannot be combined here')
        epochs = WINDOW[:WINDOW.index(EXTENDED[0])]
    counts = np.empty((repeats, len(DS), len(epochs)), int)
    trials = np.array([[late_shots(d, t) if late else WINDOW_SHOTS.get(d, 2**17)
                        for t in epochs] for d in DISTANCES])
    if paired_offset is not None and not (extend or early_only):
        raise ValueError('Use distinct early and extended windows for the paired counts')
    for index in range(repeats):
        rep = index + int(paired_offset is not None)
        folder = source/f'r{rep}' if rep else PILOT
        for i, d in enumerate(DISTANCES):
            key = base_seed(rep, d)
            path = folder/f'P30_d{d}'
            job = read(path, 'completed')
            log = read(path, 'training')
            if ((job.d, job.P, job.seed, job.epochs, job.candidates, job.shots, job.cycles,
                 job.controls) != (d, 30, key, 500, 40, 4096, 10, 30*(6*d*d-4*d-1))
                    or not np.array_equal(log.epoch, np.arange(EPOCHS))
                    or not np.array_equal(log.seed, key+BATCH*log.epoch)):
                raise ValueError(f'Incompatible training record {path}')
            if snapshots and (log.baseline[0] != np.load(path/'baseline.npy').mean()
                              or not np.array_equal(np.load(path/'rates_-1.npy'),
                                                    np.load(PILOT/path.name/'rates_-1.npy'))):
                raise ValueError(f'Incompatible baseline or ideal policy {path}')
            for j, t in enumerate(epochs):
                seed = key+25_000+t
                if paired_offset is not None:
                    row = read(folder/('late' if late else 'window'), f'd{d}_{t}')
                    seed = key+paired_offset+t
                elif late and not reuse_late(rep, d, t):
                    row = read(source/f'r{rep}'/'late', f'd{d}_{t}')
                    seed = key+40_000+t
                elif not rep and d not in WINDOW_SHOTS:
                    row = pilot[d][pilot[d].epoch == t][0]
                else:
                    row = read(folder/'window', f'd{d}_{t}')
                    if not rep:
                        seed = 74_000_000+10_000*d+t
                if ((row.d, row.P, row.epoch, row.seed, row.shots) != (d, 30, t, seed, trials[i, j])
                        or not 0 <= row.failures < row.shots/2
                        or row.ler != per_cycle(row.failures/row.shots)):
                    raise ValueError(f'Incompatible counts {path}, epoch={t}')
                counts[index, i, j] = row.failures
    k, n = np.array([(floor[d].failures, floor[d].shots) for d in DISTANCES]).T
    return counts, trials, k, n


def reference(epochs=WINDOW):
    paper = read(DATA, 'fig5b')
    q = []
    for d in DISTANCES:
        a = paper[(paper.d == d) & np.isin(paper.epoch, epochs)]
        if not np.array_equal(a.epoch, epochs):
            raise ValueError('Incomplete paper window')
        q.append((a.floor/a.ler)**(2/(d+1)))
    return np.asarray(q)


def trajectories(counts, trials, k, n, paper, *, near=False, distances=DS):
    """Shape (..., paper and repeats, d, t). Share floor draws across repeats."""
    valid = (counts >= MIN_COUNT) & (k[..., None, :, None] >= MIN_COUNT)
    ratio = np.divide(per_cycle(k/n)[..., None, :, None], per_cycle(counts/trials),
                      out=np.ones_like(counts, dtype=float), where=valid)
    q = ratio**(2/(np.asarray(distances)[:, None]+1))
    q = np.concatenate([np.broadcast_to(paper, q[..., :1, :, :].shape), q], axis=-3)
    valid = np.concatenate([np.ones_like(valid[..., :1, :, :]), valid], axis=-3)
    ok = (valid[..., :-2] & valid[..., 1:-1] & valid[..., 2:]
          & (q[..., 1:-1] > (.75 if near else .5)) & (q[..., 1:-1] < 1))
    return q, ok


def coordinates(q, axis, stride=10):
    gap = 1-q if axis == 'caption' else 1/q-1
    return gap[..., 1:-1], (50/stride)*(gap[..., :-2]-gap[..., 2:])


def slopes(x, y, mask):
    """Keep negative velocities. Pool using sums, never average slopes over d."""
    numerator = (mask*x*y).sum(-1)
    denominator = (mask*x*x).sum(-1)
    def pooled(a):
        return np.concatenate([a, a.sum(-1, keepdims=True)], axis=-1)
    return pooled(numerator)/pooled(denominator)


def contrasts(b):
    """Last column is pooled, remaining seven are distances in ascending order."""
    u = (DS-DS.mean())/2
    return np.stack([b[..., -2]/b[..., 0]-1, b[..., :-1]@u/(u@u)], axis=-1)


def support(x, ok):
    """Intersect the trajectory ranges within each draw, preserving the sample mask."""
    low = np.where(ok, x, np.inf).min(-1).max(axis=(-2, -1))
    high = np.where(ok, x, -np.inf).max(-1).min(axis=(-2, -1))
    aligned = ok & (x >= low[..., None, None, None]) & (x <= high[..., None, None, None])
    if low.ndim:
        return low, high, aligned
    if low > high:
        return None, None, aligned
    return float(low), float(high), aligned


def comparisons(q, ok, folder, centres=CENTRES, *, by_progress=False):
    points, rows, trends = [], [], []
    common = ok.all(axis=(0, 1))
    within = ok.all(axis=0)
    low, high, aligned = support(coordinates(q, 'caption')[0], ok)
    for axis in AXES:
        x, y = coordinates(q, axis)
        for r, i, j in np.ndindex(ok.shape):
            take = ok[r, i, j]
            points.append(dict(axis=axis, source=f'r{r-1}' if r else 'paper', d=DS[i],
                               epoch=centres[j], x=x[r,i,j] if take else None,
                               y=y[r,i,j] if take else None, eligible=take,
                               common=common[j], within_d=within[i,j], overlap=aligned[r,i,j]))
        for scope, mask in [('common', common), ('within_d', within), ('overlap', aligned)]:
            if by_progress and scope != 'overlap':
                continue
            num = np.broadcast_to(mask, x.shape).sum(-1)
            if num.min() < 5:
                continue
            b = slopes(x, y, mask)
            ref, local = b[0], b[1:].mean(0)
            for i, d in enumerate([*DISTANCES, 'all']):
                v = b[1:, i]
                rows.append(dict(axis=axis, scope=scope, d=d,
                                 paper_n=int(num[0].sum() if d == 'all' else num[0,i]),
                                 paper=ref[i], r0=v[0], r1=v[1], r2=v[2],
                                 mean=local[i], delta=local[i]-ref[i], relative=local[i]/ref[i]-1,
                                 within_10pct=bool(abs(local[i]/ref[i]-1) <= .1)))
            for j, metric in enumerate(('d15_over_d3_minus_1', 'slope_per_two')):
                values = contrasts(b)[:, j]
                # Ratio of the two means, not mean of the three ratios.
                value = contrasts(local)[j]
                trends.append(dict(axis=axis, scope=scope, metric=metric, paper=values[0],
                                   r0=values[1], r1=values[2], r2=values[3],
                                   local=value, delta=value-values[0]))
    write_csv(folder/'centres.csv', points)
    if rows:
        write_csv(folder/'slopes.csv', rows)
        write_csv(folder/'trends.csv', trends)
    return dict(common_epochs=centres[common].tolist(), within_d=within.sum(-1).tolist(),
                overlap=[low, high], overlap_counts=aligned.sum(-1).tolist(),
                slopes=rows, trends=trends)


def sampling(obs, paper, folder, draws=10_000, seed=20261214, *, near=False, by_progress=False):
    """Conditional evaluation noise. Re-select the matched epochs in each draw."""
    counts, trials, k, n = obs
    rng = np.random.default_rng(seed)
    samples = {axis: [] for axis in AXES}
    retained = np.zeros(paper.shape[-1]-1, int)
    for first in range(0, draws, 500):
        size = min(500, draws-first)
        hits = rng.binomial(trials, counts/trials, (size, *counts.shape))
        floors = rng.binomial(n, k/n, (size, len(n)))
        q, ok = trajectories(hits, trials, floors, n, paper, near=near)
        if by_progress:
            _, _, mask = support(coordinates(q, 'caption')[0], ok)
            number = mask.sum(-1).min(axis=(1, 2))
        else:
            mask = ok.all(axis=(1, 2), keepdims=True)
            number = mask.sum(axis=(1, 2, 3))
        retained += np.bincount(number, minlength=len(retained))
        keep = number >= 5
        for axis in AXES:
            b = slopes(*coordinates(q[keep], axis), mask[keep])
            local = b[:, 1:].mean(1)
            ref = b[:, 0]
            samples[axis].append(np.column_stack([local, local/ref-1, contrasts(local),
                                                  contrasts(local)-contrasts(ref)]))
    rows = []
    names = [f'{kind}_{d}' for kind in ('slope', 'relative') for d in [*DISTANCES, 'all']]
    names += ['d15_over_d3_minus_1', 'slope_per_two', 'endpoint_delta', 'trend_delta']
    valid = int(retained[5:].sum())
    if valid:
        for axis in AXES:
            limits = np.quantile(np.concatenate(samples[axis]), [.025, .50, .975], axis=0)
            for label, (low, mid, high) in zip(names, limits.T):
                rows.append(dict(axis=axis, metric=label, low=low, median=mid, high=high))
        write_csv(folder/'sampling.csv', rows)
    key = 'min_overlap_count_histogram' if by_progress else 'common_epoch_histogram'
    return dict(draws=draws, seed=seed, valid=valid, excluded=draws-valid,
                **{key: retained.tolist()})


def progress_bands(q, ok, folder):
    """Post hoc balance of two broad intervals. Use all time points in the paper."""
    paper = read(DATA, 'fig5b')
    x, y = coordinates(q, 'caption')
    rows = []
    for r in range(len(q)):
        for i, d in enumerate(DISTANCES):
            if r == 0:
                a = paper[paper.d == d]
                _, u, v = np.asarray(speed_points(a, d, a.floor[0], False, a.ler > 0)).T
            else:
                u, v = x[r,i,ok[r,i]], y[r,i,ok[r,i]]
            low, high = (u >= .25) & (u < .375), (u >= .375) & (u < .5)
            # Separate coverage check for the region closer to the optimum.
            # Do not use it to replace missing points in either planned band.
            near = (u > 0) & (u < .25)
            def fit(m, minimum=2):
                return u[m]@v[m]/(u[m]@u[m]) if m.sum() >= minimum else None
            b1, b2 = fit(low), fit(high)
            usable = b1 is not None and b2 is not None and (low | high).sum() >= 5
            rows.append(dict(source=f'r{r-1}' if r else 'paper', d=d,
                             n_low=low.sum(), n_high=high.sum(), low=b1, high=b2,
                             balanced=(b1+b2)/2 if usable else None,
                             n_near=near.sum(), near=fit(near, 5)))
    write_csv(folder/'progress.csv', rows)
    return [f"{row['source']}/d{row['d']}" for row in rows if row['balanced'] is None]


def digitized(common_epochs, folder):
    """Direct fit to panel c, without using the inferred conversion from panel b."""
    c = read(DATA, 'fig5c')
    paired = read(DATA, 'paired')
    shown = c[(c.P == 30) & (c.visible == 1)]
    windows = [('visible', shown), ('inferred_red', shown[shown.x < 2])]
    if len(common_epochs) >= 5:
        windows.append(('common', paired[np.isin(paired.epoch, common_epochs)]))
    rows = []
    for scope, points in windows:
        for d in [*DISTANCES, 'all']:
            a = points if d == 'all' else points[points.d == d]
            if scope == 'common' and d != 'all' and sorted(a.epoch) != list(common_epochs):
                raise ValueError(f'Incomplete Fig. 5c epoch match, d={d}')
            rows.append(dict(scope=scope, d=d, n=len(a), slope=a.x@a.y/(a.x@a.x)))
    write_csv(folder/'fig5c.csv', rows)
    return float(shown.red_slope[0])


def plot(result, folder):
    """Compare at shared epochs only. Plot training variation separately from shot noise."""
    import matplotlib.pyplot as plt

    epochs = result['common_epochs']
    if len(epochs) < 5:
        return
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
    fig.subplots_adjust(left=.077, right=.976, top=.76, bottom=.25, wspace=.20)
    title = f'P = 30 controls per gate    /    {len(epochs)} shared epochs    /    t = '
    times = ', '.join(map(str, epochs))
    if len(epochs) > 7 and np.all(np.diff(epochs) == 10):
        times = f'{epochs[0]} to {epochs[-1]} (step 10)'
    fig.suptitle(title + times, fontsize=11 if len(times) > 34 else 13, fontweight='bold', y=.96)
    limits = read(folder, 'sampling') if result['sampling']['valid'] else []
    for ax, axis, label in zip(axes, AXES, ('Fig. 5 caption   ·   1 − q',
                                           'Fig. 5c points   ·   1/q − 1')):
        rows = [a for a in result['slopes'] if a['axis'] == axis and
                a['scope'] == 'common' and a['d'] != 'all']
        ax.set_title(label, loc='left', fontsize=12, pad=9)
        ax.set_xlabel('Code distance d')
        ax.set_xticks(DS)
        ax.set_axisbelow(True)
        ax.spines[['right', 'top']].set_visible(False)
        ax.grid(axis='y', color='#dee6ee')
        ax.plot(DS, [a['paper'] for a in rows], 's--', color='#a53c24', markersize=5,
                label='Paper, recomputed')
        ax.plot(DS, [a['mean'] for a in rows], 'o-', color='#005b70',
                label='Simulation, mean of 3')
        for j in range(3):
            ax.scatter(DS+.26, [a[f'r{j}'] for a in rows], s=22, color='#6c8497',
                       label='Individual runs' if j == 0 else None)
        bars = [a for a in limits if a.axis == axis and a.metric in {f'slope_{d}' for d in DS}]
        if bars:
            ax.vlines(DS, [a.low for a in bars], [a.high for a in bars], color='#42acb0',
                      linewidth=3, label='95% range, evaluation only')
    axes[0].set_ylabel('Fitted slope (100 × rate per epoch)')
    fig.legend(*axes[0].get_legend_handles_labels(), loc='lower center', ncol=4,
               frameon=False, bbox_to_anchor=(.5, .025))
    fig.savefig(folder/'comparison.png', dpi=165)
    plt.close(fig)

    # Panel c gives individual velocities, not just a pooled coefficient.
    # In the lower left use the original vector points, not 5b re-expressed.
    points, direct = read(folder, 'centres'), read(DATA, 'paired')
    direct = direct[np.isin(direct.epoch, epochs)]
    fig, axes = plt.subplots(2, 2, figsize=(10, 7), sharex='row', sharey='row')
    fig.subplots_adjust(left=.09, right=.97, top=.86, bottom=.15, wspace=.09, hspace=.36)
    fig.suptitle('P = 30    /    shared epochs   ' + times,
                 y=.973, fontsize=13, fontweight='bold')
    axes[0, 0].set_title('Paper   ·   Fig. 5b recomputed', pad=9)
    axes[1, 0].set_title('Paper   ·   Fig. 5c points', pad=9)
    colors = plt.cm.viridis(np.linspace(.04, .89, len(DS)))
    fits = []
    for i, axis in enumerate(AXES):
        same = points[(points.axis == axis) & points.common]
        paper = direct if i else same[same.source == 'paper']
        local = same[same.source != 'paper']
        top = max(local.x.max(), paper.x.max())*1.06
        for source in ['paper', 'r0', 'r1', 'r2']:
            a = paper if source == 'paper' else local[local.source == source]
            slope = a.x@a.y/(a.x@a.x)
            fits.append(dict(axis=axis, source=source, n=len(a), slope=slope,
                             rms_residual=np.sqrt(np.mean((a.y-slope*a.x)**2))))
        b = np.mean([r['slope'] for r in fits[-3:]])
        axes[i, 1].set_title('Simulation   ·   3 runs', pad=9)
        for ax, a, slope in zip(axes[i], [paper, local], [fits[-4]['slope'], b]):
            ax.spines[['right', 'top']].set_visible(False)
            ax.set_axisbelow(True)
            ax.grid(color='#e5ebef', linewidth=.7)
            ax.axhline(0, lw=.7, color='#7c898f')
            ax.plot([0, top], [0, top*slope], '--', lw=1.4, color='#374151')
            for d, color in zip(DS, colors):
                select = a.d == d
                ax.scatter(a.x[select], a.y[select], s=21, color=color,
                           edgecolors='white', linewidths=.3, alpha=.84, label=f'd = {d}')
            ax.set_xlabel('1 − q' if i == 0 else '1/q − 1')
            ax.set_xlim(0, top)
        axes[i, 0].set_ylabel('100 dq/dt' if i == 0 else '−100 d(1/q)/dt')
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc='lower center',
               ncol=len(DS), columnspacing=1.6, handletextpad=.3, frameon=False)
    fig.savefig(folder/'points.png', dpi=155)
    plt.close(fig)
    write_csv(folder/'scatter.csv', fits)


def plot_stages(output, *, extend=False):
    """Compare caption fits on a common scale, by stage or by matching rule."""
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    windows = (output/'extended', output/'extended_overlap') if extend else (output, output/'near')
    scopes = ('common', 'overlap' if extend else 'common')
    if not all((p/'metrics.json').is_file() for p in windows):
        return
    fits = [json.loads((p/'metrics.json').read_text()) for p in windows]
    if any(not f['sampling']['valid'] or not any(a['scope'] == scope for a in f['slopes'])
           for f, scope in zip(fits, scopes)):
        return
    fonts = {f.name for f in font_manager.fontManager.ttflist}
    face = next((f for f in ('Hiragino Sans GB', 'Noto Sans CJK SC', 'Microsoft YaHei')
                 if f in fonts), None)
    labels = (('训练中段', '接近最优', '码距', '原图重算', '本地三次均值', '各次训练',
               '评估抽样的中间 95% 范围', '每轮消掉的剩余差距 (%)', '每门 30 个控制量')
              if face else ('Middle', 'Near optimum', 'Distance', 'Paper', 'Local mean',
                            'Runs', '95% range, evaluation only', 'Gap closed per epoch (%)',
                            '30 controls per gate'))
    middle, near, distance, ref, local, runs, limits, rate, title = labels
    if extend:
        middle, near = ('相同轮次', '剩余差距') if face else ('Epochs', 'Gap')
        limits = '合格抽样的中间 95% 范围' if face else '95% of eligible draws'
    with plt.rc_context({'font.family': face or 'DejaVu Sans', 'font.weight': 300 if face else 400}):
        fig, axes = plt.subplots(1, 2, sharey=True, figsize=(11, 4.8))
        fig.subplots_adjust(left=.085, right=.97, bottom=.25, top=.73, wspace=.09)
        fig.suptitle(f'Fig. 5c    /    {title}    /    d = 3 → 15', y=.967, size=15)
        for ax, folder, data, stage, scope in zip(axes, windows, fits, (middle, near), scopes):
            t = data['common_epochs']
            rows = [r for r in data['slopes'] if r['axis'] == 'caption'
                    and r['scope'] == scope and r['d'] != 'all']
            bars = [r for r in read(folder, 'sampling') if r.axis == 'caption'
                    and r.metric in {f'slope_{d}' for d in DS}]
            if scope == 'overlap':
                lo, hi = data['overlap']
                selection = f'{lo:.1%}–{hi:.1%}'
            else:
                selection = f't = {t[0]}–{t[-1]}'
            sample = data['sampling']
            note = (f"{sample['valid']}/{sample['draws']}" if extend else f'n = {len(t)}')
            ax.set_title(f'{stage}     {selection}    ({note})', loc='left', pad=24, size=12)
            for j, (key, label, fmt, color) in enumerate([('paper', ref, 's--', '#a53c24'),
                                                          ('mean', local, 'o-', '#005b70')]):
                b = np.array([a[key] for a in rows])
                ax.plot(DS, b, fmt, color=color, markersize=5, label=label)
                ax.text(.46*j, 1.025, f'{label}  {b[-1]/b[0]-1:+.1%}',
                        transform=ax.transAxes, color=color)
            ax.scatter(np.repeat(DS+.23, 3), [r[f'r{i}'] for r in rows for i in range(3)],
                       color='#75869c', s=16, label=runs)
            ax.vlines(DS, [r.low for r in bars], [r.high for r in bars], lw=4,
                      color='#94d3d3', zorder=1, label=limits)
            ax.set(xticks=DS, xlabel=distance+' d')
            ax.spines[['right', 'top']].set_visible(False)
            ax.set_axisbelow(True)
            ax.grid(axis='y', color='#e7ebef')
        axes[0].set_ylabel(rate)
        fig.legend(*axes[0].get_legend_handles_labels(), loc='lower center', ncol=4,
                   frameon=False, bbox_to_anchor=(.5, .028))
        fig.savefig(output/('matching.png' if extend else 'stages.png'), dpi=160)
        plt.close(fig)


def combine(main, late):
    """Use the late counts at both shared epochs. Never duplicate a measurement."""
    if not all(np.array_equal(a, b) for a, b in zip(main[2:], late[2:])):
        raise ValueError('Inconsistent ideal reference')
    start = WINDOW.index(LATE[0])
    if list(WINDOW[start:]) != list(LATE[:len(WINDOW)-start]):
        raise ValueError('Inconsistent time grid')
    return (*(np.concatenate([a[..., :start], b], axis=-1)
              for a, b in zip(main[:2], late[:2])), *main[2:])


def compare_progress(source, output, *, extend=False):
    obs = combine(observations(source), observations(source, late=True, extend=extend))
    epochs = np.arange(WINDOW[0], (EXTENDED if extend else LATE)[-1]+1, 10)
    paper = reference(epochs)
    jobs = [(True, 'extended_overlap')] if extend else [(False, 'overlap'), (True, 'overlap_near')]
    for near, name in jobs:
        folder = output/name
        folder.mkdir(exist_ok=True, parents=True)
        q, ok = trajectories(*obs, paper, near=near)
        result = comparisons(q, ok, folder, epochs[1:-1], by_progress=True)
        result.update(paper_reproduced=False, window='combined_extended' if extend else 'combined', near_only=near,
                      new_eval_shots=0, new_train_shots=0, new_pilot_shots=0,
                      sampling=sampling(obs, paper, folder, near=near, by_progress=True))
        (folder/'metrics.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
        print(name, result['overlap'], result['sampling'])


def analyze(source, folder, *, late=False, near=False, extend=False):
    if extend:
        late = near = True
    if near and not late:
        raise ValueError('Near-optimum comparison requires the late window')
    epochs = EXTENDED if extend else LATE if late else WINDOW
    folder.mkdir(exist_ok=True, parents=True)
    obs, paper = observations(source, late=late, extend=extend), reference(epochs)
    q, ok = trajectories(*obs, paper, near=near)
    result = comparisons(q, ok, folder, np.asarray(epochs)[1:-1])
    if late:
        # The near subset reuses late counts. Count only new epochs in the extension.
        added = epochs[len(LATE):] if extend else () if near else epochs
        cost = sum(late_shots(d, t) for d in DISTANCES for t in added
                   for r in range(3) if not reuse_late(r, d, t))
        result.update(window='extended' if extend else 'late', near_only=near,
                      counts_shared_with='late' if near else None)
    else:
        cost = 2*obs[1].sum()
    result.update(paper_reproduced=False, P=30, distances=list(DISTANCES),
                  repeats=3, new_train_shots=0 if late else 14*BATCH*SHOTS*EPOCHS,
                  new_pilot_shots=0 if late else 14*BATCH*SHOTS, cycles_per_shot=CYCLES,
                  new_eval_shots=int(cost),
                  red=digitized(result['common_epochs'], folder))
    if not late:
        result['incomplete_bands'] = progress_bands(q, ok, folder)
    result['sampling'] = sampling(obs, paper, folder, near=near)
    (folder/'metrics.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    plot(result, folder)
    return result


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source', type=Path, default=RESULT)
    ap.add_argument('--output', type=Path)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--late', action='store_true', help='Analyze late epochs and shared progress')
    mode.add_argument('--extend', action='store_true', help='Analyze the additional near-optimum data through 340')
    args = ap.parse_args()
    output = args.output or args.source
    for name in (['extended'] if args.extend else ['late', 'near'] if args.late else ['']):
        result = analyze(args.source, output/name, late=args.late, near=name == 'near', extend=args.extend)
        print(name, result['common_epochs'], result['sampling'])
    if args.late or args.extend:
        compare_progress(args.source, output, extend=args.extend)
        plot_stages(output, extend=args.extend)
