"""Faulty Shor EC for Z-axis channels, Gutiérrez et al. 1605.03604 and 1501.00068."""
import argparse
from collections import Counter
import csv
from itertools import permutations
import json
import math
import re
import zlib
from pathlib import Path

from scipy.optimize import brentq
import numpy as np

from gutierrez_pseudo_thresholds import X_STABS

# Quotient of physical Z strings by the three Z stabilizers: syndrome + parity.
Q = np.arange(16)
COLUMNS = [8 + sum(1 << k for k, supp in enumerate(X_STABS) if j in supp) for j in range(7)]
SIGNS = [1 - 2*((Q >> k) & 1) for k in range(3)]


def noise(rho, qubits, b, h):
    """Z probability b and imaginary I,Z cross term +ih in unnormalized Pauli basis."""
    for j in qubits:
        perm = Q ^ COLUMNS[j]
        left = rho[..., perm, :]
        rho = (1-b)*rho + b*left[..., perm] + 1j*h*(rho[..., perm]-left)
    return rho


def params(theta, channel):
    b, h = math.sin(theta/2)**2, math.sin(theta)/2
    if channel == "RZC":
        return b, h
    if channel == "PCa":
        return b, 0.
    if channel == "PCw":
        return math.sin(theta/2), 0.
    if channel == "CMCa":
        q = (b+h)/2
    elif channel == "CMCw":
        q = math.sin(theta/2)/math.sqrt(2)
    else:
        raise ValueError(channel)
    return q, q


def channel_map(theta, channel="RZC", order="XXXZZZ"):
    b, h = params(theta, channel)
    # Four cat controls, with a channel before and after each controlled gate.
    cat = (1-2*b-2j*h)**8
    kernels = [np.array([(1+s[:, None]*s[None, :] + sign*(
        cat*s[None, :] + cat.conjugate()*s[:, None]))/4 for sign in [1, -1]]) for s in SIGNS]

    def measure(state):
        # New binary outcome on the left, so the first stabilizer is the low bit.
        count = {"X":0, "Z":0}
        for op in order:
            i = count[op]
            if op == "X":
                state = (kernels[i][:, None]*state).reshape(-1, 16, 16)
            state = noise(state, X_STABS[i], b, h)
            count[op] += 1
        return state

    rho = np.zeros((1, 16, 16), complex)
    rho[0, 0, 0] = 1
    rho = noise(rho, range(7), b, h)
    match_z = ((1+cat.real**2)/2)**3
    def z_block(state):
        gates = sum(X_STABS, [])
        two = noise(state, gates*2, b, h)
        return match_z*two + (1-match_z)*noise(two, gates, b, h)

    separate = order in ("pre", "post")
    post = order == "post"
    if separate:
        if not post:
            rho = z_block(rho)
        order = "XXX"
    elif sorted(order) != list("XXXZZZ"):
        raise ValueError(order)
    first = measure(rho)
    second = measure(first).reshape(8, 8, 16, 16)
    # The Z-check record is independent of the data, but can trigger a retry.
    keep = 1. if separate else match_z
    match = second[np.arange(8), np.arange(8)]
    other = second[~np.eye(8, dtype=bool)].sum(axis=0) + (1-keep)*match.sum(axis=0)
    retained = keep*match + measure(other[None])
    if post:
        retained = z_block(retained)
    return decode(retained)


def decode(retained):
    """Apply the reported correction and then perfect recovery, summing actual syndromes."""
    chi = np.zeros((2, 2), complex)
    for report, branch in enumerate(retained):
        if report:
            branch = branch[np.ix_(Q ^ (8+report), Q ^ (8+report))]
        # Final perfect correction. A nonzero syndrome adds one more Z.
        idx = np.arange(8)
        idx[1:] += 8
        for a in range(2):
            for c in range(2):
                chi[a,c] += branch[idx ^ (8*a), idx ^ (8*c)].sum()
    return chi*2


def signatures(order):
    # Low bits contain data parity and syndrome. Higher bits carry three measurement records.
    flags = []
    last = [8+i for i in range(1,8)]
    checks = [j+6*k for k in range(3) for j in order]
    for job in checks[::-1]:
        flags += [1 << (4+job)] * 8
        flags += [last[q] for q in X_STABS[job%3]]
        if job%6 < 3:
            for q in X_STABS[job%3]:
                last[q] |= 1 << (4+job)
    flags.extend(last)
    return np.array(flags, dtype=int)


