"""SI Eq. (3) remains primary; three other sign pairs are diagnostics only.

Offline replay: --states states.csv --output DIR/metrics.json.
Numerical run: --simulate --workers 4 --output DIR/metrics.json.
Only missing states are solved; archived standard values are never rerun.
No fitting, translation, interpolation or choice of signs by agreement.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
from statistics import median

from birnbaum_fort import STATE_KEYS, CHANGE_KEYS, LIMITS, physical

ROOT = Path(__file__).resolve().parents[1]
RED = ROOT/'results/birnbaum-blockade-2005-20261213/figure2.csv'
BLACK = ROOT/'results/birnbaum-fort-20261215/comparison.csv'
SIGNS = ((4.4, -43.), (-4.4, -43.), (4.4, 43.), (-4.4, 43.))
KEYS = ('split', 'trap', 'drive_mode', 'x', 'model')
FIELDS = KEYS + STATE_KEYS + ('error',)


def key(r):
    return tuple(r[k] for k in KEYS)


def state(r, mode, split=4.4, trap=-43.):
    return dict(split=split, trap=trap, drive_mode=mode, x=float(r['x']),
                model=r['model'], **{k: float(r[k]) for k in STATE_KEYS},
                error=r.get('error', ''))


def archives(red=RED, black=BLACK):
    points, states = [], {}
    hashes = {}
    for mode, path in (('y', red), ('z', black)):
        hashes[mode] = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        with Path(path).open(newline='', encoding='utf-8') as f:
            for r in csv.DictReader(f):
                if r['model'] not in ('N3', 'N4'):
                    continue
                s = state(r, mode)
                k = key(s)
                if k in states and states[k] != s:
                    raise ValueError('Conflicting archive states')
                states[k] = s
                if r['model'] != 'N4':
                    continue
                if mode == 'z':
                    refs = [(r['task'], float(r['paper']))]
                else:
                    refs = [('log_g', math.log10(float(r['figure_g2'])))]
                    if r['figure_T']:
                        refs.append(('T', float(r['figure_T'])))
                for task, paper in refs:
                    points.append(dict(index=len(points), drive_mode=mode,
                                       x=s['x'], task=task, paper=paper))
    return points, states, hashes


def required(points):
    return {(split, trap, p['drive_mode'], p['x'], model)
            for split, trap in SIGNS for p in points for model in ('N3', 'N4')}


def read_states(path, expected):
    found = {}
    with Path(path).open(newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != list(FIELDS):
            raise ValueError('Unexpected states header')
        for r in reader:
            s = state(r, r['drive_mode'], float(r['split']), float(r['trap']))
            k = key(s)
            if k not in expected or k in found:
                raise ValueError('Unexpected or duplicate new state')
            if not all(math.isfinite(s[n]) for n in STATE_KEYS + ('x', 'split', 'trap')):
                raise ValueError('Nonfinite state')
            found[k] = s
    return found


@lru_cache(maxsize=2)
def operators(model):
    from birnbaum_blockade import operators as build
    return build(int(model[1:]))


def solve(k):
    from birnbaum_blockade import stationary, CORRECTED
    if tuple(CORRECTED) != (33.9, 4.1, 2.6, 4.4, -43.):
        raise ValueError('Upstream parameters changed')
    split, trap, mode, x, model = k
    values = stationary(operators(model), x, 33.9, 4.1, 2.6,
                        split, trap, drive_mode=mode)
    return state(dict(zip(KEYS, k), **values), mode, split, trap)


def comparison(points, states):
    rows = []
    for split, trap in SIGNS:
        for p in points:
            pair = [states.get((split, trap, p['drive_mode'], p['x'], m))
                    for m in ('N3', 'N4')]
            low, high = pair
            changes = {n: abs(low[n]/high[n]-1)
                       if low and high and high[n] != 0 else None for n in CHANGE_KEYS}
            converged = bool(low and high and physical(low) and physical(high)
                             and all(v is not None and v < .01 for v in changes.values()))
            sim = None
            if high:
                v = high['g2'] if p['task'] == 'log_g' else high['transmission']
                if math.isfinite(v) and (p['task'] != 'log_g' or v > 0):
                    sim = math.log10(v) if p['task'] == 'log_g' else v
            delta = sim-p['paper'] if sim is not None else None
            within = delta is not None and abs(delta) <= LIMITS[p['task']]
            ok = bool(high and physical(high))
            row = dict(**p, split=split, trap=trap,
                       role='primary_eq3' if (split, trap) == SIGNS[0] else 'sign_diagnostic',
                       simulation=sim, delta=delta, tolerance=LIMITS[p['task']],
                       within_half_linewidth=within, physical=ok,
                       n3_n4_converged=converged,
                       accepted=bool(within and ok and converged),
                       missing_n3=low is None, missing_n4=high is None)
            row.update({'relative_change_'+n: v for n, v in changes.items()})
            rows.append(row)
    summary = []
    for split, trap in SIGNS:
        for mode in ('y', 'z'):
            for task in LIMITS:
                group = [r for r in rows if (r['split'], r['trap'], r['drive_mode'],
                                            r['task']) == (split, trap, mode, task)]
                errors = [abs(r['delta']) for r in group if r['delta'] is not None]
                peaks = {}
                for name, field in (('paper', 'paper'), ('simulation', 'simulation')):
                    available = [r for r in group if r[field] is not None]
                    peak = max(available, key=lambda r: r[field]) if available else None
                    peaks[name] = dict(x=peak['x'], value=peak[field]) if peak else None
                summary.append(dict(split=split, trap=trap, drive_mode=mode, task=task,
                    count=len(group), computed=len(errors),
                    within=sum(r['within_half_linewidth'] for r in group),
                    physical=sum(r['physical'] for r in group),
                    converged=sum(r['n3_n4_converged'] for r in group),
                    accepted=sum(r['accepted'] for r in group),
                    median_abs_delta=median(errors) if errors else None,
                    max_abs_delta=max(errors) if errors else None, sampled_peaks=peaks))
    return rows, summary


def write_csv(path, fields, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def run(output, states_path=None, simulate=False, workers=4):
    if workers < 1:
        raise ValueError('workers must be positive')
    output = Path(output)
    if output.name in ('states.csv', 'comparison.csv'):
        raise ValueError('Output collides with CSV')
    points, archived, hashes = archives()
    expected = required(points) - archived.keys()
    new = read_states(states_path, expected) if states_path else {}
    missing = sorted(expected-new.keys())
    output.parent.mkdir(parents=True, exist_ok=True)
    if simulate:
        def save():
            tmp = output.parent/'states.csv.tmp'
            write_csv(tmp, FIELDS, [new[k] for k in sorted(new)])
            tmp.replace(output.parent/'states.csv')

        def collect(solutions):
            for s in solutions:
                new[key(s)] = s
                if len(new) % 64 == 0:
                    save()
            save()

        if workers == 1:
            collect(map(solve, missing))
        else:
            with ProcessPoolExecutor(max_workers=workers) as pool:
                collect(pool.map(solve, missing))
    combined = dict(archived)
    combined.update(new)
    rows, summary = comparison(points, combined)
    write_csv(output.parent/'comparison.csv', list(rows[0]), rows)
    report = dict(paper_reproduced=False, primary_signs=dict(split=4.4, trap=-43.),
        parameters=dict(g=33.9, kappa=4.1, gamma=2.6, empty_cavity_n=.05),
        reference_sha256=hashes, reference_rows=len(points),
        archived_states=len(archived), new_states=len(new),
        missing_states=len(required(points)-combined.keys()),
        summary=summary, convergence=dict(keys=list(CHANGE_KEYS), relative_limit=.01, denominator='N4'),
        limitations=['Other signs are diagnostics, never replacements for Eq. (3).',
                     'Peaks are maxima at published vertices, not continuous extrema.',
                     'Missing N3/N4 or nonphysical states cannot pass.',
                     'No new source search; archived source review and solver reused.'])
    output.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--states', type=Path)
    parser.add_argument('--simulate', action='store_true')
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error('--workers must be positive')
    run(args.output, args.states, args.simulate, args.workers)


if __name__ == '__main__':
    main()
