"""Exact syndrome-conditioned coherent information for depolarizing cat codes.

The rate calculation does not use the reference values. Rates are
achievable lower bounds, not evaluations of the unknown quantum capacity.
"""
import argparse
import bisect
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path


def entropy(p):
    return -math.fsum(x * math.log2(x) for x in p if x > 0)


def hashing(f):
    if not 0 <= f <= 1:
        raise ValueError('F must lie in [0,1]')
    return 1 - entropy([f] + [(1-f)/3] * 3)


def cat_flags(n, f):
    """Return (multiplicity, joint P(s,L)) by syndrome weight.

    L is indexed 2*x+z. Choose x_0 as logical X and parity(z) as
    logical Z, with syndrome x_i XOR x_0. No decoding/postselection.
    """
    if n < 1 or not isinstance(n, int) or not 0 <= f <= 1:
        raise ValueError('positive integer n and F in [0,1] required')
    q = (1-f)/3
    flags = []
    for w in range(n):
        vals = []
        for k in (w, n-w):
            total = (f+q)**(n-k) * (2*q)**k
            contrast = (f-q)**n if k == 0 else 0.0
            vals.extend(((total+contrast)/2, (total-contrast)/2))
        flags.append((math.comb(n-1, w), tuple(vals)))
    return flags


def conditional_information(flags):
    # Each flag's four masses are joint, not normalized conditionals.
    # Evaluate directly to avoid cancellation of large joint entropies.
    terms = []
    for multiplicity, p in flags:
        s = math.fsum(p)
        if s:
            terms.append(multiplicity * (s - s*entropy([v/s for v in p])))
    return math.fsum(terms)


def single_rate(n, f):
    return conditional_information(cat_flags(n, f))/n


def two_flags(inner, outer, f):
    """Exact two-level cat, with a Hadamard between the two levels.

    Permutations of flagged inner channels leave the outer summed entropy
    invariant; multiset weights replace ordered flag tuples exactly. All
    inner syndromes remain visible to the outer hashing code.
    """
    if outer < 1 or not isinstance(outer, int):
        raise ValueError('positive integer outer required')
    base = cat_flags(inner, f)
    for indices in itertools.combinations_with_replacement(range(inner), outer):
        counts = [indices.count(i) for i in range(inner)]
        mult = math.factorial(outer)
        for i, count in enumerate(counts):
            mult //= math.factorial(count)
        # Swap X and Z: (00,01,10,11) -> (00,10,01,11).
        channels = []
        for i in indices:
            m, p = base[i]
            mult *= m
            channels.append((p[0], p[2], p[1], p[3]))
        for bits in itertools.product((0, 1), repeat=outer-1):
            pattern = (0,) + bits
            vals = []
            for logical_x in (0, 1):
                total = contrast = 1.0
                for channel, bit in zip(channels, pattern):
                    x = bit ^ logical_x
                    a, b = channel[2*x:2*x+2]
                    total *= a+b
                    contrast *= a-b
                vals.extend(((total+contrast)/2, (total-contrast)/2))
            yield mult, tuple(vals)


def two_rate(inner, outer, f):
    return conditional_information(two_flags(inner, outer, f))/(inner*outer)


def threshold(rate):
    lo, hi = 0.75, 1.0
    if not rate(lo) < 0 < rate(hi):
        raise ValueError('root not bracketed')
    for _ in range(44):
        mid = (lo+hi)/2
        if rate(mid) > 0:
            hi = mid
        else:
            lo = mid
    return (lo+hi)/2


