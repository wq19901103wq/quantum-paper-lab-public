"""DSS quant-ph/9706061v3. Distinguish the 1999 correction from endnote [36]."""
import argparse
import csv
import itertools
import json
import math
from functools import lru_cache
from pathlib import Path

from cat_caps import inverse
from cat_capacity import (ARCHIVE, BASE, conditional_information, hashing,
                          read, table, threshold)
from shor_dashes import polyline, projection
from shor_spline import HALF_WIDTH

OLD_FIGURES = "596f71d421a474e41c1bac6d69eba88164278088110195945544a75fb0871396"
REFERENCES = "fdb3a789f22cb5c16f0df75bc87d3683b157bd49e263f4ebd7873c17c16ab53c"
TOL = 0.000005


def bell(p, f, *, old_count=False, old_power=False):
    """Multiplicity and Phi+, Phi-, Psi+, Psi- for ONE weight-r syndrome."""
    g = (1-f)/3
    a = f+g
    for r in range(p):
        psi = 2**(r-1 if old_power else p-r-1) * g**(p-r) * a**r
        if r == 0:
            plus, minus = (a**p+(f-g)**p)/2, (a**p-(f-g)**p)/2
        else:
            plus = minus = 2**(r-1)*g**r*a**(p-r)
        yield math.comb(p if old_count else p-1, r), (plus, minus, psi, psi)


