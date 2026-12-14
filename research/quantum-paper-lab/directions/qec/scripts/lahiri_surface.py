"""Lahiri & Marquardt, Table I: native rotated surface-code encoders."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations, permutations, product
import json
from pathlib import Path

import stim

import lahiri_gross
import lahiri_rm_hadamard
from lahiri_code_switch import resources, reverse
from lahiri_state_preparation import target_checks


def layout(d):
    """Ancilla -> four corner slots. Keep the unpruned supports for the target."""
    x, z = {}, {}
    for r, c in product(range(-1, d), repeat=2):
        corners = tuple(i*d+j if 0 <= i < d and 0 <= j < d else None
                        for i in (r, r+1) for j in (c, c+1))
        is_x = (r+c) % 2 == 0
        if None in corners and (corners.count(None) != 2 or is_x != (r in (-1, d-1))):
            continue
        (x if is_x else z)[d*d + len(x) + len(z)] = corners
    return x, z


def support(corners):
    return [q for q in corners if q is not None]


def corrections(x):
    # v2 pp. 18-19: grow paths from the boundary using reverse data order.
    paths = {}
    for radius in range(len(x)):
        for a, corners in x.items():
            if a in paths:
                continue
            for q in reversed(support(corners)):
                other = next((b for b in x if b != a and q in x[b]), None)
                if other is None or (other in paths and len(paths[other]) <= radius):
                    paths[a] = [q] + paths.get(other, [])
                    break
        if len(paths) == len(x):
            return paths
    raise ValueError("Unreachable X check")


def encoder(d, x, z, method, *, x_order=(1, 0, 3, 2)):
    n = d*d
    if method == "UEA":
        # Transpose Colmenarez et al. Fig. 3 to our top/bottom X boundaries.
        ops = []
        for a, corners in sorted(x.items(), key=lambda item: min(support(item[1])) % d):
            tl, tr, bl, br = (corners[i] for i in (0, 2, 1, 3))
            r = min(support(corners)) % d
            pivot, targets = (bl, (tl, tr, br)) if r % 2 == 0 else (br, (tr, tl, bl))
            ops.extend([("H", pivot), ("CX", pivot, a)])
            ops.extend(("CX", a, q) for q in support(targets))
            ops.append(("CX", pivot, a))
        return ops

    # Author program, or its X checks alone (ME). Also compare ancilla-basis ME.
    if method != "ours":
        z = {}
    unitary_x = method == "ours" and d == 3
    dual = not unitary_x and method != "ME-ancilla"
    h_sites = [*range(n), *z] if dual else list(x)
    ops = [("H", q) for q in h_sites]
    for step in range(4):
        for a, corners in x.items():
            q = corners[x_order[step]]
            if q is not None:
                ops.append(("CX", q, a) if dual else ("CX", a, q))
        for a, corners in z.items():
            if step == 0 and None not in corners and corners[0] < d:
                continue
            q = corners[(1, 3, 0, 2)[step]]
            if q is not None:
                ops.append(("CX", a, q) if dual else ("CX", q, a))
    if unitary_x:
        for a, corners in x.items():
            pivot = next(q for q in support(corners) if sum(q in s for s in x.values()) == 1)
            ops.append(("CX", pivot, a))
        return ops + [("M", a) for a in z]

    if not dual:
        ops.extend(("H", a) for a in x)
    ops.extend(("M", a) for a in x)
    if dual:
        ops.extend(("H", q) for q in h_sites)
    ops.extend(("M", a) for a in z)
    paths = corrections(x)
    for q in range(n):
        controls = tuple(i for i, a in enumerate(x) if q in paths[a])
        if controls:
            ops.append(("Z_IF", q, controls))
    return ops


def ideal(ops, checks, z):
    # No measured wire is reused. Coherently apply the final frame before
    # measuring, so a pure target certifies all outcomes at once.
    sim = stim.TableauSimulator()
    measured = []
    for gate, q, *args in ops:
        if gate == "M":
            measured.append(q)
        elif gate == "Z_IF":
            for i in args[0]:
                sim.cz(measured[i], q)
        elif gate == "H":
            sim.h(q)
        elif gate == "CX":
            sim.cx(q, args[0])
        else:
            raise ValueError(gate)
    if any(sim.peek_observable_expectation(p) != 1 for p in checks):
        raise ValueError("Wrong logical zero")
    flags = [q for q in measured if q in z]
    if any(sim.peek_z(q) != 1 for q in flags):
        raise ValueError("Nonzero ideal flag")
    for q in measured:
        if q not in z:
            if sim.peek_z(q) != 0:
                raise ValueError("Dependent X-check outcome")
            sim.postselect_z(q, desired_value=False)
    return flags, 1 << (len(measured) - len(flags))


def fault_groups(ops, total, units, flags, shift):
    """Backpropagate final signatures. Each yield is one physical location."""
    x = list(units) + [0] * (total - len(units))
    z = [0] * total
    bits = {q: 1 << (shift+i) for i, q in enumerate(flags)}

    def axes(q):
        return (x[q], x[q] ^ z[q], z[q])

    for gate, q, *args in reversed(ops):
        if gate == "M":
            x[q] = bits.get(q, 0)
            yield "readout", [x[q]]
        elif gate == "CX":
            t = args[0]
            yield "CX", [a ^ b for a, b in product((0, *axes(q)), (0, *axes(t)))][1:]
            x[q] ^= x[t]
            z[t] ^= z[q]
        elif gate == "H":
            yield "H", axes(q)
            x[q], z[q] = z[q], x[q]
        elif gate != "Z_IF":  # Terminal Z corrections cannot change the X component.
            raise ValueError(gate)
    for q in range(total):
        yield "input", axes(q)


def higher_orders(events, shift, light2, units, t):
    # Once orders 1-2 pass, adding any unflagged single fault to a passing
    # silent-pattern combination increases the weight by at most one.
    singles, pairs = defaultdict(set), defaultdict(set)
    flagged = {e for e in events if e >> shift}
    mask = (1 << shift) - 1
    for e in flagged:
        singles[e >> shift].add(e & mask)
    for a, b in combinations(flagged, 2):
        pairs[(a ^ b) >> shift].add((a ^ b) & mask)
    # Repeated identical signatures cancel. Allow even same-location pairs:
    # passing this superset proves zero without counting its multiplicities.
    # Silent triples (quadruples) split into a single and a pair (two
    # pairs) with identical detector bits. Only their data bits remain.
    light3 = {a ^ b for a in light2 for b in {0, *units}}
    triples = {a ^ b for p in singles for a in singles[p] for b in pairs.get(p, ())}
    if not triples <= light3:
        raise ValueError("Potential silent triple, expand to distinct locations")
    sizes = {3: len(triples)}
    if t == 4:
        quads = {a ^ b for group in pairs.values() for a, b in combinations(group, 2)}
        if any(not any(s ^ a in light3 for a in units) for s in quads - light3):
            raise ValueError("Potential silent quadruple, expand to distinct locations")
        sizes[4] = len(quads)
    return sizes


def target(n, x, z):
    checks = target_checks(n, list(map(support, x.values())), list(map(support, z.values())))
    rows = checks[len(x):]
    units = [sum(bool(p[q]) << i for i, p in enumerate(rows)) for q in range(n)]
    return checks, units


def score(d, method, *, x_order=(1, 0, 3, 2)):
    n, total, t = d*d, 2*d*d-1, (d-1)//2
    x, z = layout(d)
    checks, units = target(n, x, z)
    ops = encoder(d, x, z, method, x_order=x_order)
    flags, branches = ideal(ops, checks, z)
    metrics = resources(ops, n, total)
    metrics["detectors"] = len(flags)
    shift = len(checks) - len(x)
    mask = (1 << shift)-1
    light1 = {0, *units}
    groups = list(fault_groups(ops, total, units, flags, shift))
    events = [e for _, group in groups for e in group]
    heavy = [e for e in events if (e & mask) not in light1]
    metrics["silent1"] = sum(e >> shift == 0 for e in heavy)
    counts = Counter()
    for kind, group in groups:
        counts[kind] += len(group)
    result = dict(metrics=metrics, target_checks_passed=n, ideal_branches=branches,
                  single_faults=len(events), single_faults_by_kind=counts,
                  silent1_if_flags_ignored=len(heavy))
    if method == "ME-ancilla":
        result["x_order"] = x_order
        readout = [op for op in ops if op[0] != "Z_IF"]
        result["depth_through_readout"] = resources(readout, n, total)["depth"]
    if flags:
        alarms = {e >> shift for e in heavy if e >> shift}
        costs = Counter()
        for _, group in groups:
            for e in group:
                if (e >> shift) in alarms:
                    costs["waste" if (e & mask) in light1 else "herald"] += 15 // len(group)
        for name in ("herald", "waste"):
            cost = Fraction(costs[name], 15)
            result["exact_" + name] = str(cost)
            metrics[name] = float(cost)
    if t >= 2:
        light2 = {a ^ b for a in light1 for b in light1}
        # Count pairs of physical faults, retaining multiplicity but excluding
        # pairs at the same location. A nonzero pattern occupies the high bits.
        seen, by_kind = Counter(), Counter()
        pairs = 0
        for kind, group in groups:
            for e in group:
                for (prev, other), count in seen.items():
                    s = e ^ other
                    if s >> shift == 0 and s not in light2:
                        by_kind["+".join(sorted((prev, kind)))] += count
            pairs += len(group) * sum(seen.values())
            seen.update((kind, e) for e in group)
        result["silent2_by_kind"] = dict(sorted(by_kind.items()))
        metrics["silent2"] = silent = sum(by_kind.values())
        result["distinct_location_fault_pairs"] = pairs
        if t > 2 and metrics["silent1"] == silent == 0:
            sizes = higher_orders(events, shift, light2, units, t)
            result["higher_order_signature_counts"] = sizes
            for order in sizes:
                metrics[f"silent{order}"] = 0
    return result


def depths(ops, n, total):
    def packed(**timing):
        return resources(ops, n, total, **timing)["depth"]
    return dict(explicit=packed(), zero_duration=packed(conditional_layers=0),
                ignore_readout_dependency=packed(wait_for_measurement=False))


def depth_comparison():
    rows = {"fig5-rm-to-steane": depths(reverse(), 22, 38),
            "fig6-rm-hadamard": depths(lahiri_rm_hadamard.circuit(), 15, 17),
            "gross": depths(lahiri_gross.encoder(*lahiri_gross.checks()),
                            lahiri_gross.N, lahiri_gross.TOTAL)}
    for d in (3, 5, 7, 9):
        n, total = d*d, 2*d*d-1
        x, z = layout(d)
        rows[f"ours-d{d}"] = depths(encoder(d, x, z, "ours"), n, total)
        # Without feedback, certify X_i * Z_ancilla_i = +1 for every i.
        # The independent outcomes then give exactly one all-positive branch.
        checks, _ = target(n, x, z)
        for p, a in zip(checks, x):
            p += stim.PauliString(total-n)
            p[a] = "Z"
        for method, order in (("ME", "1032"), ("ME-ancilla", "3201")):
            ops = encoder(d, x, z, method, x_order=tuple(map(int, order)))
            raw = [op for op in ops if op[0] != "Z_IF"]
            _, count = ideal(raw, checks, {})
            rows[f"{method}-{order}-d{d}"] = dict(
                **depths(ops, n, total), raw_branches=count, correct_without_frame=1)
    return rows


def local_order_bounds(d, data_h, ancilla_h):
    """Lower bounds for one X-check round, even with incompatible local orders."""
    x, z = layout(d)
    _, units = target(d*d, x, z)
    light2 = {a ^ b for a in {0, *units} for b in {0, *units}}

    def pattern(corners, order):
        # Each CX contributes its site, the remaining suffix and their XOR
        # four times each. The full support is a stabilizer. Keep duplicates.
        u = [units[corners[i]] for i in order if corners[i] is not None]
        if len(u) == 2:
            return ((u[0], 16),)
        a, b, c, e = u
        return tuple(sorted(((a, 12), (b, 4), (c, 4), (e, 12), (a ^ b, 8))))

    def cost(left, right):
        return sum(i*j for a, i in left for b, j in right if a ^ b not in light2)

    inputs = [(u, 2) for u in units]

    def minima(orders):
        options = [{pattern(corners, o) for o in orders} for corners in x.values()]
        # Two faults within one check reduce to weight <= 2. Minimize each
        # cross-check pair independently, relaxing the shared-order constraint.
        cx = sum(min(cost(a, b) for a in left for b in right)
                 for left, right in combinations(options, 2))
        inp = sum(min(cost(a, inputs) for a in group) for group in options)
        return {"CX+CX": cx, "CX+input": inp, "CX+H": 2*inp}

    horizontal = [tuple(map(int, label)) for label in data_h]
    for label, order in zip(data_h, horizontal):
        counts = minima([order])
        # Ancilla H faults have zero X signature.
        ancilla = {k: v for k, v in counts.items() if k != "CX+H"}
        for row, expected in ((data_h[label], counts), (ancilla_h[label], ancilla)):
            if expected != row["silent2_by_kind"] or sum(expected.values()) != row["silent2"]:
                raise ValueError(f"Local pair counts disagree for d={d}, order={label}")

    bounds = {"uniform_circuits_checked": 2*len(horizontal)}
    for label, orders in (("horizontal", horizontal), ("unrestricted", list(permutations(range(4))))):
        counts = minima(orders)
        bounds[label] = dict(orders_per_bulk_check=len(orders), data_h_by_kind=counts,
                             data_h_silent2_lower_bound=sum(counts.values()))
    return bounds


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    results = {f"{method}-d{d}": score(d, method) for d in (3, 5, 7, 9)
               for method in ("ours", "ME", "UEA") if d != 3 or method != "UEA"}
    # Separate the post-comparison diagnosis from the original ME reconstruction.
    for d in (3, 5, 7, 9):
        data_h, ancilla_h = {}, {}
        for order in permutations(range(4)):
            if order[0] // 2 != order[1] // 2:  # keep horizontal hooks
                continue
            label = "".join(map(str, order))
            if d == 3 and label not in ("1032", "3201"):
                continue
            row = score(d, "ME-ancilla", x_order=order)
            if label in ("1032", "3201"):
                results[f"ME-ancilla-{label}-d{d}"] = row
            if d > 3:
                data = results[f"ME-d{d}"] if label == "1032" else score(d, "ME", x_order=order)
                for table, case in ((data_h, data), (ancilla_h, row)):
                    table[label] = {**case["metrics"], "silent2_by_kind": case["silent2_by_kind"]}
        if ancilla_h:
            results[f"ME-ancilla-silent2-d{d}"] = {k: r["silent2"] for k, r in ancilla_h.items()}
            results[f"ME-comparison-d{d}"] = dict(data_h=data_h, ancilla_h=ancilla_h)
            results[f"ME-local-orders-d{d}"] = local_order_bounds(d, data_h, ancilla_h)
    results["depth_comparison"] = depth_comparison()
    args.output.write_text(json.dumps(results, indent=2) + "\n")
