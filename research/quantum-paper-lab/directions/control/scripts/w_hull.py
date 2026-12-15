"""Directional quadratic hull supports for Fig12; Python standard library."""
import argparse
import csv
import hashlib
import heapq
import json
import math
from pathlib import Path
import w_tangent as old
import w_direction as wd

GUARD = 1e-8
SLOPES = (1.305, 1.35, 1.45)
BUDGET = 2500
PAIRS = old.PAIRS


def eigen_upper(a, vector=False):
    """Jacobi similarities, then Gershgorin: no eigenvector optimality needed."""
    a = [list(row) for row in a]
    v = [[float(i == j) for j in range(4)] for i in range(4)]
    for _ in range(28):
        p, q = max(PAIRS, key=lambda ij: abs(a[ij[0]][ij[1]]))
        if abs(a[p][q]) < 1e-13:
            break
        angle = .5*math.atan2(2*a[p][q], a[q][q]-a[p][p])
        c, s = math.cos(angle), math.sin(angle)
        for j in range(4):
            x, y = v[j][p], v[j][q]
            v[j][p], v[j][q] = c*x-s*y, s*x+c*y
        app, aqq, apq = a[p][p], a[q][q], a[p][q]
        a[p][p] = c*c*app-2*s*c*apq+s*s*aqq
        a[q][q] = s*s*app+2*s*c*apq+c*c*aqq
        a[p][q] = a[q][p] = 0.
        for j in range(4):
            if j not in (p, q):
                x, y = a[p][j], a[q][j]
                a[p][j] = a[j][p] = c*x-s*y
                a[q][j] = a[j][q] = s*x+c*y
    bound = max(a[i][i]+sum(abs(a[i][j]) for j in range(4) if j != i)
                for i in range(4))+GUARD
    j = max(range(4), key=lambda i: a[i][i])
    return (bound, [row[j] for row in v]) if vector else bound


def support(m, u, k):
    """For all real unit a: u.(Ma)^2 <= b+k*sqrt(e2(a^2))."""
    a = [[sum(u[l]*m[l][i]*m[l][j] for l in range(4))
          for j in range(4)] for i in range(4)]
    v = [2*a[i][j] for i, j in PAIRS]
    n = math.sqrt(sum(x*x for x in v))
    # Any norm<=1 vector gives a global quadratic majorant by Cauchy.
    z = [x/max(n, k) for x in v]
    best = math.inf
    for step in range(16):
        b = [row[:] for row in a]
        for x, (i, j) in zip(z, PAIRS):
            b[i][j] -= .5*k*x
            b[j][i] = b[i][j]
        bound, direction = eigen_upper(b, True)
        best = min(best, bound)
        z = [x+1.5/math.sqrt(step+1)*direction[i]*direction[j]
             for x, (i, j) in zip(z, PAIRS)]
        norm = max(1., math.sqrt(sum(x*x for x in z)))
        z = [x/norm for x in z]
    return best+GUARD


def cover(m, t, scalar_cap, budget=BUDGET):
    if not 0 <= t <= math.sqrt(3/8)+GUARD or budget < 0:
        raise ValueError("invalid cover inputs")
    old.env.orth.geometry(m)
    heap = []
    serial = 0
    best = 0.
    def add(face, x, y, h):
        nonlocal serial, best
        u = wd.direction(face, x, y)
        center = min(support(m, u, k)+k*t for k in SLOPES)
        # u.F = u.(F-1/4); simplex centered radius sqrt(3/4).
        cap = min(scalar_cap, center+math.sqrt(1.5)*h)+GUARD
        best = max(best, min(center, scalar_cap))
        serial += 1
        heapq.heappush(heap, (-cap, serial, face, x, y, h))
    for f in range(6):
        add(f, 0., 0., 1.)
    for _ in range(budget):
        _, _, f, x, y, h = heapq.heappop(heap)
        h /= 2
        for sx in (-1, 1):
            for sy in (-1, 1):
                add(f, x+sx*h, y+sy*h, h)
    return dict(support_upper=-heap[0][0]+GUARD, splits=budget,
                leaves=len(heap), center_reference=best,
                budget_exhausted=True)


def run(output):
    output = Path(output)
    if output.suffix != ".json":
        raise ValueError("JSON output required")
    names = ("w-tangent-20261215/metrics.json",
             "w-dual-20261215/metrics.json",
             "w-output-20261215/comparison.csv")
    paths = [old.CONTROL/"results"/n for n in names]
    baseline, dual = [json.loads(p.read_text(encoding="utf-8")) for p in paths[:2]]
    with paths[2].open(encoding="utf-8", newline="") as f:
        paper = {float(r["R"]): float(r["paper"]) for r in csv.DictReader(f)
                 if r["figure"] == "12" and r["cut"] == "separable" and r["arm"] == "1"}
    before = {r["R"]: r for r in baseline["records"]}
    upper = {r["R"]: r["upper"] for r in dual["records"]}
    grid = [i/10 for i in range(1, 10)]
    if any(sorted(x) != grid for x in (paper, before, upper)):
        raise ValueError("nine aligned points required")
    m = old.env.orth.wm.wo.output_matrix(12, 0)
    # New slopes only: archived 19 supports remain fixed comparison inputs.
    added = [old.Cover(m, k).certify(budget=22000, gap=2e-5)
             for k in (1.304, 1.306)]
    records, covers = [], []
    for r in grid:
        b = before[r]
        lo = b["lower"]
        if b["status"] == "unknown":
            t = old.env.effective_t(r)
            cap = min(s["b"]+s["k"]*t for s in baseline["supports"]+added)+GUARD
            c = cover(m, t, cap)
            covers.append(dict(R=r, **c))
            lo = max(lo, .75-c["support_upper"]**2-GUARD)
        hi, y = upper[r], paper[r]
        if lo > hi+GUARD:
            raise ArithmeticError("lower exceeds feasible upper")
        records.append(dict(R=r, paper=y, previous_lower=b["lower"],
                            lower=lo, upper=hi, gain=lo-b["lower"],
                            lower_difference=lo-y, upper_difference=hi-y,
                            previous_status=b["status"], status=old.classify(lo, hi, y)))
    result = dict(paper_url="https://arxiv.org/pdf/0903.0851v1",
                  scope="Fig12 separable mixtures; output loss; large vacuum root",
                  q=.1, tolerance=.02, guard=GUARD,
                  budget=dict(splits_per_unknown=BUDGET, slopes=SLOPES),
                  input_sha256={n: hashlib.sha256(p.read_bytes()).hexdigest()
                                for n, p in zip(names, paths)},
                  added_supports=added, covers=covers, records=records,
                  determined=sum(r["status"] != "unknown" for r in records),
                  newly_determined=sum(r["previous_status"] == "unknown" and
                                       r["status"] != "unknown" for r in records),
                  limitations=["No directed rounding", "Original loss placement unresolved",
                               "Finite cover budget; no exact minimum"])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+"\n",
                      encoding="utf-8")
    with output.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(records)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True)
    result = run(p.parse_args().output)
    print(json.dumps(result["records"], ensure_ascii=False))
