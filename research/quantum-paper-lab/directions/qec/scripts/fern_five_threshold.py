"""Finite five-code thresholds. Replay grouped scores or resume physical draws."""
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics
import tempfile

import fern_five_mc as mc

HERE = Path(__file__).resolve().parents[1]/'results'/'fern-five-mc-20261217'
PRINTED = {'III': ('6.299(0)', '6.299(3)', '6.299(5)', '6.299(6)'),
           'IV': ('10.949(1)', '10.949(9)', '10.950(4)', '10.950(7)', '10.950(8)')}
LOW = {'III': (6.298730942880098, 6.297958432103430, 6.298509244812184),
       'IV': (10.946683101460062, 10.94728108558264)}
GROUPS, TREES = 64, 4096
WIDTH, TOL = 1e-10, .0005    # percentage points
KERNEL = hashlib.sha256(Path(mc.__file__).with_suffix('.cpp').read_bytes()).hexdigest()


def seed(table, level, group):
    return 202612170000 + 1000*{'III':3, 'IV':4}[table] + 100*level + group


def measure(folder, exe, table, level, grid, prefix=None):
    """Each file is an atomic checkpoint of one stream and its abscissae."""
    records = []
    for g in range(GROUPS):
        key = seed(table, level, g)
        info = dict(table=table, level=prefix or level, p0=grid[0] if prefix else
                    float(PRINTED[table][level-8].split('(')[0]), grid=grid, seed=key,
                    trees=TREES, kernel=KERNEL)
        tag = hashlib.sha256(json.dumps(info,sort_keys=True).encode()).hexdigest()[:16]
        path = folder/f'{key}-{tag}.json'
        if not path.exists():
            rows = mc.sample(table, info['level'], info['p0']/100, [p/100 for p in grid],
                             1, TREES, key, exe)
            record = dict(**info, sums=[[r['sum_w_h_minus_1'], r['sum_w'], r['sum_w2']]
                                       for r in rows])
            path.with_suffix('.tmp').write_text(json.dumps(record, allow_nan=False)+'\n')
            path.with_suffix('.tmp').replace(path)
        record = json.loads(path.read_text())
        sums = record.pop('sums')
        if record != info or len(sums)!=len(grid):
            raise ValueError('incorrect stream')
        records.append(sums)
    return dict(grid=grid, sums=records)


def pool(data, drop=None):
    if len(data['sums'])!=GROUPS:
        raise ValueError('missing groups')
    groups = [r for i,r in enumerate(data['sums']) if i!=drop]
    scores, ess = [], []
    for col in zip(*groups, strict=True):
        s, w, w2 = (math.fsum(x) for x in zip(*col,strict=True))
        n = len(groups)*TREES
        if not (w>0 and 0<w*w<=n*w2*(1+1e-12) and abs(s)<=w):
            raise ValueError('invalid sums')
        scores.append(s/n)
        ess.append(w*w/w2)
    if len(scores)!=len(data['grid']):
        raise ValueError('missing points')
    return scores, min(ess)


def root(grid, values):
    """Lagrange interpolation at equally spaced points, then bisection in pp."""
    if not values[0]<=0<=values[-1] or any(x>=y for x,y in zip(values,values[1:])):
        return None
    lo, hi = grid[0], grid[-1]
    weights = [v/math.prod(x-t for t in grid if t!=x) for x,v in zip(grid,values,strict=True)]
    for _ in range(80):
        mid = (lo+hi)/2
        if hi-lo<=WIDTH:
            return mid
        score = math.fsum(w*math.prod(mid-t for t in grid if t!=x)
                          for w,x in zip(weights,grid,strict=True))
        if score<0:
            lo=mid
        else:
            hi=mid
    raise ArithmeticError('no root')


def simulate(folder):
    folder.mkdir(parents=True,exist_ok=True)
    cells, checks = [], []
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td)/'mc'
        mc.build(exe)
        for level in range(3,8):
            for table in PRINTED:
                if level<8-len(PRINTED[table]):
                    continue
                if level==8-len(PRINTED[table]):
                    for k, pct in enumerate(LOW[table],1):
                        checks.append(dict(table=table, level=k, **measure(folder, exe, table,
                                           level, [pct], prefix=k)))
                ref = float(PRINTED[table][level-8].split('(')[0])
                def evaluate(grid):
                    return measure(folder, exe, table, level, grid)
                data = evaluate([ref+i*.005 for i in range(-4,5)])
                scores, _ = pool(data)
                center = root(data['grid'], scores)
                direct = []
                if center is not None:
                    lo,hi = max(ref-.02,center-.49*WIDTH), min(ref+.02,center+.49*WIDTH)
                    direct.append(evaluate([lo,hi]))
                    a,b = pool(direct[0])[0]
                    if not a<=0<=b:
                        j = next(i for i,v in enumerate(scores) if v>=0)
                        lo,hi = data['grid'][max(0,j-1):j+1] if j else data['grid'][:2]
                        while hi-lo>WIDTH:
                            mid = (lo+hi)/2
                            direct.append(evaluate([mid]))
                            if pool(direct[-1])[0][0]<0:
                                lo=mid
                            else:
                                hi=mid
                cells.append(dict(table=table, level=level, grid_data=data, direct=direct,
                                  seeds=[seed(table,level,g) for g in range(GROUPS)]))
                print('sampled',table,level,'direct grids',len(direct),flush=True)
    return dict(kernel=KERNEL, trees=TREES, checks=checks, cells=cells)


