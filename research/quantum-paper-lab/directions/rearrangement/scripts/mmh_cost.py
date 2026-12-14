"""Exact sparse integer assignment, with rectangular primal/dual certificates."""
import argparse
import csv
import hashlib
import heapq
import json
from math import isqrt, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'results/minimax-20261027/metrics.json'
LATTICE = 'results/mmh-lattice-20261215/metrics.json'


def allowed_edges(atoms, targets, q):
    index = {p: i for i, p in enumerate(atoms)}
    r = isqrt(q)
    offsets = [(a, b, a*a+b*b) for a in range(-r, r+1)
               for b in range(-r, r+1) if a*a+b*b <= q]
    return [[(index[x+a, y+b], c) for a, b, c in offsets
             if (x+a, y+b) in index] for x, y in targets]


def certify(adj, n, chosen, u, v):
    if len(chosen) != len(adj) or len(u) != len(adj) or len(v) != n:
        raise ValueError('certificate dimensions')
    if len(set(chosen)) != len(chosen) or any(j < 0 or j >= n for j in chosen):
        raise ValueError('not an injection')
    used = set(chosen)
    if any(x > 0 for x in v) or any(v[j] for j in range(n) if j not in used):
        raise ValueError('column dual sign or unused column')
    total = 0
    for i, row in enumerate(adj):
        costs = dict(row)
        if chosen[i] not in costs or any(u[i]+v[j] > c for j, c in row):
            raise ValueError('primal or dual infeasible')
        c = costs[chosen[i]]
        if u[i]+v[chosen[i]] != c:
            raise ValueError('assigned edge not tight')
        total += c
    if total != sum(u)+sum(v):
        raise ValueError('duality gap')
    return total


def solve(adj, n):
    u, v = [0]*len(adj), [0]*n
    chosen, owner = [-1]*len(adj), [-1]*n
    for start, row in enumerate(adj):
        if not row:
            raise ValueError('infeasible assignment')
        u[start] = min(c-v[j] for j, c in row)
        dr, dc, parent, heap = {start: 0}, {}, {}, []
        def relax(i, distance):
            for j, c in adj[i]:
                d = distance+c-u[i]-v[j]
                if d < dc.get(j, 10**30):
                    dc[j], parent[j] = d, i
                    heapq.heappush(heap, (d, j))
        relax(start, 0)
        end = None
        while heap:
            distance, j = heapq.heappop(heap)
            if distance != dc[j]:
                continue
            if owner[j] < 0:
                end, limit = j, distance
                break
            i = owner[j]
            if i not in dr:
                dr[i] = distance
                relax(i, distance)
        if end is None:
            raise ValueError('infeasible assignment')
        for i, d in dr.items():
            if d <= limit:
                u[i] += limit-d
        for j, d in dc.items():
            if d <= limit:
                v[j] -= limit-d
        j = end
        while j >= 0:
            i = parent[j]
            previous = chosen[i]
            chosen[i], owner[j] = j, i
            j = previous
    return certify(adj, n, chosen, u, v), chosen, u, v


def run():
    raw, latraw = (ROOT/SOURCE).read_bytes(), (ROOT/LATTICE).read_bytes()
    data, lattice = json.loads(raw), json.loads(latraw)
    digest = hashlib.sha256(raw).hexdigest()
    if lattice['source_sha256'] != digest:
        raise ValueError('bottleneck input hash differs')
    old = {r['case']: r for r in data['records'] if r['method'] == 'mmh'}
    lat = {r['case']: r for r in lattice['records']}
    records = []
    for x in data['inputs']:
        if x['unit'] != 'um':
            continue
        if x['scale'] != 4:
            raise ValueError('expected 4 um spacing')
        atoms = [(i, j) for i, row in enumerate(x['occupancy'])
                 for j, occupied in enumerate(row) if occupied]
        a, b, c, d = x['target']
        targets = [(i, j) for i in range(a, b) for j in range(c, d)]
        q = lat[x['id']]['q']
        adj = allowed_edges(atoms, targets, q)
        cost, chosen, u, v = solve(adj, len(atoms))
        if max(dict(adj[i])[j] for i, j in enumerate(chosen)) != q:
            raise ValueError('bottleneck not attained')
        radius = 4*sqrt(q)
        t = isqrt(64*q)
        t += t*t < 64*q
        prior = old[x['id']]
        delta = 16*cost-prior['sum_squared_distance']
        if abs(delta) > 1e-9 or abs(radius-prior['max_distance']) > 1e-9:
            raise ValueError('old objective differs')
        if radius != lat[x['id']]['radius_um'] or t != lat[x['id']]['T']:
            raise ValueError('lattice metrics differ')
        records.append(dict(case=x['id'], scenario=x['scenario'], q=q,
                            edges=sum(map(len, adj)), squared_cost_lattice=cost,
                            squared_cost_um2=16*cost,
                            old_squared_cost_um2=prior['sum_squared_distance'],
                            squared_cost_minus_old_um2=delta, radius_um=radius, T=t,
                            target_to_atom=chosen, dual_target=u, dual_atom=v,
                            dual_cost_lattice=sum(u)+sum(v), duality_gap=0))
    if len(records) != 60 or len(lat) != 60:
        raise ValueError('expected 60 cases')
    summary = []
    for w, h, distance, time in [(20, 15, 8.10, 16.8), (40, 32, 7.60, 15.7),
                                (60, 45, 9.40, 19.2)]:
        scenario = f'{w}x{w}-to-{h}x{h}'
        rows = [r for r in records if r['scenario'] == scenario]
        if len(rows) != 20:
            raise ValueError('expected 20 cases per scale')
        mean = lambda key: sum(r[key] for r in rows)/20
        summary.append(dict(scenario=scenario, samples=20,
                            paper_radius_um=distance, radius_um=mean('radius_um'),
                            radius_minus_paper_um=mean('radius_um')-distance,
                            paper_T=time, T=mean('T'), T_minus_paper=mean('T')-time,
                            squared_cost_um2=mean('squared_cost_um2'),
                            old_squared_cost_um2=mean('old_squared_cost_um2'),
                            squared_cost_minus_old_um2=mean('squared_cost_minus_old_um2'),
                            max_duality_gap=0))
    return dict(scope='exact second-stage MMH on archived local inputs',
                paper_reproduced=False, sources={SOURCE: digest,
                LATTICE: hashlib.sha256(latraw).hexdigest()},
                assumptions=dict(spacing_um=4, step_um=0.5, samples_per_scenario=20,
                                 old_tolerance=1e-9, paper_distance_tolerance_um=0.005,
                                 paper_T_tolerance=0.05, training=False,
                                 selection='all archived um inputs'),
                records=records, summary=summary)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    with args.output.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(result['summary'][0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['summary'])


if __name__ == '__main__':
    main()
