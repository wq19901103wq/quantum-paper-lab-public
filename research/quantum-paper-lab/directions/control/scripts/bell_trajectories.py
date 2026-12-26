"""Bell trajectories in Macchiavello, quant-ph/9807074v1."""
import argparse
from collections import Counter
import csv
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
import json
from pathlib import Path
import re
import tarfile

import numpy as np
import macchiavello_qpa_convergence as old

BASE = Path(__file__).resolve().parents[1] / 'results/bell-trajectories-20261226'
PUBLISHED = (57, 41, 1, 1)


def step(state):
    """Arithmetic in the input type, including exact rational boundary states."""
    a, b, c, d = state
    p = (a+b)**2 + (c+d)**2
    return ((a*a+b*b)/p, 2*c*d/p, (c*c+d*d)/p, 2*a*b/p)


def value(state):
    a, b, _, _ = state
    return (2*a-1)*(1-2*b)


def circuit(weights):
    """Opposite Rx rotations. Measure the target in each Bell product component."""
    rx = np.array([[1, 1j], [1j, 1]])/np.sqrt(2)
    bell = np.column_stack(list(old.BELL.values()))
    rotated = np.kron(rx, rx.conj()) @ bell
    pairs = np.kron(rotated, rotated)
    joint = np.zeros(4)
    for target in (0, 3):
        # Bilateral XOR implies target_in = target_measured XOR control.
        surviving = pairs[[4*j+(target ^ j) for j in range(4)]]
        joint += np.abs(bell.T @ surviving)**2 @ np.kron(weights, weights)
    return joint/joint.sum(), joint.sum()


def read_eps(path):
    with tarfile.open(path) as archive:
        data = archive.extractfile("fig1proof.eps").read().decode("ascii")
    # PGPLOT writes a rectangular frame and the coordinates of each marker origin.
    rect = re.search(r"(\d+) 0 (\d+) (\d+) L 0 (\d+) C -\1 0 C 0 -\4 C", data)
    width, x0, y0, height = map(int, rect.groups())
    marks = re.findall(r"(\d+) (\d+) M(17|18)\b", data)
    return [dict(series="a" if kind == "17" else "f", x=int(x), y=int(y),
                 x0=x0, y0=y0, width=width, height=height) for x, y, kind in marks]


def trajectory(initial, markers):
    points = {}
    state = tuple(x/100 for x in initial)
    for i in range(11):
        points[i] = state[0], value(state)
        state = step(state)
    rows = []
    for m in markers:
        t = (m["x"]-m["x0"])*10/m["width"]
        original = (m["y"]-m["y0"])/m["height"]
        calc = points[round(t)][m["series"] == "f"]
        dx, dy = (round(t)-t)*m["width"]/10, (calc-original)*m["height"]
        rows.append(dict(step=round(t), series=m["series"], original=original, calc=calc,
                         delta=calc-original, dx=dx, dy=dy, within=bool(max(abs(dx), abs(dy)) <= 1)))
    return rows


def simplex(n):
    for a in range(n+1):
        for b in range(n-a+1):
            for c in range(n-a-b+1):
                yield a, b, c, n-a-b-c


def infer(markers):
    first = {m["series"]: m for m in markers if m["x"] == m["x0"]}
    for w in simplex(100):
        pair = (w[0]/100, (2*w[0]-100)*(100-2*w[1])/10000)
        if all(abs(v*first[k]["height"]+first[k]["y0"]-first[k]["y"]) <= 1
               for k, v in zip(("a", "f"), pair)):
            yield w

def grid(n=40):
    counts, rounds = Counter(missed_target=0), Counter()
    for integers in simplex(n):
        w = tuple(F(x, n) for x in integers)
        z = step(w)
        a, b, c, d = w
        p = (a+b)**2+(c+d)**2
        assert sum(z) == 1
        assert p*(1-2*z[0]) == (2*a-1)*(2*b-1)
        assert p*(1-2*z[1]) == 2*(c*c+d*d)-2*(c+d)+1
        if 2*max(integers) < n:
            counts["below"] += 1
            counts["crossed"] += int(2*max(z) >= 1)
        elif 2*max(integers) == n:
            counts["boundary"] += 1
            counts["left_boundary"] += int(2*max(z) != 1)
        else:
            idx = integers.index(max(integers))
            name = "abcd"[idx]
            counts[name] += 1
            if idx == 0:
                counts["decreased_a"] += int(z[0] < a)
                counts["flat_f"] += int(value(z) == value(w))
                counts["decreased_f"] += int(value(z) < value(w))
                counts["not_strict_two_steps_excluding_fixed"] += int(
                    a != 1 and value(step(z)) <= value(w))
                s = c+d
                g = 2*s**4 - 4*s**3 + 4*s**2 - s - c*c - d*d
                assert (g == 0) == (s == 0) == (value(z) == value(w))
                assert g <= 0
            target = 0 if idx < 2 else 2
            state = tuple(float(x) for x in w)
            for i in range(4097):
                if sum(x for j, x in enumerate(state) if j != target) <= 1e-12:
                    rounds[name, i] += 1
                    break
                if i < 4096:
                    state = step(state)
            else:
                counts["missed_target"] += 1
    return counts, [dict(dominant=k, step=t, count=v) for (k, t), v in sorted(rounds.items())]


