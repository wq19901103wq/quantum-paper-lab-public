"""Compare saved finite-shot training with Sivak Fig. 5b and 5c. No retraining."""
import argparse
import json
from pathlib import Path

import numpy as np

from sivak_scaling import DATA, DISTANCES, PARAMETERS, crossing, fit, read, write_csv

RUN = DATA.parent/'rl-qec-static-20261213'
TARGET = .00179
MIN_COUNT = 25


def load(folder, parameters=PARAMETERS):
    """Require complete jobs and keep the shared optimal sample only once."""
    runs, floors, jobs = {}, {}, []
    for d in DISTANCES:
        for p in parameters:
            path = folder/f'P{p}_d{d}'
            job = read(path, 'completed')
            tr = read(path, 'training')
            ev = read(path, 'evaluation')
            expected = np.where(np.isin(ev.epoch, [-1, 500]), 2**(22 if d >= 11 else 20),
                                2**(17 if d <= 7 else 16))
            if (job.d, job.P, job.epochs, job.candidates, job.shots, job.cycles) != (
                    d, p, 500, 40, 4096, 10) or not (
                    job.controls == (2*d*d-1+4*d*(d-1))*p and
                    np.array_equal(tr.seed, job.seed + 40*np.arange(500)) and
                    np.array_equal(ev.shots, expected) and
                    np.allclose((1-(1-2*ev.ler)**10)/2, ev.failures/ev.shots, atol=1e-14) and
                    np.array_equal(tr.epoch, np.arange(500)) and
                    np.array_equal(ev.epoch, np.arange(0, 501, 10) if p != 30 else
                                   np.r_[-1, np.arange(0, 501, 10)]) and
                    np.all((ev.P == p) & (ev.d == d))):
                raise ValueError(f'Incomplete or mislabelled run in {path}')
            if p == 30:
                floors[d] = ev[0]
            a = runs[p, d] = ev[ev.epoch >= 0]
            jobs.append(dict(d=d, P=p, seed=int(job.seed), controls=int(job.controls),
                         train_cycles=int(job.epochs*job.candidates*job.shots*job.cycles),
                         eval_shots=int(ev.shots.sum()), seconds=float(job.seconds),
                         first_edr=tr.edr[0], last_edr=tr.edr[-1], first_x=a.physical[0],
                         last_x=a.physical[-1], first=a.ler[0], last=a.ler[-1] if a.failures[-1] else None,
                         last_upper=a.hi[-1], last_failures=int(a.failures[-1])))
    for job in jobs:
        floor = floors[job['d']]
        job['floor_failures'] = int(floor.failures)
        job['floor'] = floor.ler if floor.failures else None
        job['floor_upper'] = floor.hi
        ok = min(job['last_failures'], floor.failures) >= MIN_COUNT
        job['last_over_floor'] = job['last']/floor.ler if ok else None
    return runs, floors, jobs


def first_branch(a):
    """Do not extrapolate beyond a turn, a time gap or a low-count sample."""
    stop = np.flatnonzero((np.diff(a.physical) >= 0) | (np.diff(a.epoch) != 10))
    if len(stop):
        a = a[:stop[0]+1]
    if 'failures' in a.dtype.names:
        low = np.flatnonzero(a.failures < MIN_COUNT)
        if len(low):
            a = a[:low[0]]
    return a


def intersection(series):
    # For the static scan the index only orders amplitudes, it is not training time.
    points = []
    for d, a in series.items():
        for j, r in enumerate(a):
            points.append((d, 10*j, r.physical, r.ler))
    result = crossing(np.rec.fromrecords(points, names='d,epoch,physical,ler'))
    value = result.pop('from_figure')
    result['min_dispersion_at'] = value
    boundary = bool(np.any(np.isclose(value, result['interval'], rtol=1e-9, atol=0)))
    result['boundary'] = boundary
    result['adjacent_pairs_crossing'] = sum(bool(v) for v in result['adjacent'].values())
    result['estimate'] = None if boundary or not result['adjacent_pairs_crossing'] else value
    if result['estimate'] is None:
        result.update(delta=None, relative=None, within_5pct=False)
    return result


