"""Replay all 160 Zen Fig. 21 points and certify shared log-fit weights."""

import argparse
import csv
from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import product
import json
import math
from pathlib import Path

from zen_fits import GRID, ROOT, SOURCES, fit, inputs, load

PANELS = ("21a", "21b")
SCALE = 10**12
PAD = 100  # 1e-10 in the unscaled inequalities


def signature(x, z, checks):
    return sum(((x & cz).bit_count() + (z & cx).bit_count()) % 2 << i
               for i, (cx, cz) in enumerate(checks))


def masks(word):
    return tuple(sum(1 << i for i, axis in enumerate(word) if axis in axes)
                 for axes in ("XY", "YZ"))


def pullback(gate, x, z):
    """Conjugate a Pauli by a self-inverse Clifford, ignoring its sign."""
    name, *sites = gate.split()
    control = 1 << int(sites[0])
    if name == "H":
        swap = (x ^ z) & control
        return x ^ swap, z ^ swap
    target = 1 << int(sites[1])
    if name == "CX":
        return x ^ (target if x & control else 0), z ^ (control if z & target else 0)
    if name == "CZ":
        return x, z ^ (target if x & control else 0) ^ (control if x & target else 0)
    raise ValueError(gate)


def five_points(gates, words, recovery):
    """Port the XOR convolution in zen_surface17 to the standard library."""
    size = 1 + max(int(site) for gate in gates for site in gate.split()[1:])
    checks = [masks(word) for word in words + ["ZZZZZ"]]
    checks += [(0, 1 << i) for i in range(5, size)]
    states = 1 << len(checks)
    transitions = []
    for gate in reversed(gates):
        sites = [1 << int(site) for site in gate.split()[1:]]
        offsets = [0] * states
        for axes in product(range(4), repeat=len(sites)):
            if any(axes):
                x = sum(site for site, axis in zip(sites, axes) if axis & 1)
                z = sum(site for site, axis in zip(sites, axes) if axis & 2)
                offsets[signature(x, z, checks)] += 1
        transitions.append([(i, count / (4**len(sites) - 1))
                            for i, count in enumerate(offsets) if count])
        checks = [pullback(gate, x, z) for x, z in checks]

    failed = [i + 16 * (1 - bit) for i, bit in enumerate(recovery)]
    points = []
    for p in GRID:
        frame = [1.0] + [0.0] * (states - 1)
        for offsets in transitions:
            frame = [(1 - p) * frame[i] + p * math.fsum(
                mass * frame[i ^ offset] for offset, mass in offsets
            ) for i in range(states)]
        if not math.isclose(math.fsum(frame), 1, rel_tol=2e-13):
            raise ValueError("five-qubit probability mass mismatch")
        accepted = math.fsum(frame[:32])
        points.append((p, accepted, math.fsum(frame[i] for i in failed) / accepted))
    return points


def replay():
    blocks, direct = inputs()
    circuits = load("references/zen-fig21-five.json")["circuits"]
    words = load("references/zen-table1.json")["code_generators"]["Perfect"]
    archive = load(SOURCES[2])
    for key, spec in circuits.items():
        block = blocks["five/" + key]
        points = five_points(spec["gates"], words, archive[key]["logical_flip_by_syndrome"])
        if any(not math.isclose(x, y, rel_tol=2e-12)
               for new, old in zip(points, block["points"]) for x, y in zip(new, old)):
            raise ValueError("five-qubit archive mismatch")
        block.update(points=points, mode="pauli_signature_forward")
    return blocks, direct


def inequalities(block, panel):
    """Return nearest integer coefficients of SCALE * G, where G w <= 0."""
    index = PANELS.index(panel)
    center = Decimal(str(block["targets"][index]))
    half = Decimal(str(block["tolerance"]))
    with localcontext() as ctx:
        ctx.prec = 50
        lo, hi = center - half, center + half
        if panel == "21b":
            lo, hi = lo.ln(), hi.ln()
        rows = [[], []]
        for p, a, q in block["points"]:
            p, a, q = map(Decimal.from_float, (p, a, q))
            if panel == "21a":
                numerator, denominator = -p * a.ln(), p * p
            else:
                numerator, denominator = q.ln() - 2 * p.ln(), Decimal(1)
            rows[0].append(round(SCALE * (lo * denominator - numerator)))
            rows[1].append(round(SCALE * (numerator - hi * denominator)))
    return rows


