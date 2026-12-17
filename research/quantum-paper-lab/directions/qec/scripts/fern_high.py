"""Fern and Whaley Table II, sampling levels 8 through 10 around level 7."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

import fern_whaley as fw

SOURCE = Path(__file__).with_suffix('.cpp')
RESULTS = SOURCE.parents[1]/'results'
HERE = RESULTS/'fern-high-20261217'
PREV = RESULTS/'fern-levels-20261217'/'comparison.csv'
CHANNELS = ('depolarizing','independent','two_pauli')
TARGETS = (('6.373(5)','11.275','11.395(1)'),
           ('6.375','11.277','11.397'),('6.376','11.27(7)','11.398'))
GRID = (-2,-1,0,1,2)
STEP = .0001


def anchor(col):
    with PREV.open() as stream:
        rows = [r for r in csv.DictReader(stream)
                if r['channel']==CHANNELS[col] and r['level']=='7']
    row, = rows
    return float(row['local_percent'])/100


def categories(col,p):
    flags = fw.flags(5,col,p)
    out = []
    for d in range(3):
        for z in (0,1):
            a,b = flags[d][1][z::2]
            out.append((math.comb(5,d)*(a+b),(a-b)/(a+b)))
    return out


def params(col):
    return ''.join(f'{q} {b}\n' for x in GRID for q,b in categories(col,anchor(col)+x*STEP))


def draw(exe,col,seed,trees):
    stdout = subprocess.check_output([str(exe),str(seed),str(trees)],
                                     text=True,input=params(col))
    return [list(map(float,line.split())) for line in stdout.splitlines()]


def coeff(x,grid=GRID):
    return [math.prod((x-j)/(i-j) for j in grid if i!=j) for i in grid]


def dot(a,b):
    return math.fsum(x*y for x,y in zip(a,b,strict=True))


def fit(sums,short=False):
    grid = GRID[1:4] if short else GRID
    values = sums[1:4] if short else sums
    def f(x):
        return dot(values,coeff(x,grid))
    lo,hi = -1.,1.
    if not f(lo)<0<f(hi):
        raise ValueError('no bracket')
    for _ in range(48):
        x = (lo+hi)*.5
        if f(x)<0:
            lo=x
        else:
            hi=x
    return (lo+hi)*.5


def estimate(row):
    n = int(row[0])
    means = [x/n for x in row[1:6]]
    x = fit(means)
    basis = coeff(x)
    def slope(h):
        return (dot(means,coeff(x+h))-dot(means,coeff(x-h)))/(2*h*STEP)
    derivative = slope(.001)
    if derivative<=0 or abs(slope(.002)-derivative)>1.e-5*derivative:
        raise ArithmeticError('unstable derivative')
    v = math.fsum((1 if i==j else 2)*basis[i]*basis[j]*row[16+i*(i+1)//2+j]
                  for i in range(5) for j in range(i+1))
    return dict(samples=n,offset_pp=100*x*STEP,slope=derivative,
                se_pp=100*math.sqrt(v/(n*(n-1)))/derivative,
                interpolation_diff_pp=100*STEP*(x-fit(means,short=True)),
                min_ess_fraction=min(a*a/(b*n) for a,b in zip(row[6:11],row[11:16])),
                residual_at_anchor=means[2])


GROUPS,TREES,BASE = 128,32768,56420261217


def build(exe):
    flags = ['c++','-O3','-std=c++17','-ffp-contract=off']
    if sys.platform=='darwin':
        sdk = subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip()
        flags.extend(['-isystem',sdk+'/usr/include/c++/v1'])
    subprocess.run(flags+[str(SOURCE),'-o',str(exe)],check=True)


def digest(col):
    return hashlib.sha256(SOURCE.read_bytes()+params(col).encode()).hexdigest()


def verify(item,c,g):
    if (item['column'],item['seed'],item['digest'])!=(c,BASE+c*GROUPS+g,digest(c)):
        raise ValueError('wrong group')
    for k,row in zip(range(7,11),item['rows'],strict=True):
        n = TREES*5**(10-k)
        if not (len(row)==31 and all(map(math.isfinite,row)) and row[0]==n
                and row[8]==row[13]==n and 0<=row[21]<=n
                and all(w>0 for w in row[6:16])):
            raise ValueError('invalid summary')
        for j in range(5):
            if (row[j+6]**2>n*row[j+11]*(1+1e-10) or
                    row[j+1]**2>n*row[16+j*(j+3)//2]+1e-7):
                raise ValueError('inconsistent second moment')


def simulate(folder):
    folder.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td)/'high'
        build(exe)
        for g in range(GROUPS):
            for c in range(3):
                dest = folder/f'{c}-{g:03}.json'
                if dest.exists():
                    verify(json.loads(dest.read_text()),c,g)
                    continue
                seed = BASE+c*GROUPS+g
                item = dict(column=c,seed=seed,digest=digest(c),rows=draw(exe,c,seed,TREES))
                verify(item,c,g)
                part = dest.with_suffix('.tmp')
                part.write_text(json.dumps(item,allow_nan=False)+'\n')
                part.replace(dest)
            print(f'completed {g+1}/{GROUPS} groups per channel',flush=True)


def pool(rows):
    total = [math.fsum(v) for v in zip(*rows,strict=True)]
    ans = estimate(total)
    deleted = [100*STEP*fit([t-r for t,r in zip(total[1:6],row[1:6])]) for row in rows]
    center = math.fsum(deleted)/len(rows)
    ans['jackknife_se_pp'] = math.sqrt((1-1/len(rows))*math.fsum((x-center)**2 for x in deleted))
    ans['mean_weight'] = [s/total[0] for s in total[6:11]]
    return ans


def compare(label,value,se):
    center,_,unc = label.partition('(')
    unit = 10**(-len(center.split('.')[1]))
    paper_se = int(unc[:-1])*unit if unc else None
    delta = value-float(center)
    allowed = unit/2+3*math.hypot(paper_se or 0.,se)
    return dict(printed=label,paper_percent=float(center),paper_se_pp=paper_se,
                local_percent=value,delta_pp=delta,rounding_pp=unit/2,
                within_rounding=abs(delta)<=unit/2,allowed_pp=allowed,
                within_uncertainty=abs(delta)<=allowed)


def calculate(items):
    if len(items)!=3*GROUPS:
        raise ValueError('incomplete simulation')
    rows = []
    controls = []
    for c,channel in enumerate(CHANNELS):
        items_c = items[GROUPS*c:GROUPS*(c+1)]
        for g,item in enumerate(items_c):
            verify(item,c,g)
        for k in range(7,11):
            estimate_k = pool([a['rows'][k-7] for a in items_c])
            ref = 100*anchor(c)
            value = ref+estimate_k['offset_pp']
            se = estimate_k['se_pp']
            if k==7:
                controls.append(dict(channel=channel,exact_percent=ref,local_percent=value,
                                     within_three_se=abs(value-ref)<=3*se,**estimate_k))
                continue
            cmp = compare(TARGETS[k-8][c],value,se)
            passed = (cmp['within_uncertainty'] and se<=.0005 and
                      abs(estimate_k['interpolation_diff_pp'])<=.00005 and
                      controls[-1]['within_three_se'])
            rows.append(dict(level=k,channel=channel,**cmp,**estimate_k,passed=passed))
    return dict(source='https://arxiv.org/pdf/0708.1597v3#page=4',table='II',
                levels=[8,9,10],base_seed=BASE,groups_per_channel=GROUPS,trees_per_group=TREES,
                grid_offsets_pp=[100*STEP*t for t in GRID],se_limit_pp=.0005,
                interpolation_limit_pp=.00005,baseline_checks=controls,
                comparisons=rows,compatible_count=sum(r['passed'] for r in rows),
                rounded_count=sum(r['within_rounding'] for r in rows),
                cell_count=len(rows),paper_reproduced=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group()
    src.add_argument('--simulate',type=Path,help='run or resume in this directory')
    src.add_argument('--collect',type=Path,help='read groups from a completed simulation')
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    if args.simulate:
        simulate(args.simulate)
    folder = args.simulate or args.collect
    if folder:
        files = [folder/f'{c}-{g:03}.json' for c in range(3) for g in range(GROUPS)]
        if set(files)!=set(folder.glob('*.json')):
            raise ValueError('incomplete or unexpected groups')
        items = [json.loads(f.read_text()) for f in files]
    else:
        items = json.loads((HERE/'batches.json').read_text())
    result = calculate(items)
    dest = args.output.parent
    dest.mkdir(parents=True,exist_ok=True)
    if folder:
        (dest/'batches.json').write_text('['+',\n'.join(json.dumps(r,allow_nan=False)
                                                     for r in items)+']\n')
    args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    fields = [k for k in result['comparisons'][0] if k!='mean_weight']
    with (dest/'comparison.csv').open('w',newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=fields,lineterminator='\n',extrasaction='ignore')
        writer.writeheader()
        writer.writerows(result['comparisons'])
    print(result['compatible_count'],'compatible,',result['rounded_count'],'within rounding')


if __name__=='__main__':
    main()
