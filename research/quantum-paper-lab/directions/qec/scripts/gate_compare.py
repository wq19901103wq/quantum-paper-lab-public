"""Rebuild the table comparisons from archived counts without ML dependencies."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean, median, pstdev, stdev

ROOT = Path(__file__).resolve().parents[1]


def scores(data, table, x, branch):
    paper = branch == 'paper'
    d, p = (int(x), 10) if table == 1 else (7, round(x*10000) if table == 3 else 10)
    entry = data['scores'][f'{"paper" if paper else "repo"}-d{d}-p{p if paper else 10}-s42']
    if not paper and p != 10:
        s = entry['frozen'][str(p)]
    else:
        s = entry['file' if branch == 'repo_file' else 'held']
    n = s['n']
    if table == 2:
        r = next(g for g in s['gate'] if g['threshold'] == x)
        err = r['disagree' if branch == 'repo_file' else 'wrong']
        return dict(fast=1-r['sent']/n, sent=r['sent']/n, accuracy=1-err/n)
    err = s['disagree' if branch == 'repo_file' else 'nn_wrong']
    return dict(accuracy=1-err/n, confidence=s['confidence'],
                us=s['seconds']*1e6/n, rate=n/s['seconds'])


def grid_stats(g, branch):
    rows = g['trials'][:3 if branch == 'repo3' else 6]
    stats = dict(d=g['d'], p=g['p'], shots=5000, data=g['d']**2,
                 detectors=g['detectors'], lines=g['lines'], observables=g['observables'])
    field = {'network': 'nn_wrong', 'gated': 'gate_wrong'}.get(branch, 'mwpm_wrong')
    ler = [t[field]/5000 for t in rows]
    secs = [t['seconds'] for t in rows]
    for metric, values in [('ler', ler), ('accuracy', [1-v for v in ler]),
                           ('seconds', secs), ('rate', [5000/v for v in secs])]:
        stats[metric] = mean(values)
        stats['sd_'+metric] = pstdev(values)
    return stats


def comparisons(data, references):
    variants = {}
    for branch in ('network', 'gated', 'paper_mwpm', 'repo3', 'repo6'):
        mode = 'repo' if branch.startswith('repo') else 'paper'
        grid = {(g['d'], g['p']): grid_stats(g, branch) for g in data['grids'] if g['mode'] == mode}
        assert len(grid) == 30
        variants[branch] = grid
    for row in references:
        t, setting, p, metric, source = row
        table = int(t)
        x = float(setting) if table != 10 else None
        values = {}
        if table <= 3:
            for b in ('paper', 'repo_file', 'repo_held'):
                values[b] = scores(data, table, x, b)[metric]
        elif table == 4:
            for mode, rows in data['throughput'].items():
                rates = [50000/r['seconds'] for r in rows if r['batch'] == x]
                for opname, v in [('first', rates[0]), ('median', median(rates))]:
                    values[mode+'_'+opname] = v if metric == 'rate' else 1e6/v
        else:
            for b, grid in variants.items():
                if b in ('network', 'gated') and (table not in (6, 7, 10) or
                        metric.removeprefix('sd_') not in ('accuracy', 'ler')):
                    continue  # do not assign MWPM timing to the network
                if table == 5:
                    if b in ('paper_mwpm', 'repo6'):
                        values[b] = grid[x, .001][metric]
                elif table < 10:
                    values[b] = grid[x, float(p)][metric]
                else:
                    base = metric.removeprefix('sd_')
                    if metric.startswith('sd_') and base in ('d', 'p', 'detectors', 'lines', 'observables'):
                        values[b] = stdev(v[base] for v in grid.values())
                    else:
                        values[b] = mean(v[metric] for v in grid.values())
        for branch, actual in values.items():
            yield [t, setting, p, metric, source, branch, actual, actual-float(source)]


def write(metrics, output):
    with (ROOT/'references/confidence-gate.csv').open() as f, output.open('w') as dest:
        refs = csv.reader(f)
        writer = csv.writer(dest, lineterminator='\n')
        writer.writerow(next(refs)+['branch', 'observed', 'delta'])
        writer.writerows(comparisons(json.loads(metrics.read_text()), refs))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--metrics', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    opt = ap.parse_args()
    write(opt.metrics, opt.output)