def packing(rows):
    """Exact simplex: maximize sum(x), with (shift + rows) x <= shift."""
    m, n = len(rows), len(rows[0])
    shift = 1 + max(abs(value) for row in rows for value in row)
    tableau = [
        list(map(Fraction, [shift + value for value in row]
                 + [int(i == j) for j in range(m)] + [shift]))
        for i, row in enumerate(rows)
    ]
    tableau.append(list(map(Fraction, [-1] * n + [0] * (m + 1))))
    basis = list(range(n, n + m))
    while True:
        # Bland's rule gives deterministic pivots and handles degeneracy.
        column = next((j for j, cost in enumerate(tableau[-1][:-1]) if cost < 0), None)
        if column is None:
            break
        leaving = min((row[-1] / row[column], basis[i], i)
                      for i, row in enumerate(tableau[:-1]) if row[column] > 0)[2]
        pivot = tableau[leaving]
        pivot = [value / pivot[column] for value in pivot]
        for i, row in enumerate(tableau):
            if i == leaving:
                tableau[i] = pivot
            elif row[column]:
                tableau[i] = [value - row[column] * p for value, p in zip(row, pivot)]
        basis[leaving] = column
    primal = [Fraction(0)] * (n + m)
    for j, row in zip(basis, tableau):
        primal[j] = row[-1]
    return primal[:n], tableau[-1][n:n + m]


def weighted_fit(points, weights):
    denominator = math.fsum(w * p * p for w, (p, _, _) in zip(weights, points))
    a = math.fsum(-w * p * math.log(acc) for w, (p, acc, _) in zip(weights, points))
    c = math.fsum(w * math.log(q / p**2) for w, (p, _, q) in zip(weights, points))
    return a / denominator, math.exp(c)


def certify(rows):
    outer = [[value - PAD for value in row] for row in rows]
    x, dual = packing(outer)
    if sum(x) < 1:
        multipliers = [v / sum(dual) for v in dual]
        bound = min(sum(y * value for y, value in zip(multipliers, column))
                    for column in zip(*outer))
        if min(multipliers) < 0 or bound <= 0:
            raise ArithmeticError("invalid separating combination")
        return dict(status="infeasible", multipliers={
            str(i): str(y) for i, y in enumerate(multipliers) if y
        }, lower_bound=str(bound / SCALE))

    inner = [[value + PAD for value in row] for row in rows]
    x, _ = packing(inner)
    if sum(x) < 1:
        return dict(status="unresolved")

    sparse = [v / sum(x) for v in x]
    # Blend toward uniform only as far as the certified slack permits.
    uniform = Fraction(1, len(sparse))
    largest = max(abs(value) for row in rows for value in row)
    blend = Fraction(PAD, 2 * (largest + PAD))
    positive = [(1 - blend) * v + blend * uniform for v in sparse]
    upper = max(sum(w * value for w, value in zip(positive, row)) for row in rows)
    if min(positive) <= 0 or sum(positive) != 1 or upper > -Fraction(PAD, 2):
        raise ArithmeticError("invalid positive witness")
    return dict(status="positive_feasible", weights=list(map(str, positive)),
                sparse_weights=list(map(str, sparse)),
                rounded_row_upper_bound=str(upper / SCALE))


def groups(blocks):
    for key in sorted(blocks):
        yield key, [key]
    five = ["five/all", "five/grid"]
    steane = ["steane/all", "steane/grid"]
    yield "five_pair", five
    yield "steane_pair", steane
    for version in ("grid", "9_0.stim", "9_5.stim"):
        nine = ["surface/all", "surface/" + version]
        yield "surface_pair/" + version, nine
        yield "cross_code/" + version, nine + steane + five


def run():
    blocks, direct = replay()
    coefficients = {(key, panel): inequalities(block, panel)
                    for key, block in blocks.items() for panel in PANELS}
    results, comparisons = {}, []

    def compare(group, sample, key, panel, current):
        block = blocks[key]
        paper = block["targets"][PANELS.index(panel)]
        comparisons.append(dict(group=group, sample=sample, circuit=key, panel=panel,
                                paper=paper, current=current, delta=current - paper))

    for key, block in sorted(blocks.items()):
        for panel, value in zip(PANELS, fit(block["points"], "log")):
            compare(key, "equal", key, panel, value)

    for group, keys in groups(blocks):
        results[group] = {}
        for panels in (("21a",), ("21b",), PANELS):
            pairs = [(key, panel) for key in keys for panel in panels]
            labels = [[key, panel, side] for key, panel in pairs for side in ("lo", "hi")]
            rows = [row for pair in pairs for row in coefficients[pair]]
            result = certify(rows)
            result["rows"] = labels
            if result["status"] == "positive_feasible":
                result["fits"] = {}
                for sample in ("weights", "sparse_weights"):
                    weights = [float(Fraction(value)) for value in result[sample]]
                    result["fits"][sample] = []
                    for key, panel in pairs:
                        values = weighted_fit(blocks[key]["points"], weights)
                        index = PANELS.index(panel)
                        block = blocks[key]
                        if abs(values[index] - block["targets"][index]) > block["tolerance"]:
                            raise ArithmeticError("substituted fit outside rounding interval")
                        compare(group, sample, key, panel, values[index])
                        result["fits"][sample].append(comparisons[-1])
            results[group]["+".join(panels)] = result

    return dict(grid=GRID, row_scale=SCALE, row_padding=PAD, groups=results,
                original_direct_scores=direct, circuits=blocks, new_shots=0, training=0), comparisons


def main(output):
    metrics, comparisons = run()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    with output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(comparisons[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(comparisons)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    main(parser.parse_args().output)
