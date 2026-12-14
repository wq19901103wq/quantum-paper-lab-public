"""Finite-block purification, quant-ph/9604024v2 §6.3. Pair numbers start at 1."""
import argparse
import json
import random
from heapq import heappop, heappush
from itertools import combinations, permutations
from math import prod
from pathlib import Path

import bdsw_five

KINDS = ("BXOR", "Ry", "Z", "XRx")


def inputs(n):
    yield (0,) * (2*n)
    for i in range(n):
        for pair in ((0, 1), (1, 0), (1, 1)):
            yield (0,) * (2*i) + pair + (0,) * (2*(n-i-1))


def apply(x, gate, flip=1, physical_z=False):
    """Apply to a single row or to packed input differences (flip=0)."""
    p = 2*(gate[1]-1)
    if gate[0] == "BXOR":
        q = 2*(gate[2]-1)
        x[p] ^= x[q]
        x[q+1] ^= x[p+1]
    elif gate[0] == "Ry":
        x[p], x[p+1] = x[p+1], x[p]
    elif gate[0] == "Z":
        x[p if physical_z else p+1] ^= flip  # Fig.18 phase vs. p.58 low bit
    elif gate[0] == "XRx":
        x[p+1] ^= x[p]
    else:
        raise ValueError(gate)


def differences(n):
    # Bit k is the XOR between two different inputs, one column per label bit.
    pairs = list(combinations(inputs(n), 2))
    return [sum((a[j] ^ b[j]) << k for k, (a, b) in enumerate(pairs))
            for j in range(2*n)]


def correctable(cols):
    detected = 0
    for j in range(3, len(cols), 2):
        detected |= cols[j]
    return not ((cols[0] | cols[1]) & ~detected)  # Eq. (74), not (75)


def replay(n, gates, physical_z=False):
    rows, lookup = [], {}
    for initial in inputs(n):
        state = list(initial)
        for gate in gates:
            apply(state, gate, physical_z=physical_z)
        measurement = bdsw_five.string(state[3::2])
        kept = bdsw_five.string(state[:2])
        lookup.setdefault(measurement, set()).add(kept)
        rows.append(dict(initial=bdsw_five.string(initial), final=bdsw_five.string(state),
                         measurement=measurement, required_xor=kept))
    return dict(operations=len(gates), bxor=sum(g[0] == "BXOR" for g in gates),
                gates=gates, eq74=all(len(s) == 1 for s in lookup.values()),
                eq75=len(lookup) == len(rows), rows=rows)


def monte_carlo(n, trials=8192, limit=256):
    seed = 20261214 + n
    rng = random.Random(seed)
    initial = differences(n)
    choices = [tuple(permutations(range(1, n+1), 2))] + [
        tuple((i,) for i in range(1, n+1))] * 3
    hits, selected = [], {}
    steps = 0
    for trial in range(1, trials+1):
        cols, gates = initial.copy(), []
        for _ in range(limit):
            kind = rng.randrange(4)
            gate = (KINDS[kind], *rng.choice(choices[kind]))
            gates.append(gate)
            apply(cols, gate, flip=0)
            if correctable(cols):
                hit = replay(n, gates)
                if not hit["eq74"]:
                    raise ArithmeticError("packed and row-wise recovery disagree")
                hits.append(dict(trial=trial, operations=hit["operations"],
                                 bxor=hit["bxor"], eq75=hit["eq75"]))
                for first, second in (("operations", "bxor"), ("bxor", "operations")):
                    old = selected.get(first)
                    if old is None or (hit[first], hit[second]) < (old[first], old[second]):
                        selected[first] = dict(trial=trial, **hit)
                break
        steps += len(gates)
    winners = {v["trial"]: v for v in selected.values()}
    return dict(n=n, seed=seed, trials=trials, limit=limit, steps=steps,
                misses=trials-len(hits), hit_counts=hits, winners=list(winners.values()),
                selected={k: v["trial"] for k, v in selected.items()})


def space_test(space, n):
    """Test all weight-one/two differences directly, without replaying the gates."""
    # Every difference is one or two single-site errors. If its syndrome
    # vanishes, it must map to phases of measured pairs only.
    even = sum(1 << (2*i) for i in range(n))
    singles = [a << (2*i) for i in range(n) for a in (1, 2, 3)]
    for x, y in combinations([0] + singles, 2):
        d = x ^ y
        if any((d & row).bit_count() % 2 for row in space):
            continue
        swapped = ((d & even) << 1) | ((d >> 1) & even)
        if swapped not in space:
            return False
    return True


def linear_map(images):
    """All XOR combinations, indexed by the subset bit mask."""
    words = [0]
    for v in images:
        words += [w ^ v for w in words]
    return words


def all_spaces(n):
    """Count isotropic (n-1)-spaces by successively choosing independent rows."""
    return prod(4**k-1 for k in range(2, n+1)) // prod(2**k-1 for k in range(1, n))


