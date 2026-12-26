"""Dür et al., quant-ph/9808065v1. Bell basis Phi+, Psi-, Psi+, Phi-."""
import argparse
import csv
import json
import math
import re
from pathlib import Path

import numpy as np

from dur_quantum_repeaters import dur_eq9, dur_fixed_points


def initial(f, shape="W"):
    u = (1 - f) / 3
    if shape == "W":
        return f, u, u, u
    return (f, *(1 - f if k == shape else 0. for k in "BCD"))


def connect(x, p):
    """Two copies, two independent readouts. X and Z errors each flip one bit."""
    a, b, c, d = x
    same = a*a + b*b + c*c + d*d
    both, bit, phase = 2*(a*b + c*d), 2*(a*c + b*d), 2*(a*d + b*c)
    u, v, w = p*p, (1-p)**2, p*(1-p)
    return tuple(u*(u*i + v*j + w*(k+l)) + (1-u)/4 for i, j, k, l in
                 [(same, both, bit, phase), (both, same, bit, phase),
                  (bit, phase, same, both), (phase, bit, same, both)])


def step(x, y, p):
    """DEJMPS with unequal input pairs. Keep the first pair on reported agreement."""
    a, b, c, d = x
    e, f, g, h = y
    even = a*e+b*f, c*h+d*g, c*g+d*h, a*f+b*e
    odd = a*g+b*h, c*f+d*e, c*e+d*f, a*h+b*g
    flip = 2*p*(1-p)
    z = [p*p*((1-flip)*i + flip*j) + (1-p*p)/8 for i, j in zip(even, odd)]
    prob = sum(z)
    return tuple(v / prob for v in z), prob


def fixed(x, p, pump):
    y = x
    for _ in range(5000):
        z, _ = step(x, y if pump else x, p)
        if max(abs(i-j) for i, j in zip(x, z)) < 1e-14:
            return z[0]
        x = z
    raise ArithmeticError("No convergence")


def loop(x, target, p, scheme):
    joined = connect(x, p)
    x = joined
    probs = []
    for _ in range(500):
        if x[0] >= target:
            break
        if scheme == "A":
            a, den = dur_eq9(x[0], p, p)
            x, ok = initial(a), p**2 * den
        else:
            x, ok = step(x, joined if scheme == "C" else x, p)
        probs.append(ok)
    return x, probs if x[0] >= target else None


def expected(probs):
    pairs, steps = 1., 0.
    for prob in probs:
        pairs, steps = (pairs + 1) / prob, (steps + 1) / prob
    return pairs, steps


def costs(level):
    return (30+33*2**(level-1))*1e-6, (30+33*2**level)*1e-6


def levels(scheme, shape, p=.995, target=.96):
    x = initial(target, shape)
    resource, time, kmax = 1., .00032, 0
    for m in range(1, 11):
        before = x
        x, probs = loop(x, target, p, scheme)
        row = dict(scheme=scheme, shape=shape, level=m, connected=connect(before, p)[0],
                   output=x[0], steps=None, probabilities=probs, R=None, seconds=None, eq26=None)
        if probs is None:
            yield row
            break
        k = len(probs)
        kmax = max(k, kmax)
        join, purify = costs(m)
        if scheme == "C":
            pairs, steps = expected(probs)
            resource = m
            time = (time+join)*pairs + steps*purify  # mean-only estimate, excludes straggler delay
        else:
            resource *= math.prod(2/v for v in probs)
            time += join + k*purify
            row["eq26"] = (320 + m*(3+3*kmax)*10 + 33*(1+2*kmax*(2**m-1))) * 1e-6
        yield dict(row, steps=k, R=resource, seconds=time)


def simulate(rows, seed, count, offset=0):
    """Empirical waiting time recursion (27), redraw BOTH child links for every pair."""
    rng = np.random.default_rng(seed)
    pool = np.full(count, .00032)
    for r in rows:
        probs = r["probabilities"]
        if probs is None:
            return
        join, purify = costs(r["level"] + offset)

        def draw_pairs(n):
            left, right = rng.integers(count, size=(2, n))
            return np.maximum(pool[left], pool[right]) + join

        elapsed = draw_pairs(count)
        progress = np.zeros(count, dtype=int)
        live = np.arange(count)
        while len(live) and probs:
            elapsed[live] += draw_pairs(len(live)) + purify
            fail = rng.random(len(live)) >= np.take(probs, progress[live])
            retry = live[fail]
            progress[live] += 1
            progress[retry] = 0
            elapsed[retry] += draw_pairs(len(retry))
            live = live[progress[live] < len(probs)]
        pool = elapsed
        yield float(pool.mean())


