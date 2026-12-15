"""Minimize the bottleneck among archived unconstrained squared-cost optima."""
import argparse
import csv
import hashlib
import json
from math import sqrt
from pathlib import Path

from mmh_cost import ROOT, SOURCE, allowed_edges, solve
from mmh_lattice import bottleneck, frames

LATTICE = 'results/mmh-lattice-20261215/metrics.json'


def tie_optimum(atoms, targets, cost, lower, upper):
    """Integer lattice costs; no atom or reassignment is removed."""
    if not 0 <= lower <= upper or cost < 0:
        raise ValueError('invalid bounds or cost')
    cache = {}

    def evaluate(q):
        if q not in cache:
            adj = allowed_edges(atoms, targets, q)
            try:
                value, chosen, u, v = solve(adj, len(atoms))
            except ValueError as exc:
                if str(exc) != 'infeasible assignment':
                    raise
                cache[q] = None
            else:
                if value < cost:
                    raise ValueError('archived cost is not globally optimal')
                cache[q] = (value, chosen, u, v)
        return cache[q]

    high = evaluate(upper)
    if high is None or high[0] != cost:
        raise ValueError('upper bound does not attain archived cost')
    lo, hi = lower-1, upper
    while hi-lo > 1:
        mid = (lo+hi)//2
        result = evaluate(mid)
        if result is not None and result[0] == cost:
            hi = mid
        else:
            lo = mid
    best = evaluate(hi)
    previous = evaluate(hi-1) if hi else None
    if previous is not None and previous[0] <= cost:
        raise ValueError('nonminimal bottleneck')
    chosen = best[1]
    actual = max(((atoms[j][0]-targets[i][0])**2 +
                  (atoms[j][1]-targets[i][1])**2
                  for i, j in enumerate(chosen)), default=0)
    if actual != hi:
        raise ValueError('bottleneck not attained')
    return dict(q=hi, cost_lattice=best[0], target_to_atom=chosen,
                dual_target=best[2], dual_atom=best[3],
                previous_cost_lattice=None if previous is None else previous[0],
                previous_infeasible=previous is None, solves=len(cache))


def run():
    raw = (ROOT/SOURCE).read_bytes()
    data = json.loads(raw)
    digest = hashlib.sha256(raw).hexdigest()
    lattice_path = ROOT/LATTICE
    latraw = lattice_path.read_bytes() if lattice_path.exists() else None
    lattice = json.loads(latraw) if latraw else None
    if lattice and lattice['source_sha256'] != digest:
        raise ValueError('lattice source hash differs')
    lower = {r['case']: r['q'] for r in lattice['records']} if lattice else {}
    old = {r['case']: r for r in data['records'] if r['method'] == 'sqeuclidean'}
    records = []
    for x in data['inputs']:
        if x['unit'] != 'um':
            continue
        if x['scale'] != 4:
            raise ValueError('expected 4 um lattice')
        atoms = [(i, j) for i, row in enumerate(x['occupancy'])
                 for j, occupied in enumerate(row) if occupied]
        a, b, c, d = x['target']
        targets = [(i, j) for i in range(a, b) for j in range(c, d)]
        prior = old[x['id']]
        cost = round(prior['sum_squared_distance']/16)
        upper = round((prior['max_distance']/4)**2)
        if abs(16*cost-prior['sum_squared_distance']) > 1e-9:
            raise ValueError('noninteger archived cost')
        if abs(4*sqrt(upper)-prior['max_distance']) > 1e-9:
            raise ValueError('noninteger archived radius')
        low = lower[x['id']] if lattice else bottleneck(atoms, targets)[0]
        result = tie_optimum(atoms, targets, cost, low, upper)
        result.update(case=x['id'], scenario=x['scenario'], geometric_q=low,
                      archived_q=upper, archived_radius_um=prior['max_distance'],
                      archived_T=prior['geometric_steps'],
                      cost_um2=16*cost, cost_minus_archive_um2=0,
                      radius_um=4*sqrt(result['q']), T=frames(result['q']))
        records.append(result)
    if len(records) != 60:
        raise ValueError('expected all 60 inputs')
    summary = []
    for w, h, distance, time in [(20,15,9.95,20.5), (40,32,9.54,19.5),
                                 (60,45,12.23,24.9)]:
        scenario = f'{w}x{w}-to-{h}x{h}'
        rows = [r for r in records if r['scenario'] == scenario]
        if len(rows) != 20:
            raise ValueError('expected 20 cases')
        mean = lambda key: sum(r[key] for r in rows)/len(rows)
        summary.append(dict(scenario=scenario, samples=20,
                            paper_TDH_radius_um=distance, paper_TDH_T=time,
                            archived_radius_um=mean('archived_radius_um'),
                            radius_um=mean('radius_um'),
                            radius_minus_archive_um=mean('radius_um')-mean('archived_radius_um'),
                            radius_minus_paper_um=mean('radius_um')-distance,
                            archived_T=mean('archived_T'), T=mean('T'),
                            T_minus_archive=mean('T')-mean('archived_T'),
                            T_minus_paper=mean('T')-time,
                            cost_um2=mean('cost_um2'), cost_minus_archive_um2=0,
                            improved_cases=sum(r['q'] < r['archived_q'] for r in rows),
                            paper_rounding_match=abs(mean('radius_um')-distance)<.005
                            and abs(mean('T')-time)<.05))
    return dict(paper_reproduced=False,
                conclusion='同费用最短最长边仅检验平方和基线的选解影响；不能确认 TDH 费用或作者输入。',
                scope='all 60 archived local inputs; squared cost first, bottleneck second',
                source_sha256=digest,
                sources={SOURCE:digest, **({LATTICE:hashlib.sha256(latraw).hexdigest()}
                                          if latraw else {})},
                assumptions=dict(spacing_um=4, step_um=.5, samples_per_scale=20,
                                 selection='all inputs, no training or tuning',
                                 archived_global_cost='fixed archived unconstrained sqeuclidean optimum',
                                 paper_distance_tolerance_um=.005, paper_T_tolerance=.05),
                records=records, summary=summary)


def write_results(result, outdir):
    outdir.mkdir(parents=True, exist_ok=True)
    # Keep the integer certificates compact, one complete assignment per line.
    rows = [json.dumps(r, separators=(',', ':')) for r in result['records']]
    header = {k: v for k, v in result.items() if k != 'records'}
    body = json.dumps(header, ensure_ascii=False, indent=2)[:-1]
    body = body.rstrip() + ',\n  "records": [\n    ' + ',\n    '.join(rows) + '\n  ]\n}\n'
    (outdir/'metrics.json').write_text(body, encoding='utf-8')
    with (outdir/'comparison.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(result['summary'][0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['summary'])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--outdir', type=Path, required=True)
    args = parser.parse_args()
    write_results(run(), args.outdir)


if __name__ == '__main__':
    main()