def jackknife(data, stride):
    grid = data['grid'][::stride]
    estimates = [root(grid,pool(data,g)[0][::stride]) for g in range(GROUPS)]
    if None in estimates:
        return None
    return statistics.pstdev(estimates)*math.sqrt(GROUPS-1)


def comparison(data):
    if data['kernel']!=KERNEL or data['trees']!=TREES:
        raise ValueError('unexpected kernel or budget')
    controls = []
    expected = {(t,i) for t,seq in LOW.items() for i in range(1,len(seq)+1)}
    for r in data['checks']:
        t,i = r['table'], r['level']
        if (t,i) not in expected or r['grid']!=[LOW[t][i-1]]:
            raise ValueError('incorrect control point')
        expected.remove((t,i))
        scores, _ = pool(r)
        se = statistics.stdev(group[0][0]/TREES for group in r['sums'])/math.sqrt(GROUPS)
        controls.append(dict(table=t, level=i, exact_pct=r['grid'][0], residual=scores[0],
                             se=se, passed=abs(scores[0])<=4*se))
    if expected:
        raise ValueError('missing control points')
    rows = []
    expected = {(t,i) for t,seq in PRINTED.items() for i in range(8-len(seq),8)}
    for cell in data['cells']:
        table,level = cell['table'],cell['level']
        if (table,level) not in expected or cell['seeds']!=[seed(table,level,g) for g in range(GROUPS)]:
            raise ValueError('incorrect cell or seeds')
        expected.remove((table,level))
        paper = PRINTED[table][level-8]
        ref = float(paper.split('(')[0])
        d = cell['grid_data']
        if d['grid']!=[ref+i*.005 for i in range(-4,5)]:
            raise ValueError('incorrect grid')
        scores, ess = pool(d)
        points = dict(zip(d['grid'],scores,strict=True))
        for trial in cell['direct']:
            vals, eff = pool(trial)
            ess = min(ess,eff)
            for p,v in zip(trial['grid'],vals,strict=True):
                if not ref-.02<=p<=ref+.02:
                    raise ValueError('outside registered window')
                points[p] = v
        nominal = root(d['grid'],scores)
        low = max((x for x,v in points.items() if v<=0),default=None)
        high = min((x for x,v in points.items() if v>=0),default=None)
        local = delta = se = coarse = None
        if nominal is not None and low is not None and high is not None and 0<=high-low<=WIDTH:
            local = (low+high)/2
            delta = local-ref
            se,coarse = jackknife(d,1),jackknife(d,2)
        valid = all(x['passed'] for x in controls if x['table']==table)
        assessed = (valid and ess>=.1*GROUPS*TREES and delta is not None and se is not None)
        rows.append(dict(table=table, level=level, paper=paper, reference_pct=ref,
                         assumed_paper_se_pp=int(paper[-2])*.001, local_pct=local, delta_pp=delta,
                         jackknife_se_pp=se, five_point_se_pp=coarse, bracket_lo=low,
                         bracket_hi=high, center_residual=scores[4], trees=GROUPS*TREES,
                         min_effective_trees=ess, controls_passed=valid, assessed=assessed,
                         within_half_digit=assessed and abs(delta)<=TOL,
                         precision_met=assessed and 3*se<=TOL,
                         passed=assessed and abs(delta)<=TOL and 3*se<=TOL))
    if expected:
        raise ValueError('incomplete budget')
    return dict(controls=controls, comparisons=rows, tolerance_pp=TOL, paper_reproduced=False)


def run(dest, simulate_dir=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if simulate_dir is not None:
        data = simulate(simulate_dir)
        dest.with_name('batches.json').write_text(json.dumps(data, allow_nan=False)+'\n')
    else:
        data = json.loads((HERE/'batches.json').read_text())
    report = comparison(data)
    dest.write_text(json.dumps(report,allow_nan=False,indent=2)+'\n')
    with dest.with_name('comparison.csv').open('w',newline='') as f:
        w = csv.DictWriter(f,fieldnames=report['comparisons'][0],lineterminator='\n')
        w.writeheader()
        w.writerows(report['comparisons'])
