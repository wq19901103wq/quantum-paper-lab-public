"""Fern & Whaley Fig. 1, exact through level two and independent trees through ten."""
import argparse
import csv
from functools import lru_cache
import hashlib
import itertools
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import fern_adaptive as five

HERE = Path(__file__).resolve().parents[1]/'results'/'fern-entropy-20261217'
SOURCE = Path(__file__).with_suffix('.cpp')
NOISE = (.062,.0629965,.064)
GROUPS, TREES = 128,512
BASE = 51320261217
Y = ((2674,2661,2632,2576,2473,2288,1964,1455,875,613,600),
     (2698,2700,2701,2701,2701,2701,2701,2701,2701,2700,2700),
     (2721,2739,2771,2828,2930,3116,3441,3954,4535,4789,4800))


def build(exe):
    cmd = ['c++','-O3','-std=c++17','-ffp-contract=off']
    if sys.platform=='darwin':
        sdk = subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip()
        cmd.extend(['-isystem',sdk+'/usr/include/c++/v1'])
    subprocess.run(cmd+[str(SOURCE),'-o',str(exe)],check=True)


def joint(rows):
    """Distribution of the syndrome and logical Pauli, in I X Y Z order."""
    a = [1.]+[0.]*63
    for (dx,dz),(i,x,y,z) in zip(five.increments('five'),rows,strict=True):
        a = [i*w+x*a[j^dx]+y*a[j^dx^dz]+z*a[j^dz] for j,w in enumerate(a)]
    return [(a[j],a[j+1],a[j+3],a[j+2]) for j in range(0,64,4)]


@lru_cache(None)
def law(p):
    """Joint masses of the sampled error and its translated posterior at level two."""
    classes = five.class_posteriors('five','III',p)
    if len(classes)!=2:
        raise ValueError('unexpected first-level classes')
    atoms = []
    for group in itertools.product(classes,repeat=5):
        prior = math.prod(w for w,_ in group)
        for z in joint(row for _,row in group):
            total = math.fsum(z)
            for e,weight in enumerate(z):
                atoms.append((weight*prior,tuple(z[j^e]/total for j in range(4))))
    if abs(math.fsum(w for w,_ in atoms)-1)>2e-13:
        raise ArithmeticError('probability loss')
    return atoms


@lru_cache(None)
def alias_table(p):
    """Walker alias table with a uniform column and a 53-bit coin per draw."""
    atoms = law(p)
    n = len(atoms)
    if n!=2048:
        raise ValueError('wrong number of atoms')
    masses = [w*n for w,_ in atoms]
    below,above = [],[]
    for i,w in enumerate(masses):
        (below if w<1 else above).append(i)
    entries = [(1<<53,i) for i in range(n)]
    while below and above:
        a,b = below.pop(),above.pop()
        entries[a] = (round(masses[a]*(1<<53)),b)
        masses[b] -= 1-masses[a]
        (below if masses[b]<1 else above).append(b)
    return ''.join(f'{c} {j} '+' '.join(map(str,v))+'\n' for (c,j),(_,v) in zip(entries,atoms,strict=True))


def digest(p):
    return hashlib.sha256(SOURCE.read_bytes()+alias_table(p).encode()).hexdigest()


def draw(exe,p,seed,n):
    raw = subprocess.check_output([str(exe),str(seed),str(n)],input=alias_table(p),text=True)
    return [[int(k),int(count),float(s),float(ss)] for k,count,s,ss in
            (line.split() for line in raw.splitlines())]


def check(item,i,g):
    p = NOISE[i]
    if (item['p'],item['seed'],item['signature'])!=(p,BASE+i*GROUPS+g,digest(p)):
        raise ValueError('group identity mismatch')
    for k,(level,n,s,ss) in zip(range(3,11),item['moments'],strict=True):
        if not (level==k and n==TREES*min(25,5**(10-k)) and
                0<=s<=2*n+1e-7 and s*s/n-1e-7<=ss<=2*s+1e-7):
            raise ValueError('invalid moments')


def simulate(folder):
    folder.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td)/'entropy'
        build(exe)
        for g in range(GROUPS):
            for i,p in enumerate(NOISE):
                f = folder/f'{i}-{g:03}.json'
                if f.exists():
                    check(json.loads(f.read_text()),i,g)
                    continue
                seed = BASE+i*GROUPS+g
                item = dict(p=p,seed=seed,signature=digest(p),moments=draw(exe,p,seed,TREES))
                check(item,i,g)
                part = f.with_suffix('.tmp')
                part.write_text(json.dumps(item,allow_nan=False)+'\n')
                part.replace(f)
            print(f'completed {g+1}/{GROUPS} groups per input',flush=True)


def validate(items):
    """Only accept one complete contiguous series per input, in canonical order."""
    if len(items) != GROUPS*len(NOISE):
        raise ValueError('incomplete simulation')
    for i, g in itertools.product(range(len(NOISE)), range(GROUPS)):
        check(items[i*GROUPS+g], i, g)


