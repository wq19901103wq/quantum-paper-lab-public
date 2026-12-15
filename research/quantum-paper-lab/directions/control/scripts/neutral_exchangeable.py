"""Exchangeable 5-atom phase hull on K=6 grid for Fig.3D; stdlib only."""
import argparse,csv,hashlib,itertools,json,math
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/"results/neutral-quadrature-20261216/metrics.json"
SHA="8bca6b34e8cc27e649f0f1fa21eaccc21737272383cfcca33bd216f2fc6dad04"
K,M,N_RANGE=6,5,(2,3,4,5)
STEPS=(("coarse",.1),("fine",.05))
MODELS=("printed","half")

def multisets(k,m):
    for nodes in itertools.combinations_with_replacement(range(k),m):
        r=tuple(nodes.count(i) for i in range(k))
        yield r,math.factorial(m)//math.prod(math.factorial(c) for c in r)

def load_source():
    raw=SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA: raise ValueError("source SHA mismatch")
    d=json.loads(raw)
    if d["selection"]!={"K":K,"dt":.05}: raise ValueError("source selection")
    return d

def loss_table(d,model,step):
    q=d["models"][model]["grids"][str(K)][step]; out={}
    for x in q["records"]:
        r=[0]*K
        for i,c in x["counts"]: r[i]=c
        key=(x["m"],tuple(r))
        if key in out or sum(r)!=x["m"] or not math.isfinite(x["loss"]): raise ValueError("record")
        out[key]=x["loss"]
    if len(out)!=sum(math.comb(K+m-1,m) for m in range(1,M+1)): raise ValueError("count")
    return out,q["values"]

def vertex(r,t):
    means=[0.]
    for m in range(1,M+1):
        ws=[(math.prod(math.comb(a,b) for a,b in zip(r,s)),s) for s in itertools.product(*(range(c+1) for c in r)) if sum(s)==m]
        if sum(w for w,_ in ws)!=math.comb(M,m): raise ArithmeticError("weight")
        means.append(math.fsum(w*t[(m,s)] for w,s in ws)/math.comb(M,m))
    return [math.fsum(math.comb(n,m)*means[m] for m in range(1,n+1))/2**n for n in N_RANGE]

def build_vertices(t):
    rows=[(r,mult,vertex(r,t)) for r,mult in multisets(K,M)]
    if len(rows)!=252 or sum(m for _,m,_ in rows)!=K**M: raise ArithmeticError("weights")
    return rows

def solve(a,b):
    a=[list(r)+[v] for r,v in zip(a,b)]; n=len(a)
    for j in range(n):
        p=max(range(j,n),key=lambda i:abs(a[i][j]))
        if abs(a[p][j])<1e-14: return None
        a[j],a[p]=a[p],a[j]; piv=a[j][j]; a[j]=[v/piv for v in a[j]]
        for i in range(n):
            if i!=j and a[i][j]:
                f=a[i][j]; a[i]=[x-f*y for x,y in zip(a[i],a[j])]
    return [r[-1] for r in a]

