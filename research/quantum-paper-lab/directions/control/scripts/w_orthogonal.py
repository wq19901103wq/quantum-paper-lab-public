"""Lougovski Fig12: analytic lower bound for fully separable mixtures.
Only output-stage loss with eq30 row normalization. Standard library only.
The derivation and fixed budget are in W_ORTHOGONAL_COMPARISON.md.
"""
import argparse
import cmath
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
import random

import w_mixture as wm

CONTROL = Path(__file__).resolve().parents[1]
SOURCE = CONTROL / "results/w-output-20261215/comparison.csv"
GUARD = 1e-10
S = .1


def support(t, b):
    """Nondecreasing concave envelope, including the plateau."""
    if not math.isfinite(t) or t < 0 or not math.isfinite(b) or not 0 <= b <= 1:
        raise ValueError("finite t>=0 and 0<=b<=1 required")
    peak = math.sqrt(3*(1-b*b)/8)
    x = min(t, peak)
    return b*math.sqrt(max(0., .75-2*x*x)) + math.sqrt(2*(1-b*b))*x


def lower(R, s=S):
    if not math.isfinite(R) or R < 0 or not math.isfinite(s) or not 0 <= s <= 1:
        raise ValueError("finite R>=0 and 0<=s<=1 required")
    # For T below the s-plateau, the envelope increases with b on [0,s].
    return max(0., .75-support(math.sqrt(3*R/8), s)**2-GUARD)


