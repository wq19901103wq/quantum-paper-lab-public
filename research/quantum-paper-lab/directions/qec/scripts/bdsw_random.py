#!/usr/bin/env python3
"""Fixed-6-BXOR random topology search, BDSW quant-ph/9604024v2 pp.57-61.

Five Bell pairs of (phase, amplitude) labels in GF(2)^10; keep pair 1 and
measure the amplitude bit of pairs 2-5 (four syndrome bits).  The gate library
is that of p.58: BXOR(i,j) (source phase ^= target phase, target amplitude ^=
source amplitude), bilateral Ry (swap a pair's two bits), unilateral Z
(p.58 low-bit convention, not physical phase flip) and the composite sigma_x B_x, written XRx (target
amplitude ^= phase).  Eq.(74) is the objective: inputs sharing a measurement
must require the same recovery on the kept pair; all 16 inputs (no error + 15
single-pair errors) must be decidable.  Eq.(75) (all syndromes distinct) is
recorded but not used for selection.  All arithmetic is exact GF(2), no
floating-point tolerance.

This is a LOCAL extension: it fixes exactly 6 BXOR, samples random topologies
from scratch (no known gate order as a start), counts distinct BXOR topologies modulo
the S5 pair relabelings, and completes each topology by exhaustive readout
enumeration: the measured bit of each of the four discarded pairs can be any
of the three nonzero linear combinations of that pair's two output rows, which
is exactly what an appended Ry or XRx realizes ("three-axis enumeration", Z is
a constant flip that cannot change input differences).  It is NOT the original
authors' search and does not replace the archived unconstrained random or
exact searches.  Reference numbers from the archived runs are kept for
comparison.

Python 3 standard library only, offline.  Writes --output metrics.json and a
comparison.csv beside it (LF endings).
"""
import argparse
import csv
import itertools
import json
import random
from pathlib import Path

PAIRS = 5
NBITS = 2 * PAIRS
SINGLE_KINDS = ("Ry", "XRx")  # Z is a constant flip; see module docstring.
EXACT_MIN_OPS = 9  # archived exact search minimum operations, 6 BXOR.
EXACT_REFERENCE = (  # archived exact-search winner, results/bdsw-search-20261214.
    ("BXOR", 1, 4), ("BXOR", 2, 3), ("BXOR", 3, 1), ("BXOR", 4, 2),
    ("BXOR", 1, 5), ("BXOR", 4, 1), ("Ry", 4), ("XRx", 3), ("XRx", 2))


def inputs():
    yield (0,) * NBITS
    for i in range(PAIRS):
        for err in ((0, 1), (1, 0), (1, 1)):
            yield (0,) * (2 * i) + err + (0,) * (2 * (PAIRS - i - 1))


INPUTS = list(inputs())


def string(values):
    return "".join(map(str, values))


def apply(x, gate, flip=1):
    """Apply one gate to a 10-bit state, or to packed difference columns."""
    if gate[0] == "BXOR":
        p, q = 2 * (gate[1] - 1), 2 * (gate[2] - 1)
        x[p] ^= x[q]
        x[q + 1] ^= x[p + 1]
    elif gate[0] == "Ry":
        p = 2 * (gate[1] - 1)
        x[p], x[p + 1] = x[p + 1], x[p]
    elif gate[0] == "XRx":
        p = 2 * (gate[1] - 1)
        x[p + 1] ^= x[p]
    elif gate[0] == "Z":
        x[2 * (gate[1] - 1) + 1] ^= flip
    else:
        raise ValueError(gate)


def differences():
    """One packed column per label bit over all C(16,2) input pairs."""
    pairs = list(itertools.combinations(INPUTS, 2))
    return [sum((a[j] ^ b[j]) << k for k, (a, b) in enumerate(pairs))
            for j in range(NBITS)]


DIFFERENCES = differences()  # deterministic; reused everywhere.


def bad_score(cols, readout=None):
    """Eq.(74): input-pairs whose kept-pair difference stays undetected."""
    if readout is None:
        readout = (1,) * (PAIRS - 1)  # default: amplitude bits, pairs 2-5.
    detected = 0
    for k, idx in enumerate(readout):
        p = 2 * (k + 1)
        if idx == 0:
            detected |= cols[p]
        elif idx == 1:
            detected |= cols[p + 1]
        elif idx == 2:
            detected |= cols[p] ^ cols[p + 1]
        else:
            raise ValueError(idx)
    return ((cols[0] | cols[1]) & ~detected).bit_count()


def correctable(cols):
    return bad_score(cols) == 0


def best_readout(cols):
    """Smallest bad_score over the 3^4 readout choices; returns (score, combo).

    Combo index per measured pair: 0 = phase row, 1 = amplitude row, 2 = XOR;
    these are exactly what appended Ry, (nothing) and XRx realize.  Among
    score-0 combos the one with the fewest suffix gates is preferred, then the
    lexicographically first.
    """
    best_score, best_combo = None, None
    zero = []
    for combo in itertools.product((0, 1, 2), repeat=PAIRS - 1):
        score = bad_score(cols, combo)
        if best_score is None or score < best_score:
            best_score, best_combo = score, combo
        if score == 0:
            zero.append(combo)
    if best_score == 0 and zero:
        best_combo = min(zero, key=lambda c: (sum(x != 1 for x in c), c))
    return best_score, best_combo


