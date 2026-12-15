"""Fig12 scalar affine supports, conservative quadratic box bounds; stdlib."""
import argparse
import csv
import hashlib
import heapq
import itertools
import json
import math
from pathlib import Path

import w_envelope as env

CONTROL = env.CONTROL
GUARD = 1e-8
SLOPES = (1.05, 1.125, 1.2, 1.275, 1.35) + tuple(i/200 for i in range(256,270))
SPLITS = 40000
GAP = 0.0002
PAIRS = tuple(itertools.combinations(range(4), 2))


def polynomial(m, axis):
    """H=|| (Mx)^2-S/4 ||^2, x_axis=1; sparse exact algebra."""
    others = [i for i in range(4) if i != axis]
    powers = [(0, 0, 0)]*4
    for j, i in enumerate(others):
        p = [0]*3
        p[j] = 1
        powers[i] = tuple(p)
    H = {}
    for row in m:
        d = {}
        for i in range(4):
            for j in range(4):
                p = tuple(a+b for a, b in zip(powers[i], powers[j]))
                d[p] = d.get(p, 0.) + row[i]*row[j] - (0.25 if i == j else 0.)
        for p, v in d.items():
            for q, w in d.items():
                r = tuple(a+b for a, b in zip(p, q))
                H[r] = H.get(r, 0.) + v*w
    return H


def derivatives(poly):
    def diff(p, j):
        out = {}
        for e, c in p.items():
            if e[j]:
                f = list(e)
                f[j] -= 1
                out[tuple(f)] = c*e[j]
        return out
    grad = [diff(poly, j) for j in range(3)]
    return grad, [[diff(grad[i], j) for j in range(3)] for i in range(3)]


def value(poly, x):
    return sum(c*math.prod(x[j]**e[j] for j in range(3)) for e, c in poly.items())


class Cover:
    def __init__(self, m, k):
        if not math.isfinite(k) or k < 0:
            raise ValueError("nonnegative finite slope required")
        env.orth.geometry(m)
        self.m, self.k = m, k
        self.polys = []
        for axis in range(4):
            h = polynomial(m, axis)
            g, hh = derivatives(h)
            self.polys.append((h, g, hh))

    def bound(self, axis, c, r):
        """Upper bound of (||D||-k||P||)/S on a whole closed box."""
        others = [i for i in range(4) if i != axis]
        x = [1.]*4
        for j, i in enumerate(others):
            x[i] = c[j]
        S = sum(z*z for z in x)
        P = [x[i]*x[j] for i, j in PAIRS]
        pn = math.sqrt(sum(z*z for z in P))
        d = [sum(row[j]*x[j] for j in range(4))**2-S/4 for row in self.m]
        hn = math.sqrt(sum(z*z for z in d))
        f = (hn-self.k*pn)/S
        # A second independent cap, also covering H=0 and P=0.
        lowp = 0.
        for i, j in PAIRS:
            ai = 1. if i == axis else max(0., abs(c[others.index(i)])-r[others.index(i)])
            aj = 1. if j == axis else max(0., abs(c[others.index(j)])-r[others.index(j)])
            lowp += (ai*aj)**2
        smax = 1+sum((abs(c[j])+r[j])**2 for j in range(3))
        cap = math.sqrt(.75)-self.k*math.sqrt(lowp)/smax
        if hn < 1e-7:
            return cap+GUARD, f
        u = [z/pn for z in P] if pn else [0.]*6
        h, grad, hess = self.polys[axis]
        # J=H/(2hn)+hn/2-k<u,P>. J/S >= objective everywhere.
        # N=J-f*S vanishes at center. Bound its Taylor remainder.
        gp = [0.]*3
        hp = [[0.]*3 for _ in range(3)]
        for v, (i, j) in zip(u, PAIRS):
            if i != axis:
                gp[others.index(i)] += v*x[j]
            if j != axis:
                gp[others.index(j)] += v*x[i]
            if i != axis and j != axis:
                a, b = others.index(i), others.index(j)
                hp[a][b] += v
                hp[b][a] += v
        g = [value(grad[j], c)/(2*hn)-self.k*gp[j]-2*f*c[j] for j in range(3)]
        radius = [abs(c[j])+r[j] for j in range(3)]
        err = abs(value(h, c)-hn*hn)/(2*hn)
        err += sum(abs(g[j])*r[j] for j in range(3))
        for i in range(3):
            for j in range(3):
                hbound = sum(abs(v)*math.prod(radius[l]**e[l] for l in range(3))
                             for e, v in hess[i][j].items())/(2*hn)
                hbound += abs(self.k*hp[i][j]+(2*f if i == j else 0.))
                err += .5*hbound*r[i]*r[j]
        smin = 1+sum(max(0., abs(c[j])-r[j])**2 for j in range(3))
        # Identity J(center)-f*S(center)=0 incurs only binary64 error.
        return min(cap, f+err/smin)+GUARD, f

    def certify(self, budget=SPLITS, gap=GAP):
        if budget < 0 or gap <= 0:
            raise ValueError("invalid budget/gap")
        heap = []
        serial = 0
        best = -math.inf
        def add(axis, c, r):
            nonlocal serial, best
            cap, f = self.bound(axis, c, r)
            best = max(best, f)
            serial += 1
            heapq.heappush(heap, (-cap, serial, axis, c, r))
        for axis in range(4):
            add(axis, (0., 0., 0.), (1., 1., 1.))
        n = 0
        while n < budget and -heap[0][0]-best > gap:
            _, _, axis, c, r = heapq.heappop(heap)
            j = max(range(3), key=lambda i: r[i])
            rr = list(r)
            rr[j] /= 2
            for sign in (-1, 1):
                cc = list(c)
                cc[j] += sign*rr[j]
                add(axis, tuple(cc), tuple(rr))
            n += 1
        b = max(0., -heap[0][0])+GUARD
        return dict(k=self.k, b=b, sampled_max=best, gap=b-best,
                    splits=n, leaves=len(heap), budget_exhausted=n == budget)


