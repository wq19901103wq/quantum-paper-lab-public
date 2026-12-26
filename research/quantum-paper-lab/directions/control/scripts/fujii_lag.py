"""Check whether v2 Fig. 4c and Table II can describe the same autonomous trajectories."""
import argparse
import csv
import hashlib
import json
import re
import zlib
from pathlib import Path

import numpy as np

from fujii_mg import CASES, TRAIN, TEST, two_digit_limit
from fujii_phase import ARCHIVE, FIGURE_SHA, PANELS, REFERENCE, RESULTS, compare, reference

CACHE = RESULTS / 'fujii-lag-20261226'
LAG, EPS = 15, .002
TIME_STROKES = (4, 5, 6, 27, 28, 29, 30, 31)


def extract(pdf, directory, ref):
    """Keep only subpath lengths and calibrated time vertices absent from the old archive."""
    raw = pdf.read_bytes()
    if hashlib.sha256(raw).hexdigest() != FIGURE_SHA:
        raise ValueError('Expected v2 figure3.pdf')
    strokes = ' '.join(zlib.decompress(raw.split(b'stream\n', 1)[1]).decode('latin1').split()).split(' S ')

    def parts(i):
        pts = re.findall(r'([\d.]+) ([\d.]+) ([ml])\b', strokes[i])
        if i == 11:
            pts = pts[4:-20]  # remove both frames and ticks
        cuts = [j for j, p in enumerate(pts) if j and p[-1] == 'm']
        return np.split(np.array([p[:2] for p in pts], float), cuts)

    lengths = {}
    with (directory/'time.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['panel', 'step', 'value'])
        for (key, (_, idx, _)), line in zip(PANELS.items(), TIME_STROKES, strict=True):
            lengths[key] = list(map(len, parts(idx)))
            frame = parts(3 if line < 7 else 26)[0]
            left, bottom = frame[0]
            right, top = frame[2]
            raw_time = np.vstack(parts(line))
            x, y = stitch(raw_time, list(map(len, parts(line))), .003).T
            steps = 11000 + (x-right)*1050/(right-left)
            rounded = steps.round().astype(int)
            if (max(abs(steps-rounded)) > .15 or min(np.diff(rounded)) < 1
                    or (rounded[0], rounded[-1]) != (9950, 11000)):
                raise ValueError('Time axis mismatch')
            for step, value in zip(rounded, (y-bottom)/(top-bottom)):
                writer.writerow([key, step, f'{value:.9f}'])
            stitch(ref[key], lengths[key])
    (directory/'segments.json').write_text(json.dumps(lengths, indent=1)+'\n')


def stitch(points, lengths, epsilon=.0001):
    """PDF reverses the subpath order, but draws each subpath forwards."""
    if sum(lengths) != len(points) or min(lengths) < 2:
        raise ValueError('Invalid segment lengths')
    paths = np.split(points, np.cumsum(lengths)[:-1])[::-1]
    if any(np.max(abs(a[-1]-b[0])) > epsilon for a, b in zip(paths, paths[1:])):
        raise ValueError('Discontinuous subpaths')
    return np.vstack([paths[0]]+[p[1:] for p in paths[1:]])


def placements(points, missing):
    """Enumerate internal omissions only. Both ends must be observed vertices."""
    x, y = points.T
    size = len(points) + missing
    active = [()]
    for i in range(size):
        keep = []
        for gaps in active:
            j = i-len(gaps)
            if 0 < i < size-1 and len(gaps) < missing:
                keep.append(gaps+(i,))
            before = i-LAG
            if j >= len(points):
                continue
            if before < 0 or before in gaps or abs(x[j]-y[before-sum(g < before for g in gaps)]) <= EPS:
                keep.append(gaps)
        active = keep
        if not active:
            break
    return active


def recover(points):
    """Do not interpolate values missing in both coordinates."""
    choices = [gaps for m in range(TEST-LAG-len(points)+1) for gaps in placements(points, m)]
    if len(choices) != 1:
        raise ValueError(f'Expected one internal placement, got {len(choices)}')
    gaps, = choices
    size = len(points)+len(gaps)
    both = np.full((size+LAG, 2), np.nan)
    ix = np.delete(np.arange(size), list(gaps))
    both[ix, 0], both[ix+LAG, 1] = points.T
    count = np.isfinite(both).sum(axis=1)
    series = np.nansum(both, axis=1)/np.where(count, count, np.nan)
    return series, dict(missing_pairs=gaps, length=len(series),
                        missing_values=np.flatnonzero(count == 0).tolist(),
                        double_read=int(sum(count == 2)),
                        max_difference=float(np.nanmax(abs(both[:, 0]-both[:, 1]))))


def align(series, time, start):
    """Test against every time line of the same delay at each possible origin."""
    observed = time[start-9950:]
    diff = abs(observed-series[:len(observed)])
    return dict(start=start, count=int(sum(np.isfinite(diff))), outside=int(sum(diff > EPS)),
                maximum=float(np.nanmax(diff)))


def score(pred, truth):
    """Lower bound uses zero unseen residuals and the largest possible target energy."""
    mask = np.isfinite(pred+truth)
    a, b = truth[mask], pred[mask]
    if not len(a) or len(a) > TEST or min(a) < -EPS or max(a) > 1+EPS:
        raise ValueError('Missing or out-of-range targets')
    residual = abs(a-b)
    numerator = np.sum(np.maximum(0, residual-2*EPS)**2)
    denominator = np.sum(np.minimum(1, a+EPS)**2) + (TEST-len(a))
    return dict(count=len(a), observed=float(residual@residual/(a@a)),
                lower=float(numerator/denominator))


def evaluate(directory):
    ref = reference(REFERENCE)
    old, _ = compare(ARCHIVE, ref)
    lengths = json.loads((directory/'segments.json').read_text())
    time = {k: np.full(1051, np.nan) for k in PANELS}
    with (directory/'time.csv').open() as f:
        for k, step, value in list(csv.reader(f))[1:]:
            i = int(step)-9950
            if not 0 <= i < 1051 or np.isfinite(time[k][i]) or not np.isfinite(float(value)):
                raise ValueError('Invalid or duplicate time vertex')
            time[k][i] = float(value)
    panels, series = {}, {}
    for k, pts in ref.items():
        ordered = stitch(pts, lengths[k])
        z, info = recover(ordered)
        series[k] = z
        fits = {other: [align(z, t, start) for start in (9999, 10000, 10001)]
                for other, t in time.items() if other[:2] == k[:2]}
        matches = [(other, r['start']) for other, tests in fits.items() for r in tests
                   if r['count'] >= 950 and not r['outside']]
        def conflicts(p):
            return int(sum(abs(p[LAG:, 0]-p[:-LAG, 1]) > EPS))
        panels[k] = dict(**info, vertices=len(pts), joins=len(lengths[k])-1,
                         raw_conflicts=conflicts(pts), ordered_conflicts=conflicts(ordered),
                         fits=fits, matches=matches)
    rows = []
    for (delay, case, _, _, _, paper, _), rec in zip(CASES, old, strict=True):
        k, t = f'{delay}_{case}', f'{delay}_target'
        visible = score(time[k][51:], time[t][51:])
        early = score(time[k][51:251], time[t][51:251])
        tail = score(time[k][251:], time[t][251:])
        phase = None
        if all(panels[name]['matches'] == [(name, TRAIN)] for name in (k, t)):
            stop = min(len(series[k]), len(series[t]))
            phase = score(series[k][1:stop], series[t][1:stop])
            phase.update(last=TRAIN+stop-1, lower_delta=phase['lower']-paper)
        tol = two_digit_limit(paper)
        rows.append(dict(key=k, paper=paper, tolerance=tol, local=rec['local_nmse'],
                         delta=rec['nmse_delta'], projections=rec['projections'],
                         early=early, later_visible=tail, visible=visible, phase=phase,
                         visible_lower_delta=visible['lower']-paper,
                         visible_excludes=visible['lower'] > paper+tol,
                         phase_excludes=None if phase is None else phase['lower'] > paper+tol))
    overlap = abs(series['16_target'][1:]-series['16_1'][:-1])
    return dict(status='passed', paper_reproduced=False, coordinate_tolerance=EPS,
                panels=panels, shifted_16_count=int(sum(overlap <= EPS)),
                shifted_16_max=float(np.nanmax(overlap)), cases=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--figure', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.figure:
        extract(args.figure, args.out, reference(REFERENCE))
    result = evaluate(args.out if args.figure else CACHE)
    (args.out/'metrics.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