def at_target(a, target=TARGET):
    x = np.log(a.physical[::-1])
    if not len(x) or not x[0] <= np.log(target) <= x[-1]:
        return None, None
    ler = np.exp(np.interp(np.log(target), x, np.log(a.ler[::-1])))
    epoch = (np.interp(np.log(target), x, a.epoch[::-1]) if 'epoch' in a.dtype.names else None)
    return ler, epoch


def cycle_range(row, target):
    """Invert the parity model, including the saved per-cycle Wilson bounds."""
    def log_parity(p):
        return np.log1p(-2*p)
    observed = log_parity(row.failures/row.shots)
    lower, upper = log_parity(1.2*target), log_parity(.8*target)
    return dict(exact=observed/log_parity(target), low=observed/lower, high=observed/upper,
                wide_low=10*log_parity(row.lo)/lower, wide_high=10*log_parity(row.hi)/upper)


def scale_range(scan, x, target):
    """Invert a monotone fixed-direction scan. Require support for the full band."""
    if np.any(scan.failures < MIN_COUNT) or not np.all(np.diff(scan.physical) < 0):
        raise ValueError('Insufficient scan or unordered x')

    def inverse(curve, level):
        if not (np.all(np.diff(curve) < 0) and 0 < curve[-1] <= level <= curve[0]):
            raise ValueError('Missing bracket or non-monotone scan')
        log_x = np.interp(np.log(level), np.log(curve[::-1]), np.log(scan.physical[::-1]))
        return np.exp(log_x)/x
    return dict(exact=inverse(scan.ler, target),
                low=inverse(scan.ler, .8*target), high=inverse(scan.ler, 1.2*target),
                wide_low=inverse(scan.hi, .8*target), wide_high=inverse(scan.lo, 1.2*target))


def common_range(rows):
    result = dict(n=len(rows))
    for prefix in ('', 'wide_'):
        lo = max(r[prefix+'low'] for r in rows)
        hi = min(r[prefix+'high'] for r in rows)
        result[prefix+'max_low'] = lo
        result[prefix+'min_high'] = hi
        result[prefix+'overlap'] = bool(lo <= hi)
    return result


def envelope(a, left, right, wide):
    """Extrema occur at endpoints or intervening knots, even for noisy curves."""
    x = a.physical[::-1]
    if not len(x) or not x[0] <= left <= right <= x[-1]:
        return None, None
    grid = np.log(np.r_[left, x[(left < x) & (x < right)], right])
    low, high = (a.lo, a.hi) if wide else (a.ler, a.ler)
    return (np.exp(np.interp(grid, np.log(x), np.log(low[::-1])).min()),
            np.exp(np.interp(grid, np.log(x), np.log(high[::-1])).max()))


def transfer_scale(b, actual, limits, folder):
    """Apply the scan-derived factor to training. Exclude the reference anchors."""
    rows, starts = [], 0
    for d in DISTANCES:
        paper = b[b.d == d]
        _, t = at_target(first_branch(paper))
        starts += int(at_target(actual[d], 1.46*paper.physical[0])[0] is not None)
        for r in paper[1:]:
            if 10*np.floor(t/10) <= r.epoch <= 10*np.ceil(t/10):
                continue
            row = dict(d=d, epoch=r.epoch, paper_x=r.physical, paper=r.ler)
            for label, factor in [('original', 1.), ('scaled', 1.46)]:
                y, _ = at_target(actual[d], factor*r.physical)
                row[label] = y
                row[label+'_relative'] = y/r.ler-1 if y is not None else None
            for prefix in ('', 'wide_'):
                low, high = envelope(actual[d], r.physical*limits[prefix+'max_low'],
                                     r.physical*limits[prefix+'min_high'], bool(prefix))
                row[prefix+'min_ler'], row[prefix+'max_ler'] = low, high
                row[prefix+'band'] = (None if low is None else 'below' if high < .8*r.ler
                                      else 'above' if low > 1.2*r.ler else 'intersects')
            rows.append(row)
    write_csv(folder/'transfer.csv', rows)
    common = [r for r in rows if r['original'] is not None and r['scaled'] is not None]
    result = dict(factor=1.46, scaled_starts_in_range=starts, eligible=len(rows), common=len(common))
    for key in ('band', 'wide_band'):
        statuses = [r[key] for r in rows if r[key]]
        result[key] = dict(covered=len(statuses), below=statuses.count('below'),
                           above=statuses.count('above'))
    for label in ('original', 'scaled'):
        diffs = [abs(r[label+'_relative']) for r in rows if r[label] is not None]
        shared = [abs(r[label+'_relative']) for r in common]
        result[label] = dict(covered=len(diffs), within_20pct=sum(int(v <= .2) for v in diffs),
                             common_within_20pct=sum(int(v <= .2) for v in shared),
                             common_median_abs_relative=np.median(shared) if shared else None)
    return result