def classify(lo, hi, paper):
    if lo > paper+.02+GUARD or hi < paper-.02-GUARD:
        return "excluded"
    if lo >= paper-.02+GUARD and hi <= paper+.02-GUARD:
        return "compatible"
    return "unknown"


def run(output):
    output = Path(output)
    if output.suffix != ".json":
        raise ValueError("--output must name a JSON file")
    names = ("w-envelope-20261215/metrics.json", "w-dual-20261215/metrics.json",
             "w-output-20261215/comparison.csv")
    paths = [CONTROL/"results"/n for n in names]
    old, dual = [json.loads(p.read_text()) for p in paths[:2]]
    with paths[2].open(newline="", encoding="utf-8") as f:
        paper = {float(x["R"]): float(x["paper"]) for x in csv.DictReader(f)
                 if x["figure"] == "12" and x["cut"] == "separable" and x["arm"] == "1"}
    previous = {x["R"]: x for x in old["records"]}
    upper = {x["R"]: x["upper"] for x in dual["records"]}
    expected = [n/10 for n in range(1, 10)]
    if any(sorted(x) != expected for x in (previous, upper, paper)):
        raise ValueError("expected nine aligned points")
    m = env.orth.wm.wo.output_matrix(12, 0)
    supports = [Cover(m, k).certify() for k in SLOPES]
    records = []
    for R in expected:
        t = env.effective_t(R)
        chosen = min(supports, key=lambda s: s["b"]+s["k"]*t)
        cap = min(math.sqrt(.75), chosen["b"]+chosen["k"]*t)+GUARD
        candidate = max(0., .75-cap*cap-GUARD)
        before = previous[R]["lower"]
        lo, hi, y = max(before, candidate), upper[R], paper[R]
        if lo > hi+GUARD:
            raise ArithmeticError("lower exceeds feasible upper")
        records.append(dict(R=R, paper=y, previous_lower=before, tangent_lower=candidate,
                            lower=lo, upper=hi, gain=lo-before, lower_difference=lo-y,
                            upper_difference=hi-y, effective_t=t, k=chosen["k"],
                            b=chosen["b"], status=classify(lo, hi, y)))
    result = dict(paper_url="https://arxiv.org/pdf/0903.0851v1",
                  scope="Fig12 fully separable mixtures; output loss; large-vacuum root",
                  q=.1, tolerance=.02, guard=GUARD, supports=supports,
                  budget=dict(slopes=SLOPES, splits_per_slope=SPLITS, target_gap=GAP),
                  input_sha256={n: hashlib.sha256(p.read_bytes()).hexdigest()
                                for n, p in zip(names, paths)},
                  records=records, determined=sum(x["status"] != "unknown" for x in records),
                  limitations=["Binary64 guards, no directed rounding",
                               "Original loss placement unresolved",
                               "Budget exhaustion retains covering upper bound"],
                  minimum_determined=all(x["status"] != "unknown" for x in records))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False)+"\n", encoding="utf-8")
    with output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = run(args.output)
    print(json.dumps(dict(records=result["records"], supports=result["supports"]), ensure_ascii=False))
