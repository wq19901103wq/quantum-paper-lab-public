"""Fig12: vacuum plus two product states; standard library, archived lower bounds."""
import argparse
import cmath
import csv
import hashlib
import json
import math
from pathlib import Path

import w_direction as wd

orth = wd.orth
CONTROL = orth.CONTROL
GUARD = 1e-10
SWEEPS = 70


def target_r(R):
    if not math.isfinite(R) or not 0 < R < 1:
        raise ValueError("requires 0<R<1")
    return .75*R*.01/(.9+math.sqrt(.81-.015*R))


def sector(log_odds, phases, m):
    odds = [math.exp(x) for x in log_odds]
    p = 1/math.prod(1+x for x in odds)
    q = p*sum(odds)
    # Positive polynomial avoids subtraction cancellation for small r.
    r = p*sum(math.prod(odds[j] for j in range(4) if mask >> j & 1)
              for mask in range(1,16) if mask.bit_count()>1)
    a = [cmath.rect(math.sqrt(p*odds[j]), phases[j]) for j in range(4)]
    clicks = [abs(sum(row[j]*a[j] for j in range(4)))**2 for row in m]
    return p,q,r,clicks


def evaluate(x, m, R):
    """Solve lambda1*q1+lambda2*q2=q and the analogous r equation."""
    if len(x)!=16 or any(not math.isfinite(v) for v in x):
        raise ValueError("16 finite coordinates required")
    if any(abs(v)>24 for v in x[:8]):
        return None
    a = sector(x[:4],x[8:12],m)
    b = sector(x[4:8],x[12:16],m)
    r = target_r(R)
    determinant = a[1]*b[2]-b[1]*a[2]
    if abs(determinant)<1e-20:
        return None
    wa = (.1*b[2]-b[1]*r)/determinant
    wb = (a[1]*r-.1*a[2])/determinant
    vacuum = 1-wa-wb
    if min(wa,wb,vacuum)<0:
        return None
    f = [(wa*a[3][i]+wb*b[3][i])/.1 for i in range(4)]
    return dict(delta=1-sum(v*v for v in f), F=f,
                weights=[vacuum,wa,wb], coordinates=list(x))


def amplitude_check(candidate, m):
    """Independent full tensor product, sector classification, output summation."""
    x = candidate["coordinates"]
    vacuum = orth.wm.product([(1,0)]*4)
    states = [vacuum]
    for k in range(2):
        local = [(1,cmath.rect(math.exp(x[4*k+j]/2),x[8+4*k+j])) for j in range(4)]
        states.append(orth.wm.product(local))
    mix = list(zip(candidate["weights"],states))
    obs = orth.direct(mix,m)
    other = orth.wm.observe(mix,m)
    obs["formula_difference"] = abs(obs["delta"]-candidate["delta"])
    obs["observer_difference"] = max(abs(obs[k]-other[k]) for k in ("p","q","r","R","delta"))
    obs["normalization_error"] = max(abs(sum(abs(z)**2 for z in s)-1) for s in states)
    return obs


def improve(x,m,R,sweeps=SWEEPS,phases=False):
    current=evaluate(x,m,R)
    if current is None:
        return None,1
    calls=1
    step=.5 if not phases else .15
    indices=range(16) if phases else range(8)
    for _ in range(sweeps):
        changed=False
        for j in indices:
            best=current
            for sign in (-1,1):
                trial=current["coordinates"].copy()
                trial[j]+=sign*step
                candidate=evaluate(trial,m,R)
                calls+=1
                if candidate is not None and candidate["delta"]<best["delta"]-1e-14:
                    best=candidate
            if best is not current:
                current=best
                changed=True
        if not changed:
            step/=2
        if step<1e-6:
            break
    return current,calls


def search(m,R):
    constructions=[]
    calls=0
    for row in range(4):
        phases=[0. if v>=0 else math.pi for v in m[row]]
        for arm in range(4):
            weak=[.2 if j==arm else .0001 for j in range(4)]
            for strong in (.03,.08,.3):
                x=[math.log(v) for v in weak+[strong]*4]+phases*2
                candidate,count=improve(x,m,R)
                calls+=count
                if candidate is None:
                    constructions.append(dict(row=row,arm=arm,strong=strong,status="infeasible_start"))
                    continue
                check=amplitude_check(candidate,m)
                if max(abs(check["q"]-.1),abs(check["R"]-R),
                       check["formula_difference"],check["observer_difference"])>GUARD:
                    raise ArithmeticError("amplitude mismatch")
                constructions.append(dict(row=row,arm=arm,strong=strong,status="feasible",
                                          **candidate,amplitude_check=check))
    valid=[c for c in constructions if c["status"]=="feasible"]
    if not valid:
        raise ArithmeticError("no feasible pair")
    best=min(valid,key=lambda c:c["delta"])
    refined,count=improve(best["coordinates"],m,R,24,True)
    calls+=count
    check=amplitude_check(refined,m)
    if max(abs(check["q"]-.1),abs(check["R"]-R),check["formula_difference"])>GUARD:
        raise ArithmeticError("phase refinement mismatch")
    constructions.append(dict(status="phase_refinement",**refined,amplitude_check=check))
    return refined,constructions,calls


