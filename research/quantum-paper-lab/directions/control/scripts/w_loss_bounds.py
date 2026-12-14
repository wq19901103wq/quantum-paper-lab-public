"""Standard-library feasible ket bounds for Lougovski Figs. 11 and 12."""
import argparse
import cmath
import csv
import hashlib
import itertools as it
import json
import math
from pathlib import Path
import random

CONTROL = Path(__file__).resolve().parents[1]
Q = .1


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def mm(a, b):
    return [[dot(row, col) for col in zip(*b)] for row in a]


def network(fig, stage, arm, mode):
    r = math.sqrt(.5 if fig == 11 else .55)
    t = math.sqrt(.5 if fig == 11 else .45)
    a = [[r,t,0,0],[t,-r,0,0],[0,0,r,t],[0,0,t,-r]]
    b = [[row[i] for i in (0,2,1,3)] for row in a]
    loss = [[(math.sqrt(.6) if i == arm else 1.) if i == j else 0.
             for j in range(4)] for i in range(4)]
    m = {"input": lambda: mm(mm(b,a),loss),
         "internal": lambda: mm(mm(b,loss),a),
         "output": lambda: mm(loss,mm(b,a))}[stage]()
    if mode == "eq30":
        m = [[x/math.sqrt(dot(row,row)) for x in row] for row in m]
    return m


def observe(a, m, mode):
    f = [abs(dot(row,a))**2 for row in m]
    if mode == "click":
        f = [v/sum(f) for v in f]
    return sum(v*(1-v) for v in f), f


def scale(w):
    s = Q
    for _ in range(26):
        s = Q*math.prod(1+s*v for v in w)
    p = 1/math.prod(1+s*v for v in w)
    r = p*sum(s**k*math.prod(w[i] for i in c)
              for k in (2,3,4) for c in it.combinations(range(4),k))
    return s, 8*p*r/(3*(p*s)**2)


def products(R, count):
    rng = random.Random(20261215+round(R*10000))
    out = []
    for n in range(count):
        base = [rng.expovariate(1) for _ in range(4)]
        base[n % 4] = 0.
        base = [v/sum(base) for v in base]
        if n < 4 or scale(base)[1] > R:
            base = [float(i == n % 4) for i in range(4)]
        lo, hi = 0., 1.
        for _ in range(36):
            u = (lo+hi)/2
            w = [(1-u)*.25+u*v for v in base]
            if scale(w)[1] > R:
                lo = u
            else:
                hi = u
        w = [(1-hi)*.25+hi*v for v in base]
        s, _ = scale(w)
        for k in range(8):
            phases = ([0]+[math.pi*((k >> j)&1) for j in range(3)]
                      if n < 8 else [0]+[rng.uniform(-math.pi,math.pi) for _ in range(3)])
            out.append([math.sqrt(s*v)*cmath.exp(1j*h) for v,h in zip(w,phases)])
    return out


def ket(z, blocks):
    psi = [0j]*16
    psi[0] = 1.
    for block in blocks:
        new = [0j]*16
        for mask, a in enumerate(psi):
            new[mask] += a
            for i in block:
                new[mask | (1 << i)] += a*z[i]
        psi = new
    norm = math.sqrt(sum(abs(a)**2 for a in psi))
    return [a/norm for a in psi]


def describe(z, blocks, m, mode, R):
    psi = ket(z, blocks)
    p = abs(psi[0])**2
    q = sum(abs(psi[1 << i])**2 for i in range(4))
    r = sum(abs(a)**2 for i,a in enumerate(psi) if i.bit_count() > 1)
    norm = sum(abs(a)**2 for a in psi)
    actual = 8*p*r/(3*q*q)
    error = max(abs(norm-1),abs(q-Q),abs(actual-R))
    if error > 2e-9:
        raise ValueError(("constraints", norm,q,actual,R))
    delta, f = observe([psi[1 << i]/math.sqrt(q) for i in range(4)],m,mode)
    single = [psi[1 << i]/math.sqrt(q) for i in range(4)]
    return dict(p=p,q=q,r=r,R_actual=actual,norm=norm,delta=delta,F=f,
                measurement_norm=sum(abs(dot(row,single))**2 for row in m),
                block_norms=[1+sum(abs(z[i])**2 for i in b) for b in blocks],
                constraint_error=error,blocks=blocks,
                z=[[a.real,a.imag] for a in z],
                state=[[a.real,a.imag] for a in psi])


