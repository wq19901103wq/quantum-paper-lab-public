"""Compare AtomMovr Fig. 3 times and Table 1 exponents with independent simulations."""
import argparse
import ast
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
from scipy.optimize import curve_fit
import xarray as xr

from run_atommovr_fig4 import COMMIT, dump, now, sha

SIDES = [10, 14, 18, 22, 26, 30]
N = [49, 81, 144, 225, 324, 441]
HEURISTICS = ['Hungarian', 'ParHungarian', 'BalanceCompact']
BOUNDS = ['Z*', 'Z* (grid)']
SERIES = HEURISTICS + BOUNDS
INK = ['#52bc7e', '#f57f38', '#565656', '#8bb0dd', '#542c7f']
PUBLISHED = dict(zip(SERIES, [1.45, 1.26, .84, .45, .45]))
PUBLISHED_ERROR = dict(zip(SERIES, [.01, .01, .02, .06, .06]))
P0 = dict(zip(SERIES, [(1.6,.1), (1.1,.01), (1,.01), (1,.01), (1.6,.1)]))


def read_figure(path):
    """Recover arithmetic centers of the paper's ±10% bars on log axes."""
    by_ink = {c: {} for c in INK}
    def ms(y):
        return 10**((103.5064-y)/(149.6628-103.5064))
    for el in ET.parse(path).iter():
        if el.get('d') != 'M0 0V4.023':
            continue
        a, b, c, d, x, y = map(float, el.attrib['transform'][7:-1].split(','))
        assert (a, b, c, d) == (1, 0, 0, -1)
        target = round(100 * 2**((x-107.3645)/(148.9199-107.3645)))
        points = by_ink[el.attrib['stroke']]
        assert target in N and target not in points
        points[target] = (ms(y)+ms(y-4.023))/2
    return {name: [by_ink[color][n] for n in N] for name, color in zip(SERIES, INK)}


def read_reference(folder):
    svg = folder/'Fig_3_final.svg'
    nc = folder/'fig3_final_260508.nc'
    digests = {p.name: sha(p) for p in (svg, nc)}
    assert digests[svg.name] == 'd13a7fee155e3cc1b105d364db196764a35aa49faa105bc22c87e7ae515ca2d8'
    assert digests[nc.name] == '85b0060319e975f1a3f303b0a8bca6f2710aab1b4051e9bb61809852dcd08e90'
    digitized = read_figure(svg)
    means = dict(digitized)
    with xr.open_dataset(nc, engine='scipy') as ds:
        assert ds['algorithm'].values.tolist() == ['Hungarian','Parallel Hungarian','Balance & Compact']
        assert ds['sys size'].values.tolist() == SIDES and ds['error model'].item() == 'ZeroNoise'
        s = ds.isel({'target':0, 'error model':0, 'physical params':0, 'num rounds':0})
        for i, method in enumerate(HEURISTICS):
            for j, n in enumerate(N):
                assert ast.literal_eval(s['n targets'].values[i,j]) == [n]*100
                assert ast.literal_eval(s['filling fraction'].values[i,j]) == [1.0]*100
            means[method] = (1000*s['time'].values[i]).tolist()
            np.testing.assert_allclose(means[method], digitized[method], rtol=.0001)
    deviation = max(np.max(abs(np.array(digitized[m])/means[m]-1)) for m in HEURISTICS)
    urls = {nc.name: f'https://raw.githubusercontent.com/bernienlab/atommovr/{COMMIT}/data/{nc.name}',
            svg.name: f'https://arxiv.org/html/2508.02670v2/{svg.name}'}
    dump(folder/'run.json', dict(status='passed', exit_code=0, run_format='standalone',
         command=[sys.executable, *sys.argv], scope='Fig. 3 archive and vector markers; Table 1 printed exponents.',
         identity='author_data_recalculation', paper_reproduced=False,
         completed_at=now(), upstream_commit=COMMIT, source_files=urls, sha256=digests,
         paper_pdf='https://arxiv.org/pdf/2508.02670v2', figure_page=4, table_page=5,
         new_simulation_shots=0))
    dump(folder/'metrics.json', dict(target_sites=N, reservoir_side=SIDES, paper_times_ms=means,
         svg_times_ms=digitized, max_archive_svg_relative_difference=deviation,
         heuristic_successes_per_point=100, exponent=PUBLISHED, exponent_error=PUBLISHED_ERROR,
         external_table1={'Tetris [34]':'1.03(7)', 'Hungarian [34]':'1.6(1)'}))
    return means


def read_shots(folder, method, i):
    shots = []
    for first in range(0, 100, 10):
        shots.extend(json.loads((folder/'shots'/f'{method}-{i}-{first:02}.json').read_text()))
    assert [s['shot'] for s in shots] == list(range(100))
    return shots