def compare(runs, floors, scan, folder):
    b = read(DATA, 'fig5b')
    reference, actual, static = {}, {}, {}
    pairs, cuts, units = [], [], []
    if len(scan) != len(DISTANCES)*11:
        raise ValueError('Incomplete amplitude scan')
    for d in DISTANCES:
        curve = b[b.d == d]
        a = runs[30, d]
        reference[d] = first_branch(curve)
        actual[d] = first_branch(a)
        static[d] = scan[scan.d == d]
        s = static[d]
        if not (np.array_equal(s.alpha, [1.3, 1.25, 1.2, 1.15, 1.1, 1.05, 1, .9, .8, .7, .6])
                and np.all(s.P == 30) and np.all(np.diff(s.physical) < 0)
                and np.array_equal(s.reused_start, s.alpha == 1)
                and all(s[k][6] == a[k][0] for k in ('physical', 'seed', 'shots', 'failures'))):
            raise ValueError(f'Invalid scan or mismatched start at d={d}')
        paper, pt = at_target(reference[d])
        for label, row, ref in [('start', a[0], curve.ler[0]), ('optimum', floors[d], curve.floor[0])]:
            if row.failures >= MIN_COUNT:
                units.append(dict(unit='cycles', point=label, d=d, paper_x=None, paper=ref,
                                  **cycle_range(row, ref)))
        for label, x, ref in [('start', curve.physical[0], curve.ler[0]), ('threshold', TARGET, paper)]:
            units.append(dict(unit='x_ratio', point=label, d=d, paper_x=x, paper=ref,
                              **scale_range(s, x, ref)))
        local, t = at_target(actual[d])
        fixed, _ = at_target(static[d])
        cuts.append(dict(d=d, physical=TARGET, paper=paper, trained=local,
                         delta=local-paper if local is not None else None, scan=fixed,
                         scan_delta=fixed-paper if fixed is not None else None,
                         paper_epoch=pt, trained_epoch=t, delay=t-pt if t is not None else None))
        lookup = {r.epoch: r for r in curve}
        for r in [floors[d], *a]:
            point = lookup.get(r.epoch)
            ref = curve.floor[0] if r.epoch == -1 else (point.ler if point is not None else None)
            x = point.physical if point is not None else None
            val = r.ler if r.failures else None
            delta = val-ref if ref and val else None
            reliable = bool(r.failures >= MIN_COUNT and ref is not None)
            same_x, local_time = at_target(actual[d], x) if x else (None, None)
            pairs.append(dict(d=d, epoch=r.epoch, paper_x=x, physical=r.physical,
                              delta_x=r.physical-x if x else None, paper=ref, ler=val,
                              delta=delta, relative=delta/ref if delta is not None else None,
                              shots=r.shots, failures=r.failures, lo=r.lo, hi=r.hi,
                              within_20pct=bool(abs(delta/ref) <= .2) if reliable else None,
                              ler_at_paper_x=same_x, epoch_at_paper_x=local_time,
                              relative_at_paper_x=same_x/ref-1 if same_x else None))
    write_csv(folder/'comparison.csv', pairs)
    write_csv(folder/'at_threshold.csv', cuts)
    write_csv(folder/'units.csv', units)
    ranges = {}
    for unit, second in [('cycles', 'optimum'), ('x_ratio', 'threshold')]:
        group = [r for r in units if r['unit'] == unit]
        ranges[unit] = {point: common_range([r for r in group if r['point'] == point])
                        for point in ('start', second) if any(r['point'] == point for r in group)}
        ranges[unit]['combined'] = common_range(group)
    counts = {}
    for name, epoch in [('initial', 0), ('final', 500), ('optimum', -1)]:
        group = [r['within_20pct'] for r in pairs if r['epoch'] == epoch]
        counts[name] = dict(close=group.count(True), outside=group.count(False),
                            low_count=group.count(None))
    matched = [r['relative_at_paper_x'] for r in pairs if r['ler_at_paper_x'] is not None]
    return dict(endpoints=counts, units=ranges,
                transfer=transfer_scale(b, actual, ranges['x_ratio']['combined'], folder),
                training=intersection(actual), scan=intersection(static),
                common_x=dict(points=len(matched), below=sum(int(x<0) for x in matched),
                              within_20pct=sum(int(abs(x)<=.2) for x in matched)))


