"""归档方形源的确定性保序调度；本地补充分析，非作者 PPM。"""
import argparse
import csv
import gzip
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from ppm_rectangular import RectScheduler, mean_std, fit_scaling

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'results/ppm-20261028/cases.jsonl.gz'
OLD = ROOT / 'results/ppm-20261028/metrics.json'


def load_cases():
    with gzip.open(ARCHIVE, 'rt', encoding='utf-8') as f:
        rows = [json.loads(line) for line in f]
    rows = [x for x in rows if x['case']['dataset'] == 'paper-square']
    expected = {(L, t) for L in (4, 8, 16, 24, 32) for t in range(100)}
    if len(rows) != 500 or {(x['case']['L'], x['case']['trial']) for x in rows} != expected:
        raise ValueError('方形源归档不完整或重复')
    old = [r for r in json.loads(OLD.read_text())['records'] if r['dataset'] == 'paper-square']
    lookup = {(r['L'], r['trial']): r for r in old}
    if len(old) != 500 or set(lookup) != expected:
        raise ValueError('旧 metrics 不完整')
    for x in rows:
        r = x['record']
        if r != lookup[(r['L'], r['trial'])]:
            raise ValueError('归档与旧 metrics 不一致')
    return sorted(rows, key=lambda x: (x['case']['L'], x['case']['trial']))


class SquareScheduler(RectScheduler):
    """列均衡→行分配→目标列压实；复用逐批碰撞回放。"""
    def __init__(self, case):
        self.k = case['L']
        self.L = self.M = case['side']  # 继承回放器的行列边界
        n = math.ceil(math.sqrt(self.k**2 / .4))
        self.c0 = (n-self.k)//2
        self.target_set = set(map(tuple, case['target_sites']))
        expected = {(r, c) for r in range(self.c0, self.c0+self.k)
                    for c in range(self.c0, self.c0+self.k)}
        self.occ = {tuple(s): tuple(s) for s in case['source_sites']}
        if self.M != n or self.target_set != expected:
            raise ValueError('不支持的几何')
        if len(self.occ) != len(case['source_sites']) or any(
                not (0 <= r < n and 0 <= c < n) for r, c in self.occ):
            raise ValueError('重复或越界输入')
        self.initial = set(self.occ.values())
        self.steps, self.traveled, self.moved = [], {}, set()

    def line(self, kind, i):
        axis = 1 if kind == 'row' else 0
        return sorted((s[axis], a, s) for s, a in self.occ.items() if s[1-axis] == i)

    def place(self, kind, i, destinations):
        row = self.line(kind, i)
        assert len(row) == len(destinations)
        moves = []
        for (_, atom, start), d in zip(row, sorted(destinations)):
            end = (i, d) if kind == 'row' else (d, i)
            if start != end:
                moves.append((atom, start, end))
        if moves:
            self.run_batch(kind, i, moves)
        assert set(self.occ.values()) == self.initial
        assert len(self.occ) == len(self.initial)

    def build(self):
        n, k = self.M, self.k
        if len(self.occ) < k*k:
            return 'unreachable_insufficient_atoms'
        if self.target_set <= self.occ.keys():
            return 'assembled'
        # 连续循环行槽令各行原子数最多相差一。
        offset = 0
        for c in range(n):
            count = len(self.line('col', c))
            self.place('col', c, [(offset+j) % n for j in range(count)])
            offset = (offset+count) % n
        counts = [len(self.line('row', r)) for r in range(n)]
        degrees = [min(k, x) for x in counts]
        while sum(degrees) > k*k:
            r = max(range(n), key=lambda r: (degrees[r], -r))
            degrees[r] -= 1
        assert sum(degrees) == k*k
        slots = [set() for _ in range(n)]
        # 二部度序列的 Havel-Hakimi 构造；每目标列至少 k 个原子。
        for c in range(self.c0, self.c0+k):
            selected = sorted(range(n), key=lambda r: (-degrees[r], r))[:k]
            assert all(degrees[r] > 0 for r in selected)
            for r in selected:
                slots[r].add(c)
                degrees[r] -= 1
        assert not any(degrees)
        for r in range(n):
            free = sorted(set(range(n))-slots[r])
            original = [c for c, _, _ in self.line('row', r)]
            free.sort(key=lambda c: (min((abs(c-x) for x in original), default=0), c))
            self.place('row', r, slots[r] | set(free[:counts[r]-len(slots[r])]))
        for c in range(self.c0, self.c0+k):
            coords = [v[0] for v in self.line('col', c)]
            choices = []
            for p in range(len(coords)-k+1):
                if any(x >= self.c0 for x in coords[:p]):
                    continue
                if any(x < self.c0+k for x in coords[p+k:]):
                    continue
                dest = coords[:p]+list(range(self.c0, self.c0+k))+coords[p+k:]
                delta = [abs(x-y) for x, y in zip(coords, dest)]
                choices.append((max(delta, default=0), sum(delta), p, dest))
            assert choices
            self.place('col', c, min(choices)[3])
        assert self.target_set <= self.occ.keys()
        assert len(set(self.occ)-self.target_set) == len(self.initial)-k*k
        return 'assembled'


