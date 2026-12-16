"""Fig. 3, arXiv:0708.1597v3. Segments crossing qX=qZ, in original EPS units."""
import argparse
import csv
import json
import math
from pathlib import Path

SEGMENTS = {
    'ind': ((2354, 1712, 2412, 1671), (2412, 1703, 2470, 1669),
            (2432, 1690, 2383, 1730), (2429, 1703, 2445, 1693),
            (2431, 1702, 2417, 1712)),
    'inds': ((2410, 2668, 3353, 1986), (3353, 2524, 4296, 1956),
             (3673, 2295, 2878, 2968), (3630, 2508, 3883, 2348),
             (3652, 2493, 3428, 2674)),
}


def intersections(hashing_pct, single_pct, concatenated_pct):
    names = ('hashing', 'bit', 'phase', 'bit_phase', 'phase_bit')
    values = (hashing_pct, single_pct, single_pct, concatenated_pct, concatenated_pct)
    results = []
    for panel, segments in SEGMENTS.items():
        xmin, low, span = (1140, 0, 50) if panel == 'ind' else (1260, 10, 3)
        w, h = 6860-xmin, 4000
        for label, local, (x, y, x2, y2) in zip(names, values, segments):
            dx, dy = x2-x, y2-y
            t = ((y-800)*w - (x-xmin)*h) / (dx*h - dy*w)
            if not 0 <= t <= 1:
                raise ValueError('segment misses qX=qZ')
            paper = low + span*(x + t*dx - xmin)/w
            u = xmin + w*(local-low)/span - x
            v = 800 + h*(local-low)/span - y
            closest = max(0, min(1, (dx*u+dy*v)/(dx*dx+dy*dy)))
            dist = math.hypot(u-closest*dx, v-closest*dy)
            results.append(dict(panel=panel, curve=label, paper_pct=paper, local_pct=local,
                                delta_pp=local-paper, distance_eps=dist, half_width=2.5,
                                within=dist <= 2.5))
    return results


def boundary(x, n, m):
    """At fixed bit marginal x, solve for the phase marginal with H=1."""
    from fern_independent import logical_parity_information, phase_flip_entropy
    info = logical_parity_information(n, m, x)
    lo, hi = 0.0, 0.5
    for _ in range(53):
        mid = (lo+hi)/2
        q = (1-(1-2*mid)**n)/2
        if phase_flip_entropy(m, q) < info:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def envelope(x):
    """Screen Fig. 3 concatenated candidates at an attainable endpoint."""
    from fern_independent import logical_parity_information, phase_flip_entropy
    best = boundary(x, 5, 77), 5, 77
    for n in range(1, 9):
        for m in range(1, 220):
            if (n, m) == (5, 77):
                continue
            q = (1-(1-2*best[0])**n)/2
            info, _, tail = logical_parity_information(n, m, x, True, tolerance=1e-8)
            if phase_flip_entropy(m, q) > info+tail:
                continue
            best = max(best, (boundary(x, n, m), n, m))
    return best


def single_envelope(x):
    """Solve short codes, then exclude long codes by the central weight alone."""
    from fern_independent import phase_flip_entropy
    # This diagnostic is local to the two adjacent knots, where n<=50 suffices.
    candidates = []
    for n in range(1, 51):
        hx = phase_flip_entropy(n, x)
        lo, hi = 0., 0.5
        for _ in range(53):
            mid = (lo+hi)/2
            if phase_flip_entropy(1, (1-(1-2*mid)**n)/2) < 1-hx:
                lo = mid
            else:
                hi = mid
        candidates.append(((lo+hi)/2, n, 1))
    best = max(candidates)
    # A central weight has posterior entropy h2(x) for odd n, one for even n.
    # H_bit > (1-2*z)**(2*n) >= 1-H_phase rules out an improvement.
    log_entropy = math.log(-x*math.log2(x)-(1-x)*math.log2(1-x))
    for n in range(51, 1501):
        w = n//2
        log_lower = math.log(math.comb(n, w)) + w*math.log(x) + (n-w)*math.log1p(-x)
        if n % 2:
            log_lower += log_entropy
        if log_lower <= 2*n*math.log1p(-2*best[0]):
            raise ValueError('single-code tail not ruled out at this endpoint')
    return best


