"""Compare ED8a per-round suppression with the 60 vector markers and old windows."""
import argparse
import csv
import json
import math
from pathlib import Path

import ed8a_rounds as base
from sample_ed8a_correlated import OLD

DATA = OLD.parents[1]/'ed8a-correlated-20261216'
MODES = ('standard', 'correlated', 'undecomposed', 'november')
N = base.SHOTS_PER_POINT


def paired(cells, total=N):
    if len(cells) != 4 or any(type(c) != int or c < 0 for c in cells) or sum(cells) != total:
        raise ValueError('invalid contingency table')
    _, a, b, both = cells
    delta = (b-a)/total
    se = math.sqrt(max(0., ((a+b)/total-delta**2)/(total-1)))
    return dict(standard=a+both, correlated=b+both, matched_delta=delta,
                matched_delta95=[delta-1.96*se, delta+1.96*se])


def index(records, expected):
    items = {(r['distance'], r['rounds']): r for r in records}
    if len(items) != len(records) or set(items) != expected:
        raise ValueError('unexpected grid')
    return items


def load_points(data):
    archive = (base.DEFAULT_RESULTS/'records.jsonl').read_text().splitlines()
    grid = {(d, n) for d in base.GRID_DISTANCES for n in range(1, 21)}
    endpoints = {(d, n) for d, n in grid if n in base.GRID_ROUNDS}
    nov = index(list(map(json.loads, archive)), grid)
    prev = index(json.loads(OLD.read_text())['records'], endpoints)
    rows = index(json.loads((data/'counts.json').read_text())['records'], endpoints)
    rows.update(index(json.loads((data/'extended.json').read_text())['records'], grid-endpoints))
    points = {}
    for key, row in rows.items():
        d, n = key
        summary = row['sampling_summary']
        if (summary['seed'], summary['shots'], summary['batch'], row['circuit_sha256']) != (
                base.seed_for(d, n), N, base.BATCH, nov[key]['circuit_sha256']):
            raise ValueError('changed circuit or sampling settings')
        point = paired(row['cells'])
        if key in prev:
            if summary != prev[key]['sampling_summary'] or point['standard'] != prev[key]['standard']['errors']:
                raise ValueError('replay differs')
            point['undecomposed'] = prev[key]['undecomposed']['errors']
        else:
            point['undecomposed'] = row['undecomposed']
        point['november'] = nov[key]['logical_errors']
        point.update(distance=d, rounds=n, november_shots=nov[key]['shots'])
        for mode in MODES:
            shots = point['november_shots'] if mode == 'november' else N
            point[mode] = dict(shots=shots, rounds=n, **base.summarize(point[mode], shots, n))
        points[key] = point
    return points


def compare(data=DATA):
    points = load_points(data)
    with (data/'reference.csv').open(newline='') as stream:
        ref = list(csv.DictReader(stream))
    readings = json.loads(base.DEFAULT_READINGS.read_text())['series']
    windows = {(s['distance'], int(n)): v for s in readings
               for n, v in s['ratio_reading_ranges'].items()}
    keys = [(d, n) for d in base.GRID_DISTANCES[:-1] for n in range(1, 21)]
    if [(int(x['distance']), int(x['rounds'])) for x in ref] != keys:
        raise ValueError('wrong figure series')
    idle_grid = {(d, n) for d in base.GRID_DISTANCES for n in (1, 4, 20)}
    idle = index(json.loads((data/'idle.json').read_text())['records'], idle_grid)
    for (d, n), item in idle.items():
        if (item['seed'] != 2026131600+100*d+n or
                item['shots'] != (1_000_000 if n == 1 else N) or
                not 0 < item['errors'] < item['shots']/2):
            raise ValueError('unexpected idle diagnostic')
    ratios = []
    drops = []
    for (d, n), target in zip(keys, ref):
        r = float(target['ratio'])
        lo, hi = windows.get((d, n), (None, None))
        if lo is not None and not lo <= r <= hi:
            raise ValueError('vector point outside prior reading')
        row = dict(distance=d, next_distance=d+2, rounds=n, paper=r,
                   bar_half=float(target['bar_half']), window_lo=lo, window_hi=hi)
        for mode in MODES:
            result = base.ratio_stats(points[d, n][mode], points[d+2, n][mode])
            value = result['ratio']
            row.update({mode: value, mode+'_delta': value-r, mode+'_lower': result['lower'],
                        mode+'_upper': result['upper'], mode+'_se': result['standard_error'],
                        mode+'_in_window': None if lo is None else lo <= value <= hi})
        res = base.ratio_stats(idle[d, n], idle[d+2, n]) if (d, n) in idle else {}
        row.update(initial_idle=res.get('ratio'), idle_delta=res['ratio']-r if res else None,
                   idle_lower=res.get('lower'), idle_upper=res.get('upper'),
                   idle_in_window=None if lo is None else lo <= res['ratio'] <= hi)
        ratios.append(row)
    for d in base.GRID_DISTANCES[:-1]:
        r4, r20 = [x for x in ratios if x['distance'] == d and x['rounds'] in (4, 20)]
        change = dict(distance=d, paper=1-r20['paper']/r4['paper'])
        for mode in MODES:
            change[mode] = base.decrease(*(dict(ratio=r[mode], standard_error=r[mode+'_se'])
                                            for r in (r4, r20)))
        drops.append(change)
    stats = {}
    for mode in MODES:
        errors = [abs(x[mode+'_delta']) for x in ratios]
        stats[mode] = dict(mae=sum(errors)/60, rmse=math.sqrt(sum(e*e for e in errors)/60),
                           max_abs=max(errors), hits=sum(x[mode+'_in_window'] is True for x in ratios))
    return dict(paper_reproduced=False, shots=80*N, replayed_shots=20*N, new_shots=60*N,
                stats=stats, decrease=drops,
                initial_idle=dict(hits=sum(x['idle_in_window'] is True for x in ratios),
                                  shots=sum(x['shots'] for x in idle.values())), points=[points[k] for k in sorted(points)],
                max_center_difference=max(abs(float(r['center_minus_bar'])) for r in ref)), ratios


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--data', type=Path, default=DATA)
    args = parser.parse_args()
    metrics, rows = compare(args.data)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')
    with args.output.with_name('comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(metrics['stats'])


if __name__ == '__main__':
    main()
