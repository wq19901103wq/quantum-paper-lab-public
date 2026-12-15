"""Figure 7 cat circuit: sparse complex amplitudes, independent of cat_flags."""
import argparse
import csv
import itertools
import json
import math
from pathlib import Path

BELLS = ("Phi+", "Phi-", "Psi+", "Psi-")
PAULIS = ("I", "X", "Y", "Z")
GRID = (0.0, .75, .80964, .81, .82, .9, 1.0)
TOL = 1e-12


def cnot(state, control, target):
    """Basis index bit 0 is reference; physical bits are 1,...,p."""
    return {b ^ ((1 << target) if b & (1 << control) else 0): a
            for b, a in state.items()}


def network(state, p):
    for target in range(p, 1, -1):
        state = cnot(state, 1, target)
    return state


def initial(p):
    if type(p) is not int or p < 1:
        raise ValueError("p must be a positive integer")
    a = complex(1 / math.sqrt(2))
    return {0: a, 3: a}


def pauli(state, position, operator):
    if operator not in PAULIS:
        raise ValueError("unknown Pauli")
    result = {}
    for b, a in state.items():
        bit = (b >> position) & 1
        phase = (1j if bit == 0 else -1j) if operator == "Y" else (
            -1 if bit and operator == "Z" else 1)
        out = b ^ ((1 << position) if operator in ("X", "Y") else 0)
        result[out] = a * phase
    return result


def evolve(error):
    """Encode Bell+zero ancillas, apply actual Pauli matrices, decode."""
    p = len(error)
    state = network(initial(p), p)
    for position, operator in enumerate(error, 1):
        state = pauli(state, position, operator)
    return network(state, p)


def project(state, p):
    """Joint Bell/ancilla projective amplitudes, no label rule used."""
    amplitudes = {}
    for basis, amplitude in state.items():
        r = basis & 1
        logical = (basis >> 1) & 1
        syndrome = tuple((basis >> j) & 1 for j in range(2, p + 1))
        x = logical ^ r
        for z in (0, 1):
            key = (syndrome, 2*x + z)
            amplitudes[key] = amplitudes.get(key, 0j) + (
                amplitude * (-1 if z and r else 1) / math.sqrt(2))
    return amplitudes


def predicted(error):
    """Independent Pauli conjugation rule, used only for comparison."""
    x = [int(e in ("X", "Y")) for e in error]
    z = sum(e in ("Y", "Z") for e in error) % 2
    return tuple(b ^ x[0] for b in x[1:]), 2*x[0] + z


def profile(p):
    """Weight coefficients come from measured amplitudes, not predicted labels."""
    initial(p)
    counts = {s: [[0.0]*(p+1) for _ in BELLS]
              for s in itertools.product((0, 1), repeat=p-1)}
    records = []
    norm_error = leakage = phase_error = 0.0
    mismatches = 0
    for error in itertools.product(PAULIS, repeat=p):
        state = evolve(error)
        projections = project(state, p)
        probabilities = {key: abs(a)**2 for key, a in projections.items()}
        key = max(probabilities, key=probabilities.get)
        norm_error = max(norm_error, abs(sum(abs(a)**2 for a in state.values())-1),
                         abs(math.fsum(probabilities.values())-1))
        leakage = max(leakage, abs(probabilities[key]-1),
                      math.fsum(v for k, v in probabilities.items() if k != key))
        mismatches += key != predicted(error)
        phase = projections[key]
        phase_error = max(phase_error, abs(phase - 1j**error.count("Y")))
        weight = sum(e != "I" for e in error)
        for (syndrome, bell), probability in probabilities.items():
            counts[syndrome][bell][weight] += probability
        records.append(dict(error="".join(error), syndrome="".join(map(str, key[0])),
                            bell=BELLS[key[1]], phase=[phase.real, phase.imag]))
    checks = dict(errors=4**p, label_mismatches=mismatches,
                  normalization_error=norm_error, bell_leakage=leakage,
                  phase_error=phase_error)
    if mismatches or max(norm_error, leakage, phase_error) > TOL:
        raise AssertionError(checks)
    return counts, records, checks


def distribution(counts, f):
    if not 0 <= f <= 1:
        raise ValueError("F must lie in [0,1]")
    p = len(next(iter(counts.values()))[0])-1
    q = (1-f)/3
    factors = [f**(p-w)*q**w for w in range(p+1)]
    return {s: [math.fsum(a*b for a, b in zip(weights, factors)) for weights in bells]
            for s, bells in counts.items()}