def suffix_gates(combo):
    """Gates appended to a 6-BXOR block that realize a readout combo."""
    gates = []
    for k, idx in enumerate(combo):
        pair = k + 2  # measured pairs are 2..5
        if idx == 0:
            gates.append(("Ry", pair))      # amplitude <- phase
        elif idx == 2:
            gates.append(("XRx", pair))     # amplitude <- phase^amplitude
    return gates


def replay(gates):
    """Per-input replay of Eq.(74)/(75); must agree with the packed check."""
    rows, lookup = [], {}
    for initial in INPUTS:
        state = list(initial)
        for gate in gates:
            apply(state, gate)
        measurement = string(state[3::2])
        kept = string(state[:2])
        lookup.setdefault(measurement, set()).add(kept)
        rows.append(dict(initial=string(initial), final=string(state),
                         measurement=measurement, required_xor=kept))
    return dict(operations=len(gates), bxor=sum(g[0] == "BXOR" for g in gates),
                split=len(gates) + sum(g[0] == "XRx" for g in gates),
                gates=list(gates),
                eq74=all(len(v) == 1 for v in lookup.values()),
                eq75=len(lookup) == len(rows), rows=rows)


def is_correctable(gates):
    cols = DIFFERENCES.copy()
    for gate in gates:
        apply(cols, gate, flip=0)
    return correctable(cols)


def canon_topology(topology):
    """Canonical label of a 6-BXOR sequence under pair relabelings (S5)."""
    best = None
    for perm in itertools.permutations(range(1, PAIRS + 1)):
        key = tuple((perm[i - 1], perm[j - 1]) for (_, i, j) in topology)
        if best is None or key < best:
            best = key
    return best


def canon_circuit(gates):
    """Canonical label of a full circuit under pair relabelings (S5)."""
    best = None
    for perm in itertools.permutations(range(1, PAIRS + 1)):
        key = tuple((g[0], perm[g[1] - 1], *(perm[t - 1] for t in g[2:]))
                    for g in gates)
        if best is None or key < best:
            best = key
    return best


def random_topology(rng):
    return tuple(("BXOR", i, j)
                 for i, j in (tuple(rng.sample(range(1, PAIRS + 1), 2))
                              for _ in range(6)))


def topology_cols(topology):
    cols = DIFFERENCES.copy()
    for gate in topology:
        apply(cols, gate, flip=0)
    return cols


def complete_and_prune(topology, combo):
    """6 BXOR + readout suffix, then remove redundant suffix gates."""
    circuit = list(topology) + suffix_gates(combo)
    while True:
        removed = False
        for i in range(len(topology), len(circuit)):
            trial = circuit[:i] + circuit[i + 1:]
            if is_correctable(trial):
                circuit = trial
                removed = True
                break
        if not removed:
            return circuit


def random_fixed_length(rng, length, trials, collect=False):
    """Uniform random circuits with exactly 6 BXOR and (length-6) singles."""
    hits = 0
    found = []
    for _ in range(trials):
        positions = set(rng.sample(range(length), 6))
        gates = []
        for pos in range(length):
            if pos in positions:
                gates.append(random_topology(rng)[0])
            else:
                gates.append((rng.choice(SINGLE_KINDS),
                              rng.randrange(1, PAIRS + 1)))
        cols = DIFFERENCES.copy()
        for gate in gates:
            apply(cols, gate, flip=0)
        if correctable(cols):
            hits += 1
            if collect and len(found) < 3:
                found.append(list(gates))
    return hits, found


def replay_rows(gates, implementation):
    rows = []
    state_lookup = {}
    records = []
    for initial in INPUTS:
        state = list(initial)
        for gate in gates:
            apply(state, gate)
        measurement = string(state[3::2])
        kept = string(state[:2])
        records.append((initial, state, measurement, kept))
        state_lookup.setdefault(measurement, set()).add(kept)
    for idx, (initial, state, measurement, kept) in enumerate(records, 1):
        rows.append(dict(i=idx, implementation=implementation,
                         initial=string(initial), final=string(state),
                         measurement=measurement, required_xor=kept,
                         syndrome_unique=len(state_lookup[measurement]) == 1))
    return rows


