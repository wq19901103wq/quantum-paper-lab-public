"""Fern Tables III/IV: exact nonadaptive (Unoptimized) thresholds.

Only the four Unoptimized cells are in scope.  The threshold is the basin
boundary between infinite concatenation converging to identity and not doing
so, not the adaptive entropy=1 criterion.  Python's standard library suffices.
"""
import argparse
import csv
from decimal import Decimal, localcontext
import json
import math
from pathlib import Path

import fern_adaptive as adaptive
import rahn


TOLERANCE = 5e-9  # percentage points
DECIMAL_PRECISION = 80
ITERATION_LIMIT = 256
BISECTION_LIMIT = 100
SIDE_DELTA = Decimal('1e-9')
REFERENCE = {
    'III': {'five': 4.58758548, 'steane': 3.22981197},
    'IV': {'five': 7.14780025, 'steane': 6.45962393},
}
CSV_FIELDS = ['table', 'code', 'paper', 'calculated', 'delta', 'tolerance', 'passed']


def physical_axes(table, p):
    """Return Bloch x,y,z, reusing Fern's I,X,Y,Z channel definition."""
    if isinstance(p, Decimal):
        # Validate against the shared implementation, then avoid rounding the
        # Decimal bisection parameter through a binary float.
        adaptive.channel_probs(table, float(p))
        if table == 'III':
            q = 1 - 4 * p
            return q, q, q
        q = 1 - 2 * p
        return q, q * q, q
    _, px, py, pz = adaptive.channel_probs(table, p)
    return 1 - 2 * (py + pz), 1 - 2 * (px + pz), 1 - 2 * (px + py)


def steane_s(x):
    return (7 * x**3 - 3 * x**7) / 4


def steane_t(x, y, z):
    return (7 * y**3 + 9 * y**7 - 21 * (x**4 + z**4) * y**3
            + 42 * x**2 * y * z**2) / 16


def five_u(x, y, z):
    return (5 * x * (y**2 + z**2) - 5 * x * y**2 * z**2 - x**5) / 4


def channel_map(code, state):
    """Rahn eqs. (43)-(46), retaining all three axes."""
    x, y, z = state
    if code == 'steane':
        return steane_s(x), steane_t(x, y, z), steane_s(z)
    if code == 'five':
        return five_u(x, y, z), five_u(y, z, x), five_u(z, x, y)
    raise ValueError('unknown code')


def iterate(code, table, p, limit=ITERATION_LIMIT):
    state = physical_axes(table, p)
    identity = (1, 1, 1) if not isinstance(p, Decimal) else (Decimal(1),) * 3
    zero = (0, 0, 0) if not isinstance(p, Decimal) else (Decimal(0),) * 3
    steps = 0
    for steps in range(1, limit + 1):
        state = channel_map(code, state)
        if state == identity or state == zero:
            break
    return state, steps


def _axis_distance(code, table, root, target):
    """Closest approach of the critical trajectory to Rahn's unstable axis."""
    state = physical_axes(table, root)
    best = math.inf
    for _ in range(ITERATION_LIMIT):
        state = channel_map(code, state)
        indices = (0, 1, 2) if code == 'five' else (0, 2)
        best = min(best, max(abs(float(state[i]) - target) for i in indices))
    return best


def threshold(code, table):
    """High-precision bisection on the infinite-iteration basin boundary."""
    with localcontext() as context:
        context.prec = DECIMAL_PRECISION
        lo, hi = Decimal(0), Decimal('0.2')

        def converges(p):
            state, _ = iterate(code, table, p)
            return min(state) > Decimal('0.9')

        if not converges(lo) or converges(hi):
            raise ValueError('threshold endpoints do not bracket the basin boundary')
        for _ in range(BISECTION_LIMIT):
            mid = (lo + hi) / 2
            if converges(mid):
                lo = mid
            else:
                hi = mid
        root = (lo + hi) / 2
        below, below_steps = iterate(code, table, root - SIDE_DELTA)
        above, above_steps = iterate(code, table, root + SIDE_DELTA)
        if min(below) <= Decimal('0.9') or max(above) >= Decimal('0.1'):
            raise ArithmeticError('critical-point side checks failed')

        axis_fn = rahn.five_qubit_u if code == 'five' else rahn.steane_s
        axis_root = rahn.interior_fixed_point(axis_fn)
        direct_factor = 4 if table == 'III' else 2
        direct_p = None if code == 'five' and table == 'IV' else (1 - axis_root) / direct_factor
        initial = physical_axes(table, root)
        mapped = channel_map(code, initial)
        return {
            'root': root,
            'bracket_width': hi - lo,
            'below': below,
            'above': above,
            'below_steps': below_steps,
            'above_steps': above_steps,
            'axis_root': axis_root,
            'axis_residual': abs(axis_fn(axis_root) - axis_root),
            'direct_p': direct_p,
            'axis_distance': _axis_distance(code, table, root, axis_root),
            'initial_fixed_point_residual': max(abs(float(a - b)) for a, b in zip(mapped, initial)),
        }