def calculate():
    rows = load_cases()
    records = []
    for x in rows:
        case = x['case']
        rec = dict(dataset='paper-square', L=case['L'], trial=case['trial'],
                   old_status=x['record']['status'])
        try:
            s = SquareScheduler(case)
            rec['status'] = s.build()
            if rec['status'] == 'assembled':
                m = s.metrics()
                rec.update({key:m[key] for key in ('steps', 'parallel_displacement',
                                                  'total_displacement', 'surplus_outside')})
        except (AssertionError, ValueError) as exc:
            rec.update(status='failed', reason=str(exc))
        records.append(rec)
    summary = []
    for L in (4, 8, 16, 24, 32):
        group = [r for r in records if r['L'] == L]
        done = [r for r in group if r['status'] == 'assembled']
        old = [x['record'] for x in rows if x['case']['L'] == L]
        row = dict(L=L, N=L*L, inputs=len(group), success=len(done),
                   unreachable=sum(r['status'].startswith('unreachable') for r in group),
                   failed=sum(r['status'] == 'failed' for r in group),
                   old_status_counts=dict(sorted(Counter(r['status'] for r in old).items())))
        for field, a, b in (('steps', 1.98, .50), ('parallel_displacement', .59, .99)):
            mean, sd = mean_std([r[field] for r in done])
            pred = a*(L*L)**b
            row.update({field+'_mean':mean, field+'_sd':sd, field+'_paper_fit':pred,
                        field+'_difference':None if mean is None else mean-pred,
                        field+'_old_mean':mean_std([r[field] for r in old
                                                   if r['status']=='assembled'])[0]})
        summary.append(row)
    return dict(paper='https://doi.org/10.1364/OE.578094', paper_reproduced=False,
                scope='全部归档方形源；本地三阶段保序构造，非作者PPM',
                archive_sha256=hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),
                policy=dict(budget='5 sizes x 100 archived inputs; no resampling or training',
                            selection='all inputs in denominator; successful subset means',
                            sd='population', tolerance='not supplied; no fit acceptance threshold',
                            steps='nonempty single-row/column batches',
                            parallel_displacement='sum of batch maximum lattice displacement',
                            surplus='conserved outside target; removal cost excluded'),
                summary=summary, fits={field:fit_scaling(records, 'paper-square', field)
                    for field in ('steps','parallel_displacement')}, records=records)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    result = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    rows = [dict(r, old_status_counts=json.dumps(r['old_status_counts'], sort_keys=True))
            for r in result['summary']]
    with args.output.with_name('comparison.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(result['summary'], ensure_ascii=False))


if __name__ == '__main__':
    main()
