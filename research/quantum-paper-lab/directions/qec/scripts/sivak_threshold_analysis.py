"""Compare Fig. 5b,c with the shared two-floor setting. No policy updates."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.stats import beta

from sivak_endpoint import READ_ERROR, compare as suppression_limits, paired_limits
from sivak_scaling import DATA, DISTANCES, fit, read, write_csv
from sivak_static import BATCH, SHOTS, interval, per_cycle
from sivak_static_analysis import (MIN_COUNT, TARGET, at_target, first_branch,
                                   intersection, learning_speed, load, speed_points,
                                   trajectory_panel, velocities)
from sivak_threshold import EXTRA, OUTPUT, WINDOW, WINDOW_SHOTS


def on_axis(a, axis):
    series = a.copy()
    series.physical[:] = a[axis]
    return series


def estimate(branches):
    lengths = {d: len(a) for d, a in branches.items()}
    if (min(lengths.values()) < 2 or
            max(a.physical[-1] for a in branches.values()) >=
            min(a.physical[0] for a in branches.values())):
        return dict(points=lengths, estimate=None, delta=None, relative=None,
                    within_5pct=None, reason='no_common_interval')
    result = intersection(branches)
    if result['estimate'] is None:
        result.update(within_5pct=None, reason='no_interior_crossing')
    return dict(points=lengths, **result)


def passages(a, threshold):
    """Report sampled transitions through the line, retaining the time order."""
    above = a.physical > threshold
    below = a.physical < threshold
    strict = np.flatnonzero(above | below)
    signs = above[strict]
    down = strict[:-1][signs[:-1] & ~signs[1:]]
    up = strict[:-1][~signs[:-1] & signs[1:]]
    return dict(start_above=above[0], end_below=below[-1],
                down=len(down), up=len(up),
                first_from=a.epoch[down[0]] if len(down) else None,
                first_to=a.epoch[down[0]+1] if len(down) else None,
                crossed_once=bool(above[0] and below[-1] and len(down) == 1 and not len(up)))


def crossings(runs, paper, folder):
    results, rows, cuts = {}, [], []
    for axis in ('physical', 'plain_x'):
        full = {d: on_axis(runs[30, d], axis) for d in DISTANCES}
        for start in (0, 50):
            branches = {d: first_branch(a[a.epoch >= start]) for d, a in full.items()}
            summary = results[f'{axis}_{start}'] = estimate(branches)
            for d, branch in branches.items():
                ref, pt = at_target(first_branch(paper[paper.d == d]))
                ler, t = at_target(branch)
                cuts.append(dict(axis=axis, start=start, d=d, target=TARGET,
                                 paper=ref, ler=ler, delta=ler-ref if ler is not None else None,
                                 paper_epoch=pt, epoch=t, delay=t-pt if t is not None else None))
            if start == 0:
                lines = {'paper': TARGET, 'primary': summary['estimate']}
            else:
                lines = {'after_50': summary['estimate']}
            for name, x in lines.items():
                if x is None:
                    continue
                for d, a in full.items():
                    rows.append(dict(axis=axis, line=name, d=d, threshold=x,
                                     **passages(a, x)))
    write_csv(folder/'crossings.csv', rows)
    write_csv(folder/'at_threshold.csv', cuts)
    return results


def extra_samples(source, original, *, final=False):
    """Replace just the two large-distance estimates. Never pool with the first draw."""
    kind, epoch, offset = ('final', 500, 73_000_000) if final else ('floor', -1, 72_000_000)
    out = original.copy()
    for d, count in EXTRA.items():
        sample = original[d].copy()
        k, n = 0, 0
        for j in range(count):
            row = read(source, f'{kind}_d{d}_{j}')
            if ((row.d, row.P, row.epoch, row.shots, row.seed) !=
                    (d, 30, epoch, 2**22, offset+100*d+j)
                    or row.seed == sample.seed or row.physical != sample.plain_x
                    or not 0 <= row.failures < row.shots/2):
                raise ValueError(f'Unexpected independent block d={d}, j={j}')
            k += int(row.failures)
            n += int(row.shots)
        sample.seed, sample.reused = offset+100*d, 0  # first seed in the block sequence
        sample.failures, sample.shots, sample.ler = k, n, per_cycle(k/n)
        sample.lo, sample.hi = interval(k, n)
        out[d] = sample
    return out


def relative(value, ref):
    return value/ref-1 if value is not None and ref is not None else None


def difference(value, ref):
    return value-ref if value is not None and ref is not None else None


def points(runs, floors, paper, folder):
    rows, counts = [], {}
    for d in DISTANCES:
        a, curve = runs[30, d], paper[paper.d == d]
        lookup = {r.epoch: r for r in curve}
        first, branch = first_branch(a), first_branch(a[a.epoch >= 50])
        for row in [floors[d], *a]:
            r = lookup.get(row.epoch)
            x = r.physical if r is not None else None
            ref = curve.floor[0] if row.epoch == -1 else (r.ler if r is not None else None)
            y = row.ler if row.failures else None
            diff = relative(y, ref)
            close = abs(diff) <= .2 if diff is not None and row.failures >= MIN_COUNT else None
            primary, t0 = at_target(first, x) if x is not None else (None, None)
            aligned, t = at_target(branch, x) if x is not None else (None, None)
            rows.append(dict(d=d, epoch=row.epoch, paper_x=x, physical=row.physical,
                             delta_x=difference(row.physical, x), plain_x=row.plain_x,
                             paper=ref, ler=y, delta=difference(y, ref), relative=diff,
                             shots=row.shots, failures=row.failures, lo=row.lo, hi=row.hi,
                             within_20pct=close, ler_at_paper_x=primary,
                             epoch_at_paper_x=t0, relative_at_paper_x=relative(primary, ref),
                             ler_at_paper_x_after50=aligned,
                             epoch_at_paper_x_after50=t, relative_at_paper_x_after50=relative(aligned, ref)))
    for epoch in (-1, 0, 500):
        group = [r['within_20pct'] for r in rows if r['epoch'] == epoch]
        counts[epoch] = dict(close=group.count(True), outside=group.count(False),
                             low_count=group.count(None))
    write_csv(folder/'comparison.csv', rows)
    return counts


def matched_points(local, paper, distances):
    """Pair by distance and centre epoch, enforcing the minimum within each distance."""
    left, right, included = [], [], []
    for d in distances:
        ref = {p[0]: p for p in paper[d]}
        common = [p for p in local[d] if p[0] in ref]
        if len(common) >= 5:
            included.append(d)
            left.extend(common)
            right.extend(ref[p[0]] for p in common)
    return left, right, included


def same_formula(runs, floors, folder, summaries):
    """Compare with Fig. 5b converted using the very same definition, window and distances."""
    b, rows = read(DATA, 'fig5b'), []
    for summary in summaries:
        axis, red = summary['axis'], summary['red']
        reciprocal = axis == 'reciprocal'
        local, paper = {}, {}
        for d in DISTANCES:
            a = runs[30, d]
            ref = b[(b.d == d) & (b.epoch >= a.epoch[0]) & (b.epoch <= a.epoch[-1])]
            paper[d] = speed_points(ref, d, ref.floor[0], reciprocal, ref.ler > 0)
            local[d] = velocities(a, floors[d], reciprocal)
        for key in [*DISTANCES, 'all']:
            ds = summary['distances'] if key == 'all' else [key]
            sim = [pt for d in ds for pt in local[d]]
            orig = [pt for d in ds for pt in paper[d]]
            def slope(points):
                if len(points) < 5:
                    return None
                _, x, y = np.asarray(points).T
                return fit(x, y, red)['slope']
            val, target = slope(sim), slope(orig)
            both, ref, ds_used = matched_points(local, paper, ds)
            own, digitized = slope(both), slope(ref)
            if key == 'all' and val != summary['slope']:
                raise ValueError('Pool differs from the selected distances')
            rows.append(dict(axis=axis, d=key, n=len(sim), negative=sum(y < 0 for _, _, y in sim),
                             slope=val, paper_n=len(orig), paper_slope=target,
                             delta=difference(val, target), relative=relative(val, target),
                             red=red, red_delta=difference(val, red), red_relative=relative(val, red),
                             paired_distances=' '.join(map(str, ds_used)), paired_n=len(both),
                             paired_slope=own, paired_paper=digitized,
                             paired_delta=difference(own, digitized),
                             paired_relative=relative(own, digitized)))
    write_csv(folder/'same_formula.csv', rows)


def reciprocal_terms(k, n, d, reference=None):
    """Columns are one optimum and the ordered window. Reuse each draw in all differences."""
    valid = k >= MIN_COUNT
    ler = per_cycle(np.where(valid, k/n, 0.))
    base = np.where(valid[:, :1], ler[:, :1], 1.)
    gap = (ler[:, 1:]/base)**(2/(d+1))-1
    x, y = gap[:, 1:-1], 5*(gap[:, :-2]-gap[:, 2:])
    mask = (valid[:, :1] & valid[:, 1:-2] & valid[:, 2:-1] & valid[:, 3:] &
            (x > 0) & (x < 1))
    if reference is None:
        rx = ry = np.zeros(len(k))
    else:
        u, v = reference
        mask &= u > 0
        rx, ry = mask @ (u*u), mask @ (u*v)
    x = np.where(mask, x, 0.)
    return np.sum(x*y, axis=1), np.sum(x*x, axis=1), mask.sum(axis=1) >= 5, rx, ry


def speed_sampling(window, floors, folder, draws=10_000, seed=20261214):
    paper = read(DATA, 'fig5b')
    rng = np.random.default_rng(seed)
    rows = []

    def summarize(d, scope, xy, xx, ok, rx, ry):
        values = xy[ok]/xx[ok]
        lo, median, hi = np.quantile(values, [.025, .5, .975]) if len(values) else (None,)*3
        diff = values-ry[ok]/rx[ok] if scope == 'paired' else []
        dl, dh = np.quantile(diff, [.025, .975]) if len(diff) else (None, None)
        rows.append(dict(scope=scope, d=d, seed=seed, draws=draws, valid=len(values),
                         lo=lo, median=median, hi=hi, paired_diff_lo=dl, paired_diff_hi=dh))

    pools = {'local': [], 'paired': []}
    for d in DISTANCES:
        a, opt = window[30, d], floors[d]
        ref = paper[(paper.d == d) & np.isin(paper.epoch, WINDOW)]
        points = {t: (x, y) for t, x, y in speed_points(ref, d, ref.floor[0], True, ref.ler > 0)}
        reference = np.array([points.get(t, (0., 0.)) for t in a.epoch[1:-1]]).T
        n = np.r_[opt.shots, a.shots]
        p = np.r_[opt.failures, a.failures]/n
        k = rng.binomial(n, p, size=(draws, len(n)))
        for scope, keep in [('local', None), ('paired', reference)]:
            terms = reciprocal_terms(k, n, d, keep)
            summarize(d, scope, *terms)
            pools[scope].append(terms)
    for scope, terms in pools.items():
        xy, xx, ok, rx, ry = zip(*terms)
        summarize('all', scope, np.sum(xy, axis=0), np.sum(xx, axis=0), np.all(ok, axis=0),
                  np.sum(rx, axis=0), np.sum(ry, axis=0))
    write_csv(folder/'sampling.csv', rows)


def speed_window(source, folder, runs, floors):
    folder.mkdir(exist_ok=True)
    window, shots = {}, 0
    for d in DISTANCES:
        a = runs[30, d]
        subset = window[30, d] = a[np.isin(a.epoch, WINDOW)]
        if not np.array_equal(subset.epoch, WINDOW):
            raise ValueError('Missing window epoch')
        if d in WINDOW_SHOTS:
            for row in subset:
                t = int(row.epoch)
                more = read(source/'window', f'd{d}_{t}')
                if ((more.d, more.P, more.epoch, more.seed, more.shots, more.physical) !=
                        (d, 30, t, 74_000_000+10_000*d+t, WINDOW_SHOTS[d], row.plain_x)
                        or more.ler != per_cycle(more.failures/more.shots)):
                    raise ValueError(f'Wrong pilot window measurement d={d}, t={t}')
                for k in ('shots', 'seed', 'failures', 'ler', 'lo', 'hi'):
                    row[k] = more[k]
                shots += int(row.shots)
    summary = learning_speed(window, floors, folder, (30,))
    same_formula(window, floors, folder, summary)
    speed_sampling(window, floors, folder)
    return dict(extra_shots=shots, slopes=summary)


def verify_pair(originals, runs, shared, floors, source):
    for d in DISTANCES:
        fixed, pilot = originals[30, d], runs[30, d]
        if not (np.array_equal(fixed.seed, pilot.seed) and np.all(pilot.reused[1:] == 0)):
            raise ValueError(f'Inconsistent paired evaluations at d={d}')
        for a, b in [(shared[d], floors[d]), (fixed[0], pilot[0])]:
            if b.reused != 1 or any(a[k] != b[k] for k in a.dtype.names if k != 'reused'):
                raise ValueError(f'Unmatched start or optimum at d={d}')
            rel = Path(f'P30_d{d}')/f'rates_{a.epoch}.npy'
            np.testing.assert_array_equal(np.load(source/rel), np.load(source.parent/rel))
        if d >= 11:
            pairs = read(source.parent, f'onset_d{d}')
            for name, data in [('fixed', fixed), ('pilot', pilot)]:
                r = pairs[(pairs.stream == 0) & (pairs.baseline == name)]
                if len(r) != 1 or r.x0[0] != data.physical[0] or r.x10[0] != data.physical[1]:
                    raise ValueError(f'Onset did not replay for {name} at d={d}')


def first_time(a):
    entry = passages(a, TARGET)
    if entry['first_from'] is None:
        return None
    i = np.searchsorted(a.epoch, entry['first_from'])
    return at_target(first_branch(a[i:i+2]))[1]


def side_by_side(originals, runs, floors, finals, paper, folder):
    rows = []
    for d in DISTANCES:
        b = paper[paper.d == d]
        t = first_time(b)
        q = (b.floor[0]/b.ler[-1])**(2/(d+1))
        row = dict(d=d, paper_time=t, paper_x_change=b.physical[1]/b.physical[0]-1,
                   paper_final=b.ler[-1], paper_q=q)
        for key, a in [('fixed', originals[30, d]), ('pilot', runs[30, d])]:
            end = a[-1] if key == 'fixed' else finals[d]
            tau = first_time(a)
            y = end.ler if end.failures else None
            ratio = ((floors[d].ler/y)**(2/(d+1)) if min(floors[d].failures, end.failures)
                     >= MIN_COUNT else None)
            values = dict(time=tau, delay=difference(tau, t), x_change=a.physical[1]/a.physical[0]-1,
                          final=y, delta=difference(y, b.ler[-1]), relative=relative(y, b.ler[-1]),
                          lo=end.lo, hi=end.hi, failures=end.failures, shots=end.shots,
                          q=ratio, delta_q=difference(ratio, q))
            row.update({key+'_'+k: v for k, v in values.items()})
        rows.append(row)
    write_csv(folder/'side_by_side.csv', rows)


def effective_cycles(f, target, factor):
    """Invert linear (0), at-least-once (1) and odd-parity (2) conversions."""
    if factor == 0:
        return f/target
    return np.log1p(-factor*f)/np.log1p(-factor*target)


def endpoint_bands(originals, floors, finals, paper, folder):
    """Simultaneous bounds on the shared start, optimum and both endpoints."""
    rows, cycles = [], []
    tail = .05/(2*4*len(DISTANCES))
    for d in DISTANCES:
        b, a = paper[paper.d == d], originals[30, d]
        for key, r, target in [('initial', a[0], b.ler[0]), ('ideal', floors[d], b.floor[0]),
                               ('fixed', a[-1], b.ler[-1]), ('pilot', finals[d], b.ler[-1])]:
            k, n = r.failures, r.shots
            f_lo = beta.ppf(tail, k, n-k+1) if k else 0.
            f_hi = beta.isf(tail, k+1, n-k)
            low, high = per_cycle(f_lo), per_cycle(f_hi)
            if key in ('initial', 'ideal'):
                for method, c in [('linear', 0), ('any', 1), ('parity', 2)]:
                    cycles.append(dict(d=d, policy=key, method=method, f_lo=f_lo, f_hi=f_hi,
                                       cycles_lo=effective_cycles(f_lo, 1.2*target*(1+READ_ERROR), c),
                                       cycles_hi=effective_cycles(f_hi, .8*target*(1-READ_ERROR), c)))
            left = low/(target*(1+READ_ERROR))-1
            right = high/(target*(1-READ_ERROR))-1
            status = ('outside' if left > .2 or right < -.2 else
                      'inside' if left >= -.2 and right <= .2 else 'overlap')
            rows.append(dict(d=d, policy=key, paper=target, ler=r.ler, relative=r.ler/target-1,
                             failures=k, shots=n, tail=tail, lo=low, hi=high,
                             relative_lo=left, relative_hi=right, band=status))
    write_csv(folder/'endpoint_bands.csv', rows)
    write_csv(folder/'cycle_ranges.csv', cycles)


def convergence(runs, floors, folder):
    rows = []
    for ref in read(DATA, 'endpoints'):
        d = int(ref.d)
        opt, end = floors[d], runs[30, d][-1]
        power = 2/(d+1)
        target = (ref.floor/ref.last)**power
        q = (opt.ler/end.ler)**power if min(end.failures, opt.failures) >= MIN_COUNT else None
        rows.append(dict(d=d, paper_floor=ref.floor, floor=opt.ler, lo=opt.lo, hi=opt.hi,
                         failures=opt.failures, shots=opt.shots, floor_delta=opt.ler-ref.floor,
                         floor_relative=relative(opt.ler, ref.floor), paper_final=ref.last,
                         final=end.ler, paper_q=target, q=q, delta_q=difference(q, target)))
    write_csv(folder/'convergence.csv', rows)
    summary = learning_speed(runs, floors, folder, (30,))
    same_formula(runs, floors, folder, summary)
    return summary


def plot(folder, paper, originals, runs, finals):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    pairs = read(folder, 'side_by_side')
    slopes = read(folder/'window', 'same_formula')
    slopes = slopes[(slopes.axis == 'reciprocal') & (slopes.d != 'all')]
    samples = read(folder/'window', 'sampling')
    samples = samples[(samples.scope == 'paired') & (samples.d != 'all')]
    colors = plt.cm.viridis(np.linspace(.05, .88, len(DISTANCES)))
    fig, axes = plt.subplots(2, 3, figsize=(14.5, 8.2), layout='constrained')
    for ax, data, title in zip(axes[0], [None, originals, runs],
            ['a    Fig. 5b  ·  digitized', 'b    Fixed initial baseline', 'c    Pilot initial baseline']):
        trajectory_panel(ax, paper, data, colors, title)
    axes[0, 0].legend(title='Code distance', ncol=4, loc='lower right', fontsize=9,
                       columnspacing=.7, handlelength=1, framealpha=1)
    axes[0, 1].legend(handles=[Line2D([], [], color='#535966', ls='none', marker=m, ms=5,
        markerfacecolor=fill, label=label) for m, fill, label in
        [('s', '#535966', 'Initial policy'), ('o', 'none', '1–24 failures'),
         ('v', '#535966', '0 failures, 95% upper limit')]], loc='lower right', fontsize=9, framealpha=1)
    for d, color in zip(DISTANCES, colors):
        if d in EXTRA:
            axes[0, 2].plot(finals[d].physical*1000, finals[d].ler, '*', ms=11,
                            color=color, markeredgecolor='#444', markeredgewidth=.5)
    axes[0, 2].legend(handles=[Line2D([], [], color='#925041', ls='--', label='Threshold 0.00179'),
                               Line2D([], [], color='#535966', ls='none', marker='*', ms=10,
                                      label='Independent endpoint')], loc='lower right',
                      fontsize=9, framealpha=1)
    dark, amber, teal = '#343750', '#bb630e', '#008479'
    time, end, speed = axes[1]
    for key, color, marker, label in [('paper', dark, 's', 'Paper'), ('fixed', amber, 'o', 'Fixed'),
                                      ('pilot', teal, 'D', 'Pilot')]:
        for ax, field in [(time, 'time'), (end, 'q')]:
            ax.plot(pairs.d, pairs[key+'_'+field], marker+'-', color=color, ms=5, lw=1.6, label=label)
    time.set(title='d    First crossing of 0.00179', ylabel='Epoch (interpolated)', ylim=(0, 210))
    time.legend(ncol=3, loc='center', fontsize=9, handlelength=1.3)
    end.set(title='e    Suppression at epoch 500', ylabel='Fraction of optimum  q', ylim=(.4, 1))
    speed.axhline(slopes.red[0], ls='--', lw=1.1, color='#925041', label='Fig. 5c line')
    speed.plot(pairs.d, slopes.paired_paper, 's-', ms=5, color=dark, label='Paper')
    speed.vlines(pairs.d, samples.lo, samples.hi, colors=teal, alpha=.6, lw=2)
    speed.plot(pairs.d, slopes.paired_slope, 'D-', ms=5, color=teal, label='Pilot (95% range)')
    speed.set(title='f    Matched epochs  ·  110–210', ylabel='Reciprocal slope per 100 epochs',
              ylim=(1.03, 1.65))
    speed.legend(ncol=3, loc='upper right', fontsize=9, handlelength=1.3, columnspacing=1)
    for ax in axes[1]:
        ax.set(xticks=pairs.d, xlabel='Code distance')
    for ax in axes.flat:
        ax.grid(axis='y', alpha=.18)
        ax.spines[['top', 'right']].set_visible(False)
    fig.savefig(folder/'comparison.png', dpi=145)
    plt.close(fig)


def analyze(source, folder, *, pilot=False):
    extra = folder/'extra'
    extra.mkdir(exist_ok=True, parents=True)
    runs, floors, jobs = load(source, (30,))
    paper = read(DATA, 'fig5b')
    more = extra_samples(source.parent if pilot else source, floors)
    write_csv(folder/'jobs.csv', jobs)
    write_csv(folder/'limits.csv', suppression_limits(source))
    metrics = dict(paper_reproduced=False, train_shots=sum(j['train_cycles'] for j in jobs)//10,
                   pilot_shots=len(jobs)*BATCH*SHOTS if pilot else 0,
                   eval_shots=sum(j['eval_shots'] for j in jobs),
                   reused_eval_shots=sum(r.shots for d in DISTANCES
                                         for r in [floors[d], *runs[30, d]] if r.reused),
                   extra_floor_shots=sum(more[d].shots for d in EXTRA),
                   shared_floors=pilot,
                   endpoints=points(runs, floors, paper, folder),
                   crossings=crossings(runs, paper, folder),
                   slopes=convergence(runs, floors, folder),
                   extra_slopes=convergence(runs, more, extra))
    if pilot:
        originals, shared, _ = load(source.parent, (30,))
        verify_pair(originals, runs, shared, floors, source)
        finals = extra_samples(source, {d: runs[30, d][-1] for d in DISTANCES}, final=True)
        metrics['extra_final_shots'] = sum(finals[d].shots for d in EXTRA)
        write_csv(extra/'paired_limits.csv', paired_limits(more, finals))
        endpoint_bands(originals, more, finals, paper, folder)
        side_by_side(originals, runs, more, finals, paper, folder)
        metrics['window'] = speed_window(source, folder/'window', runs, more)
        plot(folder, paper, originals, runs, finals)
    (folder/'metrics.json').write_text(json.dumps(metrics, indent=2, allow_nan=False,
                                                  default=lambda v: v.item())+'\n')
    return metrics


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=OUTPUT)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--pilot', action='store_true', help='Analyze pilot under the source directory')
    args = parser.parse_args()
    source = args.source/'pilot' if args.pilot else args.source
    analyze(source, args.output or source, pilot=args.pilot)
