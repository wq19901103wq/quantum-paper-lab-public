"""Haah et al., Quantum 1, 31. Uniform-angle trajectories for Fig. 5.1."""
import argparse
from collections import Counter
import csv
from functools import lru_cache, reduce
from itertools import combinations
import json
import math
from pathlib import Path
import subprocess
import tarfile
import xml.etree.ElementTree as ET

import numpy as np

import hhpw_protocols as old

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/hhpw-circuits-20261226"
LABELS = (4, 7, 15, 16, 17, 20, 21, 22, 23)
SEED, SAMPLES = 20261226, 20000
RING = ((1, 2), (3, 4), (5, 0))
OUTER = tuple(combinations(range(4), 3))
T = np.array([[np.cos(np.pi/8), -np.sin(np.pi/8)],
              [np.sin(np.pi/8), np.cos(np.pi/8)]])
I = np.eye(2)
X, Z = I[::-1], np.diag([1., -1.])
H = (X + Z)/np.sqrt(2)


def original(source):
    """Cubic Bezier endpoints, not handles or samples of the fitted power law."""
    with tarfile.open(source) as archive:
        data = archive.extractfile("figures/runs.pdf").read()
    svg = subprocess.check_output(["pdftocairo", "-svg", "-", "-"], input=data)
    paths = [p for p in ET.fromstring(svg).iter() if p.tag.endswith("path")
             and p.get("stroke", "none") != "none"]

    def coords(p):
        a, b, c, d, e, f = map(float, p.get("transform")[7:-1].split(","))
        pts = np.array([float(t) for t in p.get("d").split() if t[0] in "-0123456789"]).reshape(-1, 2)
        return pts @ [[a, b], [c, d]] + [e, f]

    x, y = coords(paths[1])[:, 0], coords(paths[0])[:, 1]
    rows = []
    for label, path in zip(LABELS, paths[2:11]):
        points = coords(path)[::3]
        assert len(points) == 6 and path.get("d").count("C") == 5
        for j, (u, v) in enumerate(points):
            rows.append(dict(protocol=label, point=j, x_pt=u, y_pt=v, xmin=x.min(), xmax=x.max(),
                             ymin=y.min(), ymax=y.max()))
    return rows


def span(rows):
    words = [0]
    for row in rows:
        words += [w ^ row for w in words]
    return words


def dot(a, b):
    return (a & b).bit_count() & 1


def checks():
    """Physical supports of stabilizers and logical X/Z representatives."""
    gen = sum(1 << i for i in (11, 9, 7, 6, 5, 1, 0))
    golay = old.gf2_basis([gen ^ (gen << i) for i in range(1, 12)])
    # Any orthonormal triple in the quotient of the 21-qubit code suffices.
    s = old.CODE21
    basis = []
    for w in range(1, 1 << 21):
        if dot(w, w) and not any(dot(w, z) for z in s + basis):
            # Do not choose the characteristic class as the first vector.
            if not basis and w ^ ((1 << 21)-1) in span(s):
                continue
            basis.append(w)
            if len(basis) == 3:
                break
    h = old.HADAMARD16
    pairs = [h[i] & h[j] for i, j in ((1, 2), (3, 4), (1, 3), (2, 4), (1, 4), (2, 3))]
    return {4: (4, [15], [12, 6]), 7: (7, old.STEANE, [127]),
            16: (16, h, pairs), 17: (17, old.COLOR17, [(1 << 17)-1]),
            20: (16, h + [pairs[2], pairs[4]], pairs[:2]),
            21: (21, s, basis), 23: (23, golay, [(1 << 23)-1])}


CODES = checks()


@lru_cache(None)
def supports(label):
    n, s, logical = CODES[label]
    assert len(logical) == n - 2*len(old.gf2_basis(s))
    assert not any(dot(a, b) for a in s for b in s+logical)
    for i, a in enumerate(logical):
        for j, b in enumerate(logical):
            assert dot(a, b) == (j == (i if n % 2 else i ^ 1))
    return np.bitwise_xor.outer(span(logical), span(s))


def subset_products(a):
    """Compute every square-free product of at most 12 columns in each row."""
    vals = np.ones((1 << a.shape[1], len(a)))
    for j, col in enumerate(a.T):
        w = 1 << j
        np.multiply(vals[:w], col, out=vals[w:2*w])
    return vals


