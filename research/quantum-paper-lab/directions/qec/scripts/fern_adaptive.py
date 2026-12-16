"""Exact syndrome-entropy thresholds for Fern's adaptive concatenation tables.

Jesse Fern, arXiv:quant-ph/0703258v3, Tables III/IV and Section IX.
Only Python's standard library is used; no training or sampling is performed.
Probability vectors are ordered I,X,Y,Z throughout the public interface.
"""
import argparse
import csv
import functools
import itertools
import json
import math
from pathlib import Path

TOLERANCE = 5e-9  # percentage points
REFERENCE = {
    'III': ((6.30965616, 6.30965616),
            (6.29873094, 6.25921455),
            (6.29795843, 6.26714580)),
    'IV': ((11.00278644, 11.00278644),
           (10.94668310, 10.94286393),
           (10.94728109, 10.95683308)),
}
CODE_NAMES = ('five', 'steane')


def channel_probs(table, p):
    """Physical probabilities in the order I,X,Y,Z."""
    if not 0.0 <= p <= (1/3 if table == 'III' else .5):
        raise ValueError('invalid physical error probability')
    if table == 'III':
        return (1.0 - 3.0 * p, p, p, p)
    if table == 'IV':
        return ((1.0 - p) ** 2, p * (1.0 - p), p * p, p * (1.0 - p))
    raise ValueError('unknown table')


@functools.lru_cache(maxsize=None)
def increments(code):
    """State increments for physical X,Z; state = syndrome << 2 | I/X/Z/Y."""
    if code == 'steane':
        return tuple((1 + 4 * i, 2 + 32 * i) for i in range(1, 8))
    if code != 'five':
        raise ValueError('unknown code')
    result = []
    for pos in range(5):
        sx = sz = 0
        for shift in range(4):
            # Four independent cyclic shifts of X Z Z X I.
            generator = ('XZZXI'[(pos - shift) % 5])
            if generator == 'Z':
                sx |= 1 << shift
            elif generator == 'X':
                sz |= 1 << shift
        result.append((1 + 4 * sx, 2 + 4 * sz))
    return tuple(result)


@functools.lru_cache(maxsize=None)
def permutations(code):
    n = 5 if code == 'five' else 7
    if code == 'five':
        return tuple(tuple((i + shift) % n for i in range(n))
                     for shift in range(n))
    # Automorphisms of the Fano plane: ordered basis images a,b,c.
    result = []
    for a, b, c in itertools.product(range(1, 8), repeat=3):
        if len({a, b, c}) == 3 and a ^ b != c:
            line = (a, b, a ^ b, c, a ^ c, b ^ c, a ^ b ^ c)
            result.append(tuple(v - 1 for v in line))
    return tuple(result)


def enumerate_joint(code, probabilities):
    """Enumerate 4^n errors into unnormalized P(syndrome, logical)."""
    n = len(increments(code))
    groups = [[0.0] * 4 for _ in range(2 ** (n - 1))] \
        if isinstance(probabilities[0], float) else [[0] * 4 for _ in range(2 ** (n - 1))]
    for errors in itertools.product(range(4), repeat=n):
        state = 0
        mass = 1.0 if isinstance(probabilities[0], float) else 1
        for pos, error in enumerate(errors):
            if error:
                x, z = increments(code)[pos]
                if error == 1:       # X
                    state ^= x
                elif error == 2:     # Y
                    state ^= x ^ z
                else:                # Z
                    state ^= z
                mass *= probabilities[error]
            else:
                mass *= probabilities[0]
        # Convert low bits I,X,Z,Y to the interface order I,X,Y,Z.
        row = groups[state >> 2]
        logical = (0, 1, 3, 2)[state & 3]
        row[logical] += mass
    return groups


def canonical(row):
    """Canonical posterior and its recovery shift under logical Paulis."""
    total = math.fsum(row) if isinstance(row[0], float) else sum(row)
    candidates = [(tuple(row[i ^ shift] / total for i in range(4)), shift)
                  for shift in range(4)]
    return max(candidates, key=lambda item: item[0])


@functools.lru_cache(maxsize=None)
def layout(code, table):
    """Posterior classes and their position-automorphism orbits."""
    weights = (13, 1, 1, 1) if table == 'III' else (81, 9, 1, 9)
    groups = enumerate_joint(code, weights)
    classes = {}
    syndrome_class = []
    shifts = []
    for row in groups:
        key, shift = canonical(row)
        if key not in classes:
            classes[key] = len(classes)
        index = classes[key]
        syndrome_class.append(index)
        shifts.append(shift)
    n = len(increments(code))
    seen = set()
    orbits = []
    for item in itertools.product(range(len(classes)), repeat=n):
        if item in seen:
            continue
        images = {tuple(item[j] for j in perm) for perm in permutations(code)}
        representative = min(images)
        seen.update(images)
        orbits.append((representative, len(images)))
    return syndrome_class, shifts, orbits


def class_posteriors(code, table, p):
    """Merge inner syndromes only after canonical Pauli recovery."""
    groups = enumerate_joint(code, channel_probs(table, p))
    syndrome_class, shifts, _ = layout(code, table)
    merged = [[0.0] * 4 for _ in range(max(syndrome_class) + 1)]
    for row, index, shift in zip(groups, syndrome_class, shifts):
        norm = math.fsum(row)
        combined = math.fsum(merged[index])
        if norm and combined and any(abs(row[j ^ shift]/norm - merged[index][j]/combined) > 1e-12
                                     for j in range(4)):
            raise ValueError('inequivalent posterior class')
        for j in range(4):
            merged[index][j] += row[j ^ shift]
    result = []
    for row in merged:
        weight = math.fsum(row)
        result.append((weight, tuple(v / weight for v in row) if weight else (0.0,) * 4))
    return result


