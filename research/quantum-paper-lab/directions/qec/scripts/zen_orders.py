"""Classify ideal-equivalent CX schedules for Zen Fig. 8e by wire order and fault counts."""
import argparse
import csv
from functools import lru_cache
from itertools import combinations, permutations, product
import json
import math
from pathlib import Path

import zen_fault_orders as faults

GRID = faults.ROOT / 'results/zen-grid-20261215'
FIG = json.loads(faults.FIG.read_text())['flag']
PRINT = tuple(map(tuple, FIG['cx']))
ZS = [w for w in json.loads(faults.TABLE.read_text())['code_generators']['Surface-17'] if 'Z' in w]


def ideal(gates):
    bits = [1 << j for j in range(13)]
    for c, t in gates:
        bits[t] ^= bits[c]
    return bits


def wires(gates):
    return tuple(tuple(g for g in gates if q in g) for q in range(13))


def schedules(a, b, order):
    # Each ancilla is loaded, fans out, then uncomputed. The last use
    # of qubit 7 as a control must precede 11 -> 7. Targets 1 and 4 are shared.
    gates, before = [], []
    for src, aux, targets in [(2, 9, [1]), (0, 10, a), (5, 11, b), (7, 12, [6])]:
        chain = [(src, aux), *((aux, t) for t in targets), (src, aux)]
        for i, edge in enumerate(chain):
            before.append(1 << (len(gates)-1) if i else 0)
            gates.append(edge)
    before[gates.index((11,7))] |= 1 << 15
    for target, reverse in zip((1,4), order):
        i, j = [k for k, (_, t) in enumerate(gates) if t == target]
        if reverse:
            i, j = j, i
        before[j] |= 1 << i

    def available(mask):
        return (i for i, req in enumerate(before) if mask >> i & 1 and not mask & req)

    @lru_cache(None)
    def count(mask):
        return sum(count(mask ^ (1 << i)) for i in available(mask)) if mask else 1

    todo = (1 << 16)-1
    total = count(todo)
    example = []
    while todo and total:
        i = next(available(todo))
        example.append(gates[i])
        todo ^= 1 << i
    return tuple(example), total


def decompose(gates):
    ops = faults.build_circuit(dict(FIG, cx=gates))
    return faults.decompose(ops, 'flag', ZS)


def evaluate(d, points, base):
    rate = lambda p: faults.point_analysis(p, 20, d)
    q1, q2 = (rate(p)['exact'] for p in (1e-6, 1e-5))
    slope, ratio = math.log10(q2/q1), base/q1
    samples = []
    for p, paper in points:
        result = rate(p)
        q, acc = result['exact'], result['acceptance']
        lo, hi, _ = faults.tolerance_band(q, acc)
        samples.append(dict(p=p, paper=paper, local=q, delta=q-paper, acceptance=acc,
                            within=lo <= paper <= hi))
    hits = sum(r['within'] for r in samples)
    return dict(hits=hits, ratio=ratio, slope=slope, coefficient=d['accepted_failed_k'][2]/d['total_labels'],
                passes=hits==20 and abs(slope-2)<=.05 and 4.5<=ratio<=5.5, samples=samples)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    path = parser.parse_args().output
    archive = json.loads((GRID/'metrics.json').read_text())
    with (GRID/'comparison.csv').open() as f:
        points = [(float(r['p']), float(r['paper'])) for r in csv.DictReader(f) if r['circuit']=='flag']
    if len(points)!=20 or archive['msmt']['points_passed']!=20:
        raise ValueError('unexpected grid or baseline')
    curves, lookup, members, ids = [], {}, [], {}
    for a, b, order in product(permutations((1,3,4)), permutations((4,7,8)), product((0,1), repeat=2)):
        gates, n = schedules(a, b, order)
        if not n:
            continue
        key = wires(gates)
        if ideal(gates)!=ideal(PRINT) or key in lookup or sorted(gates)!=sorted(PRINT):
            raise ValueError('duplicate class or different ideal action')
        d = decompose(gates)
        signature = tuple(d['accepted_k']), tuple(d['accepted_failed_k'])
        if signature not in ids:
            ids[signature] = len(curves)
            curves.append(dict(id=len(curves), accepted=signature[0], failed=signature[1],
                               **evaluate(d, points, archive['msmt']['low_rates'][0])))
        index = ids[signature]
        lookup[key] = index
        members.append(dict(fan10=''.join(map(str,a)), fan11=''.join(map(str,b)), shared=order,
                            schedules=n, curve=index))
    authors = {}
    raw = json.loads((faults.FIG.parent/'zen-grid.json').read_text())['files']
    for name, record in archive.items():
        if name=='msmt':
            continue
        gates = list(PRINT)
        if name=='exchange':
            gates[13], gates[14] = gates[14], gates[13]
        elif name!='flag':
            labels = record['flag_map']
            sites = [labels.get(x, int(x)) for x in raw[name]['text'].split('CX ')[1].split()]
            gates = list(zip(sites[::2], sites[1::2]))
        index = lookup[wires(gates)]
        authors[name] = index
        if any(list(curves[index][f]) != record['counts'][f] for f in ('accepted','failed')):
            raise ValueError('different archive counts')
    valid, matched = [], []
    for i, j in combinations(range(16), 2):
        g = list(PRINT)
        if g[i]==g[j]:
            continue
        g[i], g[j] = g[j], g[i]
        if ideal(g)==ideal(PRINT):
            valid.append([i+1,j+1])
            if curves[lookup[wires(g)]]['passes']:
                matched.append(valid[-1])
    passing = [m for m in members if curves[m['curve']]['passes']]
    result = dict(paper_reproduced=False, schedules=sum(m['schedules'] for m in members),
                  classes=len(members), curves=len(curves), accepted_curves=len({c['accepted'] for c in curves}),
                  passing_curves=sum(c['passes'] for c in curves), passing_classes=len(passing),
                  passing_7_before_8=sum(m['fan11'].index('7')<m['fan11'].index('8') for m in passing),
                  valid_swaps=len(valid), passing_swaps=matched, archive=authors, members=members, results=curves)
    print({k:v for k,v in result.items() if k not in ('members','results')})
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    with path.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['curve', *curves[0]['samples'][0]], lineterminator='\n')
        writer.writeheader()
        for c in curves:
            writer.writerows(dict(curve=c['id'], **r) for r in c['samples'])


if __name__ == '__main__':
    main()