def projected(label, angles):
    """Project product rotations onto code space, retaining coherent signs.

    Angles are half-angles. Surviving J=XZ products are grouped by logical coset.
    A stabilizer J(s)=X(s)Z(s) acts as +I. Distinct normal logical generators
    commute and overlap evenly. Hyperbolic cross signs enter in bell_map.
    """
    n = angles.shape[1]
    mid = n//2
    masks = supports(label)
    a = np.tan(angles)
    lo, hi = subset_products(a[:, :mid]), subset_products(a[:, mid:])
    weights = lo[masks & ((1 << mid)-1)] * hi[masks >> mid]
    return weights.sum(axis=1).T * np.cos(angles).prod(axis=1, keepdims=True)


def parity(bits):
    return np.array([(-1)**int(i).bit_count() for i in bits])


def normal(state, angles, label, wires):
    """One logical parity measurement in the magic basis, including both control branches."""
    before, after = np.split(angles/2, 2, axis=1)
    plus, minus = projected(label, after+before), projected(label, after-before)
    indices = np.arange(state.shape[1])
    targets = sum(1 << i for i in wires)
    sign = parity(indices & targets)
    out = np.zeros_like(state)
    for k, (a, b) in enumerate(zip(plus.T, minus.T)):
        flip = sum(((k >> j) & 1) << wire for j, wire in enumerate(wires))
        out[:, indices ^ flip] += state * parity(indices & flip) * (a[:, None]+b[:, None]*sign)/2
    return out


def raw(angles):
    state = np.ones((len(angles), 1))
    for x in angles.T/2:
        state = np.hstack((state*np.cos(x[:, None]), state*np.sin(x[:, None])))
    return state


def tensor_states(states):
    return reduce(lambda a, b: (b[:, :, None]*a[:, None, :]).reshape(len(a), -1), states)


def bk15(angles):
    """15-to-1. Sum the 16 phases on each logical orbit (complement gives conjugate)."""
    linear = (np.arange(1, 16) >> np.arange(4)[:, None]) & 1
    orbit = ((np.arange(16)[:, None] >> np.arange(4)) & 1) @ linear % 2
    phase = (angles/2) @ (1-2*orbit).T
    return np.column_stack((np.cos(phase).mean(1), np.sin(phase).mean(1)))


@lru_cache(None)
def four_matrices():
    """Physical [[4,2,2]] encoding with the logical Paulis of Sec. 1.2.1."""
    def op(*ops):
        return reduce(np.kron, ops)

    x1, z1, x2, z2 = op(X, X, I, I), op(I, Z, Z, I), op(Z, Z, I, I), op(I, X, X, I)
    h1, h2 = (x1+z1)/np.sqrt(2), (x2+z2)/np.sqrt(2)
    eye = np.eye(16)
    q = (eye+op(X, X, X, X)) @ (eye+op(Z, Z, Z, Z))/4
    init = np.linalg.eigh(q @ (eye+h1) @ (eye+h2)/4)[1][:, -1]
    j1, j2 = x1 @ z1, x2 @ z2
    enc = np.column_stack((init, j1@init, j2@init, j2@j1@init))
    return enc, h1, op(H, H, H, H)


def rotate(state, angles):
    for j, x in enumerate(angles.T):
        v = state.reshape(len(state), -1, 2, 1 << j)
        c, s = np.cos(x)[:, None, None], np.sin(x)[:, None, None]
        a, b = v[:, :, 0].copy(), v[:, :, 1].copy()
        v[:, :, 0], v[:, :, 1] = c*a-s*b, s*a+c*b
    return state


def four(angles):
    enc, h1, swap = four_matrices()
    state = raw(angles[:, :2]) @ enc.T
    a, b, c, d = np.split(angles[:, 2:]/2, 4, axis=1)
    off = rotate(rotate(state.copy(), b+a) @ h1.T, d+c)
    on = rotate(rotate(state @ swap.T, b-a) @ h1.T @ swap.T, d-c)
    return ((off+on)/2) @ enc


