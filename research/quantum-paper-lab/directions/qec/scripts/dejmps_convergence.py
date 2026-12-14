"""DEJMPS equation (10): convergence for every Bell input with A>1/2.

Standard-library only.  Each trajectory keeps the signed distance x=2A-1
(so the A=1/2 separatrix stays put), checks the V=(2A-1)(1-2B) product
identity and the sum rule on every visited state, and records the two-step
strict increase of V away from the boundary.  Writes a compact digest metrics.json and a rectangular
comparison.csv (LF endings) next to the --output path.
"""
import argparse
import csv
import json
from collections import Counter
from decimal import Decimal as D, localcontext
from pathlib import Path

TOL = D('1e-12')
LIMIT = 4096
EXPONENTS = (2, 4, 8, 12, 16, 20, 40, 80)
GRID_A = tuple(range(51, 100, 2))
SHAPES = (('B', (1, 0, 0)), ('C', (0, 1, 0)), ('D', (0, 0, 1)),
          ('BC-1', (1, 999999, 0)), ('BC-500000', (500000, 500000, 0)),
          ('BC-999999', (999999, 1, 0)), ('BD-1', (1, 0, 999999)),
          ('BD-500000', (500000, 0, 500000)), ('BD-999999', (999999, 0, 1)),
          ('CD-1', (0, 1, 999999)), ('CD-500000', (0, 1, 1)),
          ('CD-999999', (0, 999999, 1)), ('Werner', (1, 1, 1)))
FIELDS = ['kind', 'exponent', 'a_percent', 'shape', 'status', 'rounds', 'error',
          'retained', 'decreases', 'stationary_steps', 'min_acceptance',
          'max_norm_error', 'max_v_identity_error', 'max_v_fall', 'min_v_factor',
          'max_consecutive_unit_factors', 'boundary_max_drift']


def fmt(value, digits=14):
    """Canonical decimal format; exact zero reads as 0.000...e+00."""
    if value == 0:
        return '0.' + '0' * digits + 'e+00'
    return format(value, '.%de' % digits)


def cases():
    """Deterministic enumeration of every fixed input (no randomness)."""
    for exponent in EXPONENTS:
        for name, weights in SHAPES:
            yield ('near', exponent, None, name, weights)
    for a in GRID_A:
        for name, weights in SHAPES:
            yield ('grid', None, a, name, weights)
    for name, weights in SHAPES:
        yield ('boundary', None, None, name, weights)


def initial(kind, exponent, a_percent, weights):
    total = sum(weights)
    if kind == 'boundary':
        a = D('0.5')
    elif kind == 'near':
        a = D('0.5') + D(10) ** (-exponent)
    else:
        a = D(a_percent) / D(100)
    mass = D(1) - a
    b = mass * D(weights[0]) / total
    c = mass * D(weights[1]) / total
    d = mass * D(weights[2]) / total
    return a, b, c, d


def step(state):
    a, b, c, d = state
    n = (a + b) ** 2 + (c + d) ** 2
    return ((a * a + b * b) / n, 2 * c * d / n,
            (c * c + d * d) / n, 2 * a * b / n), n


def simulate(kind, exponent, a_percent, weights, precision=220):
    with localcontext() as ctx:
        ctx.prec = precision
        state = initial(kind, exponent, a_percent, weights)
        x = 2 * state[0] - 1
        retained = D(1)
        decreases = stationary = 0
        flat = max_flat = 0
        max_norm = max_v_error = max_v_fall = D(0)
        min_v_factor = D('Infinity')
        min_n = D(1)
        max_drift = D(0)
        for t in range(LIMIT + 1):
            error = sum(state[1:])
            if error <= TOL:
                status = 'hit'
                break
            if t == LIMIT:
                status = 'boundary_budget' if kind == 'boundary' else 'budget'
                break
            nxt, n = step(state)
            max_norm = max(max_norm, abs(sum(nxt) - 1))
            s = state[0] + state[1]
            v = (2 * state[0] - 1) * (1 - 2 * state[1])
            v_next = (2 * nxt[0] - 1) * (1 - 2 * nxt[1])
            factor = (s * s + (state[2] - state[3]) ** 2) / (n * n)
            max_v_error = max(max_v_error, abs(v_next - v * factor))
            max_v_fall = max(max_v_fall, v - v_next)
            min_v_factor = min(min_v_factor, factor)
            if kind != 'boundary' and abs(factor - 1) < D('1e-100'):
                flat += 1
                max_flat = max(max_flat, flat)
            else:
                flat = 0
            x = x * (1 - 2 * state[1]) / n
            mass = (1 - x) / 2
            bad = sum(nxt[1:])
            if bad:
                nxt = ((1 + x) / 2, *(v0 * mass / bad for v0 in nxt[1:]))
            else:
                nxt = ((1 + x) / 2, D(0), D(0), D(0))
            decreases += nxt[0] < state[0]
            stationary += nxt == state
            retained *= n / 2
            min_n = min(min_n, n)
            if kind == 'boundary':
                max_drift = max(max_drift, abs(nxt[0] - D('0.5')))
            state = nxt
        return dict(status=status, rounds=t, error=fmt(error),
                    retained=fmt(retained), decreases=decreases,
                    stationary_steps=stationary,
                    min_acceptance=fmt(min_n),
                    max_norm_error=fmt(max_norm, 3),
                    max_v_identity_error=fmt(max_v_error, 3),
                    max_v_fall=fmt(max_v_fall, 3),
                    min_v_factor=fmt(min_v_factor),
                    max_consecutive_unit_factors=max_flat,
                    boundary_max_drift=fmt(max_drift))