def speed_points(a, d, optimum, reciprocal, ok):
    """Common 20-epoch centred difference for published and simulated samples."""
    idx = np.flatnonzero(ok[:-2] & ok[1:-1] & ok[2:])+1
    idx = idx[(a.epoch[idx+1] - a.epoch[idx] == 10) & (a.epoch[idx] - a.epoch[idx-1] == 10)]
    r = a[idx[:, None] + [-1, 0, 1]]
    q = (optimum/r.ler)**(2/(d+1))
    gap = 1/q-1 if reciprocal else 1-q
    x, y = gap[:, 1], 100*(gap[:, 0]-gap[:, 2])/20
    take = (x > 0) & ((x < 1) if reciprocal else (x <= .5))
    return [(int(t), xx, yy) for t, xx, yy in zip(a.epoch[idx][take], x[take], y[take])]


def velocities(a, floor, reciprocal):
    """No pseudocounts for sparse observations."""
    if floor.failures < MIN_COUNT:
        return []
    return speed_points(a, floor.d, floor.ler, reciprocal, a.failures >= MIN_COUNT)


def learning_speed(runs, floors, folder, parameters=PARAMETERS):
    refs = read(DATA, 'slopes')
    paper = read(DATA, 'fig5c')
    rows, scatter = [], []
    for p in parameters:
        red = refs.red[(refs.P == p) & (refs.d == 'all')].item()
        for axis in ('caption', 'reciprocal'):
            groups = {d: velocities(runs[p, d], floors[d], axis == 'reciprocal') for d in DISTANCES}
            eligible = [d for d, points in groups.items() if len(points) >= 5]
            for d, points in groups.items():
                scatter.extend(dict(P=p, axis=axis, d=d, epoch=t, x=x, y=y,
                                    included=d in eligible) for t, x, y in points)
            groups['all'] = [point for d in eligible for point in groups[d]]
            for d, points in groups.items():
                summary = dict(n=len(points), red=red, slope=None, delta=None,
                               relative=None, within_10pct=None)
                if len(points) >= 5:
                    _, x, y = np.asarray(points).T
                    summary = fit(x, y, red)
                reason = '' if summary['slope'] is not None else (
                    'low_floor_count' if d != 'all' and floors[d].failures < MIN_COUNT
                    else 'fewer_than_five_points')
                distances = eligible if d == 'all' else [d]
                sub = paper[(paper.P == p) & np.isin(paper.d, distances) & (paper.visible == 1)
                            & (paper.x > 0) & (paper.x < 1)]
                refit = axis == 'reciprocal' and len(sub) >= 5 and not reason
                slope = fit(sub.x, sub.y, red)['slope'] if refit else None
                rows.append(dict(P=p, axis=axis, d=d, **summary, excluded=reason,
                                 distances=distances, matched_n=len(sub) if refit else None,
                                 matched_paper=slope, matched_delta=summary['slope']-slope if refit else None))
    write_csv(folder/'slopes.csv', rows)
    if scatter:
        write_csv(folder/'velocities.csv', scatter)
    return [r for r in rows if r['d'] == 'all']


