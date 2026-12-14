"""Offline paired zero-delay sensitivity, Python 3.9 standard library."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "results/fujii-middle-20261214"
VS = [1, 2, 5, 10, 25, 50]
TAUS = [2.0 ** k for k in range(-3, 8)]
LIMITS = {"STM": (1.10, .10), "PC": (.35, .04)}
EPS = 1e-11


def roots(a, b, c):
    """Real roots of a*x*x+b*x+c, using stable quadratic evaluation."""
    if abs(a) < 1e-15:
        return [] if abs(b) < 1e-15 else [-c / b]
    disc = b*b - 4*a*c
    if disc < -1e-13 * max(1, b*b, abs(4*a*c)):
        return []
    q = -.5 * (b + math.copysign(math.sqrt(max(0, disc)), b))
    return [-b/(2*a)] if q == 0 else [q/a, c/q]


def value(poly, x):
    return (poly[0]*x + poly[1])*x + poly[2]


def intersect(left, right):
    pieces = sorted((max(a, c), min(b, d)) for a, b in left
                    for c, d in right if max(a, c) <= min(b, d))
    merged = []
    for a, b in pieces:
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(b, merged[-1][1])
        else:
            merged.append([a, b])
    return merged


def feasible(cuts, predicate):
    """Partition at every analytic boundary; also test singleton roots."""
    xs = sorted(set([0.0, 1.0] + [x for x in cuts if 0 <= x <= 1]))
    out = [[x, x] for x in xs if predicate(x)]
    out += [[a, b] for a, b in zip(xs, xs[1:]) if predicate((a+b)/2)]
    return intersect(out, [[0., 1.]])


def moments(totals, zeros, reference):
    n = len(totals)
    base = [t-z for t, z in zip(totals, zeros)]
    mean = math.fsum(base)/n
    slope = math.fsum(zeros)/n
    # Variance of the paired mean: covariance term must not be dropped.
    va = math.fsum((x-mean)**2 for x in base)/(n*(n-1))
    vz = math.fsum((z-slope)**2 for z in zeros)/(n*(n-1))
    cov = math.fsum((x-mean)*(z-slope) for x, z in zip(base, zeros))/(n*(n-1))
    return {"intercept": mean, "slope": slope, "error": mean-reference,
            "variance_mean": [vz, 2*cov, va]}


def point_constraint(m, allowance):
    e, z = m["error"], m["slope"]
    var = m["variance_mean"]
    cuts = []
    if z:
        cuts += [(allowance-e)/z, (-allowance-e)/z]
    for sign in (-1, 1):
        cuts += roots(z*z-9*var[0],
                      2*sign*z*(sign*e-allowance)-9*var[1],
                      (sign*e-allowance)**2-9*var[2])
    return feasible(cuts, lambda x: abs(e+z*x) <=
                    allowance+3*math.sqrt(max(0, value(var, x)))+EPS)


def rmse_constraint(ms, limit):
    n = len(ms)
    poly = [math.fsum(m["slope"]**2 for m in ms)/n,
            2*math.fsum(m["error"]*m["slope"] for m in ms)/n,
            math.fsum(m["error"]**2 for m in ms)/n-limit**2]
    return feasible(roots(*poly), lambda x: value(poly, x) <= EPS)


def common(constraints):
    out = [[0., 1.]]
    for c in constraints:
        out = intersect(out, c["intervals"])
    return out


def conflict(constraints):
    """An inclusion-minimal conflicting set; not a minimum-cardinality claim."""
    if common(constraints):
        return []
    core = list(constraints)
    for c in constraints:
        other = [r for r in core if r is not c]
        if not common(other):
            core = other
    return [c["id"] for c in core]


def analyse(archive=ARCHIVE):
    archive = Path(archive)
    raw = {n: (archive / (n + ".json")).read_bytes()
           for n in ("metrics", "trials", "paper")}
    old, saved, paper = [json.loads(raw[n])
                           for n in ("metrics", "trials", "paper")]
    trials = saved["trials"]
    if (len(trials) != 20 or
            [t["index"] for t in trials] != list(range(20)) or
            any([r["tau"] for r in t["rows"]] != TAUS for t in trials) or
            paper["tau"] != TAUS or paper["V"] != VS):
        raise ValueError("Require 20 reservoirs and the complete paper grid")
    out = {"source": paper["source"], "trials": 20,
           "scope": "Offline paired zero-delay sensitivity on archived data",
           "sha256": {n + ".json": hashlib.sha256(b).hexdigest()
                      for n, b in raw.items()},
           "results": {}, "groups": {}}
    all_constraints, csv_rows, maximum = [], [], 0.
    for task, (limit, allowance) in LIMITS.items():
        curves, group = {}, []
        for vi, v in enumerate(VS):
            key = "V" + str(v)
            ms = []
            for j, ref in enumerate(paper[task]["paper"][vi]):
                samples = [t["rows"][j][key][task] for t in trials]
                m = moments([s["total"] for s in samples],
                            [s["delay_zero"] for s in samples], ref)
                m.update(tau=TAUS[j], paper=ref)
                ms.append(m)
            prefix = task + "/" + key
            cs = [{"id": prefix + "/tau=" + str(m["tau"]),
                   "intervals": point_constraint(m, allowance)} for m in ms]
            cs.append({"id": prefix + "/rmse",
                       "intervals": rmse_constraint(ms, limit)})
            curve = {"moments": ms, "constraints": cs,
                     "intervals": common(cs), "conflict": conflict(cs),
                     "endpoints": {}}
            for x in (0, 1):
                points = []
                for j, m in enumerate(ms):
                    se = math.sqrt(max(0., value(m["variance_mean"], x)))
                    delta = m["error"] + x*m["slope"]
                    p = {"tau": m["tau"], "paper": m["paper"],
                         "local": m["intercept"] + x*m["slope"],
                         "delta": delta, "se": se,
                         "local_sd": se*math.sqrt(20),
                         "limit": allowance + 3*se}
                    p["within_limit"] = abs(delta) <= p["limit"] + EPS
                    points.append(p)
                    csv_rows.append(dict(task=task, V=v, **{"lambda": x}, **p))
                    if x == 1:
                        q = old["results"][task]["curves"][key]["points"][j]
                        maximum = max(maximum, *(abs(p[k]-q[k]) for k in
                                      ("local", "delta", "local_sd", "limit")))
                rmse = math.sqrt(math.fsum(p["delta"]**2 for p in points)/11)
                count = sum(p["within_limit"] for p in points)
                curve["endpoints"][str(x)] = {
                    "points": points, "rmse": rmse, "within_limit": count,
                    "passed": count == 11 and rmse <= limit + EPS}
            curves[key] = curve
            group.extend(cs)
        nonempty = [{"id": task + "/" + k, "intervals": c["intervals"]}
                    for k, c in curves.items() if c["intervals"]]
        out["results"][task] = {
            "rmse_limit": limit, "allowance": allowance, "curves": curves,
            "nonempty_curves_common": common(nonempty)}
        out["groups"][task] = {
            "intervals": common(group), "conflict": conflict(group)}
        all_constraints.extend(group)
    out["groups"]["all"] = {"intervals": common(all_constraints),
                            "conflict": conflict(all_constraints)}
    out["lambda1_max_abs_difference"] = maximum
    return out, csv_rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    path = parser.parse_args().output
    data, rows = analyse()
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(data, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    with path.with_name('comparison.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