PAPER = {"A": ((1.58e9, .0388), (9.01e12, .298)), "B": ((329, .0134), (4118, .103)),
         "C": ((7, .77), (10, 15.69))}


def table():
    trace, comparisons, draws = [], [], []
    for scheme, refs in PAPER.items():
        for shape in "WBCD":
            rows = list(levels(scheme, shape))
            trace.extend(rows)
            samples = []
            if scheme == "C" and len(rows) >= 7 and rows[6]["steps"] is not None:
                for seed in range(1226, 1242):
                    result = list(simulate(rows, seed, 20000))
                    printed = list(simulate(rows, seed, 20000, offset=1))
                    draws.append(dict(shape=shape, seed=seed, count=20000, t128=result[6], t1024=result[9] if len(result) == 10 else None,
                                      eq27_128=printed[6], eq27_1024=printed[9] if len(printed) == 10 else None))
                    samples.append(result)
            for m, (reference, seconds) in zip((7, 10), refs):
                r = rows[m-1] if len(rows) >= m and rows[m-1]["steps"] is not None else None
                resource = m if scheme == "C" else r["R"] if r else None
                t, se = None, None
                if r is not None:
                    t = r["seconds"]
                    if scheme == "C":
                        group = np.asarray(samples)[:, m-1]
                        t, se = float(group.mean()), float(group.std(ddof=1)/math.sqrt(len(group)))
                comparisons.append(dict(scheme=scheme, shape=shape, N=2**m, paper_R=reference, R=resource,
                                        delta_R=resource-reference if resource else None,
                                        R_ok=resource is not None and abs(resource/reference-1) <= .02,
                                        paper_s=seconds, seconds=t, delta_s=t-seconds if t else None,
                                        se=se, t_ok=t is not None and abs(t/seconds-1) <= .15))
    return trace, comparisons, draws


def polylines(folder, name):
    text = (folder / (name+".eps")).read_text(encoding="latin1")
    for path in re.findall(r"^([\d.]+ [\d.]+ m\n(?:[\d.]+ [\d.]+ [Ll]\n)+)", text, re.M):
        yield np.array([line.split()[:2] for line in path.splitlines()], float)


