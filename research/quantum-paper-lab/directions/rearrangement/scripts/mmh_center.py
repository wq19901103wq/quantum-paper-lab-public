"""Exact rational target geometry; MMH bottleneck only, standard library."""
import argparse
import csv
import hashlib
import json
from collections import deque
from math import gcd, isqrt, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'results/minimax-20261027/metrics.json'
LAYOUTS = ('floor', 'center', 'full_width')
PAPER = ((20, 15, 8.10, 16.8), (40, 32, 7.60, 15.7),
         (60, 45, 9.40, 19.2))


def geometry(width, target, layout):
    """Return denominator and scaled integer targets (source lattice units)."""
    a, b, c, d = target
    h, k = b-a, d-c
    if layout == 'floor':
        return 1, [(i, j) for i in range(a, b) for j in range(c, d)]
    if layout == 'center':
        return 2, [(width-h+2*i, width-k+2*j)
                   for i in range(h) for j in range(k)]
    if layout != 'full_width' or min(h, k) < 2:
        raise ValueError('unsupported geometry')
    scale = (h-1)*(k-1)//gcd(h-1, k-1)
    return scale, [(i*(width-1)*(scale//(h-1)),
                    j*(width-1)*(scale//(k-1)))
                   for i in range(h) for j in range(k)]


def adjacency(atoms, targets, scale, q):
    """Enumerate nearby source lattice points, never the dense distance matrix."""
    index = {p: i for i, p in enumerate(atoms)}
    if not atoms:
        return [[] for _ in targets]
    xmax = max(x for x, _ in atoms)
    ymax = max(y for _, y in atoms)
    r = isqrt(q)
    rows = []
    for x, y in targets:
        row = []
        for a in range(max(0, -((r-x)//scale)), min(xmax, (x+r)//scale)+1):
            dx2 = (a*scale-x)**2
            if dx2 > q:
                continue
            ry = isqrt(q-dx2)
            for b in range(max(0, -((ry-y)//scale)), min(ymax, (y+ry)//scale)+1):
                v = index.get((a, b))
                if v is not None:
                    row.append(v)
        rows.append(row)
    return rows


def matching(adj):
    chosen, owner = [-1]*len(adj), {}
    for start in range(len(adj)):
        queue, seen, parent = deque([start]), {start}, {}
        end = None
        while queue and end is None:
            u = queue.popleft()
            for v in adj[u]:
                if v not in owner:
                    end = (u, v)
                    break
                w = owner[v]
                if w not in seen:
                    seen.add(w)
                    parent[w] = (u, v)
                    queue.append(w)
        if end is None:
            return None
        u, v = end
        while True:
            owner[v], chosen[u] = u, v
            if u == start:
                break
            u, v = parent[u]
    return chosen


def bottleneck(atoms, targets, scale):
    if scale < 1 or len(atoms) != len(set(atoms)) or len(atoms) < len(targets):
        raise ValueError('invalid sources or scale')
    def match(q):
        return matching(adjacency(atoms, targets, scale, q))
    hi = 0
    while match(hi) is None:
        hi = max(1, hi*2)
    lo = -1
    while hi-lo > 1:
        mid = (hi+lo)//2
        if match(mid) is None:
            lo = mid
        else:
            hi = mid
    chosen = match(hi)
    if hi and match(hi-1) is not None:
        raise ArithmeticError('nonminimal bottleneck')
    for (x, y), v in zip(targets, chosen):
        a, b = atoms[v]
        if (a*scale-x)**2+(b*scale-y)**2 > hi:
            raise ArithmeticError('invalid assignment')
    if len(set(chosen)) != len(targets):
        raise ArithmeticError('not an injection')
    return hi, chosen


def frames(q, scale):
    # ceil(8 sqrt(q)/scale), using integer comparisons only.
    n = isqrt(64*q)//scale
    return n + (n*n*scale*scale < 64*q)


def run():
    raw = (ROOT/SOURCE).read_bytes()
    data = json.loads(raw)
    inputs = [x for x in data['inputs'] if x['unit'] == 'um']
    if len(inputs) != 60 or len({x['id'] for x in inputs}) != 60:
        raise ValueError('expected 60 distinct archived inputs')
    old = {r['case']: r for r in data['records'] if r['method'] == 'mmh'}
    records = []
    for x in inputs:
        if x['scale'] != 4:
            raise ValueError('expected 4 um source spacing')
        width = len(x['occupancy'])
        if any(len(row) != width for row in x['occupancy']):
            raise ValueError('expected square source')
        atoms = [(i, j) for i, row in enumerate(x['occupancy'])
                 for j, v in enumerate(row) if v]
        base = None
        for layout in LAYOUTS:
            scale, targets = geometry(width, x['target'], layout)
            q, chosen = bottleneck(atoms, targets, scale)
            radius, t = 4*sqrt(q)/scale, frames(q, scale)
            if layout == 'floor':
                base = radius, t
                if abs(radius-old[x['id']]['max_distance']) > 1e-9:
                    raise ArithmeticError('archived MMH radius differs')
            records.append(dict(case=x['id'], scenario=x['scenario'], layout=layout,
                                denominator=scale, q=q, radius_um=radius, T=t,
                                radius_minus_floor_um=radius-base[0],
                                T_minus_floor=t-base[1], target_to_atom=chosen,
                                lower_threshold_infeasible=True))
    summary = []
    for w, h, d, t in PAPER:
        scenario = f'{w}x{w}-to-{h}x{h}'
        for layout in LAYOUTS:
            rows = [r for r in records if r['scenario'] == scenario and r['layout'] == layout]
            if len(rows) != 20:
                raise ValueError('expected 20 cases per scenario/layout')
            mean = lambda key: sum(r[key] for r in rows)/20
            radius, time = mean('radius_um'), mean('T')
            summary.append(dict(scenario=scenario, layout=layout, samples=20,
                                paper_radius_um=d, radius_um=radius,
                                radius_minus_paper_um=radius-d,
                                paper_T=t, T=time, T_minus_paper=time-t,
                                radius_minus_floor_um=mean('radius_minus_floor_um'),
                                T_minus_floor=mean('T_minus_floor'),
                                paper_rounding_match=abs(radius-d)<0.005 and abs(time-t)<0.05))
    return dict(scope='target geometry sensitivity; MMH first stage only',
                paper_reproduced=False, source=SOURCE,
                source_sha256=hashlib.sha256(raw).hexdigest(),
                assumptions=dict(source_spacing_um=4, step_um=0.5,
                                 samples_per_scenario=20, selection='all archived um inputs',
                                 training=False, target_layouts=list(LAYOUTS),
                                 full_width='source endpoint span; target spacing changes',
                                 author_target_geometry_confirmed=False),
                records=records, summary=summary)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":"))+'\n', encoding='utf-8')
    with args.output.with_name('comparison.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(result['summary'][0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['summary'])


if __name__ == '__main__':
    main()