def geometry(m):
    wm.constants(m)  # Reject nonorthogonal matrices before using the identity.
    b = [[x*x for x in row] for row in m]
    v = [[row[a]*row[c] for a,c in itertools.combinations(range(4), 2)] for row in m]
    identity = max(abs(sum(b[i][k]*b[j][k] for k in range(4))
                       +2*sum(v[i][k]*v[j][k] for k in range(6))-(i == j))
                   for i in range(4) for j in range(4))
    # Explicit complete orthonormal basis: singular values 1,.1,.1,.01.
    modes = [(1,1,1,1), (1,1,-1,-1), (1,-1,1,-1), (1,-1,-1,1)]
    basis = [tuple(x/2 for x in a) for a in modes]
    gram = [[sum(b[k][i]*b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
    transformed = [[sum(basis[a][i]*gram[i][j]*basis[c][j]
                        for i in range(4) for j in range(4)) for c in range(4)] for a in range(4)]
    # Basis order can permute the three nonconstant eigenvalues.
    eigen = [transformed[i][i] for i in range(4)]
    off = max(abs(transformed[i][j]) for i in range(4) for j in range(4) if i != j)
    if off > 1e-12 or max(abs(a-c) for a,c in zip(sorted(eigen), [.0001,.01,.01,1.])) > 1e-12:
        raise ValueError("matrix is not the fixed Fig12 squared network")
    return dict(identity_error=identity, basis_off_diagonal_error=off,
                B_singular_values=[1., .1, .1, .01], centered_singular_bound=S)


def direct(components, m):
    """Independent sector sums and output amplitudes; no lower-bound formula."""
    p = q = r = 0.
    clicks = [0.]*4
    for weight, psi in components:
        for mask, z in enumerate(psi):
            mass = weight*abs(z)**2
            if mask == 0:
                p += mass
            elif mask & (mask-1) == 0:
                q += mass
            else:
                r += mass
        for i in range(4):
            clicks[i] += weight*abs(sum(m[i][j]*psi[1 << j] for j in range(4)))**2
    f = [x/q for x in clicks]
    return dict(p=p, q=q, r=r, R=8*p*r/(3*q*q), delta=1-sum(x*x for x in f), F=f)


def diagnostics(m):
    rng = random.Random(20261215)
    rows = []
    vacuum = wm.product([(1,0)]*4)
    for n in range(1,10):
        R, q = n/10, .1
        # Stable small root for target r/q at fixed q,R.
        target = .75*R*q/(1-q+math.sqrt((1-q)**2-1.5*R*q*q))
        error, slack, agreement = 0., 1., 0.
        for _ in range(8):
            states = []
            for j in range(3):
                h = rng.uniform(.15,.35)
                lo, hi = 0., .15
                for step in range(55):
                    x = (lo+hi)/2
                    multi = 3*h*x+3*(1+h)*x*x+(1+h)*x**3
                    if multi < target*(h+3*x):
                        lo = x
                    else:
                        hi = x
                odds = [h,x,x,x]
                rng.shuffle(odds)
                states.append(wm.product([(1,cmath.rect(math.sqrt(a), rng.random()*2*math.pi)) for a in odds]))
            weight = q/sum(abs(s[1 << j])**2 for s in states for j in range(4))
            if not 0 <= 3*weight <= 1:
                raise ArithmeticError("infeasible vacuum dilution")
            mix = [(weight,s) for s in states]+[(1-3*weight,vacuum)]
            obs = direct(mix,m)
            other = wm.observe(mix,m)
            agreement = max(agreement, *(abs(obs[k]-other[k]) for k in ("p","q","r","R","delta")))
            error = max(error, abs(obs["q"]-q),abs(obs["R"]-R))
            slack = min(slack, obs["delta"]-lower(obs["R"]))
        if error > GUARD or slack < -GUARD or agreement > GUARD:
            raise ArithmeticError("direct diagnostic failed")
        rows.append(dict(R=R, count=8, max_constraint_error=error,
                         minimum_slack=slack, independent_agreement=agreement))
    return dict(seed=20261215, mixtures=72, rows=rows, role="diagnostic_only_not_proof")


def run(outdir):
    m = wm.wo.output_matrix(12,0)
    geom = geometry(m)
    with SOURCE.open(newline="",encoding="utf-8") as f:
        selected = [r for r in csv.DictReader(f) if
                    r["figure"] == "12" and r["cut"] == "separable" and r["arm"] == "1"]
    if len(selected) != 9 or sorted(float(r["R"]) for r in selected) != [n/10 for n in range(1,10)]:
        raise ValueError("expected all nine distinct Fig12 separable points")
    records = []
    for row in sorted(selected, key=lambda r: float(r["R"])):
        R, paper = float(row["R"]), float(row["paper"])
        old = max(float(row["mixture_lower_bound"]),wm.norm_bound(m,R))
        new = max(old, lower(R))
        records.append(dict(R=R,paper=paper,old_lower=old,new_lower=new,
                            gain=new-old,difference=new-paper,
                            band_gap=new-paper-.02,
                            excluded=new > paper+.02+GUARD))
    arm_error = max(abs(m[i][j]-wm.wo.output_matrix(12,a)[i][j])
                    for a in range(4) for i in range(4) for j in range(4))
    if arm_error > 1e-12:
        raise ArithmeticError("output arm equivalence failed")
    result = dict(scope="Fig12 fully separable mixtures; output loss eq30 only",
                  q=.1,tolerance=.02,guard=GUARD,geometry=geom,output_arm_error=arm_error,
                  source=str(SOURCE.relative_to(CONTROL)),
                  source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                  bound="max(old, 3/4-support(sqrt(3R/8),0.1)^2-guard, 0)",
                  diagnostics=diagnostics(m),records=records,
                  excluded=sum(r["excluded"] for r in records),
                  unresolved_R=[r["R"] for r in records if not r["excluded"]],
                  minimum_determined=False,whole_paper_status_changed=False)
    outdir = Path(outdir)
    outdir.mkdir(parents=True,exist_ok=True)
    (outdir/"metrics.json").write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    with (outdir/"comparison.csv").open("w",newline="",encoding="utf-8") as f:
        writer = csv.DictWriter(f,fieldnames=list(records[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir",required=True,type=Path)
    args = parser.parse_args()
    result = run(args.outdir)
    print(json.dumps(dict(points=len(result["records"]),excluded=result["excluded"],
                          unresolved_R=result["unresolved_R"]),allow_nan=False))
