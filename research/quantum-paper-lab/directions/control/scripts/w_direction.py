"""Fig12 fully separable mixed-state directional bounds; Python standard library."""
import argparse
import csv
import hashlib
import heapq
import json
import math
from pathlib import Path

import w_orthogonal as orth

GUARD = 1e-10
BUDGET = 30000
GAP = 2e-5
BASIS = ((.5,.5,-.5,-.5),(.5,-.5,.5,-.5),(.5,-.5,-.5,.5))


def direction(face, x, y):
    z = [0.,0.,0.]
    axis, sign = divmod(face, 2)
    z[axis] = 1. if sign else -1.
    other = [k for k in range(3) if k != axis]
    z[other[0]], z[other[1]] = x, y
    n = math.sqrt(sum(v*v for v in z))
    return [sum(z[k]*BASIS[k][i] for k in range(3))/n for i in range(4)]


def support_data(m, u):
    v = [sum(m[i][j]**2*u[i] for i in range(4)) for j in range(4)]
    return max(v), math.sqrt(sum(x*x for x in v))


def joint_support(m, R, u):
    a,b = support_data(m,u)
    t = math.sqrt(3*R/8)
    return min(a+math.sqrt(max(0.,2*(1-b*b)))*t, orth.support(t,b))


def global_bound(m, R, budget=BUDGET, gap=GAP):
    """Cover all directions, with conservative bounds on each parameter box.

    Normalization of (±1,x,y) is 1-Lipschitz. B restricted to the
    centered subspace has norm .1; centered columns have norm d.
    For fixed T, h_b(T) is increasing in b up to its plateau.
    """
    orth.geometry(m)
    if not math.isfinite(R) or R < 0 or budget < 0 or gap <= 0:
        raise ValueError("invalid bound parameters")
    t = math.sqrt(3*R/8)
    d = orth.wm.constants(m)[0]
    heap = []
    best = 0.
    serial = 0

    def add(face,x,y,h):
        nonlocal serial,best
        u = direction(face,x,y)
        a,b = support_data(m,u)
        radius = math.sqrt(2)*h
        bmin,bmax = max(0.,b-.1*radius),min(.1,b+.1*radius)
        cap = min(math.sqrt(.75),
                  a+d*radius+math.sqrt(2*(1-bmin*bmin))*t,
                  orth.support(t,bmax))
        best = max(best,joint_support(m,R,u))
        serial += 1
        heapq.heappush(heap,(-cap,serial,face,x,y,h))
    for face in range(6):
        add(face,0.,0.,1.)
    splits = 0
    while splits < budget and -heap[0][0]-best > gap:
        _,_,face,x,y,h = heapq.heappop(heap)
        h /= 2
        for sx in (-1,1):
            for sy in (-1,1):
                add(face,x+sx*h,y+sy*h,h)
        splits += 1
    upper = -heap[0][0]+GUARD
    return dict(lower=max(orth.lower(R),.75-upper*upper-GUARD,0.),
                support_upper=upper,sampled_support=best,
                support_gap=upper-best,splits=splits,
                budget_exhausted=splits == budget)


def construct(m,R,w,row):
    """Product odds s*w; vacuum dilution fixes q, r/q fixes R."""
    q = .1
    target = .75*R*q/(1-q+math.sqrt((1-q)**2-1.5*R*q*q))
    e2 = sum(w[i]*w[j] for i in range(4) for j in range(i))
    e3 = sum(w[i]*w[j]*w[k] for i in range(4) for j in range(i) for k in range(j))
    e4 = math.prod(w)
    lo,hi = 0.,1.
    while hi*e2+hi*hi*e3+hi**3*e4 < target:
        hi *= 2
        if hi > 1e10:
            return None
    for _ in range(48):
        s = (lo+hi)/2
        if s*e2+s*s*e3+s**3*e4 < target:
            lo=s
        else:
            hi=s
    s=(lo+hi)/2
    psi=orth.wm.product([(1,math.copysign(math.sqrt(s*w[j]),m[row][j])) for j in range(4)])
    q0=sum(abs(psi[1<<j])**2 for j in range(4))
    weight=q/q0
    if weight > 1+GUARD:
        return None
    vacuum=orth.wm.product([(1,0)]*4)
    obs=orth.direct([(weight,psi),(1-weight,vacuum)],m)
    if max(abs(obs["q"]-q),abs(obs["R"]-R)) > GUARD:
        raise ArithmeticError("constructed constraint mismatch")
    return dict(delta=obs["delta"],q=obs["q"],R=obs["R"],F=obs["F"],
                weight=weight,odds=[s*x for x in w],phase_row=row)


