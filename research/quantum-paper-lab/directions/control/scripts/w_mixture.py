"""Fully separable mixtures, Lougovski 0903.0851v1 Figs 11/12.

Offline extension of w_separable/w_output/w_loss_bounds; no optimisation.
Proof (not inferred from tests):
For a product component, q_j^2 e2(w_j)<=p_j r_j, including zero
vacuum amplitudes by continuity. For the normalized real Hadamard H,
||F_j-1/4||^2<=2 e2. With alpha_j=lambda_j q_j/q, triangle and
Cauchy-Schwarz give ||F-1/4||<=sqrt(2pr)/q, hence
Delta>=3/4-2pr/q^2=3(1-R)/4 for arbitrary fully separable mixtures.
q_j=0 components contribute zero to the single-excitation block.

For any real orthogonal 4x4 M, let D columns be M_ij^2-1/4,
d=max_j ||D_j||, and V_ab,i=M_ia M_ib (a<b). Write
F-1/4=D w+2 V Re(a_a conjugate(a_b)). The real Gram G=V^T V
has spectral norm <=g=max row sum |G_ab|, so
||F-1/4||<=d+2 sqrt(g e2). The SAME conditional triangle argument
gives Delta>=3/4-(d+2 sqrt(g pr)/q)^2 for mixtures.
This separate proof applies to Fig12; no Hadamard assumption there.
Bounds require output eq30 row normalization and orthogonality.
Binary64 guard is conservative, not directed-rounding certification.
Existing local W_SEPARABLE_COMPARISON contains only the weaker mixed
sqrt(R) bound. Archived author-code search found none; no new web search.
Original values use the archived digitization of pp. 9-10.
"""
import argparse
import cmath
import csv
import hashlib
import importlib.util
import itertools
import json
import math
from pathlib import Path
import random

CONTROL = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("wm_output", CONTROL/"scripts/w_output.py")
wo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wo)
GUARD = 1e-10
SEED = 20261215


def constants(m):
    if len(m) != 4 or any(len(row) != 4 for row in m):
        raise ValueError("requires 4x4 real orthogonal matrix")
    if any(not math.isfinite(x) for row in m for x in row) or wo.orthogonality_error(m)>1e-12:
        raise ValueError("requires finite real orthogonal matrix")
    d = max(math.sqrt(sum((m[i][j]**2-.25)**2 for i in range(4))) for j in range(4))
    v = [[row[a]*row[b] for row in m] for a,b in itertools.combinations(range(4),2)]
    g = max(sum(abs(sum(x*y for x,y in zip(a,b))) for b in v) for a in v)
    return d,g


def norm_bound(m,R):
    if not math.isfinite(R) or R<0:
        raise ValueError("R must be finite and nonnegative")
    d,g = constants(m)
    return max(0.,.75-(d+2*math.sqrt(g*3*R/8))**2-GUARD)