def block_search(R, size, m, mode, steps):
    v = (1-math.sqrt(max(0.,1-1.5*R)))/2
    rng = random.Random(624)
    best = (float("inf"),None,None)
    for left in it.combinations(range(4),size):
        right = tuple(i for i in range(4) if i not in left)
        for u in (v,1-v):
            def project(a):
                b = list(a)
                for group, mass in ((left,u),(right,1-u)):
                    norm = math.sqrt(sum(abs(a[i])**2 for i in group))
                    for i in group:
                        b[i] = a[i]*math.sqrt(mass)/max(norm,1e-30)
                return b
            starts = [list(row) for row in m]
            starts += [[complex(rng.gauss(0,1),rng.gauss(0,1)) for _ in range(4)] for _ in range(8)]
            for start in starts:
                a = project(start)
                for _ in range(steps):
                    value,_ = observe(a,m,mode)
                    if value < best[0]:
                        best = value,list(a),[list(left),list(right)]
                    y = [dot(row,a) for row in m]
                    norm = sum(abs(z)**2 for z in y)
                    purity = sum(abs(z)**4 for z in y)/norm**2
                    d = [z*(abs(z)**2-.5) if mode == "eq30" else
                         z*(abs(z)**2/norm**2-purity/norm) for z in y]
                    grad = [dot(col,d) for col in zip(*m)]
                    a = project([z+.6*g for z,g in zip(a,grad)])
    r = .75*Q*Q*R/((1-Q)+math.sqrt((1-Q)**2-1.5*Q*Q*R))
    return [math.sqrt(Q/(1-Q-r))*z for z in best[1]], best[2]


def solve(row, candidates, steps):
    R = float(row["R"])
    mode = row["mode"]
    m = network(int(row["figure"]),row["stage"],int(row["arm"])-1,mode)
    if row["cut"] == "separable":
        # z is relative to the vacuum. Eq. (30) needs a unit one-excitation ket.
        def objective(a):
            norm = math.sqrt(sum(abs(x)**2 for x in a))
            return observe([x/norm for x in a], m, mode)[0]

        z = list(min(candidates[R], key=objective))
        step = .3
        for _ in range(16):
            for j in range(1,4):
                opts = [z]
                for sign in (-1,1):
                    trial = list(z)
                    trial[j] *= cmath.exp(1j*sign*step)
                    opts.append(trial)
                z = min(opts, key=objective)
            step *= .7
        blocks = [[i] for i in range(4)]
    else:
        z, blocks = block_search(R,int(row["cut"][0]),m,mode,steps)
    result = describe(z,blocks,m,mode,R)
    paper = float(row["paper"])
    diff = result["delta"]-paper
    result.update({k:row[k] for k in ("figure","stage","arm","mode","cut")})
    result.update(R=R,paper=paper,previous=float(row["delta"]),difference=diff,
                  lower_margin=diff+.02,upper_margin=diff-.02,
                  condition="below_lower_feasible" if diff < -.02 else
                  "above_upper_unresolved" if diff > .02 else "inside_band_not_certificate")
    return result


def run(output, samples=160, steps=100):
    if samples < 4 or steps < 1:
        raise ValueError("samples >= 4 and steps >= 1 required")
    with (CONTROL/"results/w-state-20261214/loss.csv").open() as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 888:
        raise ValueError("Expected 24 x 37 original rows")
    candidates = {float(r["R"]):None for r in rows if r["cut"] == "separable"}
    for R in candidates:
        candidates[R] = products(R,samples)
    records = [solve(row,candidates,steps) for row in rows]
    groups = {}
    for record in records:
        key = "-".join(str(record[k]) for k in ("figure","stage","arm","mode"))
        counts = groups.setdefault(key,{})
        label = record["condition"]
        counts[label] = counts.get(label,0)+1
    metrics = dict(scope="feasible upper bounds, not global minima",samples=samples,
                   product_seed="20261215 + round(R*10000)",block_seed=624,
                   product_candidates_per_R=8*samples,phase_refinement_sweeps=16,
                   source="results/w-state-20261214/loss.csv",
                   source_sha256=hashlib.sha256((CONTROL/"results/w-state-20261214/loss.csv").read_bytes()).hexdigest(),
                   block_steps=steps,rows=len(records),groups=groups,
                   max_constraint_error=max(r["constraint_error"] for r in records),
                   records=records)
    output = Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(metrics,indent=2,allow_nan=False)+"\n")
    with output.with_name("comparison.csv").open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        for record in records:
            writer.writerow({k:json.dumps(v) if isinstance(v,list) else v for k,v in record.items()})
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--samples",type=int,default=160)
    parser.add_argument("--steps",type=int,default=100)
    args = parser.parse_args()
    result = run(args.output,args.samples,args.steps)
    print(json.dumps({k:v for k,v in result.items() if k != "records"},indent=2))