def calculate():
    methods = [('hashing', hashing)]
    methods += [(f'cat_{n}', lambda f, n=n: single_rate(n, f)) for n in range(1, 41)]
    methods += [(f'cat_{n}x{m}', lambda f, n=n, m=m: two_rate(n, m, f))
                for n, m in ((3, 3), (3, 5), (5, 3), (5, 5))]
    rows = []
    for name, rate in methods:
        rows.append(dict(method=name, metric='critical_fidelity', fidelity=None,
                         calculated=threshold(rate)))
        for f in (0.81, 0.82, 0.85, 0.90):
            r = rate(f)
            rows.append(dict(method=name, metric='coherent_information_rate',
                             fidelity=f, calculated=r, achievable_rate=max(0, r)))
    def asymptotic(f):
        g = (1-f)/3
        return (f-g)**2/(f+g) - math.sqrt(8*g*(f+g))

    rows.append(dict(method='cat_inf', metric='critical_fidelity', fidelity=None,
                     calculated=threshold(asymptotic)))
    src = read(BASE/'reference.csv', 'fdb3a789f22cb5c16f0df75bc87d3683b157bd49e263f4ebd7873c17c16ab53c')
    refs = {r['method']: r for r in csv.DictReader(src)}
    for row in rows:
        row.update(paper=None, delta=None, tolerance=None, passed=None,
                   status='supplementary', source=None)
        if row['metric'] == 'critical_fidelity' and row['method'] in refs:
            ref = refs[row['method']]
            paper = float(ref['paper'])
            delta = row['calculated'] - paper
            row.update(paper=paper, delta=delta, tolerance=5e-6, passed=abs(delta) <= 5e-6,
                       status='compared', source=ref['source'])
    critical = [r for r in rows if r['metric'] == 'critical_fidelity']
    best = min(critical, key=lambda r: r['calculated'])
    return dict(paper='quant-ph/9706061', paper_version='v3',
                source_url='https://arxiv.org/abs/quant-ph/9706061v3',
                thresholds_passed=sum(r['passed'] is True for r in rows),
                training_steps=0,
                model='P(I)=F; P(X)=P(Y)=P(Z)=(1-F)/3; all syndromes retained',
                units='qubits per physical channel use', root_iterations=44,
                best_tested_candidate=best['method'],
                best_tested_critical_fidelity=best['calculated'], comparisons=rows)


