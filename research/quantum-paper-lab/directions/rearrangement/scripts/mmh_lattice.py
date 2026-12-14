"""Independent integer-lattice bottleneck and printed Table 1 consistency."""
import argparse
import csv
import hashlib
import json
from collections import deque
from decimal import Decimal, localcontext
from math import isqrt, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'results/minimax-20261027/metrics.json'
TABLE = [(20,15,'MMH','8.10','16.8'),(20,15,'TDH','9.95','20.5'),
         (40,32,'MMH','7.60','15.7'),(40,32,'TDH','9.54','19.5'),
         (60,45,'MMH','9.40','19.2'),(60,45,'TDH','12.23','24.9')]


def frames(q):
    t = isqrt(64*q)
    return t + (t*t < 64*q)


def matching(atoms, targets, q):
    index = {p:i for i,p in enumerate(atoms)}
    r = isqrt(q)
    offsets = [(a,b) for a in range(-r,r+1) for b in range(-r,r+1)
               if a*a+b*b <= q]
    adj = [[index[x+a,y+b] for a,b in offsets if (x+a,y+b) in index]
           for x,y in targets]
    owner = {}
    chosen = [-1]*len(targets)
    for start in range(len(targets)):
        queue, seen, parent = deque([start]), {start}, {}
        end = None
        while queue and end is None:
            u = queue.popleft()
            for v in adj[u]:
                if v not in owner:
                    end = (u,v)
                    break
                w = owner[v]
                if w not in seen:
                    seen.add(w)
                    parent[w] = (u,v)
                    queue.append(w)
        if end is None:
            return None
        u,v = end
        while True:
            owner[v], chosen[u] = u,v
            if u == start:
                break
            u,v = parent[u]
    return chosen


def bottleneck(atoms, targets):
    if len(atoms) < len(targets):
        raise ValueError('insufficient atoms')
    hi = 0
    while matching(atoms,targets,hi) is None:
        hi = max(1,2*hi)
    lo = -1
    while hi-lo > 1:
        mid = (lo+hi)//2
        if matching(atoms,targets,mid) is None:
            lo = mid
        else:
            hi = mid
    return hi, matching(atoms,targets,hi)


def feasibility(distance, time, n=20):
    # Rigorous floor bounds for each radius, with error < 1/scale.
    scale = 10**9
    low = int((Decimal(distance)-Decimal('.005'))*n*scale)
    high = int((Decimal(distance)+Decimal('.005'))*n*scale)
    tl = (Decimal(time)-Decimal('.05'))*n
    th = (Decimal(time)+Decimal('.05'))*n
    totals = [s for s in range(int(th)+1) if tl <= s < th]
    cap = max(totals)
    qs = sorted({a*a+b*b for a in range(cap//8+1)
                 for b in range(cap//8+1) if frames(a*a+b*b) <= cap})
    opts = [(q,frames(q),isqrt(16*q*scale*scale)) for q in qs]
    dp = [{0:(0,0)}]
    for count in range(n):
        layer = {}
        for s,(a,b) in dp[-1].items():
            for q,t,r in opts:
                if s+t > cap:
                    break
                x,y = layer.get(s+t,(10**30,-1))
                layer[s+t] = min(x,a+r),max(y,b+r)
        dp.append(layer)
    ordered = sorted(opts,key=lambda o:abs(o[2]-(low+high)//(2*n)))
    dead = set()
    def search(c,s,acc):
        bounds = dp[c].get(s)
        if bounds is None or acc+bounds[0] >= high or acc+bounds[1]+n < low:
            return None
        if c == 0:
            return [] if low <= acc and acc+n < high else None
        key = c,s,acc
        if key in dead:
            return None
        for q,t,r in ordered:
            if t <= s:
                tail = search(c-1,s-t,acc+r)
                if tail is not None:
                    return [q]+tail
        dead.add(key)
        return None
    for total in sorted(totals,key=lambda s:abs(Decimal(s)-Decimal(time)*n)):
        witness = search(n,total,0)
        if witness is not None:
            with localcontext() as ctx:
                ctx.prec = 50
                mean = sum(Decimal(16*q).sqrt() for q in witness)/n
            return dict(feasible=True,q_witness=witness,mean_distance_um=str(mean),
                        mean_T=total/n,allowed_T_sums=totals)
    # Boundary ambiguity is not an impossibility proof.
    if any(s in dp[n] and dp[n][s][0] < high and dp[n][s][1]+n >= low
           for s in totals):
        raise ArithmeticError('unresolved radical boundary')
    return dict(feasible=False,allowed_T_sums=totals,
                floor_radius_bounds={str(s):dp[n].get(s) for s in totals},scale=scale)


def run():
    raw = (ROOT/SOURCE).read_bytes()
    source = json.loads(raw)
    old = {r['case']:r for r in source['records'] if r['method']=='mmh'}
    records = []
    for x in source['inputs']:
        if x['unit'] != 'um':
            continue
        if x['scale'] != 4:
            raise ValueError('expected 4 um lattice')
        atoms = [(i,j) for i,row in enumerate(x['occupancy']) for j,v in enumerate(row) if v]
        a,b,c,d = x['target']
        targets = [(i,j) for i in range(a,b) for j in range(c,d)]
        q,assignment = bottleneck(atoms,targets)
        radius = 4*sqrt(q)
        records.append(dict(case=x['id'],scenario=x['scenario'],q=q,radius_um=radius,
                            T=frames(q),target_to_atom=assignment,
                            radius_minus_old_um=radius-old[x['id']]['max_distance']))
    if len(records)!=60:
        raise ValueError('expected 60 inputs')
    summary = []
    for w,h,m,d,t in TABLE:
        if m!='MMH':
            continue
        scenario = f'{w}x{w}-to-{h}x{h}'
        rows = [r for r in records if r['scenario']==scenario]
        if len(rows)!=20:
            raise ValueError('expected 20 inputs per group')
        radius = sum(r['radius_um'] for r in rows)/20
        time = sum(r['T'] for r in rows)/20
        summary.append(dict(scenario=scenario,samples=20,paper_radius_um=float(d),
                            radius_um=radius,radius_minus_paper_um=radius-float(d),
                            paper_T=float(t),T=time,T_minus_paper=time-float(t),
                            max_abs_radius_minus_old_um=max(abs(r['radius_minus_old_um']) for r in rows)))
    return dict(scope='bottleneck and geometric steps only; no hologram training',
                paper_reproduced=False,source=SOURCE,source_sha256=hashlib.sha256(raw).hexdigest(),
                assumptions=dict(spacing_um=4,step_um=0.5,samples=20,
                                 rounding='nearest, lower-inclusive upper-exclusive',
                                 distance_tolerance_um=0.005,T_tolerance=0.05),
                records=records,summary=summary,
                printed_table=[dict(source_width=w,target_width=h,method=m,
                                    printed_distance_um=d,printed_T=t,**feasibility(d,t))
                               for w,h,m,d,t in TABLE])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = run()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    with args.output.with_name('comparison.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,lineterminator='\n',fieldnames=list(result['summary'][0]))
        writer.writeheader()
        writer.writerows(result['summary'])


if __name__ == '__main__':
    main()