def evaluate(seed=20261215, greedy_trials=20000, max_suffix=PAIRS - 1,
             probe_lengths=None, probe_trials=1000):
    rng = random.Random(seed)
    if probe_lengths is None:
        probe_lengths = tuple(range(9, 17))
    hits = []
    tested = 0
    seen_orbit = set()
    ok_by_suffix = {}
    for trial in range(1, greedy_trials + 1):
        topology = random_topology(rng)
        tested += 1
        seen_orbit.add(canon_topology(topology))
        cols = topology_cols(topology)
        score, combo = best_readout(cols)
        suffix = suffix_gates(combo)
        if score != 0 or len(suffix) > max_suffix:
            continue
        circuit = complete_and_prune(topology, combo)
        record = replay(circuit)
        if not record["eq74"]:
            raise ArithmeticError("readout completion failed Eq.(74)")
        if record["eq74"] != is_correctable(circuit):
            raise ArithmeticError("packed and row-wise recovery disagree")
        if record["operations"] < EXACT_MIN_OPS:
            raise ArithmeticError(
                f"candidate below archived exact minimum {EXACT_MIN_OPS}")
        ok_by_suffix[len(suffix)] = ok_by_suffix.get(len(suffix), 0) + 1
        hits.append(dict(trial=trial, operations=record["operations"],
                         split=record["split"], bxor=record["bxor"],
                         suffix=record["operations"] - 6,  # post-prune length
                         eq75=record["eq75"],
                         topology=topology, combo=combo, gates=record["gates"]))
    hits.sort(key=lambda h: (h["operations"], h["trial"]))
    best = dict(hits[0]) if hits else None
    best_canon = canon_circuit(best["gates"]) if best else None
    exact_canon = canon_circuit(EXACT_REFERENCE)
    probe = []
    for length in probe_lengths:
        count, collected = random_fixed_length(rng, length, probe_trials)
        probe.append(dict(operations=length, bxor=6, trials=probe_trials,
                          hits=count, hit_rate=count / probe_trials,
                          examples=[replay(g)["gates"] for g in collected]))
    match = best is not None and best["operations"] == 11 and best["bxor"] == 6
    return dict(
        scope="quant-ph/9604024v2 pp.57-61: five-pair purification, fixed "
              "exactly 6 BXOR, random topology search (local extension)",
        paper_reproduced=False, training_steps=0, inputs=len(INPUTS),
        model="GF(2) Bell labels; Eq.(74) min distance one-pair error "
              "recovery; gate library of p.58; Z constant and excluded",
        seed=seed, budget=dict(greedy_trials=greedy_trials,
                               max_suffix=max_suffix,
                               probe_trials=probe_trials,
                               probe_lengths=list(probe_lengths)),
        gate_library=dict(kinds=["BXOR", "Ry", "XRx", "Z"],
                          composite="each sampled gate counts 1 (XRx=1)",
                          split="+1 per XRx (sigma_x and B_x)"),
        symmetry_counts=dict(group="S5 pair relabelings (symplectic)",
                                topologies_tested=tested,
                                distinct_orbits=len(seen_orbit),
                                repeats=tested - len(seen_orbit)),
        readout_enumeration=dict(
            per_pair_choices=3,
            choices=["phase row", "amplitude row", "phase^amplitude"],
            realization="appended Ry, nothing, appended XRx",
            hits_by_suffix_length=ok_by_suffix),
        greedy=dict(hits=hits, hit_count=len(hits),
                    best=best, matched_paper_claim=match,
                    split_matches_counts=best is not None and best["split"] == 11 and best["bxor"] == 6,
                    best_vs_exact=dict(
                        same_canonical_under_s5=(best_canon == exact_canon)
                        if best else None,
                        best_canonical=best_canon,
                        exact_canonical=exact_canon)),
        probe=probe,
        reference=dict(
            paper_claim=dict(operations=11, bxor=6,
                             source="quant-ph/9604024v2 p.61"),
            unconstrained_random_shortest=dict(
                operations=31, bxor=8, trial=2901,
                source="results/bdsw-search-20261214/metrics.json"),
            exact_shortest=dict(operations=9, bxor=6, split=11,
                                gates=list(EXACT_REFERENCE),
                                source="results/bdsw-search-20261214/metrics.json"),
            figure18=dict(layers=12, elementary_gates=14, bxor=7)),
        replay=dict(random_best=replay_rows(best["gates"], "random_best")
                    if best else [],
                    exact_reference=replay_rows(EXACT_REFERENCE,
                                                "exact_reference")))


def run(output, **kwargs):
    result = evaluate(**kwargs)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    fieldnames = ["i", "implementation", "initial", "final", "measurement",
                  "required_xor", "syndrome_unique"]
    with output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for rows in (result["replay"]["random_best"],
                     result["replay"]["exact_reference"]):
            writer.writerows(rows)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20261215)
    parser.add_argument("--greedy-trials", type=int, default=20000)
    parser.add_argument("--max-suffix", type=int, default=4)
    parser.add_argument("--probe-lengths", type=int, nargs="+",
                        default=list(range(9, 17)))
    parser.add_argument("--probe-trials", type=int, default=1000)
    args = parser.parse_args()
    result = run(args.output, seed=args.seed, greedy_trials=args.greedy_trials,
                 max_suffix=args.max_suffix,
                 probe_lengths=tuple(args.probe_lengths),
                 probe_trials=args.probe_trials)
    print(json.dumps({"seed": result["seed"], "greedy": result["greedy"],
                      "readout_enumeration":
                          result["readout_enumeration"]},
                     indent=2, ensure_ascii=False))