def stationary():
    with localcontext() as ctx:
        ctx.prec = 55
        low, high = D(0), D("0.5")
        for _ in range(165):
            y = (low+high)/2
            if 8*y**3 - 12*y**2 + 7*y - 1 < 0:
                low = y
            else:
                high = y
        return dict(y=str(y), delta=str(y-D("0.205122")), dxx=-1, dyy=str(24*y*y-24*y+7))


def compare_circuits():
    rng = np.random.default_rng(2026)
    diff = 0.
    for _ in range(100):
        w = rng.dirichlet(np.ones(4))
        expected, p = old.qpa_map(w)
        out, rate = circuit(w)
        diff = max(diff, abs(p-rate), np.max(np.abs(out-expected)))
    return diff


def plot(rows, path):
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(10, 4.3), layout="constrained", sharey=True)
    for ax, key, title in zip(axs, ("published", "55-42-1-2"),
                              ("Caption (0.57, 0.41, 0.01, 0.01)", "Inferred (0.55, 0.42, 0.01, 0.02)")):
        for name, color, style in (("a", "#174e87", "o"), ("f", "#b64717", "*")):
            s = [r for r in rows if r["case"] == key and r["series"] == name]
            ax.plot([r["original"] for r in s], style, color=color, ms=8, mfc="none", label=f"Fig. 1  {name}")
            ax.plot([r["calc"] for r in s], "-", color=color, label=f"Calculated  {name}")
        ax.set(title=title, xlabel="Iteration", xticks=range(11))
        ax.grid(alpha=.2)
    axs[0].legend(fontsize=8, loc="upper left")
    axs[0].set_ylabel("Bell weight a and function f")
    fig.savefig(path, dpi=155)
    plt.close(fig)


def write_csv(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(output, source=None, draw=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    if source:
        markers = read_eps(source)
        write_csv(output.with_name("vertices.csv"), markers)
    else:
        with (BASE/"vertices.csv").open() as f:
            markers = [{k: v if k == "series" else int(v) for k, v in row.items()} for row in csv.DictReader(f)]
    cases = {"published": PUBLISHED}
    cases.update({"-".join(map(str, u)): u for u in infer(markers)})
    rows, stats = [], {}
    for key, initial in cases.items():
        series = trajectory(initial, markers)
        stats[key] = {}
        for curve in ("a", "f"):
            points = [r for r in series if r["series"] == curve]
            assert [r["step"] for r in points] == list(range(11))
            stats[key][curve] = dict(within=sum(r["within"] for r in points),
                                     max_abs=max(abs(r["delta"]) for r in points),
                                     max_units=max(abs(r["dy"]) for r in points),
                                     decreases=np.flatnonzero(np.diff([r["calc"] for r in points]) < 0).tolist(),
                                     smallest_step=np.min(np.diff([r["calc"] for r in points])))
        rows.extend(dict(case=key, **r) for r in series)
    counts, rounds = grid()
    write_csv(output.with_name("curves.csv"), rows)
    write_csv(output.with_name("rounds.csv"), rounds)
    edge = (F(3, 4), F(1, 4), F(0), F(0))
    result = dict(paper_id="arxiv:quant-ph/9807074", grid=counts, root=stationary(),
                  max_map_difference=compare_circuits(), series=stats,
                  max_x_units=max(abs(r["dx"]) for r in rows),
                  equal_edge_f=[str(value(w)) for w in (edge, step(edge), step(step(edge)))])
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    if draw:
        plot(rows, output.with_name("comparison.png"))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--source", help="quant-ph/9807074v1 source archive")
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    print(run(args.output, args.source, args.plot)["grid"])
