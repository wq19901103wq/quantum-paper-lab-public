"""Replay Colmenarez S4 using both fixed grids and only the fresh follow-up shots."""
import argparse
import csv
import json
from pathlib import Path

import colmenarez_highcount as high
import colmenarez_plus as plus

ROOT = plus.ROOT / 'results'
HERE = ROOT / 'colmenarez-s4-repeat-20261217'
TARGETS = [('rotated', 'UEA', 7, 4), ('unrotated', 'ME', 7, 3)]
SEED = 20261217900


def sample(archive, path):
    if path.exists():
        raise FileExistsError(path)
    circuits = plus.load_circuits(archive, 'X')
    chunks = []
    for i, key in enumerate(TARGETS):
        for j in range(2):
            row = high.sample_chunk(('X', key, circuits[key], SEED+2*i+j, 250))
            chunks.append(row)
            print(key, row['seed'], row['errors'], flush=True)
    with path.open('x') as f:
        json.dump(dict(archive_sha256=plus.SHA, batch=high.BATCH, chunks=chunks), f, indent=2)
        f.write('\n')


def fresh(data, original):
    if data['archive_sha256'] != plus.SHA or data['batch'] != 100_000:
        raise ValueError('archive or batch differs')
    chunks = data['chunks']
    if len(chunks) != 4:
        raise ValueError('need both halves of both runs')
    for i, row in enumerate(chunks):
        k = TARGETS[i//2]
        if (plus.keyof(row) != k or row['side'] != 'X' or row['seed'] != SEED+i
                or row['shots'] != 25_000_000 or type(row['errors']) != int
                or not 0 <= row['errors'] <= row['shots']
                or any(row[f] != original[k][f] for f in ('cx', 'depth', 'late_reset', 'p'))):
            raise ValueError('incorrect sample or seed')
    return {k: sum(c['errors'] for c in chunks if plus.keyof(c) == k) for k in TARGETS}


def compare(k, ref, journal, label, n, errors):
    q, h = ref
    rate = errors/n
    limit = plus.tolerance(q, h, n)
    worst = max(journal, key=lambda x: abs(rate-x))
    return dict(zip(('layout', 'scheme', 'd', 'index'), k), sample=label, shots=n, errors=errors,
                local=rate, paper=q, half_bar=h, delta=rate-q, limit=limit, within=abs(rate-q)<=limit,
                journal_worst=worst, journal_delta=rate-worst, journal_within=abs(rate-worst)<=limit)


def analyze(path):
    import colmenarez_slice as grid
    full = grid.DEFAULT_SOURCE / 'full/sampled.json'
    data, new, _, old, refs = grid.load_inputs(full, plus.DEFAULT_SOURCE, plus.GRID)
    if data.get('fixture_only'):
        raise ValueError('synthetic grid')
    a, b = [{plus.keyof(r): r for r in points} for points in (old, new)]
    journal = {}
    with (ROOT/'colmenarez-mirror-20261215/s4.csv').open() as f:
        for row in csv.DictReader(f):
            k = plus.keyof(row)
            if float(row['preprint']) != refs[k][0]:
                raise ValueError('journal pairing')
            journal.setdefault(k, []).append(float(row['journal']))
    if set(journal) != set(refs) or len(refs) != 362 or sum(map(len, journal.values())) != 487:
        raise ValueError('incomplete reference')
    follow = fresh(json.loads(path.read_text()), a)
    earlier = json.loads((ROOT/'colmenarez-highcount-20261216/metrics.json').read_text())
    if earlier['archive_sha256'] != plus.SHA or earlier['seed_base'] != high.SEED_BASE:
        raise ValueError('different previous archive')
    for r in earlier['points']:
        if r['side'] != 'X':
            continue
        k = plus.keyof(r)
        if (k in follow or (r['old_errors'], r['old_shots']) != (a[k]['errors'], a[k]['shots'])
                or r['new_shots'] != 50_000_000 or r['combined_errors'] != r['old_errors']+r['new_errors']):
            raise ValueError('incorrect overlap')
        follow[k] = r['new_errors']
    rows = []
    for k in sorted(refs):
        n = a[k]['shots'] + b[k]['shots']
        errors = a[k]['errors'] + b[k]['errors']
        args = k, refs[k], journal[k]
        rows.append(compare(*args, 'grid', n, errors))
        if k in follow:
            rows.append(compare(*args, 'fresh', 50_000_000, follow[k]))
            n += 50_000_000
            errors += follow[k]
        rows.append(compare(*args, 'pooled', n, errors))
    missed = [plus.keyof(r) for r in rows if r['sample']=='grid' and not r['within']]
    if missed != TARGETS or len(follow) != 4:
        raise ValueError('different follow-up conditions')
    totals = {}
    for label in ('grid', 'fresh', 'pooled'):
        group = [r for r in rows if r['sample']==label]
        totals[label] = dict(count=len(group), within=sum(r['within'] for r in group),
                             journal_within=sum(r['journal_within'] for r in group))
    return dict(paper_reproduced=False, unreadable=len(plus.GRID)-len(refs), totals=totals,
                fresh_shots_this_run=100_000_000, details=[r for r in rows if plus.keyof(r) in follow]), rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sample', action='store_true')
    parser.add_argument('--archive', type=Path, default=plus.ARCHIVE)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    path = args.output.with_name('sampled.json') if args.sample else HERE/'sampled.json'
    if args.sample:
        sample(args.archive, path)
    metrics, rows = analyze(path)
    plus.write_json(args.output, metrics)
    with args.output.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(metrics['totals'])