def collect(folder):
    files = [folder/f'{i}-{g:03}.json'
             for i,g in itertools.product(range(len(NOISE)),range(GROUPS))]
    if set(files) != set(folder.glob('*.json')):
        raise ValueError('missing or extra simulation groups')
    items = [json.loads(f.read_text()) for f in files]
    validate(items)
    return items


def estimate(moments):
    n = sum(row[1] for row in moments)
    total, squares = (math.fsum(row[j] for row in moments) for j in (2,3))
    scatter = squares-total*total/n
    if scatter < -1e-10*n:
        raise ValueError('inconsistent sums')
    return n, total/n, math.sqrt(max(0.,scatter)/(n*(n-1)))


def calculate(items):
    validate(items)
    rows, curves = [], []
    for i,p in enumerate(NOISE):
        sample = items[i*GROUPS:(i+1)*GROUPS]
        for k,y in enumerate(Y[i]):
            if k <= 2:
                n,h,se = 0,five.entropy('five','III',k,p),0.
            else:
                n,h,se = estimate([batch['moments'][k-3] for batch in sample])
            target = (y-600)/2100
            delta = h-target
            rows.append(dict(p=p,level=k,eps_y=y,paper_bits=target,local_bits=h,
                             delta_bits=delta,samples=n,se_bits=se,
                             method='exact' if k<=2 else 'Monte Carlo',
                             within_three_se_and_rounding=abs(delta)<=3*se+.5/2100,
                             passed=abs(delta)<=.015 and se<=.005))
        curve = rows[-11:]
        curves.append(dict(p=p,points_passed=sum(r['passed'] for r in curve),
                           max_abs_delta_bits=max(abs(r['delta_bits']) for r in curve),
                           max_se_bits=max(r['se_bits'] for r in curve),
                           passed=all(r['passed'] for r in curve)))
    return dict(source='https://arxiv.org/pdf/0708.1597v3#page=2',figure=1,
                channel='(1-3p,p,p,p)',code='[[5,1,3]]',unit='bits',
                groups_per_p=GROUPS,trees_per_group=TREES,base_seed=BASE,
                trees_per_p=TREES*GROUPS,point_tolerance_bits=.015,se_limit_bits=.005,
                points_passed=sum(r['passed'] for r in rows),point_count=len(rows),
                curves=curves,comparison=rows,figure_reproduced=all(c['passed'] for c in curves),
                paper_reproduced=False)


def plot(result, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,(ax,res) = plt.subplots(2,1,figsize=(8,6.6),sharex=True,
                                gridspec_kw={'height_ratios':(2.4,1)},layout='constrained')
    levels = range(11)
    for p,col,marker in zip(NOISE,('#05706c','#9c5914','#4356b3'),('o','s','^')):
        pts = [r for r in result['comparison'] if r['p']==p]
        ax.plot(levels,[r['local_bits'] for r in pts],color=col,lw=1.8,label=f'p = {p}')
        ax.scatter(levels,[r['paper_bits'] for r in pts],marker=marker,s=38,
                   color=col,facecolors='white',zorder=3)
        res.errorbar(levels,[r['delta_bits'] for r in pts],yerr=[r['se_bits'] for r in pts],
                     color=col,marker=marker,ms=3,capsize=2,lw=1.1)
    ax.set_title('Five-qubit code under repeated concatenation',loc='left',weight='bold')
    ax.set_ylabel('Mean conditional entropy (bits)')
    ax.set_ylim(-.08,2.08)
    ax.legend(frameon=False,loc='upper left')
    ax.text(.02,.05,'Open markers   Paper, Fig. 1\nLines   Local simulation',transform=ax.transAxes)
    res.axhline(0,lw=.8,color='#4c5967')
    for limit in (-.015,.015):
        res.axhline(limit,color='#8b4751',ls='--',lw=.9)
    res.set(xticks=list(levels),xlabel='Concatenation level',ylabel='Local − paper (bits)')
    res.set_title('Error bars show one standard error. Dashed lines mark ±0.015 bits.',
                  loc='left',fontsize=9)
    for a in (ax,res):
        a.spines[['top','right']].set_visible(False)
        a.grid(axis='y',alpha=.17)
    fig.savefig(output,dpi=175)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--simulate',type=Path,help='run or resume the full computation here')
    source.add_argument('--collect',type=Path,help='read a complete directory of groups')
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--plot',action='store_true')
    args = parser.parse_args()
    if args.simulate:
        simulate(args.simulate)
    directory = args.collect or args.simulate
    items = collect(directory) if directory else json.loads((HERE/'batches.json').read_text())
    result = calculate(items)
    dest = args.output.parent
    dest.mkdir(parents=True,exist_ok=True)
    if directory:
        (dest/'batches.json').write_text('['+',\n'.join(json.dumps(r,allow_nan=False)
                                                     for r in items)+']\n')
    args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    with (dest/'comparison.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=result['comparison'][0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['comparison'])
    if args.plot:
        plot(result,dest/'comparison.png')
    print(result['curves'])


if __name__ == '__main__':
    main()