def equations(p, f):
    """Equivalent joint form of Eqs.36-39; each individual syndrome, no binomial."""
    q = (1-f)/3
    result = {}
    for s in itertools.product((0, 1), repeat=p-1):
        w = sum(s)
        a = (f+q)**(p-w)*(2*q)**w
        b = (f-q)**p if w == 0 else 0.0
        c = (f+q)**w*(2*q)**(p-w)
        result[s] = [(a+b)/2, (a-b)/2, c/2, c/2]
    return result


def entropy(probabilities):
    return -math.fsum(v*math.log2(v) for v in probabilities if v > 0)


def qss(joint):
    # Direct conditional entropy, not a difference of large entropies.
    terms = []
    for values in joint.values():
        mass = math.fsum(values)
        if mass:
            terms.append(mass*entropy([v/mass for v in values]))
    return math.fsum(terms)


def rate(counts, f):
    p = len(next(iter(counts)))+1
    return (1-qss(distribution(counts, f)))/p


def root(function):
    lo, hi = .75, 1.0
    if not function(lo) < 0 < function(hi):
        raise ValueError("zero not bracketed")
    for _ in range(48):
        mid = (lo+hi)/2
        if function(mid) > 0:
            hi = mid
        else:
            lo = mid
    return (lo+hi)/2


def calculate():
    # Imported strictly as a cross-check; circuit, projection, entropy and root
    # above do not call any old probability or entropy implementation.
    import cat_capacity as baseline
    references = (.81071, .81148, .80987, .81010, .80964)
    comparisons, runs = [], []
    for p, paper in enumerate(references, 1):
        counts, records, checks = profile(p)
        samples = []
        for f in GRID:
            joint = distribution(counts, f)
            analytic = equations(p, f)
            flags = baseline.cat_flags(p, f)
            formula_error = max(abs(v-analytic[s][i])
                                for s, values in joint.items() for i, v in enumerate(values))
            old_error = max(abs(v-flags[sum(s)][1][i])
                            for s, values in joint.items() for i, v in enumerate(values))
            conditional = qss(joint)
            old_entropy = 1-p*baseline.single_rate(p, f)
            item = dict(fidelity=f, conditional_entropy=conditional,
                        rate=(1-conditional)/p, formula_error=formula_error,
                        old_joint_error=old_error,
                        old_entropy_error=abs(conditional-old_entropy),
                        normalization_error=abs(math.fsum(map(math.fsum, joint.values()))-1),
                        joint=[dict(syndrome="".join(map(str, s)), masses=values)
                               for s, values in joint.items()])
            if max(formula_error, old_error, item["old_entropy_error"],
                   item["normalization_error"]) > TOL:
                raise AssertionError(item)
            samples.append(item)
        threshold = root(lambda f: rate(counts, f))
        old_threshold = baseline.threshold(lambda f: baseline.single_rate(p, f))
        row = dict(p=p, metric="critical_fidelity", paper=paper,
                   calculated=threshold, delta=threshold-paper,
                   tolerance=.000005, passed=abs(threshold-paper) <= .000005,
                   old_threshold=old_threshold, old_delta=threshold-old_threshold,
                   source="quant-ph/9706061v3 Table I")
        if abs(row["old_delta"]) > TOL:
            raise AssertionError(row)
        comparisons.append(row)
        runs.append(dict(p=p, checks=checks, error_outputs=records, samples=samples))
    return dict(paper="quant-ph/9706061v3", scope="Figure 7 single layer p=1..5",
                training_steps=0, root_iterations=48, all_syndromes_retained=True,
                amplitude_model="ideal CNOT; independent physical I/X/Y/Z; noiseless reference",
                paper_equations="Eqs. (36)-(39), per syndrome; Bell order Phi+, Phi-, Psi+, Psi-",
                comparisons=comparisons, runs=runs,
                scope_passed=all(r["passed"] for r in comparisons),
                paper_reproduced=False, two_layer_reproduced=False)


def write(output, result):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+"\n")
    with output.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(result["comparisons"][0]),
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["comparisons"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="metrics JSON file")
    args = parser.parse_args()
    result = calculate()
    write(args.output, result)
    print(json.dumps(dict(comparisons=result["comparisons"],
                          scope_passed=result["scope_passed"]), ensure_ascii=False))


if __name__ == "__main__":
    main()