def lp_certificate(P,lo,hi):
    n,d=len(P),len(lo); R=1+2*d; nv=n+4*d+1; a0=n+4*d
    A=[[0.]*nv for _ in range(R)]; b=[0.]*R
    for i in range(n): A[0][i]=1.
    A[0][a0]=1.; b[0]=1.
    for j in range(d):
        rl,ru=1+j,1+d+j
        for i in range(n): A[rl][i]=A[ru][i]=P[i][j]
        A[rl][n+j]=-1.; A[rl][n+d+j]=1.; b[rl]=lo[j]
        A[ru][n+2*d+j]=1.; A[ru][n+3*d+j]=-1.; b[ru]=hi[j]
    c=[0.]*nv; c[a0]=1.
    for j in range(d): c[n+d+j]=c[n+3*d+j]=1.
    basis=[a0]+[n+d+j for j in range(d)]+[n+2*d+j for j in range(d)]
    T=[r[:] for r in A]; rhs=b[:]
    for _ in range(10000):
        cb=[c[v] for v in basis]; bs=set(basis); e=-1; rc=0.
        for v in range(nv):
            if v in bs: continue
            s=c[v]-math.fsum(cb[k]*T[k][v] for k in range(R))
            if s<rc-1e-12: e,rc=v,s
        if e<0: break
        lv=None
        for k in range(R):
            a=T[k][e]
            if a>1e-11:
                q=rhs[k]/a
                if lv is None or q<lv[0]-1e-14 or (abs(q-lv[0])<=1e-14 and basis[k]<basis[lv[1]]): lv=(q,k)
        if lv is None: return {"status":"unknown","reason":"unbounded"}
        p=lv[1]; piv=T[p][e]; tp=[v/piv for v in T[p]]; rp=rhs[p]/piv; T[p]=tp; rhs[p]=rp
        for k in range(R):
            if k!=p and T[k][e]:
                f=T[k][e]; T[k]=[x-f*y for x,y in zip(T[k],tp)]; rhs[k]-=f*rp
        basis[p]=e
    else: return {"status":"unknown","reason":"iterations"}
    x=[0.]*nv
    for k,v in enumerate(basis): x[v]=rhs[k]
    obj=math.fsum(c[v]*x[v] for v in basis)
    if obj<=1e-9:
        w=[max(0.,x[i]) for i in range(n)]; idx=[i for i in range(n) if w[i]>1e-12]; tot=math.fsum(w[i] for i in idx)
        if not idx or tot<=0: return {"status":"unknown","reason":"empty"}
        pairs=[[i,w[i]/tot] for i in idx]; mix=[math.fsum(a*P[i][j] for i,a in pairs) for j in range(d)]
        if not all(lo[j]-1e-9<=mix[j]<=hi[j]+1e-9 for j in range(d)): return {"status":"unknown","reason":"box"}
        return {"status":"feasible","weights":pairs,"value":mix,"max_violation":max(max(lo[j]-mix[j],mix[j]-hi[j],0.) for j in range(d))}
    pi=solve([[A[k][basis[j]] for k in range(R)] for j in range(R)],[c[basis[j]] for j in range(R)])
    if pi is None: return {"status":"unknown","reason":"dual"}
    return {"status":"infeasible","normal":[-(pi[1+j]+pi[1+d+j]) for j in range(d)],"objective":obj}

def verify(P,normal,lo,hi):
    dots=[math.fsum(a*b for a,b in zip(normal,p)) for p in P]; mn=min(dots); idx=dots.index(mn)
    box=math.fsum(a*(hi[j] if a>=0 else lo[j]) for j,a in enumerate(normal)); gap=mn-box; above=sum(x>box for x in dots)
    return {"normal":list(normal),"support_min":mn,"box_max":box,"gap":gap,"argmin_index":idx,"vertices_above":above,"vertices_checked":len(P),"verified":gap>0 and above==len(P)}