def coefficients(order):
    loc = signatures(order)
    # Z-only data faults flip subsequent X checks. Ancilla faults flip one result.
    def decode(word):
        r1, r2, r3 = word >> 4 & 63, word >> 10 & 63, word >> 16 & 63
        retry = r1 != r2
        apply = np.where(retry, r3, r1) & 7
        left = (word & 7)^apply
        fails = ((word & 8)>0) ^ (apply!=0) ^ (left!=0)
        key = (word & 0xfff7) | np.where(retry, (r3+1)<<16, 0)
        return retry, fails, key

    def active(words, last):
        retry, fails, key = decode(words)
        return fails[retry | (last>=72)], key[retry | (last>=72)]

    bad, k = active(loc, np.arange(len(loc)))
    assert not np.any(bad)
    singles = Counter(k)
    i,j = np.triu_indices(len(loc), 1)
    bad, k = active(loc[i]^loc[j], i)
    doubles = Counter(k[bad])
    # Three faults overlapping the zero-fault record cannot have used round 3.
    first = loc[72:] & 0xffff
    counts = Counter(first)
    triples = sum(counts[8 ^ x ^ y] for n,x in enumerate(first) for y in first[n+1:])//3
    pair_sum = sum(singles[w]*v for w,v in doubles.items())
    return dict(order="".join("XZ"[i//3]+str(i%3) for i in order),
                singles_doubles=pair_sum, triples=int(triples), malignant=sum(doubles.values()),
                coherent_pairs=sum(v*v for v in doubles.values()),
                IZ=(pair_sum-triples)/4, ZZ=sum(v*v for v in doubles.values())/8,
                PCa=sum(doubles.values())/8)
# Table VI: normalized I,Z basis. Table VII: logical columns multiplied by 1000.
# Table XII: compare physical RZC with each logical approximation (mrad).
TARGETS = {
    "RZC":  ((558, 7870), (2600, 1200, 214, 63, 273), (7.92, 39.8, 39.8)),
    "PCa":  ((0, 206), (69, 31, 81, 24, 103), (49.5, 170, 170)),
    "PCw":  ((0, 824), (280, 130, 328, 97, 420), (0, 1.22, 1.22)),
    "CMCa": ((69.7, 206), (71, 32, 83, 25, 107), (0, 4.84, 4.84)),
    "CMCw": ((197, 412), (143, 64, 168, 49, 214), (0, 2.40, 2.40)),
}


def metrics(b, h):
    """Uniform pure inputs: mean and SD of infidelity and trace distance, half diamond norm."""
    length = math.hypot(b, h)
    return (2*b/3, math.sqrt(4/45)*b, math.pi/4*length,
            math.sqrt(2/3-(math.pi/4)**2)*length, length)


def leading(channel, order):
    power = 4 if channel in ("RZC", "PCa") else 2
    rows = []
    for t in (.0004, .0002, .0001, .00005):
        chi = channel_map(t, channel, order)
        rows.append(dict(channel=channel, order=order, theta=t, IZ=chi[0,1].imag/t**3,
                         ZZ=chi[1,1].real/t**power, diagonal_power=power,
                         trace_error=float(abs(chi.trace()-2))))
    # Remove O(theta^2) for rotations/twirl, O(theta) for linearly noisy models.
    factor = 4 if power == 4 else 2
    iz, zz = [(factor*rows[-1][k]-rows[-2][k])/(factor-1) for k in ("IZ", "ZZ")]
    return rows, (iz, zz), power


def crossing(channel, distance):
    """Follow the low-noise advantage out to its first sign change on a geometric mesh."""
    def gap(t):
        chi = channel_map(t, channel)
        b, h = chi[1,1].real/2, chi[0,1].imag/2
        return math.hypot(b,h)-math.sin(t/2) if distance else 2*(b-math.sin(t/2)**2)/3

    left = 1e-5
    if gap(left) > 0:
        return 0., 0., 0., 0.
    for right in np.geomspace(left, .35, 68)[1:]:
        if gap(right) >= 0:
            root = brentq(gap, left, right, xtol=1e-14)
            return root*1000, left, right, gap(root)
        left = right
    raise ValueError("No crossing")


def compare(table, ch, observed, labels, reference, limit):
    for key, x, y in zip(labels, observed, reference, strict=True):
        yield dict(table=table, channel=ch, metric=key, paper=y, measured=x,
                   delta=x-y, passed=bool(abs(x-y) <= limit*abs(y)))


def figure_data(folder):
    """Recover Veusz path vertices. Both PDFs share the same top and plot height."""
    if folder is None:
        source = Path(__file__).resolve().parents[1]/"results/gutierrez-cat-20261226/figures.csv"
        with source.open() as f:
            return {r["curve"]:np.array([float(r[k]) for k in ("p1","p2","p3")])
                    for r in csv.DictReader(f)}
    curves = {}
    for name, labels, top, decades in [
            ("RZC_real_f_D", ["logical_D","physical_D","logical_e","physical_e"], 0, 10),
            ("RZC_f_D_norm", ["ratio_D","ratio_e","baseline"], 2, 6)]:
        pdf = (folder/(name+".pdf")).read_bytes()
        start = re.search(rb"\bstream\r?\n", pdf).end()
        text = zlib.decompress(pdf[start:]).decode("latin1")
        assert "112.625492 11.8553150 764.519192 776.374507 re" in text
        raw = re.findall(r"143\.522664 ([\d.]+) m\n462\.345983 ([\d.]+) l\n781\.169302 ([\d.]+) l", text)
        for label, coords in zip(labels, raw, strict=True):
            curves[label] = 10**(top-(np.array(coords,float)-11.855315)*decades/776.374507)
    return curves


def figure_check(folder):
    paper = figure_data(folder)
    angles = 2*math.pi*np.array([.0001,.001,.01])
    measured = {"baseline":np.ones(3)}
    for name in ["physical","logical"]:
        values = []
        for t in angles:
            if name == "physical":
                b, h = params(t, "RZC")
            else:
                chi = channel_map(t)
                b, h = chi[1,1].real/2, chi[0,1].imag/2
            values.append(metrics(b,h))
        measured[name+"_e"], measured[name+"_D"] = np.array(values).T[::4]
    crossings = {}
    for method in ("D", "e"):
        key = "ratio_"+method
        measured[key] = measured["logical_"+method]/measured["physical_"+method]
        ratios = paper["logical_"+method]/paper["physical_"+method]
        crossings[method] = {}
        for name, arr in [("Fig5", ratios), ("Fig6", paper[key]), ("local", measured[key])]:
            assert arr[1] < 1 < arr[2]
            crossings[method][name] = 1000*angles[1]*10**(-math.log(arr[1])/math.log(arr[2]/arr[1]))
    rows = []
    for name, vals in paper.items():
        row = dict(curve=name)
        for i, (v, calc) in enumerate(zip(vals, measured[name]), 1):
            row.update({f"p{i}":v, f"local{i}":calc, f"delta{i}":calc-v})
        rows.append(row)
    return rows, crossings


def run(output, folder=None):
    figures, plotted = figure_check(folder)
    rows, results, brackets = [], [], []
    for ch, (process, distances, thresholds) in TARGETS.items():
        trace, (iz, zz), degree = leading(ch, "XXXZZZ")
        rows.extend(trace)
        results.extend(compare("VI", ch, (iz, zz), ["IZ_im", "ZZ"], process, .05))
        # At distinct orders, keep the leading term of each metric separately.
        values = metrics(zz/2, 0.)
        if degree == 4 and ch == "RZC":
            values = values[:2] + metrics(0., iz/2)[2:]
        results.extend(compare("VII", ch, values, ["e", "sd_e", "trace", "sd_trace", "diamond"],
                               distances, .05))
        roots = []
        for d in (False, True):
            root, lo, hi, residual = crossing(ch, d)
            brackets.append(dict(channel=ch, metric="diamond" if d else "e", root_mrad=root,
                                 left_rad=lo, right_rad=hi, residual=residual))
            roots.append(root)
        results.extend(compare("XII", ch, roots+[roots[1]], ["e", "trace", "diamond"], thresholds, .1))
    for group in ("pre", "post", "ZZZXXX", "XZXZXZ", "ZXZXZX"):
        for ch in ("RZC", "PCa"):
            rows.extend(leading(ch, group)[0])
    # A common renaming of the three check indices permutes the seven data columns.
    schedules = [coefficients(o) for o in permutations(range(6)) if o.index(0)<o.index(1)<o.index(2)]
    output.parent.mkdir(parents=True, exist_ok=True)
    for name, data in (("schedules", schedules), ("leading", rows), ("comparisons", results),
                       ("roots", brackets), ("figures", figures)):
        with output.with_name(name+".csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(data)
    summary = dict(source="1605.03604v1 and 1501.00068v2", paper_reproduced=False,
                   line_intersections_mrad=plotted, primary=schedules[0], schedules=len(schedules),
                   ranges={k:[min(r[k] for r in schedules), max(r[k] for r in schedules)]
                           for k in ("IZ", "ZZ", "PCa")},
                   within_5_percent={k:sum(abs(r[k]/v-1)<=.05 for r in schedules)
                                     for k,v in zip(("IZ","ZZ","PCa"), (558,7870,206))},
                   thresholds=[r for r in results if r["table"]=="XII"])
    output.write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pdf-dir", type=Path)
    args = parser.parse_args()
    run(args.output, args.pdf_dir)