def product(local):
    if len(local)!=4:
        raise ValueError("four local qubits required")
    out = [1+0j]
    for pair in local:
        if len(pair)!=2 or any(not math.isfinite(z.real) or not math.isfinite(z.imag) for z in pair):
            raise ValueError("finite qubit amplitudes required")
        n = math.sqrt(sum(abs(z)**2 for z in pair))
        if n==0:
            raise ValueError("zero local state")
        out = [out[k % len(out)]*pair[k//len(out)]/n for k in range(2*len(out))]
    return out


def observe(components,m):
    constants(m)
    if not components or any(not math.isfinite(l) or l<0 for l,_ in components):
        raise ValueError("nonnegative finite weights required")
    if abs(sum(l for l,_ in components)-1)>1e-12:
        raise ValueError("weights must sum to one")
    p=q=r=0.
    clicks=[0.]*4
    for weight,psi in components:
        if len(psi)!=16 or any(not math.isfinite(z.real) or not math.isfinite(z.imag) for z in psi):
            raise ValueError("16 finite amplitudes required")
        if abs(sum(abs(z)**2 for z in psi)-1)>1e-12:
            raise ValueError("normalized component required")
        p += weight*abs(psi[0])**2
        q += weight*sum(abs(psi[1<<i])**2 for i in range(4))
        r += weight*sum(abs(z)**2 for k,z in enumerate(psi) if k.bit_count()>1)
        for i,row in enumerate(m):
            clicks[i] += weight*abs(sum(row[j]*psi[1<<j] for j in range(4)))**2
    if q<=0:
        raise ValueError("positive single excitation mass required")
    f=[x/q for x in clicks]
    return dict(p=p,q=q,r=r,R=8*p*r/(3*q*q),F=f,delta=sum(x*(1-x) for x in f))


def simulate(count=1000,seed=SEED):
    if count<1000:
        raise ValueError("at least 1000 mixtures required")
    rng=random.Random(seed)
    margins={11:1.,12:1.}
    q_error=0.
    ratios=[]
    # Each random component has exactly one fixed |0> qubit, ensuring q0>.1
    # for excitation probabilities in [.08,.18]. Vacuum dilution fixes q=.1.
    for _ in range(count):
        raw=[rng.random()+.01 for _ in range(3)]
        weights=[x/sum(raw) for x in raw]
        comps=[]
        for weight in weights:
            zero=rng.randrange(4)
            local=[]
            for j in range(4):
                u=0. if j==zero else rng.uniform(.08,.18)
                local.append((math.sqrt(1-u),math.sqrt(u)*cmath.exp(1j*rng.uniform(-math.pi,math.pi))))
            comps.append((weight,product(local)))
        q0=sum(l*sum(abs(s[1<<i])**2 for i in range(4)) for l,s in comps)
        scale=.1/q0
        if not 0<scale<=1:
            raise ArithmeticError("vacuum dilution infeasible")
        comps=[(l*scale,s) for l,s in comps]+[(1-scale,product([(1,0)]*4))]
        for fig in (11,12):
            m=wo.output_matrix(fig,0)
            rec=observe(comps,m)
            ratios.append(rec["R"])
            q_error=max(q_error,abs(rec["q"]-.1))
            margin=rec["delta"]-norm_bound(m,rec["R"])
            margins[fig]=min(margins[fig],margin)
            if margin < -GUARD:
                raise ArithmeticError("bound violated")
    return dict(mixtures=count,seed=seed,networks=[11,12],q=.1,max_q_error=q_error,
                R_range=[min(ratios),max(ratios)], minimum_sample_slack=margins,selection="all samples; no fitting or optimisation",
                zero_q_component="vacuum in every mixture; additional deterministic tests")


def grid_checks():
    """Match q and R by fixing r_j/q_j for each component, then adding vacuum."""
    rng = random.Random(SEED + 1)
    rows = []
    vacuum = product([(1, 0)] * 4)
    for n in range(1, 10):
        q, R = .1, n/10
        target = (1-q-math.sqrt((1-q)**2 - 1.5*R*q*q))/(2*q)
        slack = {11: 1., 12: 1.}
        err = 0.
        for _ in range(128):
            states = []
            for j in range(3):
                h = rng.uniform(.15, .35)
                lo, hi = 0., .15
                # With excitation odds h,x,x,x, q/p=h+3x and r/p
                # is the sum of products of two, three or four odds.
                for step in range(55):
                    x = (lo+hi)/2
                    multi = 3*h*x + 3*(1+h)*x*x + (1+h)*x**3
                    if multi < target*(h+3*x):
                        lo = x
                    else:
                        hi = x
                odds = [h, x, x, x]
                rng.shuffle(odds)
                states.append(product([(1, cmath.rect(math.sqrt(t), rng.random()*2*math.pi))
                                       for t in odds]))
            weight = q/sum(abs(s[1<<i])**2 for s in states for i in range(4))
            mix = [(weight, s) for s in states] + [(1-3*weight, vacuum)]
            for fig in (11, 12):
                matrix = wo.output_matrix(fig, 0)
                actual = observe(mix, matrix)
                err = max(err, abs(actual["q"]-q), abs(actual["R"]-R))
                slack[fig] = min(slack[fig], actual["delta"]-norm_bound(matrix, R))
        if err >= GUARD or min(slack.values()) < -GUARD:
            raise ArithmeticError("Out of range or bound violated")
        rows.append(dict(R=R, count=128, max_constraint_error=err, minimum_slack=slack))
    return dict(seed=SEED+1, rows=rows)


def run(output,count=1000,source=None):
    source=Path(source) if source else CONTROL/"results/w-output-20261215/comparison.csv"
    with source.open(encoding="utf-8",newline="") as f:
        rows=[r for r in csv.DictReader(f) if r["cut"]=="separable" and r["arm"]=="1"]
    keys={(int(r["figure"]),float(r["R"])) for r in rows}
    if len(rows)!=18 or keys!={(fig,k/10) for fig in (11,12) for k in range(1,10)}:
        raise ValueError("expected all 18 distinct separable original points")
    records=[]
    for row in rows:
        fig,R,paper=int(row["figure"]),float(row["R"]),float(row["paper"])
        if any(not math.isfinite(x) for x in (R,paper)):
            raise ValueError("nonfinite source")
        old=float(row["mixture_lower_bound"])
        previous=max(old,max(0.,.75*(1-math.sqrt(R))-GUARD)) if fig==11 else old
        bound=norm_bound(wo.output_matrix(fig,0),R)
        new=max(old,bound)
        records.append(dict(figure=fig,R=R,paper=paper,old_output_lower=old,
            old_separable_lower=previous,norm_lower=bound,new_lower=new,
            gain=new-previous,difference=new-paper,
            strictly_excluded=new>paper+.02+GUARD,
            status="lower_bound_not_minimum"))
    result=dict(paper_reproduced=False,q=.1,tolerance=.02,arithmetic_guard=GUARD,
        scope="fully separable mixed states only; output eq30; four equivalent arms",
        source=source.name,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        formulas={"11":"Delta >= max(0, 3(1-R)/4)",
                  "12":"Delta >= max(0, 3/4-(d+2 sqrt(3gR/8))^2)"},
        constants={str(fig):dict(zip(("d","g"),constants(wo.output_matrix(fig,0)))) for fig in (11,12)},
        simulations=simulate(count),grid=grid_checks(),records=records,
        excluded=sum(r["strictly_excluded"] for r in records),
        limitations=["Bounds are not minima; tests do not prove bounds.",
                    "Archived readings and code-search record reused.",
                    "No training; no fitted parameters; no hardware claim."])
    output=Path(output)
    if output.name=="comparison.csv":
        raise ValueError("JSON output must differ from comparison.csv")
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
    with output.with_name("comparison.csv").open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--mixtures",type=int,default=1000)
    args=parser.parse_args()
    result=run(args.output,args.mixtures)
    print(json.dumps({k:v for k,v in result.items() if k!="records"},allow_nan=False))