def simplify(normal,P,lo,hi):
    scale=max(map(abs,normal))
    if scale==0: return normal
    fs=[Fraction(x/scale).limit_denominator(32) for x in normal]; den=1
    for f in fs: den=math.lcm(den,f.denominator)
    out=[f.numerator*(den//f.denominator) for f in fs]; g=0
    for x in out: g=math.gcd(g,abs(x))
    if g: out=[x//g for x in out]
    if any(out):
        s=verify(P,out,lo,hi)
        if s["verified"] and s["gap"]>1e-12: return out
    return normal

def find_certificate(P,lo,hi):
    d=len(lo)
    for j in range(d):
        col=[p[j] for p in P]; normal=None
        if min(col)>hi[j]: normal=[0]*d; normal[j]=1
        elif max(col)<lo[j]: normal=[0]*d; normal[j]=-1
        if normal:
            s=verify(P,normal,lo,hi)
            if s["verified"]: s["method"]="coordinate"; return {"status":"infeasible","separation":s}
    lp=lp_certificate(P,lo,hi)
    if lp["status"]=="infeasible":
        for raw in (lp["normal"],[-x for x in lp["normal"]]):
            s=verify(P,raw,lo,hi)
            if s["verified"]:
                z=simplify(raw,P,lo,hi); s2=verify(P,z,lo,hi)
                if s2["verified"] and s2["gap"]>1e-12: s=s2
                s["method"]="lp_dual"; s["lp_objective"]=lp["objective"]
                return {"status":"infeasible","separation":s}
        return {"status":"unknown","reason":"dual unverified"}
    if lp["status"]=="feasible": return {"status":"feasible","mixture":lp}
    return {"status":"unknown","reason":lp.get("reason","LP")}

def evaluate():
    data=load_source(); refs={int(k):v for k,v in data["reference"].items()}; tol=data["tolerance"]
    lo=[refs[n]-tol for n in N_RANGE]; hi=[refs[n]+tol for n in N_RANGE]
    out={"scope":"exchangeable five-atom phase laws on K=6; hull vs Fig.3D box",
         "assumption":"same five-atom law for N=2..5 marginals",
         "source":"results/neutral-quadrature-20261216/metrics.json","source_sha256":SHA,
         "K":K,"atoms":M,"reference":{str(n):refs[n] for n in N_RANGE},"tolerance":tol,
         "box":{str(n):[lo[j],hi[j]] for j,n in enumerate(N_RANGE)},"selection":data["selection"],
         "time_steps":data["time_steps"],"vertex_count":252,"models":{}}
    for model in MODELS:
        ent={"a":data["models"][model]["a"],"steps":{}}; hist={}
        for step,dt in STEPS:
            t,src=loss_table(data,model,step); rows=build_vertices(t); hist[step]=rows
            P=[r[2] for r in rows]; cert=find_certificate(P,lo,hi)
            if cert["status"]=="infeasible":
                sep=cert["separation"]; sep["argmin_multiset"]=list(rows[sep["argmin_index"]][0])
            elif cert["status"]=="feasible":
                mix=cert["mixture"]; mix["support_multisets"]=[[list(rows[i][0]),w] for i,w in mix["weights"]]
            unif=[math.fsum(mult*vals[j] for _,mult,vals in rows)/K**M for j in range(4)]
            srcv=[src[str(n)] for n in N_RANGE]; err=max(abs(unif[j]-srcv[j]) for j in range(4))
            ent["steps"][str(dt)]={"dt":dt,"vertex_count":len(rows),"certificate":cert,
                "uniform_crosscheck":{"values":{str(n):unif[j] for j,n in enumerate(N_RANGE)},
                    "difference_from_paper":{str(n):unif[j]-refs[n] for j,n in enumerate(N_RANGE)},
                    "passed":{str(n):abs(unif[j]-refs[n])<=tol for j,n in enumerate(N_RANGE)},
                    "max_abs_error_vs_source":err,"matches_source":err<=1e-12},
                "vertices":[[list(r),mult,vals] for r,mult,vals in rows]}
        fine,coarse=ent["steps"]["0.05"],ent["steps"]["0.1"]; fr,cr=hist["fine"],hist["coarse"]
        change=max(abs(fr[i][2][j]-cr[i][2][j]) for i in range(len(fr)) for j in range(4))
        cf,cc=fine["certificate"],coarse["certificate"]; gf=cf.get("separation",{}).get("gap"); gc=cc.get("separation",{}).get("gap")
        uchange=max(abs(fine["uniform_crosscheck"]["values"][str(n)]-coarse["uniform_crosscheck"]["values"][str(n)]) for n in N_RANGE)
        ent["step_halving"]={"coarse_dt":.1,"fine_dt":.05,"max_vertex_coordinate_change":change,
            "uniform_value_change":uchange,"fine_status":cf["status"],"coarse_status":cc["status"],
            "fine_gap":gf,"coarse_gap":gc,"gap_change":None if gf is None or gc is None else gf-gc,
            "same_separator_normal":cf.get("separation",{}).get("normal")==cc.get("separation",{}).get("normal"),
            "both_verified":all(c.get("separation",{}).get("verified",False) if c["status"]=="infeasible" else c["status"]=="feasible" for c in (cf,cc))}
        out["models"][model]=ent
    return out

def run(output):
    result=evaluate(); output=Path(output); output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    with (output.parent/"comparison.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(["model","dt","N","paper","lower","upper","uniform_value","difference","tolerance","uniform_passed","separator","support_min","box_max","gap","vertices_verified"])
        for model,data in result["models"].items():
            for dt in ("0.1","0.05"):
                e=data["steps"][dt]; cert=e["certificate"]
                if cert["status"]=="infeasible":
                    s=cert["separation"]; normal=" ".join(str(x) for x in s["normal"])
                    smin,bmax,gap=s["support_min"],s["box_max"],s["gap"]
                    ok=s["verified"] and s["vertices_above"]==result["vertex_count"]
                else:
                    normal=smin=bmax=gap=""; ok=cert["status"]=="feasible"
                for n in N_RANGE:
                    k=str(n); paper=result["reference"][k]; u=e["uniform_crosscheck"]
                    w.writerow([model,e["dt"],n,paper,paper-result["tolerance"],paper+result["tolerance"],
                                u["values"][k],u["difference_from_paper"][k],result["tolerance"],u["passed"][k],
                                normal,smin,bmax,gap,ok])
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--output",type=Path,required=True)
    run(p.parse_args().output)