def compare_times(fresh, ref):
    run = json.loads((fresh/'run.json').read_text())
    assert run['status'] == 'passed' and run['completed_chunks'] == 300
    rows = []
    for i, n in enumerate(N):
        for method in HEURISTICS + ['notebook', 'same_target']:
            shots = read_shots(fresh, method, i)
            if method in HEURISTICS:
                actual_n, side, mapping = n, SIDES[i], 'algorithm'
                assert all(s['success'] == (s['fill'] == 1) == (s['time_ms'] is not None) for s in shots)
                groups = [(method, [s['time_ms'] for s in shots if s['success']])]
            else:
                actual_n = SIDES[i]**2 if method == 'notebook' else n
                side, mapping = int(np.ceil(np.sqrt(actual_n/.5))), method
                assert all(s['target_sites'] == actual_n and s['reservoir_side'] == side and
                           s['loaded'] >= actual_n and s['euclidean_ms'] <= s['moves_ms']+1e-12 for s in shots)
                groups = [(name, [s[key] for s in shots])
                          for name, key in zip(BOUNDS, ['euclidean_ms', 'moves_ms'])]
            for name, times in groups:
                assert times and np.all(np.isfinite(times)) and min(times) >= 0
                paper = ref[name][i]
                avg = float(np.mean(times))
                rows.append(dict(method=name, mapping=mapping, axis_n=n, actual_n=actual_n,
                                 reservoir_side=side, n_samples=100, times_count=len(times),
                                 paper_ms=paper, mean_ms=avg, sd_ms=np.std(times),
                                 delta_ms=avg-paper, delta_percent=100*(avg/paper-1)))
    return rows


def fit(rows, xfield):
    m = rows[0]['method']
    x = np.array([r[xfield] for r in rows])
    y = np.array([r['mean_ms'] for r in rows])
    bound = m in BOUNDS
    sigma = [r['sd_ms'] for r in rows] if bound else y/np.sqrt(100)
    (b, c), cov = curve_fit(lambda x, b, c: c*x**b, x, y, sigma=sigma,
                            p0=P0[m], absolute_sigma=bound, maxfev=100000)
    return dict(method=m, mapping=rows[0]['mapping'], x=xfield, target_counts=x,
                exponent=b, exponent_error=np.sqrt(cov[0,0]), prefactor_ms=c,
                paper_exponent=PUBLISHED[m], delta=b-PUBLISHED[m])


def plot(rows, out):
    colors = dict(zip(SERIES, ['#18734f','#be4d0d','#424242','#206a9e','#76438c']))
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.8, 5.5), layout='constrained')
    for ax, methods in [(a, HEURISTICS), (b, BOUNDS)]:
        for m in methods:
            data = [r for r in rows if r['method'] == m and r['mapping'] != 'same_target']
            paper = [r['paper_ms'] for r in data]
            ax.plot(N, paper, '-', marker='o', fillstyle='none', ms=8, color=colors[m], lw=1.3, label=m)
            ax.plot(N, [r['mean_ms'] for r in data], '--', marker='x', ms=6, color=colors[m], lw=1.3)
            if m in BOUNDS:
                same = [r['mean_ms'] for r in rows if r['method']==m and r['mapping']=='same_target']
                ax.plot(N, same, ':', marker='+', ms=7, color=colors[m], lw=1.7)
        ax.set_xscale('log')
        ax.set_yscale('log')
        ax.set_xticks(N, labels=N, minor=False)
        ax.tick_params('x', which='minor', bottom=False, labelbottom=False)
        ax.set_xlabel('Target sites on the published axis')
        ax.grid(which='major', alpha=.23)
        ax.legend(loc='upper left', frameon=False)
    a.set_ylabel('Mean successful rearrangement time (ms)')
    b.set_ylabel('Mean time lower bound (ms)')
    a.set_title('Rearrangement algorithms', loc='left')
    b.set_title('Bottleneck matching bounds', loc='left')
    b.set_yticks([.1,.15,.2,.3,.4], labels=['0.10','0.15','0.20','0.30','0.40'])
    b.tick_params('y', which='minor', labelleft=False)
    legend = [Line2D([], [], color='#303030', ls=ls, marker=sym, fillstyle='none', label=label)
              for ls, sym, label in [('-', 'o', 'Paper'), ('--','x','Rerun (notebook sizes)'),
                                     (':','+','Rerun (matched target count)')]]
    fig.legend(handles=legend, loc='outside lower center', ncol=3, frameon=False)
    fig.savefig(out, dpi=175)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('simulation', type=Path)
    args = parser.parse_args()
    rows = compare_times(args.simulation, read_reference(args.reference))
    fits = []
    for m in SERIES:
        for mode in (['notebook', 'same_target'] if m in BOUNDS else ['algorithm']):
            group = [r for r in rows if r['method']==m and r['mapping']==mode]
            fits.append(fit(group, 'axis_n'))
            if mode == 'notebook':
                fits.append(fit(group, 'actual_n'))
    dump(args.simulation/'metrics.json', dict(time_unit='ms', rows=rows, fits=fits))
    plot(rows, args.simulation/'comparison.png')
    path = args.simulation/'run.json'
    run = json.loads(path.read_text())
    run.update(scope='Fig. 3 and Table 1: three rearrangement algorithms and two theoretical bounds.',
               identity='fresh_simulation', paper_reproduced=False,
               completed_heuristic_trials=sum(r['n_samples'] for r in rows if r['mapping']=='algorithm'),
               completed_paired_bound_initial_states=sum(r['n_samples'] for r in rows if r['method']=='Z*'),
               completed_bound_values=sum(r['times_count'] for r in rows if r['method'] in BOUNDS))
    dump(path, run)


if __name__ == '__main__':
    main()