def shannon(probabilities):
    return -math.fsum(v * math.log2(v) for v in probabilities if v > 0.0)


def row_entropy(dp):
    """H(L|S) of an unnormalized outer joint distribution."""
    terms = []
    for start in range(0, len(dp), 4):
        row = dp[start:start + 4]
        total = math.fsum(row)
        terms.extend(v * math.log2(total / v) for v in row if v > 0.0)
    return math.fsum(terms)


def outer_orbit_entropy(code, posteriors, item):
    """Exact XOR convolution for one ordered inner-posterior combination."""
    a = [1.0] + [0.0] * (4 * 2 ** (len(item) - 1) - 1)
    for pos, index in enumerate(item):
        i, j, k, l = posteriors[index][1]
        # Posteriors use I,X,Y,Z. Y increments the joint state by x XOR z.
        x, z = increments(code)[pos]
        a = [i * v + j * a[t ^ x] + k * a[t ^ x ^ z] + l * a[t ^ z]
             for t, v in enumerate(a)]
    return row_entropy(a)


def entropy(code, table, level, p):
    """Average syndrome-conditioned logical Shannon entropy, in bits."""
    if level == 0:
        return shannon(channel_probs(table, p))
    posteriors = class_posteriors(code, table, p)
    if level == 1:
        return math.fsum(weight * shannon(row) for weight, row in posteriors)
    if level != 2:
        raise ValueError('level must be 0, 1, or 2')
    _, _, orbits = layout(code, table)
    terms = []
    for item, multiplicity in orbits:
        branch = multiplicity * math.prod(posteriors[index][0] for index in item)
        if branch:
            terms.append(branch * outer_orbit_entropy(code, posteriors, item))
    return math.fsum(terms)


def threshold(code, table, level):
    """Bracketed Illinois secant root of H-1, with a residual check."""
    calls = [0]
    def residual(p):
        calls[0] += 1
        return entropy(code, table, level, p) - 1.0
    lo, hi = 0.0, 0.2
    flo, fhi = residual(lo), residual(hi)
    if not flo < 0.0 < fhi:
        raise ValueError('root is not bracketed')
    root = hi
    value = fhi
    side = 0
    for _ in range(60):
        root = hi - fhi * (hi - lo) / (fhi - flo)
        if not lo < root < hi:
            root = (lo + hi) / 2.0
        value = residual(root)
        if value < 0.0:
            lo, flo = root, value
            if side == -1:
                fhi *= 0.5
            side = -1
        else:
            hi, fhi = root, value
            if side == 1:
                flo *= 0.5
            side = 1
        if abs(value) < 2e-14 or hi - lo < 2e-15:
            break
    if abs(value) > 1e-10:
        raise ArithmeticError('root residual did not converge')
    return root * 100.0, value, calls[0]


def calculate():
    rows = []
    for table in ('III', 'IV'):
        for level in range(3):
            for column, code in enumerate(CODE_NAMES):
                calculated, residual, calls = threshold(code, table, level)
                paper = REFERENCE[table][level][column]
                delta = calculated - paper
                rows.append(dict(table=table, code=code, level=level,
                                 condition='(pX,pY,pZ)=(p,p,p)' if table == 'III'
                                 else '(pX,pY,pZ)=(p-p^2,p^2,p-p^2)',
                                 paper=paper, calculated=calculated, delta=delta,
                                 residual=residual, tolerance=TOLERANCE,
                                 passed=abs(delta) <= TOLERANCE, root_evaluations=calls))
    return dict(
        paper='Jesse Fern, Correctable noise of quantum error correcting codes under adaptive concatenation',
        paper_version='arXiv:quant-ph/0703258v3',
        source_url='https://arxiv.org/pdf/quant-ph/0703258v3',
        source_pages='Tables III/IV p.4; Section IX',
        model=('iid Pauli channel; five-qubit perfect code and seven-qubit Steane code; '
               'exact syndrome/logical joint distributions; syndrome-weighted conditional entropy'),
        metric='physical p (%) at which average conditional logical entropy equals 1 bit',
        baseline='level 0: physical Pauli Shannon entropy, without a code',
        units='percent', tolerance_percentage_points=TOLERANCE,
        training_steps=0, sampling='none; exhaustive deterministic summation',
        implementation='Pauli-shift posterior merging, code-automorphism orbits, XOR dynamic programming',
        cells_total=len(rows), cells_passed=sum(row['passed'] for row in rows),
        table_scope_reproduced=all(row['passed'] for row in rows),
        paper_reproduced=False, comparisons=rows)


def write_results(output, result):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    fields = ['table', 'code', 'level', 'condition', 'paper', 'calculated',
              'delta', 'tolerance', 'passed']
    with (output.parent / 'comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for row in result['comparisons']:
            writer.writerow({key: (f'{row[key]:+.12e}' if key == 'delta' else row[key])
                             for key in fields})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True,
                        help='metrics.json path; comparison.csv is written beside it')
    args = parser.parse_args()
    write_results(args.output, calculate())


if __name__ == '__main__':
    main()