def run(output):
    rows = []
    for kind, exponent, a_percent, name, weights in cases():
        high = simulate(kind, exponent, a_percent, weights, 220)
        if kind == 'near':
            low = simulate(kind, exponent, a_percent, weights, 120)
            if (high['status'], high['rounds']) != (low['status'], low['rounds']):
                raise ArithmeticError(
                    'first-hit differs across precision: %s %s' % (kind, name))
            if abs(D(high['retained']) - D(low['retained'])) \
                    > D('1e-12') * abs(D(high['retained'])):
                raise ArithmeticError('retained differs across precision: %s %s'
                                      % (kind, name))
        rows.append(dict(kind=kind,
                         exponent=exponent if exponent is not None else '',
                         a_percent=a_percent if a_percent is not None else '',
                         shape=name, **high))
    interior = [r for r in rows if r['kind'] in ('near', 'grid')]
    boundary = [r for r in rows if r['kind'] == 'boundary']
    near = [r for r in rows if r['kind'] == 'near']
    grid = [r for r in rows if r['kind'] == 'grid']
    slow = max(r['rounds'] for r in interior)
    slowest_near = max(r['rounds'] for r in near)
    metrics = dict(
        paper_reproduced=False,
        source='quant-ph/9604039v1 p.8 equation (10); quant-ph/9807074 eq. (6); '
               'qec/DEJMPS_COMPARISON.md, qec/DEJMPS_BOUNDARY_COMPARISON.md',
        claim='Equation (10): every Bell input with A>1/2 converges to '
              '(1,0,0,0); A=1/2 is an exact separatrix, listed separately.',
        argument=('V=(2A-1)(1-2B) with s=A+B and N=s^2+(1-s)^2 obeys '
                  'V\'/V=(s^2+(C-D)^2)/N^2; s-N=(1-s)(2s-1)>=0 on (1/2,1] '
                  'gives factor>=1, so V is non-decreasing and bounded; '
                  'compactness and V>0 rule out every other limit point; '
                  'V=1 forces A=1,B=C=D=0. A can decrease within a step.'),
        protocol=dict(stop='error=B+C+D<=%s' % TOL, max_rounds=LIMIT,
                      precision_main=220, cross_check_near_precision=120,
                      cross_check_relative_tolerance='1e-12',
                      input_selection='all fixed inputs below; no training, '
                                      'optimization or sampling',
                      exponents=list(EXPONENTS), grid_a_step_percent=2,
                      shapes=[name for name, _ in SHAPES],
                      yield_definition='product of acceptance/2 per round'),
        total=len(rows), interior=len(interior), boundary=len(boundary),
        statuses=dict(Counter(r['status'] for r in rows)),
        interior_statuses=dict(Counter(r['status'] for r in interior)),
        rounds=dict(near=dict(fastest=min(r['rounds'] for r in near),
                              slowest=slowest_near,
                              slowest_inputs=[dict(exponent=r['exponent'],
                                                   shape=r['shape'],
                                                   rounds=r['rounds'])
                                              for r in near
                                              if r['rounds'] == slowest_near]),
                    grid=dict(fastest=min(r['rounds'] for r in grid),
                              slowest=max(r['rounds'] for r in grid)),
                    all_interior_slowest=slow),
        decreased_inputs=sum(r['decreases'] > 0 for r in interior),
        boundary_max_drift=fmt(max((D(r['boundary_max_drift'])
                                    for r in boundary), default=D(0))),
        identity_checks=dict(max_normalization_error=fmt(
            max(D(r['max_norm_error']) for r in rows), 3),
            max_v_identity_error=fmt(max(D(r['max_v_identity_error'])
                                      for r in rows), 3),
            max_v_fall=fmt(max(D(r['max_v_fall']) for r in rows), 3),
            min_v_factor=fmt(min(D(r['min_v_factor']) for r in rows), 3),
            max_consecutive_unit_factors=max(r['max_consecutive_unit_factors']
                                       for r in interior)),
        limitations='Near block reuses the 13 A=1/2+10^-k B,C,D splits of '
                    'qec-dejmps-boundary so its round range 10..536 '
                    'cross-checks that record; grid adds odd percentages '
                    '51..99. Finite sample plus the monotone-V argument; '
                    'the paper gives no round or efficiency table, so this is '
                    'not a "~1000x" comparison.')
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2,
                                 allow_nan=False) + '\n')
    with output.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    return metrics


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    run(parser.parse_args().output)