def right_panel_chords():
    """Rebuild local chords at published sample positions, in probability units."""
    rows = []
    for i, (x, y, x2, y2) in enumerate(SEGMENTS['inds']):
        # Rotate the mirrored curves so the fixed marginal is always the bit input.
        mirrored = i in (2, 4)
        endpoints = []
        for u, v in ((x, y), (x2, y2)):
            a, b = .10+.03*(u-1260)/5600, .10+.03*(v-800)/4000
            if mirrored:
                a, b = b, a
            ref_n, ref_m = ((1, 1) if i == 0 else (7, 1) if i <= 2 else (5, 77))
            ref = boundary(a, ref_n, ref_m)
            if i == 0:
                val, n, m = ref, 1, 1
            elif i <= 2:
                val, n, m = single_envelope(a)
            else:
                val, n, m = envelope(a)
            endpoints.append(dict(fixed=a, drawn=b, calculated=val, n1=n, n2=m,
                                  reference_code=[ref_n, ref_m], reference_boundary=ref,
                                  delta_eps=(val-b)*(5600 if mirrored else 4000)/.03))
        p, r = endpoints
        dx, dy = r['fixed']-p['fixed'], r['calculated']-p['calculated']
        t = (p['calculated']-p['fixed'])/(dx-dy)
        if not 0 <= t <= 1:
            raise ValueError('diagnostic endpoints miss the diagonal')
        y0, y1 = p['reference_boundary'], r['reference_boundary']
        fixed_t = (y0-p['fixed']) / (dx-y1+y0)
        rows.append(dict(reference_chord_pct=100*(p['fixed'] + fixed_t*dx),
                         fixed_axis='qZ' if mirrored else 'qX', endpoints=endpoints,
                         interpolated_pct=100*(p['fixed']+t*dx)))
    return rows


def figure_check(hashing_pct, single_pct, concatenated_pct):
    rows = intersections(hashing_pct, single_pct, concatenated_pct)
    chords = right_panel_chords()
    for row, chord in zip(rows[5:], chords):
        chord['curve'] = row['curve']
        chord['interpolation_pp'] = chord['interpolated_pct'] - row['local_pct']
        chord['unexplained_pp'] = row['paper_pct'] - chord['interpolated_pct']
    return dict(
        segments_eps={k: [list(p) for p in v] for k,v in SEGMENTS.items()}, points=rows, diagnostic_chords=chords,
        passed=sum(r['within'] for r in rows), total=len(rows),
        eps_sha256={'ind.eps': 'e05d1099b26597e56803254da8e27b3c352598022557eebe12748813420c0113',
                    'inds.eps': 'cf313c1b8f17e045f7ed7a386757677e9913517d06b9a7b9c8c821ac23f7ac6c'})


def calculate():
    folder = Path(__file__).resolve().parents[1] / 'results/fern-independent-20261217'
    with (folder / 'comparison.csv').open(newline='') as f:
        values = {(int(r['n1']), int(r['n2'])): float(r['calculated_percent'])
                  for r in csv.DictReader(f)}
    figure = figure_check(values[1, 1], values[1, 7], values[5, 77])
    return dict(paper='arXiv:0708.1597v3', source='https://arxiv.org/pdf/0708.1597v3#page=8',
                scope='Fig. 3 intersections only, reusing three Table VI roots',
                source_run='qec-fern-independent', paper_reproduced=False,
                diagonal_search_repeated=False, full_curves_reproduced=False,
                figure_geometry=figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    output = parser.parse_args().output
    result = calculate()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    rows = result['figure_geometry']['points']
    with output.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