def exact(n, bxor_first=False):
    """Dijkstra on measurement row spaces, prepending one gate per edge.

    With M the measured rows and J swapping the bits in each pair, an
    undetected difference is harmless iff it belongs to J span(M): the
    free output bits are precisely the unmeasured phases of discarded pairs.
    This follows from A^-1 = J A^T J for the symplectic linear circuit A.
    Thus a basis change preserves Eq. (74). Input permutations preserve the
    test set and conjugate the gate set to itself with the same costs.
    """
    sites = range(1, n+1)
    gates = [("BXOR", *p) for p in permutations(sites, 2)]
    gates += [(kind, i) for kind in ("Ry", "XRx") for i in sites]
    maps = {}
    for gate in gates:
        # Output row i of a gate applied to the identity is e_i^T G.
        rows = [1 << i for i in range(2*n)]
        apply(rows, gate, flip=0)
        maps[gate] = linear_map(rows)
    perms = [linear_map([1 << (2*i+j) for i in p for j in (0, 1)])
             for p in permutations(range(n))]
    start = tuple(linear_map([1 << j for j in range(3, 2*n, 2)])[1:])
    frontier = [(0, 0, (), start)]
    closed = set()
    expanded = 0
    initial = differences(n)
    while frontier:
        a, b, path, space = heappop(frontier)
        if space in closed:
            continue
        expanded += 1
        closed.update(tuple(sorted(p[w] for w in space)) for p in perms)
        cols = initial.copy()
        for gate in path:
            apply(cols, gate, flip=0)
        passed = correctable(cols)
        if passed != space_test(space, n):
            raise ArithmeticError("row space and path disagree")
        if passed:
            winner = replay(n, path)
            if not winner["eq74"]:
                raise ArithmeticError("candidate failed replay")
            break
        for gate, transform in maps.items():
            child = tuple(sorted(transform[w] for w in space))
            if child not in closed:
                cost = int(gate[0] == "BXOR")
                da, db = (cost, 1) if bxor_first else (1, cost)
                heappush(frontier, (a+da, b+db, (gate,)+path, child))
    else:
        winner = None
        if len(closed) != all_spaces(n):
            raise ArithmeticError("incomplete exhaustion")
    return dict(n=n, primary="bxor" if bxor_first else "operations", orbits=expanded,
                covered=len(closed), total_spaces=all_spaces(n), winner=winner)


def state_check(gates):
    """Five-pair QECC via Fig.16. Propagate both logical amplitudes for each error.

    Construct actual complex unitaries, never infer acceptance from Bell bits.
    Z means physical Z here (as in Table 1). Keep both recovery conventions.
    """
    import numpy as np
    import bdsw_codewords as c

    candidate = replay(5, gates, physical_z=True)
    alice = bob = np.eye(32, dtype=complex)
    for gate in candidate["gates"]:
        if gate[0] == "XRx":
            rx = (c.I + 1j*c.X) / np.sqrt(2)
            a, b = c.local_gate(c.X @ rx, gate[1]), c.local_gate(rx, gate[1])
        else:
            a, b = c.gate_matrix(gate), c.gate_matrix(gate, z_on_u1=False)
        alice, bob = a @ alice, b @ bob
    encoded = alice.T[:, [0, 16]]
    conditions = c.correction_conditions(encoded)
    conditions.pop("rows")
    pauli = {"00": c.I, "01": c.X, "10": c.Z, "11": c.Y}
    errors = dict(c.error_operators())
    rows = []
    for prediction in candidate["rows"]:
        bits = prediction["initial"]
        name = "I"
        for i in range(5):
            pair = bits[2*i:2*i+2]
            if pair != "00":
                name = {"01": "X", "10": "Z", "11": "Y"}[pair] + str(i+1)
                break
        out = (bob @ errors[name] @ encoded).reshape(2, 16, 2)
        pos = int(prediction["measurement"], 2)
        leakage = float(np.max(abs(np.delete(out, pos, axis=1))))
        label = prediction["required_xor"]

        def residual(operation):
            block = operation @ out[:, pos, :]
            trace = np.trace(block)
            phase = trace / abs(trace) if abs(trace) > 1e-12 else 1
            return float(np.max(abs(block - phase*c.I)))

        rows.append(dict(error=name, syndrome=f"{pos:04b}", required_xor=label,
                         leakage=leakage,
                         table1=residual(pauli[label]), eq73=residual(pauli[label[::-1]])))
    return dict(conditions=conditions, rows=rows, tolerance=c.TOLERANCE,
                **{k: sum(max(r["leakage"], r[k]) <= c.TOLERANCE for r in rows)
                   for k in ("table1", "eq73")})


def evaluate():
    from bdsw_minimize import evaluate as minimize
    from bdsw_codewords import evaluate as codewords

    searches = [exact(n, first) for n in (3, 4, 5) for first in (False, True)]
    for result in searches:
        if result["winner"] is not None and result["n"] == 5:
            result["state_check"] = state_check(result["winner"]["gates"])
    random_search = [monte_carlo(n) for n in (3, 4, 5)]
    for winner in random_search[-1]["winners"]:
        winner["state_check"] = state_check(winner["gates"])
    return dict(paper="quant-ph/9604024v2", paper_reproduced=False, training_steps=0,
                monte_carlo=random_search, figure18=state_check(bdsw_five.GATES),
                exact=searches,
                four_states=minimize(), codewords=codewords())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = evaluate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