def decoder_summary(source, runs, floors):
    table = read(source, 'decoder')
    replay = table[(table.basis == 'X') & (table.prior == 'fixed')]
    extra = table[table.basis == 'Z']
    if len(replay) != 10 or len(table) != 40 or len(extra) != 10:
        raise ValueError('Incomplete decoder comparison')
    for row in replay:
        d = row.d
        ref = floors[d] if row.epoch == -1 else runs[30, d][0]
        group = table[(table.d == d) & (table.epoch == row.epoch) & (table.basis == 'X')]
        if (any(ref[k] != row[k] for k in ('epoch','seed','physical','shots','failures'))
                or set(group.prior) != {'fixed','cz_mean','circuit'}
                or not np.all(group.failures == row.failures + group.added - group.removed)):
            raise ValueError(f'Inconsistent replay at d={d}, epoch={row.epoch}')
    return dict(replayed_shots=int(replay.shots.sum()), new_shots=int(extra.shots.sum()),
                rows=len(table), within_20pct=int(np.count_nonzero(table.within_20pct == True)))


def plot_units(folder):
    import matplotlib.pyplot as plt
    units, points = read(folder, 'units'), read(folder, 'transfer')
    fig, (cycles, axis) = plt.subplots(1, 2, figsize=(10, 4.1), layout='constrained')
    for name, dy, color, label in [('start', -.12, '#24547a', 'Start'),
                                    ('optimum', .12, '#be6438', 'Optimum')]:
        g = units[(units.unit == 'cycles') & (units.point == name)]
        cycles.errorbar(g.exact, g.d+dy, xerr=[g.exact-g.wide_low, g.wide_high-g.exact],
                        fmt='o', capsize=3, color=color, label=label)
    cycles.axvline(10, ls='--', color='#62686f', label='Used in training evaluation')
    cycles.set(title='a    Effective cycle count by distance', xlabel='Denominator compatible with Fig. 5b',
               xlim=(0, 10.5), ylabel='Code distance')
    cycles.legend(loc='lower right', fontsize=9)
    left = np.zeros(len(DISTANCES))
    for key, label, color in [('below', 'Below', '#24547a'), ('intersects', 'Overlap', '#dce1e5'),
                              ('above', 'Above', '#be6438')]:
        counts = [np.sum((points.d == d) & (points.wide_band == key)) for d in DISTANCES]
        bars = axis.barh(DISTANCES, counts, height=1.1, left=left, label=label, color=color)
        axis.bar_label(bars, labels=[str(n) if n else '' for n in counts], label_type='center',
                       color='#202638' if key == 'intersects' else 'white', fontsize=9)
        left += counts
    axis.set(title='b    Residuals across the full x-scale interval',
             xlabel='Training curve comparisons by distance')
    axis.legend(loc='lower right', fontsize=9)
    for ax in (cycles, axis):
        ax.set(yticks=DISTANCES, ylim=(16, 2))
        ax.spines[['right','top']].set_visible(False)
    fig.savefig(folder/'units.png', dpi=158)
    plt.close(fig)


def trajectory_panel(ax, b, runs, colors, title):
    """Show finite-shot trajectories, breaking at gaps and sparse samples."""
    from matplotlib.ticker import FixedLocator, StrMethodFormatter, NullFormatter
    paper = runs is None
    for d, color in zip(DISTANCES, colors):
        a = b[b.d == d] if paper else runs[30, d]
        y = a.ler.copy()
        if not paper:
            # Break the line at imprecise estimates and show them separately.
            low = a.failures < MIN_COUNT
            y[low] = np.nan
            sparse = low & (a.failures > 0)
            ax.scatter(a.physical[sparse]*1000, a.ler[sparse], s=9, facecolor='none',
                       linewidth=.55, edgecolor=color)
            zero = a.failures == 0
            ax.scatter(a.physical[zero]*1000, a.hi[zero], marker='v', s=15, color=color)
        x = a.physical*1000
        if paper:
            gaps = np.flatnonzero(np.diff(a.epoch) != 10) + 1
            x, y = np.insert(x, gaps, np.nan), np.insert(y, gaps, np.nan)
        ax.plot(x, y, '.-', lw=1.2, ms=3, color=color, label=f'{d}')
        ax.plot(a.physical[0]*1000, a.ler[0], 's', ms=4.5, color=color)
    ax.axvline(1.79, color='#925041', ls='--', lw=1.2)
    ax.set(xscale='log', yscale='log', xlim=(.31, 4.15), ylim=(6e-8, .07),
           xlabel='Mean DEM probability (×10⁻³)', ylabel='Logical error per cycle',
           title=title)
    ax.xaxis.set_major_locator(FixedLocator([.4,.6,1,1.79,3,4]))
    ax.xaxis.set_major_formatter(StrMethodFormatter('{x:g}'))
    ax.xaxis.set_minor_formatter(NullFormatter())


