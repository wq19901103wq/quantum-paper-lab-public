"""Lahiri & Marquardt v2 Table I: [[144,12,12]] gross-code state preparation."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations, product
import json
from pathlib import Path

import stim

from lahiri_code_switch import resources

N, TOTAL = 144, 216
MASK = (1 << N) - 1
ACTIVE = (*range(64), 66, 67)
FLIP = (3, 10, 17, 19, 25, 28, 34, 39, 43, 53, 58, 67,
        77, 80, 82, 85, 87, 96, 100, 101, 104, 113, 116, 118,
        120, 121, 132, 136, 137, 143)


def bits(row):
    return sum(1 << q for q in row)


def block(i, j):
    return 6 * (i % 12) + j % 6


def checks():
    xs, zs = [], []
    for i, j in product(range(12), range(6)):
        xs.append((block(i+3, j), block(i, j+1), block(i, j+2),
                   72+block(i, j+3), 72+block(i+1, j), 72+block(i+2, j)))
        zs.append((block(i, j-3), block(i-1, j), block(i-2, j),
                   72+block(i-3, j), 72+block(i, j-1), 72+block(i, j-2)))
    return xs, zs


def eliminate(rows):
    basis = {}
    for i, row in enumerate(rows):
        mask = 1 << i
        while row:
            v = (row & -row).bit_length() - 1
            if v not in basis:
                basis[v] = (row, mask)
                break
            old, signs = basis[v]
            row ^= old
            mask ^= signs
    return basis


def encoder(xs, zs):
    # v2 p.21. The elimination masks index records in projection order.
    basis = eliminate(bits(xs[p]) for p in ACTIVE)
    phase = {}
    for v in sorted(basis, reverse=True):
        row, mask = basis[v]
        for w in phase:
            if (row >> w) & 1:
                mask ^= phase[w]
        phase[v] = mask

    def frame(left):
        for v, mask in phase.items():
            if (v < 72) == left:
                controls = tuple(i for i in range(len(ACTIVE)) if (mask >> i) & 1)
                ops.append(("Z_IF", v, controls))

    def couple(rows, ps, leg):
        ops.extend(("CX", rows[p][leg], N+p) for p in ps)

    ops = [("H", q) for q in range(N)]
    for leg in (1, 2, 0, 4, 5, 3):
        couple(xs, ACTIVE, leg)
    ops.extend(("M", N+p) for p in ACTIVE)
    ops.extend(("H", q) for q in range(N))
    all_checks = range(72)
    early = (68, 69)
    rest = [p for p in all_checks if p not in early]
    couple(zs, all_checks, 4)
    ops.extend(("X", v) for v in FLIP if v >= 72)
    frame(False)
    couple(zs, all_checks, 0)
    couple(zs, early, 3)
    couple(zs, all_checks, 1)
    couple(zs, early, 2)
    couple(zs, rest, 3)
    couple(zs, early, 5)
    ops.extend(("M", N+p) for p in early)
    cancel = [("X_IF", zs[p][5], (i,)) for i, p in enumerate(ACTIVE)]
    ops.extend(cancel)
    couple(zs, rest, 2)
    couple(zs, rest, 5)
    ops.extend(cancel)
    ops.extend(("X", v) for v in FLIP if v < 72)
    frame(True)
    ops.extend(("M", N+p) for p in rest)
    return ops


def logical_basis(xs, zs):
    # Bravyi et al., arXiv:2308.07915, Eq. (16) and Table 7.
    f = [(i, 0) for i in (0, 1, 2, 3, 6, 7, 8, 9)] + [(i, 3) for i in (1, 5, 7, 11)]
    g = [(0, 4), (2, 3), (0, 2), (1, 2), (2, 1), (1, 0)]
    h = [(0, 3), (1, 3), (0, 2), (0, 1), (1, 1), (0, 0)]
    ns = [(0, 0), (0, 1), (2, 1), (2, 5), (3, 2), (4, 0)]
    ms = [(0, 1), (0, 5), (1, 1), (0, 0), (4, 0), (5, 2)]

    def translate(a, b, shifts, sign):
        return [bits(72*k + block(i+sign*u, j+sign*v)
                     for k, terms in enumerate((a, b)) for u, v in terms)
                for i, j in shifts]

    lx = translate(f, [], ns, 1) + translate(g, h, ns, 1)
    lz = translate(h, g, ms, -1) + translate([], f, ms, -1)
    if (len(eliminate(xs)) != 66 or len(eliminate(zs)) != 66
            or any((x & z).bit_count() % 2 for x in xs for z in zs + lz)
            or any((x & z).bit_count() % 2 for x in lx + [bits(FLIP)] for z in zs)
            or any((x & z).bit_count() % 2 != (i == j)
                   for i, x in enumerate(lx) for j, z in enumerate(lz))):
        raise ValueError("Invalid code or logical basis")
    return lz


def ideal(ops, xs, zs, lz, target):
    # Keep a coherent copy of every outcome on a fresh wire. A later
    # measurement of a reused ancilla must not change the earlier record.
    sim = stim.TableauSimulator()
    record = []
    for gate, q, *args in ops:
        if gate == "M":
            record.append(TOTAL + len(record))
            sim.cx(q, record[-1])
        elif gate in ("Z_IF", "X_IF"):
            for i in args[0]:
                (sim.cz if gate == "Z_IF" else sim.cx)(record[i], q)
        else:
            getattr(sim, gate.lower())(q, *args)

    def expectation(axis, mask):
        obs = stim.PauliString(N)
        for q in range(N):
            if (mask >> q) & 1:
                obs[q] = axis
        return sim.peek_observable_expectation(obs)

    if (any(expectation("X", x) != 1 for x in xs)
            or any(expectation("Z", z) != 1 for z in zs)):
        raise ValueError("Not in the code space")
    logical = [expectation("Z", z) for z in lz]
    if logical != [(-1)**((z & target).bit_count() % 2) for z in lz]:
        raise ValueError("Wrong logical state")
    flags = [sim.peek_z(q) for q in record[len(ACTIVE):]]
    if len(flags) != 72 or 0 in flags:
        raise ValueError("Nondeterministic verification")
    for q in record[:len(ACTIVE)]:
        if sim.peek_z(q) != 0:
            raise ValueError("Dependent projection outcome")
        sim.postselect_z(q, desired_value=False)
    return dict(bravyi_bits="".join("1" if v == -1 else "0" for v in logical),
                ideal_branches=1 << len(ACTIVE), independent_state_checks=144,
                detector_bits="".join("1" if v == -1 else "0" for v in flags))


def fault_groups(ops):
    """Reverse propagation. Low 144 bits store data X, high 72 detector flips."""
    x = [1 << i for i in range(N)] + [0] * (TOTAL-N)
    z = [0] * TOTAL
    record = [0] * len(ACTIVE) + [1 << (N+i) for i in range(72)]

    def axes(q):
        return (x[q], x[q] ^ z[q], z[q])

    for gate, q, *args in reversed(ops):
        if gate == "M":
            readout = record.pop()
            yield "readout", [readout]
            x[q] ^= readout  # A physical X persists on the measured wire.
            z[q] = 0
        elif gate in ("X_IF", "Z_IF"):
            for i in args[0]:
                record[i] ^= x[q] if gate == "X_IF" else z[q]
        elif gate == "CX":
            t = args[0]
            yield gate, [a ^ b for a, b in product((0, *axes(q)), (0, *axes(t)))][1:]
            x[q] ^= x[t]
            z[t] ^= z[q]
        elif gate == "H":
            yield gate, axes(q)
            x[q], z[q] = z[q], x[q]
        elif gate != "X":
            raise ValueError(gate)
    for q in range(TOTAL):
        yield "input", axes(q)


def higher_orders(events, xs):
    """Prove zero only. Never count a relaxed candidate as a physical fault."""
    def shorten(s):
        return min([s] + [s ^ x for x in xs], key=int.bit_count)

    flagged = {(e >> N, shorten(e & MASK)) for e in events if e >> N}
    index = defaultdict(list)
    for flag, s in flagged:
        f = flag
        while f:
            index[f & -f].append((flag, s))
            f &= f-1
    pairs = defaultdict(set)
    for (a, s), (b, t) in combinations(flagged, 2):
        pairs[a ^ b].add(s ^ t)

    # A minimal counterexample includes a heavy single. An unflagged subset
    # (including a repeated signature) splits off by the lower-order bounds.
    # Every remaining completion must clear the lowest lit detector.
    candidates = {k: set() for k in range(3, 7)}

    def visit(flag, s, order):
        for t in pairs.get(flag, ()):
            candidates[order].add(s ^ t)
        if order < 6:
            for a, b in index[flag & -flag]:
                if a != flag:
                    visit(flag ^ a, s ^ b, order+1)

    for flag, s in flagged:
        if s.bit_count() > 1:
            visit(flag, s, 3)

    # A short representative proves an upper bound, even when the greedy
    # choice isn't optimal. Failure to find one would require an exact test.
    stats = {}
    for k, residuals in candidates.items():
        steps = Counter()
        for s in residuals:
            n = 0
            while s.bit_count() > k:
                t = shorten(s)
                if t == s:
                    raise ValueError(f"Order {k}: check exact weight and locations for {s:#x}")
                s = t
                n += 1
            steps[n] += 1
        stats[k] = dict(distinct_residuals=len(residuals), shortening_steps=dict(sorted(steps.items())))
    return stats


def score():
    x, z = checks()
    ops = encoder(x, z)
    xs, zs = list(map(bits, x)), list(map(bits, z))
    lz = logical_basis(xs, zs)
    state = ideal(ops, xs, zs, lz, bits(FLIP))
    control = ideal([op for op in ops if op[0] != "X"], xs, zs, lz, 0)
    metrics = resources(ops, N, TOTAL)
    metrics["detectors"] = len(state["detector_bits"])

    # The Z checks plus logical Z span the orthogonal complement of the
    # X stabilizers. Identical syndromes are exactly equal X cosets.
    rows = zs + lz
    units = [bits(i for i, row in enumerate(rows) if (row >> q) & 1) for q in range(N)]
    light1 = {0, *units}
    light2 = {a ^ b for a in light1 for b in light1}
    groups = list(fault_groups(ops))
    events = {e for _, group in groups for e in group}
    signatures = {}
    for e in events:
        s = 0
        for q, unit in enumerate(units):
            if (e >> q) & 1:
                s ^= unit
        signatures[e] = (e >> N, s)
    alarms = {f for f, s in signatures.values() if f and s not in light1}
    counts, heavy, weights = Counter(), Counter(), Counter()
    seen = defaultdict(Counter)
    singles = pairs = silent1 = silent2 = 0
    for kind, group in groups:
        counts[kind] += len(group)
        pairs += len(group) * singles
        singles += len(group)
        for e in group:
            flag, s = signatures[e]
            if s not in light1:
                heavy[kind] += 1
                silent1 += not flag
            if flag in alarms:
                weights["waste" if s in light1 else "herald"] += 15 // len(group)
            for t, count in seen[flag].items():
                if (s ^ t) not in light2:
                    silent2 += count
        for e in group:
            flag, s = signatures[e]
            seen[flag][s] += 1
    metrics.update(silent1=silent1, silent2=silent2)
    result = dict(metrics=metrics, ideal=state, without_logical_flip=control,
                  locations=len(groups), single_faults=singles, single_faults_by_kind=counts,
                  heavy_single_faults_by_kind=heavy, distinct_location_fault_pairs=pairs)
    for key in ("herald", "waste"):
        cost = Fraction(weights[key], 15)
        metrics[key] = float(cost)
        result["exact_" + key] = str(cost)
    if not (silent1 or silent2):
        stats = higher_orders(events, xs)
        result["higher_orders"] = stats
        for k in stats:
            metrics[f"silent{k}"] = 0
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(score(), indent=2) + "\n")
