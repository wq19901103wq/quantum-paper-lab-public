#!/usr/bin/env python3
"""Local column deficit filling; standard library only, not author PPM."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path

from ppm_rectangular import (ROOT, RectScheduler, LocalInfeasible,
                             load_archived_cases, check_archive, mean_std)

FIELDS = ('steps', 'parallel_displacement', 'total_displacement', 'longest_path')


class ColumnsScheduler(RectScheduler):
    def __init__(self, *args):
        super().__init__(*args)
        self.column_batches = 0
        self.column_transfers = 0
        self.fallback_used = False

    def run_batch(self, kind, line, moves):
        before = set(self.occ.values())
        result = super().run_batch(kind, line, moves)
        if set(self.occ.values()) != before or len(self.occ) != len(before):
            raise AssertionError('atom conservation violated')
        return result

    def row_counts(self):
        counts = [0] * self.L
        for r, _ in self.occ:
            counts[r] += 1
        return counts

    def column_plan(self, col, counts):
        """DP includes stationary atoms, so order also constrains blockers.

        State: last destination -> (negative filled deficits, distance, endpoints).
        For a fixed endpoint the lexicographically best prefix dominates every
        other prefix: future options depend only on that endpoint.
        """
        rows = sorted(r for r, c in self.occ if c == col)
        vacancies = [r for r in range(self.L)
                     if counts[r] < self.L and (r, col) not in self.occ]
        states = {-1: (0, 0, ())}
        for r in rows:
            options = [r] + (vacancies if counts[r] > self.L else [])
            next_states = {}
            for dest in options:
                prefixes = [value for last, value in states.items() if last < dest]
                if not prefixes:
                    continue
                prefix = min(prefixes)
                candidate = (prefix[0] - int(dest != r),
                             prefix[1] + abs(dest-r), prefix[2] + (dest,))
                next_states[dest] = candidate
            states = next_states
        best = min(states.values())
        moves = [(self.occ[(r, col)], (r, col), (d, col))
                 for r, d in zip(rows, best[2]) if r != d]
        return (-best[0], best[1], col), moves

    def build(self):
        initial = set(self.occ.values())
        if len(initial) < self.L*self.L:
            return 'insufficient_atoms'
        while True:
            counts = self.row_counts()
            if min(counts) >= self.L:
                for r in range(self.L):
                    self.compact_row(r)
                break
            plans = [self.column_plan(c, counts) for c in range(self.M)]
            score, moves = min(plans, key=lambda p: (-p[0][0], p[0][1], p[0][2]))
            if score[0] == 0:
                self.fallback_used = True
                status = super().build()
                if status != 'assembled':
                    return status
                break
            demand_before = sum(max(0, self.L-n) for n in counts)
            self.run_batch('col', score[2], moves)
            self.column_batches += 1
            self.column_transfers += len(moves)
            demand_after = sum(max(0, self.L-n) for n in self.row_counts())
            if demand_before-demand_after != len(moves):
                raise AssertionError('column did not fill its stated deficits')
        if set(self.occ.values()) != initial or not self.target_set <= set(self.occ):
            raise AssertionError('invalid final assembly')
        return 'assembled'


def evaluate(case, scheduler):
    result = {}
    obj = None
    try:
        obj = scheduler(case['L'], case['source_sites'], case['target_sites'])
        result['status'] = obj.build()
    except LocalInfeasible as exc:
        result.update(status='failed_local', reason=str(exc))
    except Exception as exc:
        result.update(status='failed_exception', reason=type(exc).__name__+': '+str(exc))
    if obj is not None:
        # Partial work is retained even on failure; means use assembled only.
        result.update(obj.metrics())
        result['column_batches'] = getattr(obj, 'column_batches', 0)
        result['column_transfers'] = getattr(obj, 'column_transfers', 0)
        result['fallback_used'] = getattr(obj, 'fallback_used', False)
    return result


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(',', ':')).encode()
    return hashlib.sha256(raw).hexdigest()


def evaluate_pair(case):
    return dict(dataset=case['dataset'], L=case['L'], trial=case['trial'],
                input_sha256=digest(dict(L=case['L'],
                    source_sites=case['source_sites'], target_sites=case['target_sites'])),
                baseline=evaluate(case, RectScheduler),
                columns=evaluate(case, ColumnsScheduler))


def summarize(records):
    rows = []
    for dataset, L in sorted({(r['dataset'], r['L']) for r in records}):
        group = [r for r in records if (r['dataset'], r['L']) == (dataset, L)]
        paired = [r for r in group if all(r[m]['status']=='assembled'
                                         for m in ('baseline', 'columns'))]
        row = dict(dataset=dataset, L=L, N=L*L, inputs=len(group), paired=len(paired))
        for method in ('baseline', 'columns'):
            counts = Counter(r[method]['status'] for r in group)
            row[method+'_status_counts'] = dict(sorted(counts.items()))
            row[method+'_success_rate'] = counts['assembled']/len(group)
            row[method+'_fallback_cases'] = sum(r[method].get('fallback_used', False)
                                                for r in group)
            done = [r[method] for r in group if r[method]['status']=='assembled']
            for field in FIELDS:
                m, sd = mean_std([r[field] for r in done])
                row[method+'_'+field+'_mean'] = m
                row[method+'_'+field+'_sd'] = sd
        for field in FIELDS:
            differences = [r['columns'][field]-r['baseline'][field] for r in paired]
            m, sd = mean_std(differences)
            row['paired_'+field+'_delta_mean'] = m
            row['paired_'+field+'_delta_sd'] = sd
            for label, test in (('better', lambda v: v<0), ('equal', lambda v: v==0),
                                ('worse', lambda v: v>0)):
                row['paired_'+field+'_'+label] = sum(test(v) for v in differences)
        for field, a, b in (('steps', 1.71, .43),
                             ('parallel_displacement', .58, .98)):
            ref = a*(L*L)**b
            row['paper_fit_'+field] = ref
            value = row['columns_'+field+'_mean']
            row['columns_minus_paper_fit_'+field] = None if value is None else value-ref
        row['paper_text_steps'] = 35 if L==32 else None
        value = row['columns_steps_mean']
        row['columns_minus_text_35'] = value-35 if L==32 and value is not None else None
        rows.append(row)
    return rows


def replay_full(old):
    from ppm_budget import digest as input_hash, generated_case, key
    case = generated_case(*key(old))
    if input_hash(case) != old['input_sha256']:
        raise ValueError(f"input changed: {key(old)}")
    record = evaluate_pair(case)
    baseline = record['baseline']
    if baseline['status'] != old['status'] or (old['status'] == 'assembled'
            and any(baseline[k] != old[k] for k in FIELDS)):
        raise ValueError(f"baseline changed: {key(old)}")
    return record


def full_budget(workers):
    from concurrent.futures import ProcessPoolExecutor
    from ppm_budget import SIZES, validate
    archive = ROOT/'results/ppm-budget-20261215/counts.jsonl.gz'
    with gzip.open(archive, 'rt', encoding='utf-8') as stream:
        records = [r for r in map(json.loads, stream) if r['dataset'] == 'paper-rect']
    validate(records, datasets=('paper-rect',), sizes=SIZES)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(replay_full, records, chunksize=10)), archive


def write_outputs(outdir, records, archive, full=False):
    paths = [outdir/'metrics.json', outdir/'comparison.csv']
    if any(p.exists() for p in paths):
        raise ValueError('output exists; choose a new directory')
    outdir.mkdir(parents=True, exist_ok=True)
    rows = summarize(records)
    scripts = Path(__file__).parent
    result = dict(paper='https://doi.org/10.1364/OE.578094',
        paper_reproduced=False, scope='local column scheduler paired against RectScheduler',
        selection='all inputs retained; means assembled-only; deltas jointly assembled',
        metric_definitions=dict(steps='nonempty single-line batches',
            parallel_displacement='sum of maximum lattice displacement per batch',
            total_displacement='sum of all atom path lengths; supplemental',
            longest_path='maximum atom path length; supplemental'),
        paper_source='§2, §3.3, Fig.5(a,b); text N=1024:35; existing excerpts in PPM_RECTANGULAR_COMPARISON.md',
        provenance=dict(archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
            script_sha256={name: hashlib.sha256((scripts/name).read_bytes()).hexdigest()
                           for name in ('ppm_columns.py', 'ppm_rectangular.py')}),
        records=records, summary=rows)
    if full:
        result['first_100'] = summarize([r for r in records if r['trial'] < 100])
        result['records'] = 'pairs.jsonl.gz'
        result['provenance']['script_sha256']['ppm_budget.py'] = hashlib.sha256(
            (scripts/'ppm_budget.py').read_bytes()).hexdigest()
        with (outdir/'pairs.jsonl.gz').open('wb') as fp:
            with gzip.GzipFile(filename='', mode='wb', fileobj=fp, mtime=0) as dest:
                for pair in records:
                    dest.write((json.dumps(pair, sort_keys=True, allow_nan=False)+'\n').encode())
    paths[0].write_text(json.dumps(result, ensure_ascii=False, indent=2,
                                  allow_nan=False)+'\n', encoding='utf-8')
    with paths[1].open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows({k: json.dumps(v, sort_keys=True) if isinstance(v, dict) else v
                          for k, v in row.items()} for row in rows)
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    dest = parser.add_mutually_exclusive_group(required=True)
    dest.add_argument('--outdir', type=Path)
    dest.add_argument('--output', type=Path, help='Combined metrics.json, implies --full')
    parser.add_argument('--full', action='store_true', help='Replay 1000 trials per size (NumPy)')
    parser.add_argument('--workers', type=int, default=3)
    parser.add_argument('--archive', type=Path,
                        default=ROOT/'results/ppm-20261028/cases.jsonl.gz')
    args = parser.parse_args(argv)
    full = args.full or bool(args.output)
    if args.output and args.output.name != 'metrics.json':
        parser.error('Expected metrics.json')
    if full:
        records, archive = full_budget(args.workers)
    else:
        archive = args.archive
        cases = load_archived_cases(archive)
        check_archive(cases)
        records = [evaluate_pair(c) for c in cases]
    rows = write_outputs(args.outdir or args.output.parent, records, archive, full)
    print(json.dumps(rows, ensure_ascii=False))


if __name__ == '__main__':
    main()