def plot(folder, runs, metrics):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    b, cuts = read(DATA, 'fig5b'), read(folder, 'at_threshold')
    colors = plt.cm.viridis(np.linspace(.05, .89, 7))
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 8.3), layout='constrained')
    for ax, paper in zip(axes[0], [True, False]):
        trajectory_panel(ax, b, None if paper else runs, colors,
                         'a    Fig. 5b · digitized' if paper else 'b    Local training · 30 controls per gate')
        if paper:
            ax.legend(title='Distance', ncol=4, loc='lower right', fontsize=9,
                      columnspacing=.7, handlelength=1)
        else:
            ax.legend(handles=[Line2D([], [], color='#555', ls='none', marker=m, ms=5,
                        markerfacecolor=fill, label=label) for m, fill, label in
                        [('s','#555','Start'),('o','none','1–24 failures'),('v','#555','0 failures · 95% upper limit')]],
                      loc='lower right', fontsize=9)
    ax = axes[1,0]
    for col, label, color, shape in [
        ('paper','Fig. 5b','#343650','o-'), ('trained','Local training','#007f78','s-'),
        ('scan','Scaled initial controls','#d57330','^--')]:
        ax.plot(cuts.d, cuts[col]*1000, shape, ms=5, color=color, label=label)
    ax.set(xticks=cuts.d, xlabel='Code distance', ylabel='Logical error per cycle (×10⁻³)',
           title='c    At the published threshold · 1.79 × 10⁻³', ylim=(0,None))
    ax.legend(fontsize=9)
    ax = axes[1,1]
    for i, p in enumerate(PARAMETERS):
        records = [r for r in metrics['slopes'] if r['P'] == p]
        values = [records[0]['red'], *(r['slope'] for r in records)]
        for j, (v, label, color) in enumerate(zip(values,
                ['Fig. 5c red line', 'Local · caption', 'Local · reciprocal'],
                ['#343650', '#007f78', '#d57330'])):
            x = i+.24*(j-1)
            if v is not None:
                ax.bar(x, v, width=.21, color=color, label=label if i == 0 else None)
                ax.annotate(f'{v:.2f}',(x, v), xytext=(0, 4), textcoords='offset points',
                            ha='center', fontsize=9)
            else:
                ax.text(x, 0, 'n/a', ha='center', va='bottom', fontsize=9)
    ax.set(xticks=range(3), xticklabels=[str(p) for p in PARAMETERS],
           title='d    Pooled slopes · eligible distances only',
           xlabel='Controls per gate', ylabel='Slope (×100 display scale)')
    ax.margins(y=.2)
    ax.legend(fontsize=9)
    for ax in axes.flat:
        ax.set_axisbelow(True)
        ax.grid(axis='y', alpha=.22)
        ax.spines[['top','right']].set_visible(False)
    fig.savefig(folder/'static.png', dpi=158)
    plt.close(fig)


def analyze(source, output):
    folder = output.parent
    folder.mkdir(parents=True, exist_ok=True)
    runs, floors, jobs = load(source)
    scan = read(source, 'scan')
    write_csv(folder/'jobs.csv', jobs)
    metrics = dict(paper_reproduced=False, model='local static XZZX with generic SI1000 prior',
                   jobs=len(jobs), train_cycles=sum(r['train_cycles'] for r in jobs),
                   eval_shots=sum(r['eval_shots'] for r in jobs),
                   scan_extra_shots=int(scan.shots[scan.reused_start == 0].sum()),
                   worker_seconds=sum(r['seconds'] for r in jobs),
                   **compare(runs, floors, scan, folder),
                   decoder=decoder_summary(source, runs, floors),
                   slopes=learning_speed(runs, floors, folder))
    plot(folder, runs, metrics)
    plot_units(folder)
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')
    return metrics


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=RUN)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    analyze(args.source, args.output)
