"""Fixed-input MEK target envelopes; Python standard library only."""
import argparse
import csv
import json
from decimal import Decimal, localcontext
from math import comb
from pathlib import Path

DATA = Path('results/mek-20261214')
MENU = ('', 'A', 'B', 'AA', 'BA', 'AAA', 'BB', 'BAA', 'AAAA', 'BBA', 'BAAA')
LOW = Decimal('1e-30')
MAX_DEPTH, MAX_NODES = 16, 200000
A_ACC = (1,-10,58,-192,400,-544,480,-256,64)
A_BAD = (9,-56,160,-256,240,-128,32)
# Exact expansion of (1-15z^7+15z^8-z^15)/32, with p^3 factored out.
B_BAD = tuple(((-15*comb(7,k) if k<=7 else 0)
               +(15*comb(8,k) if k<=8 else 0)-comb(15,k))*(-2)**k//32
              for k in range(3,16))


def poly(cs, p):
    value = Decimal(0)
    for c in reversed(cs):
        value = value*p+c
    return value


def step(p, letter):
    if letter == 'A':
        acc, bad, factor = poly(A_ACC,p), p*p*poly(A_BAD,p), 5
    else:
        acc, bad, factor = (1+15*(1-2*p)**8)/16, p**3*poly(B_BAD,p), 15
    return bad/acc, Decimal(factor)/acc


def schedule(s, p):
    cost = Decimal(1)
    for letter in s:
        p, multiplier = step(p,letter)
        cost *= multiplier
    return p,cost


def best(paths, target):
    feasible = [(c,len(s),s,e) for s,(e,c) in paths.items() if e<=target]
    if not feasible:
        return None
    c,_,s,e = min(feasible)
    return s,e,c


def search(p, low=LOW):
    # A pure-B feasible floor path provides a cost ceiling for every target.
    e, ceiling, seed = p, Decimal(1), ''
    while e>low and len(seed)<MAX_DEPTH:
        e,m = step(e,'B')
        ceiling *= m
        seed += 'B'
    if e>low:
        return {},dict(complete=False,reason='floor seed exceeds depth budget')
    paths, stack = {}, [('',p,Decimal(1))]
    pruned, depth, complete = 0,0,True
    while stack:
        s,e,c = stack.pop()
        if c>ceiling:
            pruned += 1
            continue
        if len(paths)>=MAX_NODES:
            complete = False
            break
        paths[s] = e,c
        depth = max(depth,len(s))
        # Descendants cannot beat this path once it reaches the floor.
        # Otherwise each next round costs at least five (acceptance <= 1).
        if e<=low or c*5>ceiling:
            pruned += 1
            continue
        if len(s)>=MAX_DEPTH:
            complete = False
            continue
        for letter in ('B','A'):
            q,m = step(e,letter)
            stack.append((s+letter,q,c*m))
    return paths,dict(complete=complete,nodes=len(paths),max_depth=depth,
                      pruned=pruned,ceiling=str(ceiling),seed=seed)


def envelope(p, low=LOW, high=Decimal(1)):
    paths,status = search(p,low)
    menu = {s:schedule(s,p) for s in MENU}
    edges = sorted({low,high}|{e for e,c in list(paths.values())+list(menu.values())
                                    if low<e<high})
    rows = []
    for lower,upper in zip(edges,edges[1:]):
        win,ref = best(paths,lower),best(menu,lower)
        if win is None:
            continue
        s,e,c = win
        pc = ref[2] if ref else None
        row = dict(p=str(p),lower=str(lower),upper=str(upper),sequence=s or 'none',
                   error=str(e),cost=str(c),paper_sequence=(ref[0] or 'none') if ref else 'unreachable',
                   paper_cost=str(pc) if pc is not None else None,
                   cost_delta=str(c-pc) if pc is not None else None,
                   saving_percent=str(100*(1-c/pc)) if pc is not None else None,
                   strict_cheaper=pc is not None and c<pc,complete=status['complete'])
        if rows and all(rows[-1][k]==row[k] for k in ('sequence','paper_sequence','cost','paper_cost')):
            rows[-1]['upper'] = str(upper)
        else:
            rows.append(row)
    return rows,status


def run():
    with (DATA/'figure6.csv').open() as f:
        ps = sorted({Decimal(r['p']) for r in csv.DictReader(f)})
    rows,summaries = [],[]
    for p in ps:
        r,status = envelope(p)
        rows.extend(r)
        summaries.append(dict(p=str(p),**status,segments=len(r),
                              strict_segments=sum(x['strict_cheaper'] for x in r),
                              menu_unreachable=sum(x['paper_cost'] is None for x in r)))
    cross,_ = envelope(Decimal('.01'),Decimal('1e-25'),Decimal('.1'))
    checks = []
    with (DATA/'optimal.csv').open() as f:
        for a in csv.DictReader(f):
            e,c = schedule('' if a['sequence']=='none' else a['sequence'],Decimal('.01'))
            checks.append(dict(sequence=a['sequence'],
                               error_relative_delta=str((e-Decimal(a['error']))/e),
                               cost_delta=str(c-Decimal(a['cost']))))
    fig7 = []
    with (DATA/'figure7.csv').open() as f:
        for a in csv.DictReader(f):
            e,c = schedule('' if a['sequence']=='none' else a['sequence'],Decimal('.01'))
            fig7.append(dict(mode=a['mode'],sequence=a['sequence'],
                             paper_cost=a['paper_cost'],cost=str(c),
                             cost_delta=str(c-Decimal(a['paper_cost'])),
                             archived_cost_delta=str(c-Decimal(a['cost'])),
                             switch_relative_delta=str((e-Decimal(a['switch']))/e) if a['switch'] else None))
    return rows,dict(paper_reproduced=False,precision=100,
        protocol=dict(target_range=[str(LOW),'1'],intervals='[lower,upper); final upper included',
                      selection='unrounded error <= target; minimum (cost,length,lexicographic)',
                      budget=dict(max_depth=MAX_DEPTH,max_nodes=MAX_NODES),
                      tolerance='no feasibility/strict-saving tolerance; 100-digit Decimal',
                      scope='archived fixed inputs only, not a continuous-p proof'),
        inputs=summaries,figure7=dict(segments=len(cross),
            strict_segments=sum(r['strict_cheaper'] for r in cross),
            winners=[r['sequence'] for r in reversed(cross)],archived_checks=checks,
            paper_comparison=fig7),
        total_segments=len(rows),strict_segments=sum(r['strict_cheaper'] for r in rows),
        complete_inputs=sum(s['complete'] for s in summaries),
        inputs_with_saving=sum(s['strict_segments']>0 for s in summaries),
        menu_unreachable_segments=sum(r['paper_cost'] is None for r in rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    with localcontext() as ctx:
        ctx.prec = 100
        rows,metrics = run()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with (args.output.parent/'comparison.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    args.output.write_text(json.dumps(metrics,indent=2)+'\n')


if __name__ == '__main__':
    main()
