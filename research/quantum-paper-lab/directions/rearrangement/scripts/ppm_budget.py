"""Li Fig.5 local scheduler budget; replay requires only the standard library."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIZES = (4, 8, 16, 24, 32)
DATASETS = ('paper-square', 'paper-rect')
FIELDS = ('steps', 'parallel_displacement', 'total_displacement')
FITS = {'paper-square': ((1.98, .50), (.59, .99)),
        'paper-rect': ((1.71, .43), (.58, .98))}


def packed(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':'), allow_nan=False)


def digest(x):
    return hashlib.sha256(packed(x).encode()).hexdigest()


def key(r):
    return r['dataset'], r['L'], r['trial']


def generated_case(dataset, size, trial):
    # Same NumPy calls as run_ppm.generated_case; avoids its SciPy imports.
    if dataset not in DATASETS or size not in SIZES or not 0 <= trial < 1000:
        raise ValueError('unsupported input key')
    import numpy as np
    rows = cols = int(np.ceil(np.sqrt(size*size/.4)))
    if dataset == 'paper-rect':
        rows, cols = size, int(np.ceil(size/.4))
    rng = np.random.default_rng(np.random.SeedSequence(
        [20261028, 0 if dataset == 'paper-square' else 1, size, trial]))
    occupied = rng.random((rows, cols)) < .5
    target = np.zeros((rows, cols), dtype=bool)
    r0, c0 = (rows-size)//2, (cols-size)//2
    target[r0:r0+size, c0:c0+size] = True
    return dict(geometry='compact', L=size, dataset=dataset, trial=trial,
                side=max(rows, cols), source_sites=np.argwhere(occupied).tolist(),
                target_sites=np.argwhere(target).tolist())


def validate(records, trials=1000, datasets=DATASETS, sizes=SIZES):
    expected = {(d,L,t) for d in datasets for L in sizes for t in range(trials)}
    if len(records) != len(expected) or {key(r) for r in records} != expected:
        raise ValueError('missing, duplicate or unexpected trials')
    for r in records:
        h = r.get('input_sha256', '')
        if len(h) != 64 or any(c not in '0123456789abcdef' for c in h):
            raise ValueError('invalid input fingerprint')
        if not isinstance(r.get('status'), str) or not r['status']:
            raise ValueError('missing status')
        for f in FIELDS:
            v = r.get(f)
            if (r['status']=='assembled' or v is not None) and (
                    isinstance(v, bool) or not isinstance(v, (int,float))
                    or not math.isfinite(v) or v < 0):
                raise ValueError('invalid metric')
    packed(records)


def evaluate(task):
    c = generated_case(*task)
    r = dict(dataset=c['dataset'], L=c['L'], trial=c['trial'], input_sha256=digest(c))
    try:
        if c['dataset']=='paper-square':
            from ppm_square import SquareScheduler
            s = SquareScheduler(c)
            r['status'] = s.build()
            if r['status']=='assembled':
                r.update(s.metrics())
        else:
            from ppm_rectangular import evaluate_case
            r.update(evaluate_case(c))
    except Exception as exc:
        r.update(status='failed_exception', reason=type(exc).__name__+': '+str(exc))
    return r


def load_reused(root=ROOT, generator=generated_case):
    archive = root/'results/ppm-20261028/cases.jsonl.gz'
    old_path = root/'results/ppm-20261028/metrics.json'
    old = [r for r in json.loads(old_path.read_text())['records'] if r['dataset'] in DATASETS]
    expected = {(d,L,t) for d in DATASETS for L in SIZES for t in range(100)}
    if len(old)!=len(expected) or {key(r) for r in old}!=expected:
        raise ValueError('old metrics incomplete')
    lookup = {key(r):r for r in old}
    with gzip.open(archive,'rt',encoding='utf-8') as stream:
        cases = [json.loads(line) for line in stream]
    cases = [x for x in cases if x['case']['dataset'] in DATASETS]
    if len(cases)!=len(expected) or {key(x['case']) for x in cases}!=expected:
        raise ValueError('input archive incomplete')
    fingerprints = {}
    for x in cases:
        c = x['case']
        if x['record']!=lookup[key(c)] or c!=generator(*key(c)):
            raise ValueError('archive/generated input mismatch: '+str(key(c)))
        fingerprints[key(c)] = digest(c)
    records, provenance = [], {}
    for d,folder,saved in (('paper-square','ppm-square-20261215','paper-square'),
                          ('paper-rect','ppm-rectangular-20261215','paper-rect-archived')):
        raw = (root/'results'/folder/'metrics.json').read_bytes()
        result = json.loads(raw)
        if 'archive_sha256' in result and result['archive_sha256'] != hashlib.sha256(archive.read_bytes()).hexdigest():
            raise ValueError('reused result archive fingerprint mismatch')
        selected = [dict(r) for r in result['records'] if r['dataset']==saved]
        for r in selected:
            r['dataset'] = d
            if key(r) not in fingerprints:
                raise ValueError('unexpected reused key')
            r['input_sha256'] = fingerprints[key(r)]
        validate(selected,100,datasets=(d,))
        records.extend(selected)
        provenance[folder] = hashlib.sha256(raw).hexdigest()
    provenance['input_archive'] = hashlib.sha256(archive.read_bytes()).hexdigest()
    provenance['old_metrics'] = hashlib.sha256(old_path.read_bytes()).hexdigest()
    for name in ('ppm_square.py', 'ppm_rectangular.py', 'ppm_budget.py'):
        path = root/'scripts'/name
        if path.exists():
            provenance[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return records, provenance


def mean_sd(values):
    if not values:
        return None,None
    m = math.fsum(values)/len(values)
    return m, math.sqrt(math.fsum((v-m)**2 for v in values)/len(values))


def summarize(records):
    rows = []
    for d,L in sorted({(r['dataset'],r['L']) for r in records}):
        group = [r for r in records if (r['dataset'],r['L'])==(d,L)]
        done = [r for r in group if r['status']=='assembled']
        first = [r for r in group if r['trial']<100]
        row = dict(dataset=d,L=L,N=L*L,inputs=len(group),assembled=len(done),
                   status_counts=dict(sorted(Counter(r['status'] for r in group).items())),
                   original_100_inputs=len(first),
                   original_100_assembled=sum(r['status']=='assembled' for r in first))
        for f in FIELDS:
            m,sd = mean_sd([r[f] for r in done])
            om,os = mean_sd([r[f] for r in first if r['status']=='assembled'])
            row.update({f+'_mean':m,f+'_sd':sd,f+'_original_100_mean':om,
                        f+'_original_100_sd':os,f+'_minus_original_100':
                        None if m is None or om is None else m-om})
            if f!='total_displacement':
                a,b = FITS[d][FIELDS.index(f)]
                pred = a*(L*L)**b
                row.update({f+'_paper_fit':pred,f+'_difference':None if m is None else m-pred})
        row['text_1024_steps'] = 35 if d=='paper-rect' and L==32 else None
        row['steps_minus_text_35'] = (None if row['text_1024_steps'] is None or
                                     row['steps_mean'] is None else row['steps_mean']-35)
        rows.append(row)
    return rows


def write_outputs(output, records, provenance):
    records = sorted(records,key=key)
    validate(records)
    archive, csv_path = output.with_name('counts.jsonl.gz'), output.with_name('comparison.csv')
    if len({output,archive,csv_path})!=3 or any(p.exists() for p in (output,archive,csv_path)):
        raise ValueError('choose new output paths')
    output.parent.mkdir(parents=True,exist_ok=True)
    archive.write_bytes(gzip.compress(('\n'.join(packed(r) for r in records)+'\n').encode(),mtime=0))
    rows = summarize(records)
    result = dict(paper='https://doi.org/10.1364/OE.578094',paper_reproduced=False,
        budget_completed=True,scope='Local square three-stage / rectangular row scheduler; not author PPM',
        policy=dict(seed='NumPy SeedSequence([20261028, shape_id, L, trial]); default_rng',
                    budget='each shape: five sizes x 1000; reuse 0..99, add 100..999',
                    selection='all failures retained; assembled-only means',
                    sd='sqrt(sum((x-mean)^2)/assembled)',training='none; no tuning or selection',
                    steps='nonempty single-line batches',
                    parallel_displacement='sum of batch maximum lattice displacement',
                    total_displacement='supplement: all atom path lengths'),
        limitations=['Author code, raw points and complete scheduling unavailable',
                     'Fig.5 fits are reference curves, not pointwise ground truth',
                     'Displacement scoring equivalence unresolved; no acceptance tolerance supplied',
                     'Budget completion does not establish paper-method reproduction'],
        paper_fit_source='PPM_SQUARE_COMPARISON.md / PPM_RECTANGULAR_COMPARISON.md; Fig.5',
        paper_fits=FITS,provenance=provenance,counts_archive=archive.name,
        counts_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
        records_sha256=digest(records),summary=rows)
    output.write_text(packed(result)+'\n',encoding='utf-8',newline='\n')
    with csv_path.open('w',encoding='utf-8',newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(dict(r,status_counts=packed(r['status_counts'])) for r in rows)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--replay',type=Path)
    args = parser.parse_args(argv)
    if args.workers<1:
        parser.error('--workers must be positive')
    for p in (args.output,args.output.with_name('counts.jsonl.gz'),args.output.with_name('comparison.csv')):
        if p.exists():
            parser.error('choose new output directory')
    if args.replay:
        original = json.loads(args.replay.with_name('metrics.json').read_text(encoding='utf-8'))
        if hashlib.sha256(args.replay.read_bytes()).hexdigest()!=original['counts_sha256']:
            raise ValueError('archive checksum mismatch')
        with gzip.open(args.replay,'rt',encoding='utf-8') as stream:
            records = [json.loads(line) for line in stream]
        if digest(sorted(records,key=key))!=original['records_sha256']:
            raise ValueError('record checksum mismatch')
        provenance = original['provenance']
    else:
        records,provenance = load_reused()
        tasks = [(d,L,t) for d in DATASETS for L in SIZES for t in range(100,1000)]
        if args.workers==1:
            records.extend(map(evaluate,tasks))
        else:
            with ProcessPoolExecutor(max_workers=args.workers) as pool:
                records.extend(pool.map(evaluate,tasks,chunksize=4))
    write_outputs(args.output,records,provenance)


if __name__=='__main__':
    main()
