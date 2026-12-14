"""Outward-rounded continuous MEK menu certificates (standard library only)."""
import argparse
import csv
import json
from decimal import Decimal as D, Context, ROUND_FLOOR, ROUND_CEILING, localcontext
from pathlib import Path
import mek_envelope as old

PRECISION, MAX_BOXES, MAX_LEVEL = 80, 12000, 24
ARCHIVE = Path('results/mek-envelope-20261215/comparison.csv')
MAX_CANDIDATES = 64
DOWN = Context(prec=PRECISION, rounding=ROUND_FLOOR)
UP = Context(prec=PRECISION, rounding=ROUND_CEILING)


class I:
    """Closed interval; each elementary operation rounds outwards."""
    def __init__(self, lo, hi=None):
        self.lo, self.hi = D(lo), D(lo if hi is None else hi)

    def __add__(self, x):
        x = interval(x)
        return I(DOWN.add(self.lo,x.lo),UP.add(self.hi,x.hi))

    __radd__ = __add__

    def __neg__(self):
        return I(self.hi.copy_negate(),self.lo.copy_negate())

    def __sub__(self,x):
        return self + -interval(x)

    def __rsub__(self,x):
        return interval(x) + -self

    def __mul__(self,x):
        x = interval(x)
        pairs = [(a,b) for a in (self.lo,self.hi) for b in (x.lo,x.hi)]
        return I(min(DOWN.multiply(a,b) for a,b in pairs),
                 max(UP.multiply(a,b) for a,b in pairs))

    __rmul__ = __mul__

    def __truediv__(self,x):
        x = interval(x)
        if x.lo <= 0:
            raise ValueError('nonpositive denominator enclosure')
        return self * I(DOWN.divide(D(1),x.hi),UP.divide(D(1),x.lo))

    def __pow__(self,n):
        value = I(1)
        for _ in range(n):
            value = value*self
        return value


def interval(x):
    return x if isinstance(x,I) else I(x)


def polynomial(cs,p):
    v = I(0)
    for c in reversed(cs):
        v = v*p+c
    return v


def evaluate(s,p):
    cost = I(1)
    for letter in s:
        if letter == 'A':
            acc = polynomial((1,-10,58,-192,400,-544,480,-256,64),p)
            bad = p**2*polynomial((9,-56,160,-256,240,-128,32),p)
            factor = 5
        elif letter == 'B':
            acc = (1+15*(1-2*p)**8)/16
            bad = p**3*polynomial(old.B_BAD,p)
            factor = 15
        else:
            raise ValueError(letter)
        p = bad/acc
        cost = cost*(I(factor)/acc)
    return p,cost


def certify(lo,hi,s):
    if s in old.MENU:
        return None
    try:
        e,c = evaluate(s,I(lo,hi))
        if e.lo < old.LOW or e.hi > 1:
            return None
        refs = [(r,*evaluate(r,I(lo,hi))) for r in old.MENU]
    except ValueError:
        return None
    feasible = [r for r,q,k in refs if q.hi <= e.lo]
    if not feasible or not all(q.lo > e.hi or k.lo > c.hi for r,q,k in refs):
        return None
    return dict(lower=str(lo),upper=str(hi),status='covered',sequence=s,
                feasible_reference=feasible[0] or 'none',target_lower=str(e.lo),
                target_upper=str(e.hi),cost_lower=str(c.lo),cost_upper=str(c.hi))


def candidates(p,pool):
    with localcontext() as ctx:
        ctx.prec = 100
        paths = {s:old.schedule(s,p) for s in pool}
        menu = {s:old.schedule(s,p) for s in old.MENU}
        return [s for s,(e,c) in sorted(paths.items(),key=lambda x:(x[1][1],len(x[0]),x[0]))
                if s not in old.MENU and old.LOW <= e <= 1
                and (ref := old.best(menu,e)) is not None and c < ref[2]]


FIELDS = ['lower','upper','status','sequence','feasible_reference',
          'target_lower','target_upper','cost_lower','cost_upper']


def run():
    with (old.DATA/'figure6.csv').open() as f:
        ps = sorted({D(r['p']) for r in csv.DictReader(f)})
    with ARCHIVE.open() as f:
        pool = sorted({r['sequence'] for r in csv.DictReader(f)
                       if r['strict_cheaper']=='True' and r['sequence'] not in old.MENU
                       and len(r['sequence']) <= old.MAX_DEPTH
                       and set(r['sequence']) <= set('AB')})[:MAX_CANDIDATES]
    stack = [(a,b,0,None) for a,b in reversed(list(zip(ps,ps[1:])))]
    rows,boxes = [],0
    while stack:
        lo,hi,level,preferred = stack.pop()
        boxes += 1
        with localcontext() as ctx:
            ctx.prec = 100
            mid = (lo+hi)/2
        choices = [preferred] if preferred else candidates(mid,pool)
        row = next((r for s in choices if (r := certify(lo,hi,s))),None)
        if row:
            rows.append(row)
        elif level >= MAX_LEVEL or boxes+len(stack)+2 > MAX_BOXES:
            row = dict.fromkeys(FIELDS,'')
            row.update(lower=str(lo),upper=str(hi),status='unresolved')
            rows.append(row)
        else:
            choices = candidates(mid,pool)
            chosen = choices[0] if choices else None
            stack.extend([(mid,hi,level+1,chosen),(lo,mid,level+1,chosen)])
    with localcontext() as ctx:
        ctx.prec = 100
        example_p = D('.01')
        goal, cost = old.schedule('AB', example_p)
        reference = old.best({s:old.schedule(s,example_p) for s in old.MENU}, goal)
        example = dict(p=str(example_p), sequence='AB', target=str(goal),
                       cost=str(cost), reference=reference[0],
                       reference_error=str(reference[1]), reference_cost=str(reference[2]),
                       cost_difference=str(cost-reference[2]),
                       percent_saved=str(100*(1-cost/reference[2])))
    unresolved = [[r['lower'],r['upper']] for r in rows if r['status']=='unresolved']
    return rows,dict(paper_reproduced=False,example=example,precision=PRECISION,
        domain=[str(ps[0]),str(ps[-1])],domain_definition='closed hull of archived inputs',
        target_range=[str(old.LOW),'1'],target_rule='candidate output at each p',
        strict_tolerance='zero; outward-rounded inequalities',
        budget=dict(max_boxes=MAX_BOXES,max_level=MAX_LEVEL,
                    candidate_depth=old.MAX_DEPTH,max_candidates=MAX_CANDIDATES),
        candidate_source=str(ARCHIVE),candidate_pool=pool,
        boxes=boxes,covered_boxes=len(rows)-len(unresolved),unresolved=unresolved,
        full_coverage=not unresolved,
        sequences=sorted({r['sequence'] for r in rows if r['status']=='covered'}),
        interpretation='existence against fixed menu; no global optimality or author selection recovery')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    rows,metrics = run()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with (args.output.parent/'comparison.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=FIELDS,lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    args.output.write_text(json.dumps(metrics,indent=2)+'\n',encoding='utf-8')


if __name__ == '__main__':
    main()