def pure_edge(m,R):
    """Exact q,r surface: sum odds=q/p and product(1+odds)=1/p."""
    r=target_r(R)
    p=.9-r
    total=.1/p
    results=[]
    calls=0

    def candidate(c,d,row):
        nonlocal calls
        calls+=1
        remaining=total-c-d
        if min(c,d,remaining)<0:
            return None
        ab=1/(p*(1+c)*(1+d))-1-remaining
        disc=remaining*remaining-4*ab
        if ab<0 or disc<0:
            return None
        a=(remaining+math.sqrt(disc))/2
        b=ab/a if a else 0.
        odds=[a,b,c,d]
        phases=[0. if v>=0 else math.pi for v in m[row]]
        psi=orth.wm.product([(1,cmath.rect(math.sqrt(v),phases[j]))
                             for j,v in enumerate(odds)])
        obs=orth.direct([(1.,psi)],m)
        return dict(delta=obs["delta"],odds=odds,phases=phases,
                    weights=[1.],amplitude_check=obs,parameters=[c,d],phase_row=row)

    for row in range(4):
        best=None
        for i in range(201):
            for j in range(201-i):
                trial=candidate(total*i/200,total*j/200,row)
                if trial is not None and (best is None or trial["delta"]<best["delta"]):
                    best=trial
        if best is None:
            raise ArithmeticError("no pure edge grid candidate")
        step=total/200
        for _ in range(60):
            previous=best
            for dc,dd in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)):
                c,d=best["parameters"]
                trial=candidate(c+dc*step,d+dd*step,row)
                if trial is not None and trial["delta"]<best["delta"]-1e-15:
                    best=trial
            if best is previous:
                step/=2
            if step<1e-10:
                break
        obs=best["amplitude_check"]
        if max(abs(obs["q"]-.1),abs(obs["R"]-R))>GUARD:
            raise ArithmeticError("pure edge constraint mismatch")
        # Separate polynomial and legacy observer checks for the pure witness.
        odds=best["odds"]
        pp=1/math.prod(1+v for v in odds)
        qq=pp*sum(odds)
        obs["polynomial_error"]=max(abs(pp-obs["p"]),abs(qq-obs["q"]),
                                     abs(1-pp-qq-obs["r"]))
        psi=orth.wm.product([(1,cmath.rect(math.sqrt(v),best["phases"][j]))
                            for j,v in enumerate(odds)])
        other=orth.wm.observe([(1.,psi)],m)
        obs["observer_difference"]=max(abs(obs[k]-other[k]) for k in ("p","q","r","R","delta"))
        results.append(best)
    return min(results,key=lambda c:c["delta"]),results,calls


def run(output):
    output=Path(output)
    if output.suffix!=".json":
        raise ValueError("--output must name metrics.json or another .json file")
    m=orth.wm.wo.output_matrix(12,0)
    orth.geometry(m)
    source=CONTROL/"results/w-direction-20261215/metrics.json"
    archived=json.loads(source.read_text())
    old={float(r["R"]):r for r in archived["records"]}
    with orth.SOURCE.open(newline="") as f:
        points=[r for r in csv.DictReader(f) if r["figure"]=="12"
                and r["cut"]=="separable" and r["arm"]=="1"]
    if sorted(float(r["R"]) for r in points)!=[k/10 for k in range(1,10)]:
        raise ValueError("expected nine original points")
    records=[]
    witnesses=[]
    for point in sorted(points,key=lambda r:float(r["R"])):
        R,paper=float(point["R"]),float(point["paper"])
        if abs(old[R]["paper"]-paper)>1e-12:
            raise ValueError("archived digitization mismatch")
        candidate,all_candidates,calls=search(m,R)
        edge,edge_candidates,edge_calls=pure_edge(m,R)
        calls+=edge_calls
        lower=max(old[R]["lower"],orth.lower(R))
        # Keep archived feasible reference if the new search is worse.
        new_upper=candidate["delta"]+GUARD
        upper=min(old[R]["upper"],new_upper,edge["delta"]+GUARD)
        if lower>upper+GUARD:
            raise ArithmeticError("bounds cross")
        records.append(dict(R=R,paper=paper,lower=lower,upper=upper,
                            pair_upper=new_upper,pure_edge_upper=edge["delta"]+GUARD,
                            previous_upper=old[R]["upper"],
                            upper_gain=old[R]["upper"]-upper,
                            lower_difference=lower-paper,upper_difference=upper-paper,
                            status=wd.classify(lower,upper,paper),evaluations=calls,
                            upper_source=min((new_upper,"pair"),(old[R]["upper"],"archived_direction"),
                                             (edge["delta"]+GUARD,"pure_edge"))[1]))
        witnesses.append(dict(R=R,best=candidate,amplitude_check=amplitude_check(candidate,m),
                              constructions=all_candidates,pure_edge_constructions=edge_candidates))
    result=dict(paper_url="https://arxiv.org/pdf/0903.0851v1",scope="Fig12 fully separable, eq30 output loss only",
                q=.1,tolerance=.02,guard=GUARD,
                budget=dict(seeds_per_point=48,real_sweeps=SWEEPS,phase_sweeps=24,
                            pure_grid=201,pure_sweeps=60),
                input_sha256={str(p.relative_to(CONTROL)):hashlib.sha256(p.read_bytes()).hexdigest()
                              for p in (source,orth.SOURCE)},
                records=records,witnesses=witnesses,
                compatible_points=[r["R"] for r in records if r["status"]=="compatible"],
                minimum_determined=False,whole_paper_status_changed=False,
                limitations=["Archived digitization and numerical lower bounds; no directed rounding.",
                             "Finite deterministic search; not a proof of global optimality.",
                             "Author optimizer and budget unavailable; local constructive extension."])
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    with output.with_name("comparison.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",required=True,type=Path)
    result=run(parser.parse_args().output)
    print(json.dumps(result["records"],ensure_ascii=False))
