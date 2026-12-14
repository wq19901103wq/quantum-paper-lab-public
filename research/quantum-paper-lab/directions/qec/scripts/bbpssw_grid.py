"""BBPSSW grid audit (standard library only); continuous verdict unchanged."""
import argparse
import csv
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "results/bbpssw-20261214"
H, ROUND, WIDTH = .618034, 5e-6, .002
METHODS = ("DM", "D0", "DR", "E")


def entropy(p):
    return -sum(v*math.log2(v) for v in p if v > 0)


def step(p, modified):
    # Bell order: singlet, psi+, phi-, phi+; Y/BXOR/Y then bilateral Bx.
    a, b, c, d = p
    keep = (a+b)**2 + (c+d)**2
    q = ((a*a+b*b)/keep, 2*c*d/keep, (c*c+d*d)/keep, 2*a*b/keep)
    if not modified:  # corrected twirl equalizes all three triplets
        q = (q[0],) + ((1-q[0])/3,)*3
    return keep, q


def simulate(f, method):
    if method == "E":
        t = .5 + math.sqrt(max(0., f*(1-f)))
        return entropy((t, 1-t)), None
    p = (f,) + ((1-f)/3,)*3
    if method == "D0":
        return max(0., 1-entropy(p)), 0
    remaining, best, stop = 1., 0., 0
    for n in range(65):
        net = remaining*(1-entropy(p))
        if net > best:
            best, stop = net, n
        if remaining/2 <= best:
            return best, stop
        accept, p = step(p, method == "DM")
        remaining *= accept/2
    raise ArithmeticError("tail bound not reached")


def x_at(f):
    return math.log((f-.5)/.1, 5)


def f_at(x):
    return .5 + .1*5**x


def ordinate(value):
    return H*(1+math.log10(value)/3) if value > 0 else None


def load(name):
    with (DATA/name).open() as fp:
        return list(csv.DictReader(fp))


def infer_step(points):
    # Only strict interior E abscissae; never frame coordinates or ordinates.
    fs = [f_at(float(r["x"])) for r in points
          if r["method"] == "E" and 0 < float(r["x"]) < 1]
    # Check consecutive coarse samples ending at the pure-state anchor.
    # Intersect ALL rounding intervals, then choose the smallest denominator.
    xs = [float(r["x"]) for r in points
          if r["method"] == "E" and 0 < float(r["x"]) < 1]
    lo = max((1-f_at(x+ROUND))/(len(fs)-i) for i, x in enumerate(xs))
    hi = min((1-f_at(x-ROUND))/(len(fs)-i) for i, x in enumerate(xs))
    for denominator in range(1, 10001):
        numerator = math.ceil(lo*denominator)
        if numerator/denominator <= hi:
            return Fraction(numerator, denominator)
    raise ArithmeticError("interior E samples do not support anchored uniform grid")


def match(x, spacing):
    # Coarsest dyadic refinement within printed rounding, fixed depth cap.
    for level in range(13):
        unit = float(spacing)/2**level
        j = round((1-f_at(x))/unit)
        f = 1-j*unit
        if .5 < f <= 1 and abs(x_at(f)-x) <= ROUND:
            return f, level, j
    return None, None, None


def intersect(a, b, bounds):
    lo, hi = 0., 1.
    for k, (lower, upper) in enumerate(bounds):
        delta = b[k]-a[k]
        if delta == 0:
            if not lower <= a[k] <= upper:
                return None
        else:
            t1, t2 = sorted(((lower-a[k])/delta, (upper-a[k])/delta))
            lo, hi = max(lo, t1), min(hi, t2)
    if lo > hi:
        return None
    return [tuple(a[k]+t*(b[k]-a[k]) for k in (0, 1)) for t in (lo, hi)]


def within(x, y, segments, tol, box=False):
    for a, b in segments:
        bounds = [((x-tol, x+tol), (y-tol, y+tol))] if box else [
            ((x-tol, x+tol), (y, y)), ((x, x), (y-tol, y+tol))]
        if any(intersect(a, b, bound) is not None for bound in bounds):
            return True
    return False