def write_results(output, result):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    (output/'metrics.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    fields = ['method', 'metric', 'fidelity', 'paper', 'calculated', 'delta',
              'tolerance', 'passed', 'status', 'achievable_rate', 'source']
    with (output/'comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['comparisons'])


BASE = Path(__file__).resolve().parents[1]/"results/cat-capacity-20261214"
CHART = "efc5b1a8add79ab1d74567be91e34f4ae554901b6af2cf8e4814734005876b60"
POINTS = "3c6f732ebb74019795ed3b5faded10e14452794cb0d5c1a3bf9c9862fb281d47"
ARCHIVE = "d39ae677ba512ad744148b2fe4d99de1a5025bf94d7041a732b250c11370b6cd"
STROKES = "a75e372f9478d93bae37a2169b4250fcf2af2d9935eb43de5bcf60696f39b4dc"


def read(path, sha):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError(f"unexpected version of {path.name}")
    return raw.decode("latin1").splitlines()


def extract(folder):
    rows = []
    strokes = []
    lines = read(folder/"sschart.ps", CHART)
    # Windows PostScript uses solid strokes for odd p and filled dashes for even p.
    ends = [101, 527, 1469, 1952, 2985, 3478, 4490, 4975]
    for p, (start, end) in enumerate(zip(ends, ends[1:]), 1):
        seen = set()
        for i in range(start-1, end-1):
            parts = lines[i].split()
            if len(parts) != 3 or parts[-1] not in ("M", "L"):
                continue
            if p % 2:
                points = [tuple(map(float, parts[:2]))]
                # Before clipping, record every solid path start and the final endpoint.
                end_point = dict(method=f"cat_{p}", line=i+1, x=int(parts[0]), y=int(parts[1]))
                if parts[-1] == "M":
                    strokes.append(end_point)
            elif parts[-1] == "M":
                rect = [list(map(float, l.split()[:2])) for l in lines[i:i+4]]
                points = [tuple((a+b)/2 for a, b in zip(rect[k], rect[3-k])) for k in (0, 1)]
            else:
                continue
            for x, y in points:
                if 572 <= x <= 2033 and 601 <= y <= 2345 and (x, y) not in seen:
                    rows.append(dict(figure=8, method=f"cat_{p}", line=i+1, x=x, y=y))
                    seen.add((x, y))
        if p % 2:
            strokes.append(end_point)
    for i, line in enumerate(read(folder/"threshold.ps", POINTS), 1):
        if "25 25 0 360 DrawEllipse" in line or i in (111, 115):
            x, y = map(int, line.split()[1:3])
            name = {111: "hashing", 115: "cat_5x5"}.get(i)
            if not name:
                name = "cat_inf" if x == 9600 else f"cat_{(x-2400)//120}"
            rows.append(dict(figure=9, method=name, line=i, x=x, y=y))
    return rows, strokes


def table(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def curve_distance(p, x, y, root):
    """Project onto the graph in original PS coordinates, including steep segments."""
    from scipy.optimize import minimize_scalar
    def distance(px):
        f = .8095 + (px-572)*.0055/1461
        rate = single_rate(p, f)
        if rate <= 0:
            return math.inf
        py = 601 - (1+math.log10(rate))*1744/5
        return math.hypot(px-x, py-y)

    left = 572+(root-.8095)*1461/.0055
    result = minimize_scalar(distance, bounds=(left, 2033), method="bounded",
                             options={"xatol": 1e-9})
    if not result.success:
        raise ArithmeticError("projection failed")
    px = min(result.x, 2033, key=distance)
    f = .8095+(px-572)*.0055/1461
    return f, single_rate(p, f), distance(px)


def figures(vertices, result):
    roots = {r["method"]: r["calculated"] for r in result["comparisons"]
             if r["metric"] == "critical_fidelity"}
    rows = []
    for v in vertices:
        method = v["method"]
        x, y = float(v["x"]), float(v["y"])
        if int(v["figure"]) == 8:
            f = .8095+(x-572)*.0055/1461
            ref = 10**(-1-(y-601)*5/1744)
            projected, calc, distance = curve_distance(int(method[4:]), x, y, roots[method])
            tol = 2.
        else:
            projected = f = None
            ref = .809+(7200-y)/600000
            calc = roots[method]
            distance = abs(calc-ref)*600000
            tol = {"hashing": 3.75, "cat_5x5": 7.5}.get(method, 25.)
        rows.append(dict(figure=int(v["figure"]), method=method, line=int(v["line"]),
                         paper_f=f, paper=ref, projected_f=projected, calculated=calc,
                         delta=calc-ref, distance_ps=distance, tolerance_ps=tol, passed=distance <= tol))
    summary = {}
    keys = [f"cat_{p}" for p in range(1, 8)]+["thresholds"]
    for key in keys:
        group = [r for r in rows if (r["figure"] == 9 if key == "thresholds"
                                     else r["figure"] == 8 and r["method"] == key)]
        summary[key] = dict(count=len(group), passed=sum(bool(r["passed"]) for r in group),
                            worst=max(group, key=lambda r: r["distance_ps"]))
    if [g["count"] for g in summary.values()] != [100, 262, 108, 289, 111, 285, 104, 43]:
        raise ValueError("incomplete paper figure")
    result["figures"] = summary
    result["paper_reproduced"] = (result["thresholds_passed"] == 19
        and result["best_tested_candidate"] == "cat_5x5"
        and all(g["count"] == g["passed"] for g in summary.values()))
    return rows


def sample_grid(p):
    """Hypothesis for Fig. 8 only. The off-frame point is a plotting convention."""
    positive = [(i/10000, rate) for i in range(8095, 8151)
                if (rate := single_rate(p, i/10000)) > 0]
    return [(positive[0][0] - .0001, 1e-54)] + positive


def polyline_distance(x, y, points):
    def segment(a, b):
        dx, dy = b[0]-a[0], b[1]-a[1]
        u, v = x-a[0], y-a[1]
        t = max(0, min(1, (u*dx + v*dy)/(dx*dx + dy*dy)))
        return math.hypot(u-t*dx, v-t*dy)
    return min(segment(a, b) for a, b in itertools.pairwise(points))


def sampling_diagnostic(vertices, rows, strokes, result):
    """Compare rendering hypotheses separately from the continuous-curve test."""
    details, summary = [], {}
    for p in range(1, 8):
        method = f"cat_{p}"
        grid = sample_grid(p)
        points = [(572+(f-.8095)*1461/.0055, 601-(1+math.log10(r))*1744/5)
                  for f, r in grid]
        rates = [r for _, r in grid[1:4]]
        stats = dict(first_positive_f=grid[1][0], rate_boundaries=rates,
                     counts=[0]*4, outside_curve=[0]*4, outside_polyline=[0]*4,
                     curve_only_outside=0, polyline_only_outside=0)
        if p % 2:
            anchors = [s for s in strokes if s["method"] == method]
            distances = [math.hypot(float(s["x"])-x, float(s["y"])-y)
                         for s, (x, y) in zip(anchors, points, strict=True)]
            stats.update(off_frame_distance_ps=distances[0], positive_anchors=len(distances)-1,
                         positive_anchors_within_2=sum(d <= 2 for d in distances[1:]),
                         max_positive_distance_ps=max(distances[1:]))
        for v, r in zip(vertices, rows, strict=True):
            if r["figure"] != 8 or r["method"] != method:
                continue
            band = bisect.bisect_right(rates, r["paper"])
            d = polyline_distance(float(v["x"]), float(v["y"]), points)
            outside = d > r["tolerance_ps"]
            stats["counts"][band] += 1
            stats["outside_curve"][band] += not r["passed"]
            stats["outside_polyline"][band] += outside
            stats["curve_only_outside"] += not r["passed"] and not outside
            stats["polyline_only_outside"] += r["passed"] and outside
            details.append(dict(method=method, line=r["line"], x=v["x"], y=v["y"],
                                band=band, curve_distance_ps=r["distance_ps"],
                                polyline_distance_ps=d, tolerance_ps=r["tolerance_ps"]))
        summary[method] = stats
    result["sampling_diagnostic"] = summary
    return details


def plot(rows, result, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    roots = {r["method"]: r["calculated"] for r in result["comparisons"]
             if r["metric"] == "critical_fidelity"}
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 4.8), layout="constrained")
    for p in range(1, 8):
        key = f"cat_{p}"
        trace = [r for r in rows if r["figure"] == 8 and r["method"] == key]
        f = roots[key] + np.geomspace(1e-8, .815-roots[key], 300)
        left.plot(f, [single_rate(p, x) for x in f], label=f"p = {p}", color=f"C{p-1}")
        left.scatter([r["paper_f"] for r in trace], [r["paper"] for r in trace],
                     facecolors="none", edgecolors=f"C{p-1}", s=9, lw=.5)
    left.set(yscale="log", ylim=(1e-6, .1), xlim=(.8095, .815), xlabel="Fidelity F",
             ylabel="Qubits per channel use", title="Fig. 8    Curves and paper vertices (rings)")
    left.legend(ncol=3, frameon=False, fontsize=8, loc="upper left")
    points = {r["method"]: r for r in rows if r["figure"] == 9}
    for start, label in ((1, "Odd"), (2, "Even")):
        p = list(range(start, 41, 2))
        right.plot(p, [roots[f"cat_{i}"] for i in p], label=label)
    right.scatter(range(1, 41), [points[f"cat_{i}"]["paper"] for i in range(1, 41)],
                  label="Paper", s=22, facecolors="none", edgecolors="black", lw=.8)
    for i, (key, label) in enumerate((("hashing", "Hashing"), ("cat_5x5", "5 × 5"))):
        right.axhline(roots[key], ls="--", label=label, color=f"C{i+2}")
    right.set(title="Fig. 9    Finite blocks", xlabel="Block size p", ylabel="Critical fidelity")
    right.legend(frameon=False, fontsize=8, ncol=2)
    for ax in (left, right):
        ax.grid(alpha=.18)
    fig.savefig(path, dpi=145)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), layout="constrained")
    for ax, p in zip(axes, (1, 4)):
        key = f"cat_{p}"
        trace = [r for r in rows if r["figure"] == 8 and r["method"] == key]
        grid = sample_grid(p)
        f = roots[key] + np.geomspace(1e-8, grid[4][0]-roots[key], 300)
        ax.plot(f, [single_rate(p, x) for x in f], lw=2, color="#176189", label="Continuous rate")
        ax.plot(*zip(*grid[:5]), "--", color="#c35219", lw=1.7, label="Log-linear segments")
        ax.scatter([r["paper_f"] for r in trace], [r["paper"] for r in trace],
                   s=17, lw=.8, facecolors="none", edgecolors="#252d34", zorder=3,
                   label="Paper vertices" if p == 1 else "Paper dash endpoints")
        ax.axhline(grid[1][1], color="#567753", lw=1.2, ls=":", label="First positive sample")
        ax.set(yscale="log", ylim=(1e-6, grid[4][1]*1.4), xlabel="Fidelity F",
               ylabel="Qubits per channel use", title=f"Fig. 8    p = {p}")
        ax.set_xticks([f for f, _ in grid[:5]])
        ax.ticklabel_format(axis="x", style="plain", useOffset=False)
        ax.set_xlim(roots[key]-.000025, grid[4][0]+.00001)
        ax.grid(alpha=.15)
        ax.legend(loc="lower right", frameon=False, fontsize=9)
    fig.savefig(path.with_name("sampling.png"), dpi=145)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="output directory")
    parser.add_argument("--source", type=Path, help="unpacked arXiv v3 source")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.source:
        vertices, strokes = extract(args.source)
        table(args.output/"vertices.csv", vertices)
        table(args.output/"strokes.csv", strokes)
    else:
        vertices = list(csv.DictReader(read(BASE/"vertices.csv", ARCHIVE)))
        strokes = list(csv.DictReader(read(BASE/"strokes.csv", STROKES)))
    result = calculate()
    rows = figures(vertices, result)
    table(args.output/"figures.csv", rows)
    table(args.output/"sampling.csv", sampling_diagnostic(vertices, rows, strokes, result))
    write_results(args.output, result)
    plot(rows, result, args.output/"capacity.png")


if __name__ == "__main__":
    main()