@lru_cache(None)
def orbits(p, m):
    """Count ordered strings of (inner weight, outer bit) by occupation."""
    terms = []
    for string in itertools.combinations_with_replacement(range(2*p), m):
        weight = math.factorial(m)
        counts = []
        for index, group in itertools.groupby(string):
            count = len(list(group))
            weight //= math.factorial(count)
            weight *= math.comb(p-1, index//2)**count
            counts.append((index, count))
        terms.append((weight, counts))
    if sum(w for w, _ in terms) != 2**(p*m):
        raise ArithmeticError("lost outer strings")
    return terms


def double(p, m, f):
    # After the basis swap, pool the two logical phases by sum/difference.
    channels = []
    for _, (i, z, x, y) in bell(p, f):
        channels.extend(((i+x, i-x), (z+y, z-y)))
    for weight, counts in orbits(p, m):
        masses = []
        for flip in (0, 1):
            total = bias = 1.
            for j, n in counts:
                a, b = channels[j ^ flip]
                total *= a**n
                bias *= b**n
            masses.extend(((total+bias)/2, (total-bias)/2))
        # A bit pattern and its complement describe the same outer record.
        yield weight/2, masses


def rate(p, m, f):
    flags = bell(p, f) if m == 1 else double(p, m, f)
    return conditional_information(flags)/(p*m)


def lower(f):
    """3 x 5. Ignore outer information on logical phase and all X/Z correlation."""
    b = 2*(1-f)/3
    a = 1-b
    t = a**3 + b**3
    u = (1-(a-b)**3/t)/2
    d = (a**3-b**3)/t
    hx, hz = [], []
    for k in range(6):
        w = math.comb(5, k)*t**k*(1-t)**(5-k)
        # Expected surprisal of the true pattern given the complementary pair.
        hx.append(w * math.fsum(math.comb(k, j)*u**j*(1-u)**(k-j)
                  * math.log2(1+(u/(1-u))**(k-2*j)) for j in range(k+1)))
        q = (1-d**k*(a-b)**(5-k))/2
        hz.append(-w*(q*math.log2(q)+(1-q)*math.log2(1-q)))
    x, z = math.fsum(hx), math.fsum(hz)
    return dict(f=f, h_x=x, h_z=z, lower_per_block=1-x-z, lower_per_use=(1-x-z)/15,
                joint_per_use=rate(3, 5, f), hashing=hashing(f))


def roots():
    def limit(f):
        g = (1-f)/3
        return (f-g)**2/(f+g)-math.sqrt(8*g*(f+g))

    pairs = [(p, m) for p in range(2, 13) for m in range(2, 25//p+1)]
    funcs = {"hashing": hashing, "cat_inf": limit}
    for p, m in [(p, 1) for p in range(1, 41)] + pairs:
        key = f"cat_{p}" + (f"x{m}" if m > 1 else "")
        funcs[key] = lambda f, p=p, m=m: rate(p, m, f)
    values = {key: threshold(fn) for key, fn in funcs.items()}
    comparisons = []
    for row in csv.DictReader(read(BASE/"reference.csv", REFERENCES)):
        key = row["method"]
        if key == "cat_5x5":
            row["source"] = "Sec V B"
        f = float(row["paper"])
        delta = values[key]-f
        fn = funcs[key]
        # The infinite-length row uses Eq. (42), not a finite block rate.
        comparisons.append(dict(row, calculated=values[key], delta=delta, passed=abs(delta) <= TOL,
                                equation="Eq.42 LHS-RHS" if key == "cat_inf" else "signed rate",
                                left=fn(f-TOL), center=fn(f), right=fn(f+TOL)))
    grid = []
    for p, m in pairs:
        root = values[f"cat_{p}x{m}"]
        grid.append(dict(inner=p, outer=m, length=p*m, root=root, minus_hash=root-values["hashing"],
                         minus_note36=root-.81112, in_note36_window=abs(root-.81112) <= TOL))
    return values, comparisons, grid


def normalization():
    for p in range(1, 15):
        for f in (.80944, .80952, .81071, .81112):
            row = dict(p=p, f=f)
            for label, c, e in [("v3", False, False), ("old_count", True, False),
                                ("old_power", False, True), ("both_old", True, True)]:
                row[label] = math.fsum(n*math.fsum(v) for n, v in
                                       bell(p, f, old_count=c, old_power=e))
            yield row


def chart(vertices):
    archived = csv.DictReader(read(BASE/"figures.csv", OLD_FIGURES))
    groups = {}
    for v, old in zip(vertices, archived, strict=True):
        if (v["figure"], v["method"], v["line"]) != (old["figure"], old["method"], old["line"]):
            raise ValueError("misaligned original measurements")
        if v["figure"] == "8":
            groups.setdefault((int(v["method"][4:]), int(v["line"])), []).append(
                ((float(v["x"]), float(v["y"])), float(old["distance_ps"])))
    for p in range(1, 8):
        curve = polyline(p, outside=True)
        spans = [(a, b) for a, b in zip(curve, curve[1:]) if a != b]

        def nearest(point):
            return min(projection(point, a, b) for a, b in spans)

        for (k, line), rows in groups.items():
            if k != p:
                continue
            pair = [pos for pos, _ in rows]
            adjusted, used = inverse(pair) if p % 2 == 0 and len(pair) == 2 else (pair, False)
            for ((x, y), old), pos in zip(rows, adjusted):
                raw = nearest((x, y))
                cap = nearest(pos) if used else raw
                yield dict(p=p, line=line, x=x, y=y, continuous=old, raw=raw[0],
                           near_x=raw[2][0], near_y=raw[2][1], cap_used=used,
                           cap_x=pos[0], cap_y=pos[1], cap=cap[0], cap_near_x=cap[2][0],
                           cap_near_y=cap[2][1])


def run(output):
    output.parent.mkdir(parents=True, exist_ok=True)
    values, rows, grid = roots()
    vertices = list(csv.DictReader(read(BASE/"vertices.csv", ARCHIVE)))
    nine = []
    for v in vertices:
        if v["figure"] != "9":
            continue
        key = v["method"]
        f = .809+(7200-int(v["y"]))/600000
        delta = values[key]-f
        tol = {"hashing": 3.75, "cat_5x5": 7.5}.get(key, 25.)
        nine.append(dict(v, paper=f, calculated=values[key], delta=delta,
                         tolerance_ps=tol, passed=abs(delta)*600000 <= tol))
    eight = list(chart(vertices))
    mass = list(normalization())
    bounds = [lower(f) for f in (.8098, .810705, .811115)]
    for name, data in [("comparison", rows), ("lengths", grid), ("mass", mass), ("bound", bounds),
                       ("figure8", eight), ("figure9", nine)]:
        table(output.with_name(name+".csv"), data)
    stats = {}
    for p in range(8):
        part = [r for r in eight if not p or r["p"] == p]
        stats[p or "all"] = dict(total=len(part), cap_used=sum(r["cap_used"] for r in part))
        for col in ("continuous", "raw", "cap"):
            stats[p or "all"][col] = dict(passed=sum(r[col] <= HALF_WIDTH for r in part),
                                          max_distance=max(r[col] for r in part))
    passed = sum(r["passed"] for r in rows)
    nine_ok = sum(r["passed"] for r in nine)
    rank = values["cat_5x5"] < values["cat_5x3"] < values["hashing"] < values["cat_3x5"]
    cap_ok = stats["all"]["cap"]["passed"] == len(eight) == 1259
    result = dict(paper_id="arxiv:quant-ph/9706061", version="v3", erratum="10.1103/PhysRevA.59.1717",
                  tolerance=TOL, figure8_half_width=HALF_WIDTH, inferred_rendering=True,
                  figure8_with_caps_matches=cap_ok,
                  thresholds_passed=passed, thresholds=len(rows), note36_order_matches=rank,
                  figure8=stats, figure9_passed=nine_ok, figure9_total=len(nine),
                  pairs=len(grid), closest_to_note=min(grid, key=lambda r: abs(r["minus_note36"])),
                  best_pair=min(grid, key=lambda r: r["root"]), positive_witness=bounds[0],
                  paper_reproduced=(rank and passed == len(rows) == 19 and nine_ok == len(nine) == 43
                                    and cap_ok))
    output.write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
