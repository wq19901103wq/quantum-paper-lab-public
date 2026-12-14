"""Offline DEJMPS equation (10) boundary diagnostics; standard library only."""
import argparse
import csv
import json
from collections import Counter
from decimal import Decimal as D, localcontext
from pathlib import Path

TOL = D('1e-12')
LIMIT = 4096
EXPONENTS = (2, 4, 8, 12, 16, 20, 40, 80)


def cases():
    shapes = [(name, tuple(int(i == j) for i in range(3)))
              for j, name in enumerate(('B', 'C', 'D'))]
    for i, j, name in ((0, 1, 'BC'), (0, 2, 'BD'), (1, 2, 'CD')):
        for numerator in (1, 500000, 999999):
            q = [0, 0, 0]
            q[i], q[j] = numerator, 1000000-numerator
            shapes.append((name+'-'+str(numerator), tuple(q)))
    shapes.append(('Werner', (1, 1, 1)))
    for exponent in (0, *EXPONENTS):
        for name, weights in shapes:
            yield exponent, name, weights


def initial(exponent, weights):
    delta = D(0) if exponent == 0 else D(10)**-exponent
    a = D('.5')+delta
    b, c = ((1-a)*D(w)/sum(weights) for w in weights[:2])
    return a, b, c, 1-a-b-c


def step(state):
    a, b, c, d = state
    n = (a+b)**2+(c+d)**2
    return ((a*a+b*b)/n, 2*c*d/n, (c*c+d*d)/n, 2*a*b/n), n


def simulate(exponent, weights, precision=120, mode='stable', limit=LIMIT):
    with localcontext() as ctx:
        ctx.prec = precision
        state = initial(exponent, weights)
        x = D(0) if exponent == 0 else 2*D(10)**-exponent
        if mode == 'float':
            state = tuple(float(v) for v in state)
        retained = 1
        decreases = stationary = 0
        escaped = False
        max_drift = max_norm = 0
        min_n = 1
        for t in range(limit+1):
            error = sum(state[1:])
            if error <= TOL:
                status = 'hit'
                break
            if t == limit:
                status = 'boundary_budget' if exponent == 0 else 'budget'
                break
            nxt, n = step(state)
            if mode == 'stable':
                # Exact identity keeps tiny distance from A=1/2 independently.
                x = x*(1-2*state[1])/n
                mass = (1-x)/2
                bad = sum(nxt[1:])
                nxt = ((1+x)/2, *(v*mass/bad for v in nxt[1:]))
            decreases += nxt[0] < state[0]
            stationary += nxt == state
            escaped |= exponent != 0 and nxt[0] <= D('.5')
            retained *= n/2
            min_n = min(min_n, n)
            max_norm = max(max_norm, abs(sum(nxt)-1))
            if exponent == 0:
                half = .5 if mode == 'float' else D('.5')
                max_drift = max(max_drift, abs(nxt[0]-half))
            state = nxt
        def fmt(value):
            return format(value, '.14e')
        return dict(status=status, rounds=t, error=fmt(error),
                    retained=fmt(retained), decreases=decreases,
                    stationary_steps=stationary, escaped=escaped,
                    boundary_max_drift=fmt(max_drift), min_acceptance=fmt(min_n),
                    max_normalization_error=fmt(max_norm))


def run(output):
    rows = []
    for exponent, name, weights in cases():
        high = simulate(exponent, weights, 220)
        low = simulate(exponent, weights, 120)
        direct = simulate(exponent, weights, 220, 'direct')
        floating = simulate(exponent, weights, mode='float')
        for other in ((low, direct) if exponent else (low,)):
            if (high['status'], high['rounds']) != (other['status'], other['rounds']):
                raise ArithmeticError(f'first hit differs: {exponent} {name} {other}')
            if abs(D(high['retained'])-D(other['retained'])) > D('1e-12')*D(high['retained']):
                raise ArithmeticError(f'yield differs: {exponent} {name}')
            if abs(D(high['error'])-D(other['error'])) > D('1e-12')*D(high['error']):
                raise ArithmeticError(f'error differs: {exponent} {name}')
        row = dict(exponent=exponent, shape=name)
        for prefix, result in (('decimal', high), ('direct', direct), ('float', floating)):
            row.update({prefix+'_'+k: v for k, v in result.items()})
        rows.append(row)
    interior = [r for r in rows if r['exponent']]
    boundary = [r for r in rows if not r['exponent']]
    slow = max(r['decimal_rounds'] for r in interior)
    metrics = dict(
        paper_reproduced=False,
        source='quant-ph/9604039v1 p.8 equation (10); existing DEJMPS_COMPARISON',
        protocol=dict(tolerance=str(TOL), max_rounds=LIMIT, precisions=[120, 220],
                      reference='direct equation (10), 220 decimal digits',
                      selection='all fixed inputs; no training or optimization',
                      exponents=list(EXPONENTS), yield_definition='product of acceptance/2',
                      efficiency_relative_tolerance='1e-12', first_hit_tolerance_rounds=0),
        total=len(rows), interior=len(interior), boundary=len(boundary),
        statuses=dict(Counter(r['decimal_status'] for r in rows)),
        slowest_rounds=slow,
        fastest_rounds=min(r['decimal_rounds'] for r in interior),
        slowest=[r for r in interior if r['decimal_rounds'] == slow],
        yield_range=[min(interior, key=lambda r: D(r['decimal_retained']))['decimal_retained'],
                     max(interior, key=lambda r: D(r['decimal_retained']))['decimal_retained']],
        float_statuses=dict(Counter(r['float_status'] for r in rows)),
        float_first_hit_mismatches=sum(
            (r['float_status'], r['float_rounds']) != (r['decimal_status'], r['decimal_rounds'])
            for r in interior),
        float_boundary_false_hits=sum(r['float_status'] == 'hit' for r in boundary),
        direct_boundary_false_hits=sum(r['direct_status'] == 'hit' for r in boundary),
        direct_boundary_max_drift=max((r['direct_boundary_max_drift'] for r in boundary), key=D),
        float_boundary_max_drift=max((r['float_boundary_max_drift'] for r in boundary), key=D),
        stable_boundary_max_drift=max((r['decimal_boundary_max_drift'] for r in boundary), key=D),
        limitations='Finite sample, not universal proof or a 1000x comparison.')
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False)+'\n')
    with output.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    return metrics


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    run(parser.parse_args().output)
