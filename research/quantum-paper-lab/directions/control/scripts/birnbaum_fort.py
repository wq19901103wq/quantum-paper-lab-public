"""Birnbaum 2005 SI Fig. 2 black dashed zz, fixed corrected parameters.

H=g*V-x*g*N-split*n_y+trap*e*beta[abs(m)]
  +i*kappa*sqrt(.05)*(a_z.dag()-a_z); beta from SI Eq. (3).
Jumps: sqrt(2*kappa)*a_z,y and sqrt(2*gamma)*D_q.
No fitting, interpolation, training or model selection. N4 is predefined.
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

LIMITS = {'log_g': .0355, 'T': .00164}
PARAMETERS = (33.9, 4.1, 2.6, 4.4, -43.)
MODELS = ('N3', 'N4', 'caps_z2_y1')
CHANGE_KEYS = ('n_z', 'factorial2', 'g2', 'transmission')
STATE_KEYS = ('cutoff', 'dimension', 'n_z', 'factorial2', 'g2',
              'transmission', 'edge', 'residual', 'trace_error',
              'hermiticity', 'min_eigenvalue')


def read_reference(path):
    """Retain every vertex in input order, including seams at repeated x."""
    with Path(path).open(encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ['task', 'x', 'paper']:
            raise ValueError('Expected task,x,paper header')
        rows = []
        for i, r in enumerate(reader):
            if None in r or any(r.get(k) is None for k in ('task', 'x', 'paper')):
                raise ValueError('Malformed reference row')
            task, x, paper = r['task'], float(r['x']), float(r['paper'])
            if task not in LIMITS or not all(map(math.isfinite, (x, paper))):
                raise ValueError('Unknown task or nonfinite reference')
            if task == 'T' and paper < 0:
                raise ValueError('Negative reference T')
            rows.append(dict(index=i, task=task, x=x, paper=paper))
    if {r['task'] for r in rows} != set(LIMITS):
        raise ValueError('Both log_g and T required')
    return rows


@lru_cache(maxsize=3)
def operators(label):
    from birnbaum_blockade import operators as implementation
    return implementation(3 if label == 'N3' else 4,
                          (2, 1) if label == 'caps_z2_y1' else None)


def physical(r):
    return (all(math.isfinite(r[k]) for k in STATE_KEYS)
            and all(0 <= r[k] < 1e-9 for k in
                    ('residual', 'trace_error', 'hermiticity'))
            and r['min_eigenvalue'] >= -1e-9
            and all(r[k] > 0 for k in CHANGE_KEYS)
            and -1e-9 <= r['edge'] <= 1+1e-9)


def solve(x):
    # Import only inside the numerical boundary: metadata/tests need stdlib only.
    from birnbaum_blockade import stationary, CORRECTED
    if tuple(CORRECTED) != PARAMETERS:
        raise ValueError('Upstream CORRECTED parameters differ')
    states = {}
    for label in MODELS:
        try:
            r = stationary(operators(label), x, *CORRECTED, drive_mode='z')
            if not all(math.isfinite(r[k]) for k in STATE_KEYS):
                raise ValueError('Nonfinite stationary result')
            states[label] = dict(values=r, error='')
        except (ArithmeticError, ValueError) as exc:
            states[label] = dict(values=None, error=str(exc))
    return dict(x=x, states=states)


def relative_change(a, b):
    if not all(map(math.isfinite, (a, b))) or b == 0:
        return None
    return abs(a/b-1)


def compare(points, states):
    by_x = {}
    for s in states:
        if s['x'] in by_x:
            raise ValueError('Repeated solved detuning')
        by_x[s['x']] = s['states']
    if set(by_x) != {p['x'] for p in points}:
        raise ValueError('Solved detunings do not match reference')
    rows = []
    for p in points:
        models = by_x[p['x']]
        low, high = (models[k]['values'] for k in ('N3', 'N4'))
        changes = {k: relative_change(low[k], high[k]) if low and high else None
                   for k in CHANGE_KEYS}
        converged = bool(low and high and physical(low) and physical(high)
                         and all(v is not None and v < .01 for v in changes.values()))
        for label in MODELS:
            state = models[label]
            values = state['values']
            ok = bool(values and physical(values))
            sim = None
            if values:
                v = values['g2'] if p['task'] == 'log_g' else values['transmission']
                if math.isfinite(v) and (p['task'] != 'log_g' or v > 0):
                    sim = math.log10(v) if p['task'] == 'log_g' else v
            delta = sim-p['paper'] if sim is not None else None
            within = delta is not None and abs(delta) <= LIMITS[p['task']]
            row = dict(**p, model=label, role='standard' if label == 'N4' else
                       'convergence' if label == 'N3' else 'fixed_sensitivity',
                       simulation=sim, delta=delta, tolerance=LIMITS[p['task']],
                       within_half_linewidth=within, physical=ok,
                       n3_n4_converged=converged,
                       convergence_scope='uncapped_N3_vs_N4_only',
                       accepted=bool(label == 'N4' and within and ok and converged),
                       error=state['error'])
            row.update({'relative_change_'+k: v for k, v in changes.items()})
            row.update({k: values[k] if values else None for k in STATE_KEYS})
            rows.append(row)
    summary = {}
    for label in MODELS:
        summary[label] = {}
        for task in LIMITS:
            selected = [r for r in rows if r['model'] == label and r['task'] == task]
            errors = [abs(r['delta']) for r in selected if r['delta'] is not None]
            summary[label][task] = dict(count=len(selected), computed=len(errors),
                within=sum(r['within_half_linewidth'] for r in selected),
                physical=sum(r['physical'] for r in selected),
                converged=sum(r['n3_n4_converged'] for r in selected),
                accepted=sum(r['accepted'] for r in selected),
                median_abs_delta=median(errors) if errors else None,
                max_abs_delta=max(errors) if errors else None)
    return summary, rows


def write_outputs(output, points, states, reference_hash):
    summary, rows = compare(points, states)
    metrics = dict(paper_reproduced=False,
        figure='Birnbaum 2005 supplement page 3 Fig. 2 black dashed zz',
        source_id='kimble-publication-ev7p1-k4c06',
        reference_sha256=reference_hash, drive_mode='z',
        parameters=dict(zip(('g', 'kappa', 'gamma', 'split', 'trap'), PARAMETERS)),
        empty_cavity_n=.05, standard='N4', fixed_sensitivity=dict(cutoff=4, caps=[2, 1]),
        convergence=dict(relative_limit=.01, denominator='N4', keys=CHANGE_KEYS,
                         capped_convergence_tested=False),
        formulas=dict(g2='factorial2/n_z**2', T='n_z/0.05',
                      log_g='log10(g2)', x='(omega_p-omega_0)/g'),
        reference_rows=len(points), unique_detunings=len(states),
        solver_calls_expected=3*len(states), summary=summary,
        limitations=['Capped convergence is not tested.',
                     'Caller must verify reference identity, page and original vertices.',
                     'No fitting, search, interpolation or model selection.'])
    payload = json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False)+'\n'
    for row in rows:
        if any(isinstance(v, float) and not math.isfinite(v) for v in row.values()):
            raise ValueError('Nonfinite comparison value')
    output = Path(output)
    if output.name == 'comparison.csv':
        raise ValueError('Metrics path collides with comparison.csv')
    output.parent.mkdir(parents=True, exist_ok=True)
    with (output.parent/'comparison.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    with output.open('w', encoding='utf-8', newline='\n') as stream:
        stream.write(payload)
    return metrics


def run(reference, output, workers=4):
    if workers < 1:
        raise ValueError('workers must be positive')
    raw = Path(reference).read_bytes()
    points = read_reference(reference)
    xs = sorted({p['x'] for p in points})
    if workers == 1:
        states = [solve(x) for x in xs]
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            states = list(pool.map(solve, xs))
    return write_outputs(output, points, states, hashlib.sha256(raw).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error('--workers must be positive')
    run(args.reference, args.output, args.workers)


if __name__ == '__main__':
    main()