def forward(folder, name):
    for path in polylines(folder, name):
        if len(path) >= 10:
            assert np.allclose(path, path[::-1], rtol=0, atol=.001)
            yield path[:len(path)//2+1]


def references(folder):
    # Figs. 4, 7 and 8 share the same CorelDRAW frame, with different axis labels.
    for name, fig, start, curves in [
            ("BenOxf1", 4, .65, ["A", "B"]), ("Ibk1", 7, .65, ["C"]*5),
            ("IbkOxf1", 8, .70, ["C", "B"])]:
        for idx, (path, s) in enumerate(zip(forward(folder, name), curves, strict=True)):
            p = {4:.99, 7:.96+idx*.01, 8:.96}[fig]
            for j, (xx, yy) in enumerate(path):
                assert abs(xx - (92.808 + j*446.328/(len(path)-1))) < .16
                x = {4:j, 7:j/20, 8:(70+j)/100}[fig]
                yield fig, s, p, x, float(start + (yy-227.592)*(1-start)/352.08), False
    # Fig. 5 has double-painted semicircles and pairs of diagonal strokes.
    lines = list(polylines(folder, "BenOxf3"))
    dots = [path for path in lines if len(path) == 6]
    crosses = lines[-244:]
    assert len(dots) == 380 and all(len(path) == 3 for path in crosses)
    for s, markers in [("B", dots), ("A", crosses)]:
        for i in range(0, len(markers), 2):
            a, b = markers[i:i+2]
            if s == "B":
                assert np.array_equal(a, b)
                xx, yy = a[2, 0], a[0, 1]
                upper = i < 192
            else:
                xx, yy = (a[0]+a[1])/2
                if i == 242:  # clipped lower-right cross, use intersection of the two strokes
                    xx, yy = a[0] + (a[1]-a[0])*np.linalg.solve(
                        np.column_stack([a[1]-a[0], b[0]-b[1]]), b[0]-a[0])[0]
                else:
                    assert np.allclose((b[0]+b[1])/2, [xx, yy], atol=.15)
                upper = i < 122
            j = round((xx-101.736)*100/446.328)
            assert abs(xx-101.736-j*4.46328) < .16
            yield 5, s + ("+" if upper else "-"), (94500+55*j)/100000, j, float(.5+(yy-230.616)/704.16), False
    # Fig. 12 is an embedded gnuplot graph, relative coordinates in 1/20 pt.
    text = (folder/"FIGpuriloop.eps").read_text(encoding="latin1")
    for i, s in enumerate(["A", "swap"]):
        block = text.split(f"\nLT{i}\n")[1].split("\nLT")[0]
        coords = np.cumsum([line.split()[:2] for line in block.splitlines()], axis=0, dtype=int)
        assert len(coords) == 100
        for j, (xx, yy) in enumerate(coords):
            assert abs(xx-1056-5817*j/99) < .51
            yield 12, s, .97, .25+.75*j/99, float(.25+.75*(yy-331)/4598), False
    for name, fig, x0, x1, y0, y1, top, errors in [
            ("BenRes", 13, 84.85143, 531.17943, 225.59187, 577.67187, 100, [.005]*2),
            ("Resources", 14, 91.8, 538.2, 226.728, 578.664, 15, [.01,.0075,.005,.0025,0])]:
        for i, (path, err) in enumerate(zip(forward(folder, name), errors, strict=True)):
            for xx, yy in path:
                x = .8+.2*(xx-x0)/(x1-x0)
                yield fig, "A" if (fig, i) == (13, 0) else "B", 1-err, float(x), float((yy-y0)*top/(y1-y0)), bool(yy == y1)


def minimum_b(p):
    """Threshold for a Werner input to enter B's upper basin."""
    lo, hi = .5, 1.
    for _ in range(36):
        mid = (lo+hi)/2
        if fixed(initial(mid), p, False) > .5:
            hi = mid
        else:
            lo = mid
    return hi


def faithful(fig, s, p, x):
    if fig == 4:
        state = initial(.7)
        for _ in range(int(x)):
            state = initial(dur_eq9(state[0], p, p)[0]) if s == "A" else step(state, state, p)[0]
        return state[0]
    if fig == 5:
        if s[0] == "A":
            return dur_fixed_points(p, p)[int(s[1] == "+")]
        return fixed(initial(1), p, False) if s == "B+" else minimum_b(p)
    if fig == 7:
        return fixed((.7, .15*(1-x), .15*(1-x), .30*x), p, True)
    if fig == 8:
        return fixed(initial(x, "C"), p, s == "C")
    if fig == 12:
        return dur_eq9(x, p, 1.)[0] if s == "A" else .25+.75*p**2*((4*x-1)/3)**3
    _, probs = loop(initial(x), x, p, s)
    return math.prod(2/v for v in probs) if probs is not None else None


def compare_figures(refs):
    rows = []
    for fig, s, p, x, y, clipped in refs:
        v = faithful(fig, s, p, x)
        delta = v-y if v is not None else None
        # Fig. 12: embedded gnuplot -> xfig -> EPS points before TeX scaling.
        scale = {4:352.08/.35, 7:352.08/.35, 8:352.08/.30, 12:4598/.75*.050*37.202381*.060}.get(fig)
        tolerance = 1/scale if scale else y*(.001 if fig == 5 else .02)
        alt = None
        if fig == 5 and s.endswith("-"):
            alt = math.ceil((v-1e-10)*200)/200  # first successful grid value, incl. p=1 limit
        if fig == 8 and s == "C":
            alt = fixed(initial(x, "D"), p, True)
        if fig == 12:
            alt = faithful(fig, s, math.sqrt(.95), x)
        rows.append(dict(figure=fig, scheme=s, p=float(p), x=float(x), paper=y, value=v, delta=delta,
                         clipped=clipped, ok=not clipped and delta is not None and abs(delta) <= tolerance,
                         delta_pt=delta*scale if scale else None, alternative=alt,
                         alternative_ok=abs(alt-y) <= tolerance if alt is not None else None))
    return rows


def summary(rows):
    result = {}
    for k in sorted({(r["figure"], r["scheme"]) for r in rows}):
        group = [r for r in rows if (r["figure"], r["scheme"]) == k and not r["clipped"]]
        curr = dict(pass_count=sum(r["ok"] for r in group), points=len(group),
                    max_error=max(abs(r["delta"]) for r in group if r["delta"] is not None))
        if group[0]["delta_pt"] is not None:
            curr["max_pt"] = max(abs(r["delta_pt"]) for r in group)
        if group[0]["alternative"] is not None:
            curr["alternate_pass"] = sum(r["alternative_ok"] for r in group)
            curr["alternate_max_error"] = max(abs(r["alternative"]-r["paper"]) for r in group)
        result[f"{k[0]}_{k[1]}"] = curr
    return result


def shape_grid(n=200):
    """Diagnostic only: all Bell error splits in units of 0.04/n."""
    i, j = np.triu_indices(n+1)
    errors = np.array([i, j-i, n-j])*(.04/n)
    state = np.array([np.full(len(i), .96), *errors])
    resource = np.ones(len(i))
    result = []
    for m in range(1, 11):
        state = np.array(connect(state, .995))
        for _ in range(500):
            active = state[0] < .96
            if not np.any(active):
                break
            nxt, prob = step(state[:, active], state[:, active], .995)
            state[:, active] = nxt
            resource[active] *= 2/prob
        assert np.all(state[0] >= .96)
        if m in (7, 10):
            best = np.argmin(resource)
            target = PAPER["B"][int(m == 10)][0]
            result.append(dict(N=2**m, count=len(i), min_R=float(resource[best]),
                               shape_BCD=errors[:, best].tolist(),
                               within=int(np.count_nonzero(abs(resource/target-1) <= .02))))
    return result


BASE = Path(__file__).resolve().parents[1]/"results/dur-loops-20261226"


def write_rows(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def close_example(p, f=.87):
    """Fig. 12, L=3 and ideal readout. Stop on return to the original fidelity."""
    connected = faithful(12, "swap", p, f)
    value = connected
    for k in range(501):
        if value >= f or k == 500:
            return dict(p2=p, F=f, connected=connected, steps=k, returned=value >= f,
                        final=value, interval=dur_fixed_points(p, 1))
        value = dur_eq9(value, p, 1)[0]


def working_region():
    data = []
    for k in range(800, 981):
        f = k / 1000
        costs_ab = []
        for scheme in "AB":
            _, probs = loop(initial(f), f, .995, scheme)
            costs_ab.append(math.prod(2/t for t in probs) if probs is not None else None)
        data.append(dict(f=f, A=costs_ab[0], B=costs_ab[1]))
    return data


def run(output, folder=None):
    output.parent.mkdir(exist_ok=True, parents=True)
    if folder:
        refs = list(references(folder))
    else:
        with (BASE/"curves.csv").open() as file:
            refs = [(int(r["figure"]), r["scheme"], float(r["p"]), float(r["x"]),
                     float(r["paper"]), r["clipped"] == "True") for r in csv.DictReader(file)]
    rows = compare_figures(refs)
    trace, comparisons, draws = table()
    for name, data in [("curves", rows), ("levels", trace), ("table", comparisons), ("samples", draws)]:
        write_rows(output.with_name(name+".csv"), data)
    below = [r for r in rows if r["figure"] == 14 and r["x"] < 1 and r["paper"] < 2]
    region = working_region()
    write_rows(output.with_name("working.csv"), region)
    metrics = dict(examples=[close_example(p) for p in (.95, .97, math.sqrt(.95))],
                   region_B_cheaper=sum(r["B"] < r["A"] for r in region), source="quant-ph/9808065v1", paper_reproduced=False, curves=summary(rows),
                   clipped=sum(r["clipped"] for r in rows), below_two=len(below),
                   below_even_with_tolerance=sum(1.02*r["paper"] < 2 for r in below),
                   shape_scan_B=shape_grid(), table=[r for r in comparisons if r["shape"] == "W"])
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--eps", type=Path, help="Directory of original arXiv figure files")
    args = parser.parse_args()
    run(args.output, args.eps)
