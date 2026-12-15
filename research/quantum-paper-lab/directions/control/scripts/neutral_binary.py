"""Correlated binary phase diagnostic; Python 3.11 standard library only."""
import argparse
import csv
import json
import math
from pathlib import Path
import neutral_motion_grid as grid

GUARD = 1e-6


def group_run(a, dt, m, j, phase):
    """Two bright groups, RK4 evaluated at each stage."""
    if not (0 <= j <= m <= 5) or not math.isfinite(dt) or dt <= 0:
        raise ValueError("invalid group or step")
    if j == 0:
        return grid.bright_run(a, dt, m, phase)
    steps = math.ceil(grid.T / dt)
    h = grid.T / steps
    width, norm = grid._norm_width()
    p, q = math.sqrt(m-j), math.sqrt(j)
    y = (0., 0., 0., 0., 0.)

    def rhs(t, v):
        c, b, d, _, _ = v
        s = math.sin(t/6 + phase)
        gp, gm = p*(3+s), q*(3-s)
        f = math.exp(-((t-grid.T/2)/width)**2)/norm
        return (-c/2-gp*b-gm*d-f, gp*c-a*b, gm*c-a*d,
                2*a*(b*b+d*d), (f+c)**2)

    for k in range(steps):
        t = k*h
        k1 = rhs(t, y)
        k2 = rhs(t+h/2, tuple(v+h*z/2 for v, z in zip(y, k1)))
        k3 = rhs(t+h/2, tuple(v+h*z/2 for v, z in zip(y, k2)))
        k4 = rhs(t+h, tuple(v+h*z for v, z in zip(y, k3)))
        y = tuple(v+h*(w+2*x+2*z+r)/6
                  for v, w, x, z, r in zip(y, k1, k2, k3, k4))
    c, b, d, loss, out = y
    return loss, loss+out+c*c+b*b+d*d-1


def coefficients(groups, n):
    """Elevate each degree-m conditional mean to degree n."""
    result = [0.]*(n+1)
    for m in range(1, n+1):
        for k in range(n+1):
            result[k] += math.comb(n, m)/(2**n) * math.fsum(
                math.comb(m, j)*math.comb(n-m, k-j)/math.comb(n, k)
                * groups[m][j] for j in range(m+1) if 0 <= k-j <= n-m)
    return result


def value(b, u):
    # k indexes reverse-phase counts; shared-phase probability is u.
    return math.fsum(math.comb(len(b)-1, k)*x*(1-u)**k*u**(len(b)-1-k)
                     for k, x in enumerate(b))


def split(b):
    left, right = [b[0]], [b[-1]]
    while len(b) > 1:
        b = [(x+y)/2 for x, y in zip(b, b[1:])]
        left.append(b[0])
        right.append(b[-1])
    return left, right[::-1]


def search(polys, paper, tol, guard=GUARD, max_depth=40, budget=100000):
    """Convex hull exclusion; no conclusion from a failed point search."""
    stack = [(0., 1., polys, 0)]
    excluded, unresolved = [], []
    visits = 0
    while stack and visits < budget:
        lo, hi, bs, depth = stack.pop()
        visits += 1
        bounds = {n: [min(b)-guard, max(b)+guard] for n, b in bs.items()}
        bad = next((n for n, (low, high) in bounds.items()
                    if high < paper[n]-tol or low > paper[n]+tol), None)
        if bad is not None:
            excluded.append({"interval": [lo, hi], "N": bad, "bounds": bounds[bad]})
            continue
        u = (lo+hi)/2
        vals = {n: value(b, u) for n, b in polys.items()}
        if all(abs(vals[n]-paper[n]) <= tol-guard for n in polys):
            return dict(status="witness", u=u, values=vals, visits=visits,
                        excluded=excluded, unresolved=unresolved)
        if depth >= max_depth:
            unresolved.append([lo, hi])
            continue
        pairs = {n: split(b) for n, b in bs.items()}
        # coefficients are in v=1-u order; reverse children in u.
        stack.extend([(lo, u, {n: p[1] for n, p in pairs.items()}, depth+1),
                      (u, hi, {n: p[0] for n, p in pairs.items()}, depth+1)])
    unresolved.extend([lo, hi] for lo, hi, _, _ in stack)
    return dict(status="unknown" if unresolved else "excluded", visits=visits,
                excluded=excluded, unresolved=unresolved)


def evaluate(dt=grid.DEFAULT_DT):
    if not math.isfinite(dt) or dt <= 0:
        raise ValueError("dt must be positive finite")
    refs, tol = grid.load_references()
    result = dict(reference=refs["moving"], tolerance=tol, guard=GUARD, dt=dt,
                  models={}, scope="correlated binary phase diagnostic only")
    for model, a in grid.A_MODELS:
        groups, records = {}, []
        delta = balance = 0.
        for m in range(1, 6):
            groups[m] = {}
            for j in range(m//2+1):
                losses = []
                phases = grid.QUARTER[:2] if 2*j == m else grid.QUARTER
                for phase in phases:
                    loss, bal = group_run(a, dt, m, j, phase)
                    fine, fine_bal = group_run(a, dt/2, m, j, phase)
                    delta = max(delta, abs(loss-fine))
                    balance = max(balance, abs(bal), abs(fine_bal))
                    records.append(dict(m=m, j=j, phase=phase, loss=loss,
                                        fine_loss=fine, balance=bal, fine_balance=fine_bal))
                    losses.append(loss)
                groups[m][j] = groups[m][m-j] = math.fsum(losses)/len(losses)
        polys = {n: coefficients(groups, n) for n in grid.N_RANGE}
        baselines = {str(u): {n: grid.entry(value(b, u), refs["moving"][n], tol)
                             for n, b in polys.items()} for u in (0., .5, 1.)}
        common = [grid.common_loss(a, dt, ph) for ph in grid.QUARTER]
        old = {n: math.fsum(row[n] for row in common)/4 for n in grid.N_RANGE}
        old_delta = max(abs(value(polys[n], 0)-old[n]) for n in grid.N_RANGE)
        checks = dict(step_max_difference=delta, max_energy_residual=balance,
                      u0_common_max_difference=old_delta)
        valid = max(checks.values()) < GUARD
        outcome = search(polys, refs["moving"], tol) if valid else {
            "status": "unknown", "reason": "numerical checks failed"}
        result["models"][model] = dict(groups=groups, runs=records,
            coefficients=polys, baselines=baselines, checks=checks,
            numerical_checks_passed=valid, global_search=outcome)
    return result


def run(output, dt=grid.DEFAULT_DT):
    result = evaluate(dt)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    with (output.parent/"comparison.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["model", "u", "N", "paper", "value", "difference", "tolerance", "passed"])
        for model, data in result["models"].items():
            points = dict(data["baselines"])
            witness = data["global_search"]
            if witness["status"] == "witness":
                points[str(witness["u"])] = {
                    n: grid.entry(v, result["reference"][n], result["tolerance"])
                    for n, v in witness["values"].items()}
            for u, points_n in points.items():
                for n, e in points_n.items():
                    w.writerow([model, u, n, result["reference"][n], e["value"],
                                e["difference"], result["tolerance"], e["passed"]])
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--dt", type=float, default=grid.DEFAULT_DT)
    args = parser.parse_args()
    run(args.output, args.dt)