def feasible(m,R):
    best=None
    evaluations=0
    for row in range(4):
        seeds=[[.25]*4]+[[.999 if j==k else .001/3 for j in range(4)] for k in range(4)]
        for w in seeds:
            current=construct(m,R,w,row)
            evaluations+=1
            step=.05
            for _ in range(20):
                improved=False
                for i in range(4):
                    for j in range(4):
                        if i==j or w[j] <= step:
                            continue
                        trial=w.copy()
                        trial[i]+=step
                        trial[j]-=step
                        obs=construct(m,R,trial,row)
                        evaluations+=1
                        if obs is not None and (current is None or obs["delta"] < current["delta"]):
                            w,current=trial,obs
                            improved=True
                if not improved:
                    step/=2
            if current is not None and (best is None or current["delta"] < best["delta"]):
                best=current
    if best is None:
        raise ArithmeticError("no feasible construction")
    best["evaluations"]=evaluations
    return best


def classify(lower,upper,paper):
    if lower > paper+.02+GUARD or upper < paper-.02-GUARD:
        return "excluded"
    if lower >= paper-.02+GUARD and upper <= paper+.02-GUARD:
        return "compatible"
    return "unknown"


def run(output):
    output=Path(output)
    if output.suffix != ".json":
        raise ValueError("--output must be a JSON filename")
    m=orth.wm.wo.output_matrix(12,0)
    geometry=orth.geometry(m)
    with orth.SOURCE.open(newline="",encoding="utf-8") as f:
        source=[r for r in csv.DictReader(f) if r["figure"]=="12" and r["cut"]=="separable" and r["arm"]=="1"]
    if len(source)!=9 or sorted(float(r["R"]) for r in source)!=[k/10 for k in range(1,10)]:
        raise ValueError("expected nine distinct source points")
    records=[]
    witnesses=[]
    for s in sorted(source,key=lambda s:float(s["R"])):
        R,paper=float(s["R"]),float(s["paper"])
        bound=global_bound(m,R)
        witness=feasible(m,R)
        upper=witness["delta"]+GUARD
        lower=bound["lower"]
        if lower > upper+GUARD:
            raise ArithmeticError("bounds cross")
        records.append(dict(R=R,paper=paper,orthogonal_lower=orth.lower(R),
                            lower=lower,upper=upper,lower_difference=lower-paper,
                            upper_difference=upper-paper,status=classify(lower,upper,paper),
                            support_gap=bound["support_gap"],splits=bound["splits"],
                            budget_exhausted=bound["budget_exhausted"]))
        witnesses.append(dict(target_R=R,**witness))
    result=dict(scope="Fig12 fully separable mixtures; output eq30 normalization only",
                paper_url="https://arxiv.org/pdf/0903.0851v1",
                q=.1,tolerance=.02,guard=GUARD,geometry=geometry,
                source=str(orth.SOURCE.relative_to(orth.CONTROL)),
                source_sha256=hashlib.sha256(orth.SOURCE.read_bytes()).hexdigest(),
                budget=dict(branch_splits=BUDGET,support_gap=GAP,search_sweeps=20,
                            seeds_per_phase=5,phase_rows=4),
                records=records,witnesses=witnesses,minimum_determined=False,
                whole_paper_status_changed=False,
                limitations=["Binary64 guards, no directed rounding.",
                             "Constructive search is not a global minimum proof.",
                             "Only archived network and digitization; no author code."])
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    with output.with_name("comparison.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    result=run(args.output)
    print(json.dumps(result["records"],ensure_ascii=False))