def audit():
    points, archived = load("vertices.csv"), load("figure1.csv")
    spacing = infer_step(points)
    segments, grids, unmatched = {}, {}, []
    for method in METHODS:
        inner = [r for r in points if r["method"] == method
                 and 0 < float(r["x"]) < 1 and 0 < float(r["y"]) < H-ROUND]
        grid = []
        for r in inner:
            f, level, j = match(float(r["x"]), spacing)
            if f is None:
                unmatched.append(dict(method=method, x=float(r["x"])))
            else:
                grid.append((f, level, j))
        # Coarse lattice anchored at the physical pure state, plus ALL interior
        # refinements; this is a reconstruction, not an author's sampler.
        fs = {1-j*float(spacing) for j in range(25)}
        fs.update(f for f, _, _ in grid)
        poly = [(x_at(f), ordinate(simulate(f, method)[0]))
                for f in sorted(fs) if .5 < f <= 1]
        segments[method] = []
        for a, b in zip(poly, poly[1:]):
            if a[1] is not None and b[1] is not None:
                clipped = intersect(a, b, ((0, 1), (0, H)))
                if clipped:
                    segments[method].append(clipped)
        grids[method] = [dict(F=f, level=l, index=j) for f, l, j in grid]
    assert len(points) == len(archived) == 114
    rows = []
    for i, (r, old) in enumerate(zip(points, archived)):
        m, x, y = r["method"], float(r["x"]), float(r["y"])
        assert (m, x, y) == (old["method"], float(old["x"]), float(old["y"]))
        val, rounds = simulate(f_at(x), m)
        f, level, j = match(x, spacing)
        ys = [a[1]+(x-a[0])*(b[1]-a[1])/(b[0]-a[0])
              for a, b in segments[m] if a[0]-1e-14 <= x <= b[0]+1e-14
              and b[0] != a[0]]
        py = ys[0] if ys else None
        paper = 10**(3*y/H-3)
        rows.append(dict(vertex=i, method=m, x=x, y=y, paper=paper,
                         bell_direct=val, direct_delta=val-paper,
                         matrix_archive=float(old["simulation"]),
                         bell_matrix_delta=val-float(old["simulation"]),
                         rounds=rounds, archive_rounds=old["rounds"],
                         grid_F=f, grid_level=level, grid_index=j,
                         poly_y=py, poly_y_delta=None if py is None else py-y,
                         poly_yield=None if py is None else 10**(3*py/H-3),
                         rounded=within(x, y, segments[m], ROUND, True),
                         visual=within(x, y, segments[m], WIDTH)))
    metrics = dict(scope=__doc__, step=str(spacing), points=len(rows),
                   inference="E interior joint rounding intervals; simplest anchored rational <=10000; dyadic levels 0..12",
                   tolerances=dict(half_last_digit=ROUND, half_line_width=WIDTH),
                   unmatched_grid=unmatched, grids=grids,
                   curves={m:dict(points=sum(r["method"] == m for r in rows),
                                  rounded=sum(r["rounded"] for r in rows if r["method"] == m),
                                  visual=sum(r["visual"] for r in rows if r["method"] == m),
                                  clipped_endpoints=segments[m][:1]+segments[m][-1:])
                           for m in METHODS},
                   max_bell_matrix_delta=max(abs(r["bell_matrix_delta"]) for r in rows),
                   round_mismatches=[r["vertex"] for r in rows if r["archive_rounds"]
                                     and r["rounds"] != int(r["archive_rounds"])],
                   failures=[r for r in rows if not r["rounded"]],
                   sources={n:hashlib.sha256((DATA/n).read_bytes()).hexdigest()
                            for n in ("vertices.csv", "figure1.csv", "protocol.md")})
    return metrics, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    metrics, rows = audit()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, indent=2, ensure_ascii=False, allow_nan=False)+"\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as fp:
        writer = csv.DictWriter(fp, lineterminator="\n", fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({k:v for k,v in metrics.items() if k not in ("grids", "sources", "failures")}))


if __name__ == "__main__":
    main()