def calculate():
    rows = []
    for table in ('III', 'IV'):
        for code in ('five', 'steane'):
            answer = threshold(code, table)
            calculated = float(answer['root'] * 100)
            paper = REFERENCE[table][code]
            delta = calculated - paper
            direct_difference = (None if answer['direct_p'] is None else
                                 abs(float(answer['root']) - answer['direct_p']))
            rows.append({
                'table': table,
                'code': code,
                'paper': paper,
                'calculated': calculated,
                'calculated_decimal': str(answer['root'] * 100),
                'delta': delta,
                'tolerance': TOLERANCE,
                'passed': abs(delta) <= TOLERANCE,
                'bisection_steps': BISECTION_LIMIT,
                'bracket_width_p': float(answer['bracket_width']),
                'iteration_limit': ITERATION_LIMIT,
                'side_delta_p': float(SIDE_DELTA),
                'below': {
                    'state': [float(v) for v in answer['below']],
                    'identity_error': float(max(1 - v for v in answer['below'])),
                    'steps': answer['below_steps'],
                },
                'above': {
                    'state': [float(v) for v in answer['above']],
                    'zero_error': float(max(answer['above'])),
                    'steps': answer['above_steps'],
                },
                'initial_fixed_point_residual': answer['initial_fixed_point_residual'],
                'rahn_cross_check': {
                    'symmetric_recursion': 'U(x,x,x)' if code == 'five' else 'S(x)',
                    'interior_fixed_point': answer['axis_root'],
                    'fixed_point_residual': answer['axis_residual'],
                    'direct_p': answer['direct_p'],
                    'direct_p_abs_difference': direct_difference,
                    'critical_trajectory_min_axis_distance': answer['axis_distance'],
                },
            })
    passed = sum(row['passed'] for row in rows)
    return {
        'paper': 'Jesse Fern, Correctable noise of quantum error correcting codes under adaptive concatenation',
        'paper_version': 'arXiv:quant-ph/0703258v3',
        'source_url': 'https://arxiv.org/pdf/quant-ph/0703258v3#page=4',
        'source_pages': 'Tables III/IV p.4 Unoptimized; nonadaptive [3,4] mapping noted on p.5',
        'scope': 'Only the four Unoptimized cells; adaptive levels 0-2 and high-level Monte Carlo excluded',
        'metric': 'physical p (%) at the infinite-concatenation identity/non-identity basin boundary',
        'baseline': 'Unoptimized nonadaptive Rahn channel mapping, references [3,4]; not entropy=1',
        'model': 'III: pX=pY=pZ=p; IV: pX=pZ=p-p^2 and pY=p^2; full x,y,z maps',
        'units': 'percent',
        'tolerance_percentage_points': TOLERANCE,
        'training_steps': 0,
        'sampling': 'none',
        'decimal_precision': DECIMAL_PRECISION,
        'iteration_limit': ITERATION_LIMIT,
        'bisection_limit': BISECTION_LIMIT,
        'result_selection': 'fixed four cells; no selection or discarded deviations',
        'cells_total': len(rows),
        'cells_passed': passed,
        'table_scope_reproduced': passed == len(rows),
        'paper_reproduced': False,
        'comparisons': rows,
    }


def write_results(output, result):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    with (output.parent / 'comparison.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS, lineterminator='\n')
        writer.writeheader()
        for row in result['comparisons']:
            writer.writerow({key: (f'{row[key]:+.12e}' if key == 'delta' else row[key])
                             for key in CSV_FIELDS})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True,
                        help='metrics.json path; comparison.csv is written beside it')
    args = parser.parse_args()
    result = calculate()
    write_results(args.output, result)
    print(f"wrote {args.output} and comparison.csv; "
          f"{result['cells_passed']}/{result['cells_total']} comparisons passed")


if __name__ == '__main__':
    main()
