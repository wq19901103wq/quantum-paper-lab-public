"""Exact syndrome-entropy thresholds for Fern & Whaley Table III.

Reference: Fern & Whaley, New lower bounds on the non-zero capacity of
Pauli Channels, arXiv:0708.1597v3, Table III (p. 5) and Proposition 3
(p. 7).  The calculation is deterministic and uses no sampling.
"""
import argparse
import csv
import json
import math
from pathlib import Path

from cat_capacity import conditional_information


TOLERANCE = 5e-9  # percentage points; half a unit in the 8th decimal
ROOT_ITERATIONS = 60
COLUMNS = (
    ('pX=pY=pZ=p', lambda p: (p, p, p)),
    ('pX=pZ=p-p^2,pY=p^2', lambda p: (p - p * p, p * p, p - p * p)),
    ('pX=pZ=p,pY=0', lambda p: (p, 0.0, p)),
)
# Raw Table III values in percent, rows n=1..9 followed by the Prop. 3 row.
REFERENCE = (
    (1, (6.30965616, 11.00278644, 11.35460976)),
    (2, (6.28410724, 11.00278644, 11.18454296)),
    (3, (6.33766430, 11.16520399, 11.30915446)),
    (4, (6.32983488, 11.16162540, 11.29120242)),
    (5, (6.34520293, 11.21042175, 11.33392680)),
    (6, (6.33623898, 11.19383617, 11.31378370)),
    (7, (6.34108373, 11.21074102, 11.32891165)),
    (8, (6.33195564, 11.19067373, 11.30752673)),
    (9, (6.33268543, 11.19549408, 11.31166177)),
    ('inf', (6.06394190, 10.69243112, 10.79171085)),
)


def channel_probs(column, p):
    """Return (pI, pX, pY, pZ) for one of the three Table III columns."""
    if not 0.0 <= p <= 1.0:
        raise ValueError('p must lie in [0,1]')
    pX, pY, pZ = COLUMNS[column][1](p)
    pI = 1.0 - pX - pY - pZ
    probs = (pI, pX, pY, pZ)
    if min(probs) < -1e-15:
        raise ValueError('channel probabilities must be nonnegative')
    return probs


def flags(n, column, p):
    """Return (multiplicity, joint P(s,L)) grouped by syndrome weight.

    Pauli errors are X^x Z^z.  For the n-bit bit-flip code the syndrome is
    s_i = x_i XOR x_0 (i=1..n-1), logical X is x_0, and logical Z is the
    parity of z.  L is indexed by 2*x_0 + parity(z).  All syndromes are kept.
    """
    if not isinstance(n, int) or n < 1:
        raise ValueError('n must be a positive integer')
    pI, pX, pY, pZ = channel_probs(column, p)
    s0, s1 = pI + pZ, pX + pY
    d0, d1 = pI - pZ, pX - pY
    grouped = []
    for w in range(n):
        masses = []
        for k in (w, n - w):
            total = s0 ** (n - k) * s1 ** k
            contrast = d0 ** (n - k) * d1 ** k
            masses.extend(((total + contrast) / 2.0,
                           (total - contrast) / 2.0))
        grouped.append((math.comb(n - 1, w), tuple(masses)))
    return grouped


def average_conditional_entropy(n, column, p):
    """Average over all syndromes of H(logical Pauli | syndrome), in bits."""
    return 1.0 - conditional_information(flags(n, column, p))


def threshold_percent(residual, lo, hi):
    """Bisect the low-noise crossing. The two endpoints must bracket zero."""
    if not residual(lo) < 0 < residual(hi):
        raise ValueError('root not bracketed')
    for _ in range(ROOT_ITERATIONS):
        mid = (lo + hi) / 2.0
        if residual(mid) < 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0 * 100.0


def finite_threshold(n, column):
    """Solve average syndrome-conditioned entropy = 1 for p, in percent."""
    return threshold_percent(lambda p: -conditional_information(flags(n, column, p)),
                             0.0, 0.25)


def prop3_residual(p, column):
    """Left minus right side of the Proposition 3 equality, in probability."""
    pI, pX, pY, pZ = channel_probs(column, p)
    qX = pX + pY
    return (2.0 * (qX * (1.0 - qX)) ** 1.5
            - (pX - pY) ** 2 * (1.0 - qX)
            - (pI - pZ) ** 2 * qX)


def prop3_threshold(column):
    """Return the smallest positive equality root of Proposition 3, in percent."""
    # Skip p=0, a trivial equality for every channel, and the high-noise branch.
    return threshold_percent(lambda p: prop3_residual(p, column), 1e-12, 0.2)


def calculate():
    rows = []
    for n, papers in REFERENCE:
        source = 'Table III, p.5' + (' (Proposition 3, p.7)' if n == 'inf' else '')
        for column, (name, _) in enumerate(COLUMNS):
            calculated = (prop3_threshold(column) if n == 'inf'
                          else finite_threshold(n, column))
            paper = papers[column]
            delta = calculated - paper
            rows.append(dict(n=n, column=name, source=source, paper=paper,
                             calculated=calculated, delta=delta,
                             tolerance=TOLERANCE,
                             passed=abs(delta) <= TOLERANCE))
    best = []
    for column, (name, _) in enumerate(COLUMNS):
        finite = [r for r in rows if r['n'] != 'inf' and r['column'] == name]
        winner = max(finite, key=lambda r: r['calculated'])
        best.append(dict(column=name, n=winner['n'],
                         calculated=winner['calculated']))
    return dict(
        paper='Fern & Whaley, New lower bounds on the non-zero capacity of Pauli Channels',
        paper_version='arXiv:0708.1597v3',
        source_url='https://arxiv.org/pdf/0708.1597v3',
        source_pages='Table III p.5; Proposition 3 p.7',
        model=('iid Pauli channel; n-bit bit-flip code; syndrome x_i XOR x_0; '
               'logical x_0 and Z parity; all syndromes retained'),
        metric=('physical p (%) where average syndrome-conditioned Shannon '
                'entropy of logical Pauli equals 1 bit'),
        baseline='n=1 direct hashing bound (no syndrome; H(pI,pX,pY,pZ)=1)',
        columns=[name for name, _ in COLUMNS],
        units='percent',
        tolerance_percentage_points=TOLERANCE,
        training_steps=0,
        sampling='none; exact closed-form joint probabilities and deterministic roots',
        root_iterations=ROOT_ITERATIONS,
        cells_total=len(rows),
        cells_passed=sum(r['passed'] for r in rows),
        table_reproduced=all(r['passed'] for r in rows),
        paper_reproduced=False,
        best_finite_by_column=best,
        comparisons=rows,
    )


def write_results(output, result):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    fields = ['n', 'column', 'source', 'paper', 'calculated', 'delta',
              'tolerance', 'passed']
    with (output.parent / 'comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['comparisons'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True,
                        help='path of metrics.json; comparison.csv is written beside it')
    args = parser.parse_args()
    write_results(args.output, calculate())


if __name__ == '__main__':
    main()
