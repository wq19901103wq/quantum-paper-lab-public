"""Recompute Wang et al. Fig. 3 on its digitized sizes; compare to the supplied vector art."""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

import numba
import numpy as np
import scipy
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist


GROUPS = {
    'compact': ('rgb(0%, 25.097656%, 70.195007%)', range(10, 32, 3)),
    'staggered': ('rgb(100%, 10.195923%, 10.195923%)', range(10, 47, 3)),
    'sequential': ('rgb(0%, 0%, 0%)', (3, 5, 7, 10, 12, 14, 17)),
}
SEED = 20261211
TRIALS = 10000
# Tick positions on the untransformed PDF paths.
X0, X1000 = 77.99887, 501.410355
Y0, Y200 = 389.251836, 324.4756


def references(svg, color):
    # Coordinates from PDF tick positions at x=0,1000 and y=0,200.
    rows = []
    for path in ET.parse(svg).findall('.//{*}path'):
        if path.get('stroke') != color or path.get('stroke-linecap') != 'butt':
            continue
        segment = re.fullmatch(r'M (\S+) (\S+) L (\S+) (\S+) ', path.get('d', ''))
        if segment:
            x, y, x1, y1 = map(float, segment.groups())
            if x == x1 and y1 > y:
                yscale = 200 / (Y0 - Y200)
                rows.append((round(1000*(x-X0)/(X1000-X0)),
                             round((Y0-y)*yscale, 1), round((y1-y)*yscale, 1)))
    return sorted(rows)


@numba.njit
def parallel_distance(loaded, size, offset, staggered, compact_surplus=False, column_offset=None):
    """Same order as the third-party planner, storing only remaining rows and max displacements."""
    stride = 2 if staggered else 1
    if column_offset is None:
        column_offset = offset
    next_row = np.full(size, offset, np.int64)
    if staggered:
        next_row += np.arange(size) % 2
    vertical = np.zeros(size, np.int64)
    horizontal = 0
    for row in range(len(loaded)):
        active = np.flatnonzero(next_row < offset + size)
        if not len(active):
            break
        source = np.flatnonzero(loaded[row])
        count = min(len(source), len(active))
        order = np.argsort(next_row[active] * size + active)
        columns = np.sort(active[order[:count]])
        for col in columns:
            vertical[col] = max(vertical[col], abs(row - next_row[col]))
            next_row[col] += stride
        if compact_surplus and not staggered and count < len(source) <= size:
            # On rows that fit in the compact target band, align extra atoms to
            # the leftmost remaining columns as described in the Fig. 2a caption.
            keep = np.zeros(size, np.bool_)
            keep[columns] = True
            leftmost = np.flatnonzero(~keep)[:len(source) - count]
            keep[leftmost] = True
            columns = np.flatnonzero(keep)
        longest = 0
        for idx, col in enumerate(columns):
            longest = max(longest, abs(source[idx] - col - column_offset))
        horizontal += longest
    if np.any(next_row < offset + size):
        return -1
    return horizontal + vertical.sum()


def assignment_distance(targets, sources):
    if len(targets) == 0:
        return 0.
    costs = cdist(targets, sources)
    i, j = linear_sum_assignment(costs)
    return costs[i, j].sum()


def point(group, size, reference, core, success_budget=False):
    staggered = group == 'staggered'
    side = size + 1 if staggered else math.ceil(math.sqrt(2)*size + 1)
    offset = (side-size)//2
    target = np.zeros((side, side), dtype=bool)
    target[offset:offset+size, offset:offset+size] = True
    if staggered:
        target &= np.indices(target.shape).sum(axis=0) % 2 == 0
    targets = np.argwhere(target)
    assert len(targets) == reference[0]
    rng = np.random.default_rng([SEED, int(staggered), size])
    measured = []
    insufficient = unfilled = checked = 0
    draws = 0
    while (len(measured) if success_budget else draws) < TRIALS:
        trial = draws
        draws += 1
        loaded = rng.random((side, side)) < .5
        if loaded.sum() < len(targets):
            insufficient += 1
            continue
        if group == 'sequential':
            value = assignment_distance(np.argwhere(target & ~loaded), np.argwhere(loaded & ~target))
            if trial < 20:
                full = assignment_distance(targets, np.argwhere(loaded))
                np.testing.assert_allclose(value, full, rtol=1e-12, atol=1e-12)
                checked += 1
        else:
            value = parallel_distance(loaded, size, offset, staggered)
            if trial < 20:
                try:
                    plan = core.plan_tetris(map(tuple, np.argwhere(loaded)), map(tuple, targets),
                                            allow_extra_atoms=True)
                    expected = plan.parallel_displacements
                except core.TetrisPostselectionError:
                    expected = -1
                assert value == expected, (size, trial, value, expected)
                checked += 1
            if value < 0:
                unfilled += 1
                continue
        measured.append(value)
    mean = float(np.mean(measured))
    return dict(group=group, L=size, N=len(targets), reservoir_side=side, trials=draws,
                success=len(measured), insufficient=insufficient, unfilled=unfilled,
                checked_against_reference_implementation=checked, paper_mean=reference[1], paper_sd=reference[2],
                mean=mean, sd=float(np.std(measured, ddof=1)), difference=mean-reference[1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--svg', type=Path, required=True)
    parser.add_argument('--core', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--success-budget', action='store_true',
                        help='Continue the same random stream until 10000 successful trials at each size.')
    args = parser.parse_args()
    core_hash = hashlib.sha256(args.core.read_bytes()).hexdigest()
    if core_hash != '135c1706aa7e892c4f92819a7c4b66edfa145910d07e790206e2c58a0a432897':
        raise ValueError('Unexpected upstream Tetris implementation')
    spec = importlib.util.spec_from_file_location('upstream_tetris', args.core)
    core = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = core
    spec.loader.exec_module(core)
    rows, slopes = [], {}
    for group, (color, sizes) in GROUPS.items():
        refs = references(args.svg, color)
        for size, ref in zip(sizes, refs, strict=True):
            result = point(group, size, ref, core, args.success_budget)
            rows.append(result)
            print(group, size, result['mean'], result['difference'], flush=True)
        series = [row for row in rows if row['group'] == group]
        slopes[group] = {k: float(np.polyfit(np.log([x['N'] for x in series]),
                                              np.log([x[k] for x in series]), 1)[0])
                         for k in ('mean', 'paper_mean')}
    metrics = dict(paper='arXiv:2210.10364v2 Fig.3', reference_url='https://arxiv.org/src/2210.10364v2',
                   fig3_pdf_sha256='67e91a83db76c1eb1ad6c33b98f639aeb965313d6c698a4481d436717f7fbc8f',
                   svg_sha256=hashlib.sha256(args.svg.read_bytes()).hexdigest(), core_sha256=core_hash,
                   seed=SEED, versions=dict(numpy=np.__version__, scipy=scipy.__version__, numba=numba.__version__),
                   fits_unweighted_log_ols=slopes, rows=rows)
    if args.success_budget:
        metrics['stopping_rule'] = '10000 successes per point, continuing the original random stream'
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
