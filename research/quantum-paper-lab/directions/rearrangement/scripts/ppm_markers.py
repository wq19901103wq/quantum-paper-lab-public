"""Compare Li et al. Fig. 5 means and error bars at the actual marker positions."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
import math
from pathlib import Path
from ppm_budget import DATASETS, FITS, mean_sd, validate
from sample_ppm_markers import SIZES

HERE = Path(__file__).resolve().parents[1]/'results'
SOURCE = HERE/'ppm-markers-20261216'
OLD = HERE/'ppm-budget-20261215/counts.jsonl.gz'


def samples(old=OLD, fresh=SOURCE/'new.jsonl.gz'):
    rows = []
    for path, sizes in [(old, (32,)), (fresh, SIZES)]:
        with gzip.open(path,'rt',encoding='utf-8') as f:
            batch = [r for r in map(json.loads,f) if path==fresh or r['L']==32]
        validate(batch, sizes=sizes)
        rows.extend(batch)
    return rows


def compare(rows, reference):
    validate(rows, sizes=(*SIZES,32))
    groups = defaultdict(list)
    for row in rows:
        groups[row['dataset'],row['L']].append(row)
    output = []
    expected = {(p,d,l) for p in ('a','b') for d,l in groups}
    for ref in reference:
        p,d,l = ref['panel'],ref['dataset'],int(ref['L'])
        if (p,d,l) not in expected or abs(float(ref['N_read'])-l*l)>1:
            raise ValueError('wrong or duplicate marker')
        expected.remove((p,d,l))
        batch = groups[d,l]
        good = [r for r in batch if r['status']=='assembled']
        j = ('a','b').index(p)
        metric = ('steps','parallel_displacement')[j]
        m,sd = mean_sd([r[metric] for r in good])
        target,orig_sd,margin = [float(ref[key]) for key in ('paper','paper_sd','read_margin')]
        if not good or not (orig_sd>0 and margin>0 and abs(float(ref['midpoint_delta_pt']))<=.1):
            raise ValueError('invalid data or unresolved error bar')
        tol = 3*math.hypot(sd/math.sqrt(len(good)),orig_sd/math.sqrt(1000))+margin
        a,b = FITS[d][j]
        fit = a*(l*l)**b
        output.append(dict(panel=p,dataset=d,L=l,N=l*l,metric=metric,attempts=len(batch),
                           assembled=len(good),paper=target,local=m,delta=m-target,
                           paper_sd=orig_sd,local_sd=sd,sd_delta=sd-orig_sd,
                           diagnostic_margin=tol,compatible=abs(m-target)<=tol,
                           printed_fit=fit,fit_minus_marker=fit-target,
                           all_atom_distance=mean_sd([r['total_displacement'] for r in good])[0]))
    if expected:
        raise ValueError('missing markers')
    return output


def run(output):
    data = samples()
    with (SOURCE/'reference.csv').open(encoding='utf-8') as f:
        rows = compare(data,csv.DictReader(f))
    groups = {}
    for panel in ('a','b'):
        for d in DATASETS:
            group = [r for r in rows if r['dataset']==d and r['panel']==panel]
            groups[panel+'_'+d] = dict(compatible=sum(r['compatible'] for r in group),
                                        count=len(group),
                                        mae=mean_sd([abs(r['delta']) for r in group])[0],
                                        marker_fit_mae=mean_sd([abs(r['fit_minus_marker']) for r in group])[0],
                                        max_abs_sd_delta=max(abs(r['sd_delta']) for r in group))
    endpoint = next(r for r in rows if r['N']==1024 and r['panel']=='a' and r['dataset']=='paper-rect')
    result = dict(new_trials=18000,reused_trials=2000,status_counts=dict(Counter(r['status'] for r in data)),
                  summary=groups,rectangular_steps_1024=dict(text=35,marker=endpoint['paper'],
                  marker_minus_text=endpoint['paper']-35,local=endpoint['local'],
                  local_minus_text=endpoint['local']-35),diagnostic_only=True)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    with output.with_name('comparison.csv').open('w',encoding='utf-8',newline='') as stream:
        w = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    return result


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,required=True)
    run(ap.parse_args().output)