@lru_cache(None)
def bell_map(k):
    """Each logical pair maps J(a), J(b), J(a+b) to XX, ZZ, -XX ZZ."""
    bell = np.array([[1, 0, 0, 1], [1, 0, 0, -1], [0, 1, 1, 0], [0, 1, -1, 0]])/np.sqrt(2)
    signs = np.array([[1, x, z, -x*z] for z in (1, -1) for x in (1, -1)])
    power = lambda m: reduce(np.kron, [m]*(k//2))
    return power(bell @ np.kron(T, T)), power(signs), power(np.array([1, 1, 1, -1]))


def hyperbolic(state, angles, label, pair):
    """Two controlled swaps with common ancilla. Bell basis diagonalizes each half."""
    k = len(CODES[label][2])
    basis, signs, swap = bell_map(k)
    wires = sum(RING, ()) if label == 16 else RING[pair]
    idle = sorted(set(range(6))-set(wires))
    idx = np.arange(64)
    perm = sum(((idx >> j) & 1) << i for j, i in enumerate((*wires, *idle)))
    v = state[:, perm].reshape(len(state), -1, 1 << k)
    middle = parity(np.arange(1 << k) & (1 << (2*pair if label == 16 else 0)))
    a, b, c, d = np.split(angles/2, 4, axis=1)
    result = np.zeros_like(v)
    for sign in (1, -1):
        def half(x, delta):
            diag = projected(label, delta) @ signs.T
            if sign < 0:
                diag *= swap
            return ((x @ basis.T)*diag[:, None, :]) @ basis
        result += half(half(v, b+sign*a)*middle, d+sign*c)/2
    out = np.empty_like(state)
    out[:, perm] = result.reshape(len(state), -1)
    return out


def circuit(label, angles):
    """Run one batch. Low-order bits index the earliest input states."""
    cur = 0

    def draw(k):
        nonlocal cur
        cur += k
        return angles[:, cur-k:cur]

    def steane():
        return normal(raw(draw(1)), draw(14), 7, [0])

    if label == 4:
        state = four(draw(18))
    elif label == 15:
        state = bk15(draw(15))
    elif label in (7, 17, 23):
        state = steane()
        if label in (17, 23):
            state = normal(state, draw(34), 17, [0])
        if label == 23:
            state = normal(state, draw(46), 23, [0])
    elif label == 21:
        state = normal(tensor_states([steane() for _ in range(3)]), draw(42), 21, range(3))
    elif label == 22:
        state = raw(draw(4))
        for wires in OUTER:
            state = normal(state, draw(42), 21, wires)
    elif label in (16, 20):
        state = tensor_states([four(draw(18)) for _ in range(3)])
        for pair in range(3):
            state = hyperbolic(state, draw(64), label, pair)
    else:
        raise ValueError(label)
    assert cur == angles.shape[1]
    return state


def estimate(state):
    """Use the orthogonal component instead of subtracting a fidelity near 1."""
    prob = state**2
    acc = prob.sum(axis=1)
    return prob[:, 1:].sum(axis=1)/acc, acc


def sample(label, j, nt, theta, samples, repeat=None):
    rng = np.random.default_rng([SEED, label, j] + ([] if repeat is None else [repeat]))
    runs = []
    for start in range(0, samples, 256):
        angles = rng.uniform(-theta, theta, (min(256, samples-start), nt))
        runs.append(estimate(circuit(label, angles)))
    err, acc = np.hstack(runs)
    return dict(simulated=err.mean(), standard_error=err.std(ddof=1)/np.sqrt(samples),
                acceptance=acc.mean(), weighted=np.average(err, weights=acc))


def simulate(points, specs, samples):
    for point in points:
        label, j = int(point["protocol"]), int(point["point"])
        spec = specs[label]
        theta = 0.4 / 2**j
        p = 0.5 - np.sin(theta)/(2*theta)
        xunit = (point["xmax"]-point["xmin"])/4
        yunit = (point["ymax"]-point["ymin"])/32
        observed = 10**((point["ymin"]-point["y_pt"])/yunit)
        stat = sample(label, j, spec["total"], theta, samples)
        err = stat["simulated"]
        leading = spec["C"]*p**spec["distance"]
        dy = -np.log10(err/observed)*yunit
        dx = point["xmin"]-(np.log10(p)+1)*xunit-point["x_pt"]
        yield dict(protocol=label, point=j, theta=theta, epsilon_in=p, paper=observed,
                   samples=samples, **stat, delta=err-observed, dx_pt=dx, dy_pt=dy,
                   within=bool(abs(dy)<=.5 and abs(dx)<=.15), leading=leading,
                   leading_dy_pt=-np.log10(err/leading)*yunit,
                   no_fault=(1-p)**spec["total"])


def write_csv(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def code_distance(label):
    return min(int(w).bit_count() for w in supports(label)[1:].flat)


def resources():
    """Effective order is the lesser of a final logical fault and a masked input.

    The outer check incurs two faults per undetected parity violation. For
    pipelined pairs, a faulty input block costs at least the four-code distance.
    A last-check logical error attains the other bound, since it can be placed
    entirely after the last controlled Z layer.
    """
    table, _ = old.protocol_table()
    out = {}
    for row in table:
        label = int(row["protocol"])
        if label == 15:
            p = old.bk.fifteen_to_one()
            nt, k = p.shape[1].bit_length()-1, p.shape[0].bit_length()-1
            distance = int(np.flatnonzero(old.bk.weight_sums(p)[1] > 1e-12)[0])
            masked = None
        else:
            final = 21 if label == 22 else label
            n, _, logical = CODES[final]
            if label in (16, 20):
                groups = [(0, 1), (2, 3), (4, 5)]
                k = len(set(sum(RING, ())))
                nt = len(groups)*out[4]["total"] + len(RING)*4*n
                outer, cost = RING, out[4]["distance"]
            else:
                outer = OUTER if label == 22 else [tuple(range(len(logical)))]
                k = len(set(sum(outer, ())))
                groups = [(i,) for i in range(k)]
                first = {17: 7, 21: 7, 23: 17}.get(label)
                front = out[first] if first else dict(total=1, distance=1)
                nt = k*front["total"] + len(outer)*n*(4 if label == 4 else 2)
                cost = front["distance"]

            def weight(bits):
                before = sum(any((bits >> i) & 1 for i in group) for group in groups)
                failed = sum(sum((bits >> i) & 1 for i in check) % 2 for check in outer)
                return before*cost + 2*failed

            masked = min(weight(x) for x in range(1, 1 << k))
            distance = min(code_distance(final), masked)
        assert nt % k == 0
        out[label] = dict(protocol=label, distance=distance, total=nt, per_output=nt//k,
                          outputs=k, masked_bound=masked, C=row["computed_C"],
                          paper_d=row["paper_d"], paper_rate=row["paper_nT_per_out"],
                          paper_outputs=row["paper_n_out"], paper_C=row["paper_C"],
                          delta_d=distance-row["paper_d"], delta_rate=nt//k-row["paper_nT_per_out"],
                          delta_outputs=k-row["paper_n_out"], delta_C=row["computed_C"]-row["paper_C"],
                          rounded_C_ok=row["passed"])
    return out


def additional_checks():
    """Vary both added CSS checks with the measured hyperbolic pair fixed."""
    _, s, logical = CODES[16]
    planes = {tuple(sorted((a, b, a ^ b))) for a, b in combinations(span(logical[2:])[1:], 2)
              if not dot(a, b)}
    weights = [int(w) for w in supports(16).flat if int(w).bit_count() == 4]
    rows = []
    for plane in sorted(planes):
        counts = Counter(dot(w, logical[0])+2*dot(w, logical[1]) for w in weights
                         if all(not dot(w, h) for h in plane))
        # Each pair has 12 single-output faults on either wire. Two neighboring
        # pairs can pass by a common edge, or a single error can mask a check.
        front = 3*12**2 + 6*12*2*16
        c = front + 3*2*8*((counts[1]+counts[2])*.75+counts[3])
        rows.append(dict(checks=" ".join(f"{w:04x}" for w in plane),
                         chosen=all(w in plane for w in CODES[20][1][-2:]),
                         logical_1=counts[1], logical_2=counts[2], logical_3=counts[3], C=int(c)))
    return rows


def stochastic23(p):
    """Exact conditional probability in the independent Y model, for Sec. 5.3.3.

    With any nonempty net support, swapping pre/post on one site pairs the
    control parities. For empty support count paired faults at common sites.
    """
    state = np.array([1-p, p])
    for label in (7, 17, 23):
        n = CODES[label][0]
        mixed = np.zeros((2, 2))
        for logical, group in enumerate(supports(label)):
            for word in group:
                w = int(word).bit_count()
                if w:
                    mixed[logical, :] += (2*p*(1-p))**w * (p*p+(1-p)**2)**(n-w)/2
                else:
                    for pairs in range(n+1):
                        mixed[0, pairs % 2] += math.comb(n, pairs)*p**(2*pairs)*(1-p)**(2*(n-pairs))
        state = np.array([mixed[0, 0]*state[0]+mixed[1, 1]*state[1],
                          mixed[1, 0]*state[0]+mixed[0, 1]*state[1]])
    return dict(acceptance=state.sum(), weighted=state[1]/state.sum())


def check_outlier(rows):
    """Ten fresh replicates, never pooled into the primary comparison."""
    row = next(r for r in rows if r["protocol"] == 23 and r["point"] == 0)
    repeats = [sample(23, 0, 95, row["theta"], SAMPLES, repeat=i) for i in range(1, 11)]
    means = np.array([r["simulated"] for r in repeats])
    return dict(exact=stochastic23(row["epsilon_in"]), replicates=repeats,
                mean=means.mean(), se=means.std(ddof=1)/np.sqrt(len(means)),
                mean_weighted=np.mean([r["weighted"] for r in repeats]))


def summarize(rows, specs):
    stats = {}
    for label in LABELS:
        series = [r for r in rows if r["protocol"] == label]
        x, y = np.array([(r["epsilon_in"], r["simulated"]) for r in series]).T
        slope = np.polyfit(np.log(x[-3:]), np.log(y[-3:]), 1)[0]
        stats[label] = dict(passed=sum(r["within"] for r in series),
                            max_dy=max(abs(r["dy_pt"]) for r in series),
                            max_leading=max(abs(r["leading_dy_pt"]) for r in series),
                            slope=slope, slope_delta=slope-specs[label]["distance"],
                            max_acceptance_delta=max(abs(r["acceptance"]-r["no_fault"]) for r in series))
    return stats


def plot(rows, dest):
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(3, 3, figsize=(11, 8), layout="constrained")
    for ax, label in zip(axs.flat, LABELS):
        data = [r for r in rows if r["protocol"] == label]
        x = [r["epsilon_in"] for r in data]
        ax.loglog(x, [r["paper"] for r in data], "o", ms=7, mfc="none", color="#253550", label="Fig. 5.1")
        ax.plot(x, [r["simulated"] for r in data], ".-", color="#ba3d25", label="Uniform angles")
        ax.plot(x, [r["leading"] for r in data], "--", lw=.9, color="#16786d", label="Leading term")
        ax.invert_xaxis()
        ax.grid(alpha=.18)
        ax.set_title(f"Protocol {label}", loc="left", fontsize=11)
    axs[0, 0].legend(fontsize=8)
    fig.supxlabel("Input error", fontsize=11)
    fig.supylabel("Conditional block error", fontsize=11)
    fig.savefig(dest, dpi=155)
    plt.close(fig)


def run(output, source=None, draw=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    if source:
        points = original(source)
        write_csv(output.with_name("vertices.csv"), points)
    else:
        with (BASE/"vertices.csv").open() as f:
            points = [{k: float(v) for k, v in row.items()} for row in csv.DictReader(f)]
    specs = resources()
    planes = additional_checks()
    rows = list(simulate(points, specs, SAMPLES))
    write_csv(output.with_name("resources.csv"), list(specs.values()))
    write_csv(output.with_name("checks.csv"), planes)
    write_csv(output.with_name("curves.csv"), rows)
    if draw:
        plot(rows, output.with_name("comparison.png"))
    summary = summarize(rows, specs)
    ratio = lambda a, b: [r["simulated"]/s["simulated"] for r, s in zip(
        [r for r in rows if r["protocol"] == a], [r for r in rows if r["protocol"] == b])]
    metrics = dict(paper_id="arxiv:1703.07847", seed=SEED, samples_per_point=SAMPLES,
                   trajectories=len(rows)*SAMPLES, count=len(rows), passed=sum(r["within"] for r in rows),
                   max_dx=max(abs(r["dx_pt"]) for r in rows), results=summary,
                   curve_20_over_16=ratio(20, 16), curve_7_over_15=ratio(7, 15),
                   outlier_23=check_outlier(rows), checks_20=Counter(p["C"] for p in planes),
                   resources=specs, label_23_from_21=dict(outputs=specs[21]["outputs"],
                       total_if_each=specs[21]["total"]+2*CODES[23][0]*specs[21]["outputs"]))
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--source", help="arXiv v3 source tarball, requires pdftocairo")
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    print(run(args.output, args.source, args.plot)["passed"], "points within tolerance")
