"""Sivak Fig. 5b,c: Stim circuit checks and separate reanalysis of published points."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parents[1] / 'results/rl-qec-scaling-20261213'
DISTANCES = range(3, 16, 2)
PARAMETERS = (1, 10, 30)


def write_csv(path, rows):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def detector_gates(d, ideal, noise):
    """Return the gate channels in each detector, counting repeated occurrences."""
    pairs = noise.order_qubit_pairs(d)
    # In this schedule each controlled layer is followed by a TICK.
    layers = [{}]
    for op in ideal.flattened():
        if op.name == 'TICK':
            layers.append({})
        elif op.name in ('H', 'Y', 'CZ'):
            ids = [t.value for t in op.targets_copy()]
            if len(set(ids)) != len(ids) or layers[-1].keys() & set(ids):
                raise ValueError('Overlapping gates within one tick')
            if op.name == 'CZ':
                for a, b in zip(ids[::2], ids[1::2]):
                    layers[-1][a] = layers[-1][b] = pairs[a, b]
            else:
                layers[-1].update((i, i) for i in ids)
    positions = ideal.get_detector_coordinates()
    for target, region in ideal.detecting_regions(targets=['D']).items():
        gates = []
        for tick, pauli in region.items():
            layer = layers[tick]
            # A CZ contributes once per occurrence even if both ends are sensitive.
            gates.extend({layer[i] for i in pauli.pauli_indices() if i in layer})
        yield target.val, tuple(positions[target.val][:2]), gates


def locality(d, basis, ideal, noise):
    """Trace the support after each physical gate, checking against a forward DEM."""
    from sivak_stim import odd_probabilities
    pairs = noise.order_qubit_pairs(d)
    singles = ideal.num_qubits
    n = singles + len(pairs)//2
    rates = np.random.default_rng(17).uniform(.0001, .002, n)
    forward = odd_probabilities(noise.add_learnable_noise(d, ideal, rates))
    scale = np.where(np.arange(n) < singles, 4/3, 16/15)
    log_parity = np.log1p(-rates*scale)
    grouped, counts = {}, []
    predicted = np.full_like(forward, np.nan)
    for index, xy, gates in detector_gates(d, ideal, noise):
        predicted[index] = -.5*np.expm1(log_parity[gates].sum())
        counts.append(len(set(gates)))
        grouped.setdefault(xy, set()).update(gates)
    sizes = list(map(len, grouped.values()))
    return dict(d=d, basis=basis, detectors=len(counts), mean_gates=np.mean(counts),
                max_gates=max(counts), groups=len(sizes), links=sum(sizes),
                group_mean=np.mean(sizes), group_max=max(sizes),
                max_probability_error=np.abs(predicted-forward).max())


def structures():
    from sivak_stim import dependencies
    circuit, noise, _ = dependencies()
    local = []
    rows = []
    for d in DISTANCES:
        for basis in ('X', 'Z'):
            ideal = circuit.surface_code_XZZX(d, 10, basis)
            local.append(locality(d, basis, ideal, noise))
            sites, edges = set(), set()
            for op in ideal.flattened():
                ids = [t.value for t in op.targets_copy()]
                if op.name in ('H', 'Y'):
                    sites.update(ids)
                if op.name == 'CZ':
                    edges.update(tuple(sorted(pair)) for pair in zip(ids[::2], ids[1::2]))
            actual = len(sites) + len(edges)
            sample = ideal.compile_detector_sampler(seed=17).sample(1024, separate_observables=True)
            # A positive tag enables all allowed depolarizing faults. Only their
            # support, never their rates, is used in this distance calculation.
            tagged = noise.add_learnable_noise(d, ideal, np.full(actual, .001))
            distance = len(tagged.shortest_graphlike_error())
            for p in PARAMETERS:
                expected = (2*d*d-1 + 4*d*(d-1))*p
                rows.append(dict(d=d, basis=basis, P=p, sites=len(sites), edges=len(edges),
                                 expected=expected, controls=actual*p, delta=actual*p-expected,
                                 detectors=ideal.num_detectors, distance=distance, shots=len(sample[0]),
                                 detection_flips=int(sample[0].sum()), logical_flips=int(sample[1].sum())))
    return rows, local


def read(directory, stem):
    return np.genfromtxt(directory / (stem+'.csv'), delimiter=',', names=True, dtype=None,
                         encoding='utf-8').view(np.recarray)


def crossing(b):
    # Common piecewise-linear grid in log-log space. Stop at the first
    # non-decrease, missing sample or time gap, whichever occurs first.
    traces = []
    for d in DISTANCES:
        a = b[b.d == d]
        stop = np.flatnonzero((np.diff(a.physical) >= 0) | (np.diff(a.epoch) != 10))
        a = a[:stop[0]+1] if len(stop) else a
        traces.append((np.log(a.physical[::-1]), np.log(a.ler[::-1])))
    lo, hi = max(x[0] for x, _ in traces), min(x[-1] for x, _ in traces)
    if lo >= hi:
        raise ValueError('No shared physical error interval')
    grid = np.unique(np.concatenate([x[(x >= lo) & (x <= hi)] for x, _ in traces]))
    y = np.array([np.interp(grid, x, v) for x, v in traces])
    # Minimize variance exactly on each interval. The centred log LERs
    # interpolate from a to a+v, so the objective is quadratic in the fraction.
    centred = y-y.mean(axis=0)
    a, v = centred[:, :-1], np.diff(centred, axis=1)
    norm = (v*v).sum(axis=0)
    t = np.clip(-(a*v).sum(axis=0)/np.where(norm > 0, norm, 1), 0, 1)
    i = ((a+t*v)**2).sum(axis=0).argmin()
    x0 = grid[i] + t[i]*np.diff(grid)[i]
    pairs = {}
    for d, diff in zip(DISTANCES, np.diff(y, axis=0)):
        roots = set(grid[diff == 0])
        for j in np.flatnonzero(diff[:-1]*diff[1:] < 0):
            roots.add(grid[j] - np.diff(grid)[j]*diff[j]/(diff[j+1]-diff[j]))
        pairs[f'{d}-{d+2}'] = [np.exp(x) for x in sorted(roots)]
    ref, value = .00179, np.exp(x0)
    return dict(paper=ref, from_figure=value, delta=value-ref, relative=value/ref-1,
                within_5pct=bool(abs(value/ref-1) <= .05), interval=[np.exp(lo), np.exp(hi)],
                adjacent=pairs)


def fit(x, y, reference):
    slope = (x@y)/(x@x)
    return dict(n=len(x), red=reference, slope=slope, delta=slope-reference,
                relative=slope/reference-1, within_10pct=bool(abs(slope/reference-1) <= .10))


def slopes(c):
    for p in PARAMETERS:
        beam = c[(c.P == p) & (c.visible == 1)]
        for d in ['all', *DISTANCES]:
            a = beam if d == 'all' else beam[beam.d == d]
            yield dict(P=p, d=d, **fit(a.x, a.y, a.red_slope[0]))


def speed(b, ref):
    # Pre-specified: midpoint abscissa and secant velocity, positive gap only.
    coords = []
    for d in DISTANCES:
        a = b[b.d == d]
        q = (a.floor/a.ler)**(2/(d+1))
        dt = np.diff(a.epoch)
        x = 1 - (q[1:] + q[:-1])/2
        y = 100*np.diff(q)/dt
        coords.extend((d, u, v) for u, v, ok in zip(x, y, dt == 10) if ok)
    codes, x, y = np.array(coords).T
    for limit in (.5, .25):
        for d in ['all', *DISTANCES]:
            use = (x > 0) & (x <= limit)
            if d != 'all':
                use &= codes == d
            yield dict(max_gap=limit, d=d, **fit(x[use], y[use], ref))


def compare_axes(b, c):
    # Post hoc alignment. Match the leading retained marker per distance,
    # then advance only by object order. Never match noisy tails pointwise.
    starts = (10, 20, 30, 40, 40, 50, 50)
    for d, first in zip(DISTANCES, starts):
        a = b[b.d == d]
        q = dict(zip(a.epoch, (a.floor/a.ler)**(2/(d+1))))
        for point in c[(c.P == 30) & (c.d == d) & (c.visible == 1)]:
            t = first + 10*point.index
            if not all(i in q for i in (t-10, t, t+10)):
                continue
            yield dict(d=d, epoch=int(t), object=int(point.object), x=point.x, y=point.y,
                       caption_x=1-q[t], caption_y=5*(q[t+10]-q[t-10]),
                       reciprocal_x=1/q[t]-1, reciprocal_y=5*(1/q[t-10]-1/q[t+10]))


def axis_errors(points):
    errors = {}
    for name in ('caption', 'reciprocal'):
        for axis in ('x', 'y'):
            key = name+'_'+axis
            err = np.abs([r[key]-r[axis] for r in points])
            errors[key] = dict(mae=err.mean(), maximum=err.max())
    return dict(paired=len(points), **errors)


def analyze(folder, source=DATA):
    b, c, circuits = read(source, 'fig5b'), read(source, 'fig5c'), read(folder, 'circuits')
    local = read(folder, 'locality')
    expected = {(d, s, p) for d in DISTANCES for s in 'XZ' for p in PARAMETERS}
    if set(zip(circuits.d, circuits.basis, circuits.P)) != expected or len(circuits) != len(expected):
        raise ValueError('Incomplete circuit table')
    if (len(local) != len(expected)//3 or
            set(zip(local.d, local.basis)) != {(d, s) for d, s, _ in expected}):
        raise ValueError('Incomplete locality table')
    plateau = all(len(set(col[(local.d >= 7) & (local.basis == s)])) == 1
                  for col in (local.max_gates, local.group_max) for s in 'XZ')
    mapped = (np.all(local.detectors == 10*(local.d**2-1)) and
              np.all(local.groups == local.d**2-1) and local.max_probability_error.max() < 1e-10
              and local.links[(local.d == 3) & (local.basis == 'X')].item() == 116)
    ok = ((circuits.distance == circuits.d) & (circuits.delta == 0) &
          (circuits.sites == 2*circuits.d**2-1) & (circuits.edges == 4*circuits.d*(circuits.d-1)) &
          (circuits.detection_flips == 0) & (circuits.logical_flips == 0) & (circuits.shots == 1024))
    summary = []
    for d in DISTANCES:
        a = b[b.d == d]
        summary.append(dict(d=d, n=len(a), first=a.ler[0], last=a.ler[-1], floor=a.floor[0],
                            last_over_floor=a.ler[-1]/a.floor[0], factor=a.ler[0]/a.ler[-1]))
    visible = c[c.visible == 1]
    pooled = list(slopes(c))
    speeds = list(speed(b, c.red_slope[-1]))
    points = list(compare_axes(b, c))
    paired_fit = {}
    for name in ('caption', 'reciprocal'):
        xy = [(r[name+'_x'], r[name+'_y']) for r in points if r['reciprocal_x'] < 2]
        paired_fit[name] = fit(*np.array(xy).T, c.red_slope[-1])
    for name, rows in [('endpoints', summary), ('slopes', pooled), ('speed', speeds),
                       ('paired', points)]:
        write_csv(folder / (name+'.csv'), rows)
    windows = []
    for p in PARAMETERS:
        beam = visible[visible.P == p]
        for limit in (1, 2):
            a = beam[beam.x < limit]
            windows.append(dict(P=p, x_below=limit, **fit(a.x, a.y, a.red_slope[0])))
    return dict(paper_reproduced=False, independent_rl_training=False,
                structure=dict(circuits=len(expected)//3, shots=int(circuits.shots[circuits.P == 1].sum()),
                               all_match=bool(ok.all()), controls_max=int(circuits.controls.max())),
                locality=dict(mapping_matches=bool(mapped), plateau_from_7=plateau,
                              max_gates=int(local.max_gates.max()), group_max=int(local.group_max.max()),
                              max_probability_error=local.max_probability_error.max()),
                fig5b=dict(markers=len(b), threshold=crossing(b)),
                fig5c=dict(markers=len(c), visible=len(visible), x_above_one=int(sum(visible.x > 1)),
                           slopes=[r for r in pooled if r['d']=='all'],
                           midpoint=[r for r in speeds if r['d']=='all']),
                post_hoc=dict(axes=axis_errors(points), windows=windows, same_points=paired_fit))


def plot(folder, source, results):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager, ticker
    family = next((f for f in ('PingFang SC', 'Noto Sans CJK SC', 'Microsoft YaHei', 'SimHei')
                   if f in font_manager.get_font_names()), None)
    if family:
        plt.rcParams['font.family'] = ['DejaVu Sans', family]
    plt.rcParams.update({'axes.spines.top':False, 'axes.spines.right':False,
                         'axes.edgecolor':'#91a2b1', 'axes.labelcolor':'#283f53',
                         'text.color':'#112d44', 'xtick.color':'#385167','ytick.color':'#385167'})
    b, c, points = read(source, 'fig5b'), read(source, 'fig5c'), read(folder, 'paired')
    fig = plt.figure(figsize=(12, 8.4))
    g = fig.add_gridspec(2, 2, top=.85, bottom=.11, left=.08, right=.98, hspace=.52, wspace=.25)
    a, zoom, beam = [fig.add_subplot(grid) for grid in (g[0,0], g[0,1], g[1,0])]
    pair = g[1,1].subgridspec(1,2, wspace=.32)
    fig.text(.04, .94, '量子纠错控制  /  七种码距的交叉阈值与学习速度', fontsize=19)
    fig.text(.04, .895, 'Sivak 等  ·  图 5b、5c 原图复算    |    颜色表示码距 d，右下角比较两种公式', fontsize=11)
    colors = ['#da6741','#e39e2f','#90a538','#229d8c','#147fa1','#3d5eaa','#5e368e']
    for d, col in zip(DISTANCES, colors):
        tr = b[b.d == d]
        # A NaN breaks the path at missing epochs.
        x, y = np.full((2, 51), np.nan)
        x[tr.epoch//10], y[tr.epoch//10] = tr.physical*1000, tr.ler
        a.loglog(x, y, '.-', color=col, lw=1.25, ms=3.5, label=str(d))
        a.hlines(tr.floor[0], .322, .355, color=col, lw=2)
        zoom.loglog(x, 100*y, '.-', color=col, lw=1.6)
        scatter = c[(c.d == d) & (c.visible == 1)]
        beam.scatter(scatter.x, scatter.y, s=10, color=col, alpha=.8)
    threshold = results['fig5b']['threshold']['from_figure']*1000
    a.axvline(threshold, color='#253944', linestyle=':', lw=1)
    a.set_xticks([.4,.6,1,2,3])
    a.legend(title='d', loc='lower right', ncol=2, fontsize=8, columnspacing=.4, frameon=False)
    a.set_ylabel('逻辑错误率 LER')
    zoom.set(xlim=(1.62,1.99), ylim=(.73,2.04), ylabel='逻辑错误率 (%)')
    zoom.set_xticks([1.65,1.70,1.75,1.80,1.85,1.90,1.95])
    zoom.set_yticks([.8,1,1.2,1.4,1.6,1.8,2])
    for ax in (a.xaxis, zoom.xaxis, zoom.yaxis):
        ax.set_major_formatter(ticker.FormatStrFormatter('%g'))
        ax.set_minor_formatter(ticker.NullFormatter())
    zoom.axvline(1.79, color='#d44a33', ls='--', lw=1.1, label='论文 1.790')
    zoom.axvline(threshold, color='#253944', ls=':', lw=1.6, label=f'重算 {threshold:.3f}')
    zoom.legend(loc='upper left', frameon=False, fontsize=9)
    for ax in (a, zoom):
        ax.set_xlabel('探测器错误模型的平均错误概率  (×10⁻³)')
    for r, end in zip(results['fig5c']['slopes'], [.30,1.4,2.5]):
        beam.plot([0,end], [0,end*r['red']], color='#d53646', lw=1.7)
        beam.text(end-.02, end*r['red']+.20, f"P={r['P']}", ha='center', fontsize=9)
    beam.set(xlim=(-.05,2.65), ylim=(-.25,4.86), xlabel='图 5c 横坐标', ylabel='图 5c 纵坐标')
    for ax, title in [(a,'A   图 5b 的轨迹和下限'), (zoom,'B   七条曲线的交叉区'),
                      (beam,'C   图 5c 的框内点与原图红线')]:
        ax.set_title(title, loc='left', pad=12)
    for i, axis in enumerate(('x','y')):
        ax = fig.add_subplot(pair[0,i])
        ax.plot([0,3],[0,3], color='#759099', lw=1, ls='--')
        for prefix, name, col in [('caption','图注','#da6741'), ('reciprocal','倒数','#147fa1')]:
            ax.scatter(points[axis], points[prefix+'_'+axis], label=name, s=8, color=col, alpha=.75)
        ax.set(xlim=(-.1,3.1), ylim=(-.1,3.1), xlabel='图 5c '+('横' if not i else '纵')+'坐标')
        if not i:
            ax.set_title('D   从图 5b 推算图 5c 的两个坐标  (P=30)', loc='left', pad=12)
            ax.set_ylabel('图 5b 推算值')
            ax.legend(loc='upper left', frameon=False, fontsize=9)
    for ax in fig.axes:
        ax.set_axisbelow(True)
        ax.grid(color='#e5ebf1', lw=.6)
    fig.text(.04, .023, f'右下角每种公式使用相同的 {len(points)} 个点。虚线表示推算值等于原图读数。各图均取自论文，未独立重训。', fontsize=10)
    fig.savefig(folder/'scaling.png', dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path, help='Destination metrics.json')
    parser.add_argument('--source', default=DATA, type=Path, help='Folder with the two figure CSVs')
    parser.add_argument('--collect', action='store_true', help='Reuse circuits.csv and locality.csv')
    args = parser.parse_args()
    folder = args.output.parent
    folder.mkdir(parents=True, exist_ok=True)
    if not args.collect:
        circuits, local = structures()
        write_csv(folder/'circuits.csv', circuits)
        write_csv(folder/'locality.csv', local)
    result = analyze(folder, args.source)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    plot(folder, args.source, result)
