"""Exact level-three [[5,1,3]] threshold for Fern quant-ph/0703258v3 Table III.

Python performs the exact small enumerations and bracketed root solves.  The
level-three orbit sum is evaluated by the independent C++17 kernel beside this
file.  Probability vectors are always ordered I,X,Y,Z; merging uses only
logical-Pauli XOR shifts.  No sampling, training, or printed-value seeding.
"""
import argparse
import csv
import functools
import itertools
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import fern_adaptive as fa

TOLERANCE = 5e-9  # percentage points
REFERENCE = {1: 6.29873094, 2: 6.29795843, 3: 6.29850925}
BRACKET = (0.0629, 0.0631)
SOURCE = Path(__file__).with_suffix('.cpp')


def convolve(rows):
    """Joint syndrome/logical distribution for five ordered I,X,Y,Z rows.

    State low bits are I,X,Z,Y, while each input and each four-entry syndrome
    row remains I,X,Y,Z.  This is also the independent integer-layout routine.
    """
    if len(rows) != 5:
        raise ValueError('the outer five-qubit code needs five ordered rows')
    a = [1] + [0] * 63
    for (dx, dz), (i, x, y, z) in zip(fa.increments('five'), rows, strict=True):
        a = [i * v + x * a[t ^ dx] + y * a[t ^ dx ^ dz] + z * a[t ^ dz]
             for t, v in enumerate(a)]
    return a


def syndrome_rows(joint):
    # Convert I,X,Z,Y state bits to the I,X,Y,Z input convention.
    return [tuple(joint[start+j] for j in (0,1,3,2)) for start in range(0,64,4)]


def canonical_integer(row):
    """Reduced posterior key and recovery shift, without permuting X,Y,Z."""
    if sum(row) <= 0 or min(row) < 0:
        raise ValueError('invalid joint row')
    best = None
    best_shift = None
    for shift in range(4):
        shifted = tuple(row[j ^ shift] for j in range(4))
        # All shifts have the same denominator, so raw tuples have the same
        # lexicographic order as normalized posterior tuples.
        if best is None or shifted > best:
            best, best_shift = shifted, shift
    divisor = math.gcd(*best)
    return tuple(v // divisor for v in best), best_shift


@functools.lru_cache(maxsize=None)
def level_one_layout(weight=13):
    """Exact integer-weight layout; two classes for the depolarizing channel."""
    groups = fa.enumerate_joint('five', (weight, 1, 1, 1))
    classes = {}
    syndrome_class = []
    shifts = []
    merged = []
    for row in groups:
        key, shift = canonical_integer(row)
        if key not in classes:
            classes[key] = len(classes)
            merged.append([0] * 4)
        index = classes[key]
        syndrome_class.append(index)
        shifts.append(shift)
        for j in range(4):
            merged[index][j] += row[j ^ shift]
    if len(classes) != 2:
        raise ArithmeticError('unexpected level-one class count')
    return (tuple(syndrome_class), tuple(shifts),
            tuple(tuple(row) for row in merged))


def posterior_entropy(classes):
    return math.fsum(weight * fa.shannon(row) for weight, row in classes)


def level_one_posteriors(p):
    """Merge raw syndromes only after their known logical-Pauli recovery."""
    syndrome_class, shifts, _ = level_one_layout()
    groups = fa.enumerate_joint('five', fa.channel_probs('III', p))
    merged = [[0.0] * 4 for _ in range(2)]
    for row, index, shift in zip(groups, syndrome_class, shifts, strict=True):
        for j in range(4):
            merged[index][j] += row[j ^ shift]
    return normalize_merged(merged)


def normalize_merged(merged):
    result = []
    for row in merged:
        weight = math.fsum(row)
        if not weight > 0.0:
            raise ArithmeticError('zero posterior-class probability')
        result.append((weight, tuple(v / weight for v in row)))
    if abs(math.fsum(weight for weight, _ in result) - 1.0) > 3e-13:
        raise ArithmeticError('posterior-class probability loss')
    return tuple(result)


@functools.lru_cache(maxsize=None)
def level_two_layout():
    """Use an exact integer point to resolve ties before translating each row."""
    one = level_one_layout()[2]
    classes = {}
    records = []
    for item in itertools.product(range(len(one)), repeat=5):
        joint = convolve([one[index] for index in item])
        for syndrome, row in enumerate(syndrome_rows(joint)):
            key, shift = canonical_integer(row)
            if key not in classes:
                classes[key] = len(classes)
            records.append((item, syndrome, classes[key], shift))
    if len(classes) != 20:
        raise ArithmeticError(f'unexpected level-two class count: {len(classes)}')
    return tuple(records), len(classes)


def level_two_posteriors(p):
    """The 20 level-two class probabilities and canonical logical posteriors."""
    one = level_one_posteriors(p)
    records, count = level_two_layout()
    merged = [[0.0] * 4 for _ in range(count)]
    previous_item = None
    joint = None
    prior = 0.0
    for item, syndrome, index, shift in records:
        if item != previous_item:
            joint = syndrome_rows(convolve([one[k][1] for k in item]))
            prior = math.prod(one[k][0] for k in item)
            previous_item = item
        row = joint[syndrome]
        norm = math.fsum(row)
        combined = math.fsum(merged[index])
        if norm <= 0.0 or prior < 0.0:
            raise ArithmeticError('invalid level-two branch')
        if combined and any(abs(row[j ^ shift] / norm - merged[index][j] / combined) > 3e-12
                            for j in range(4)):
            raise ArithmeticError('level-two posterior layout changed with p')
        for j in range(4):
            merged[index][j] += prior * row[j ^ shift]
    return normalize_merged(merged)


def dihedral_permutations():
    """Ordered position maps for five rotations and five reflections."""
    return tuple(tuple((reflection * i + shift) % 5 for i in range(5))
                 for reflection in (1, -1) for shift in range(5))


@functools.lru_cache(maxsize=None)
def dihedral_orbits(class_count):
    """Small-scale Python reference; the C++ kernel streams the 20-class case."""
    seen = set()
    orbits = []
    for item in itertools.product(range(class_count), repeat=5):
        if item in seen:
            continue
        images = {tuple(item[j] for j in perm) for perm in dihedral_permutations()}
        seen.update(images)
        orbits.append((min(images), len(images)))
    return tuple(orbits)


def orbit_count(class_count):
    """Burnside count for D5 acting on ordered five-tuples."""
    n = class_count
    return (n ** 5 + 4 * n + 5 * n ** 3) // 10


def level_three_reference(classes):
    """Direct Python orbit sum, intended for small independent test alphabets."""
    terms = []
    mass = []
    for item, multiplicity in dihedral_orbits(len(classes)):
        branch = multiplicity * math.prod(classes[index][0] for index in item)
        mass.append(branch)
        terms.append(branch * fa.outer_orbit_entropy('five', classes, item))
    if abs(math.fsum(mass) - 1.0) > 3e-12:
        raise ArithmeticError('level-three orbit probability loss')
    return math.fsum(terms)


def bracketed_root(residual, bracket=BRACKET):
    """Illinois secant iterations with a permanently sign-changing bracket."""
    lo, hi = bracket
    calls = []

    def evaluate(p):
        calls.append(p)
        return residual(p)

    flo, fhi = evaluate(lo), evaluate(hi)
    if not flo < 0.0 < fhi:
        raise ValueError(f'H-1 is not negative/positive at {bracket}: {(flo, fhi)}')
    side = 0
    root = hi
    value = fhi
    for _ in range(70):
        denominator = fhi - flo
        root = hi - fhi * (hi - lo) / denominator if denominator else (lo + hi) / 2.0
        if not lo < root < hi:
            root = (lo + hi) / 2.0
        value = evaluate(root)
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
        if abs(value) < 2e-13 or hi - lo < 2e-15:
            break
    if abs(value) > 2e-11:
        raise ArithmeticError(f'root residual did not converge: {value}')
    if calls[:2] != list(bracket):
        raise AssertionError('printed threshold was used as a root initial value')
    return root * 100.0, value, len(calls)


def comparison_row(level, calculated, residual, calls):
    paper = REFERENCE[level]
    delta = calculated - paper
    return dict(table='III', code='five', level=level,
                role='target' if level == 3 else 'validation',
                condition='(pX,pY,pZ)=(p,p,p)', paper=paper,
                calculated=calculated, delta=delta, residual=residual,
                tolerance=TOLERANCE, passed=abs(delta) <= TOLERANCE,
                root_evaluations=calls)


def lower_comparisons():
    """Only the two previously established validation cells, not new targets."""
    rows = []
    for level in (1, 2):
        calculated, residual, calls = bracketed_root(
            lambda p, k=level: fa.entropy('five', 'III', k, p) - 1.0)
        rows.append(comparison_row(level, calculated, residual, calls))
    return rows


def compiler_command(exe):
    cxx = os.environ.get('CXX', 'c++')
    if not shutil.which(cxx) and not Path(cxx).is_file():
        raise RuntimeError(f'C++ compiler not found: {cxx}; level 3 was not computed')
    command = [cxx, '-O3', '-std=c++17', '-ffp-contract=off']
    if sys.platform == 'darwin':
        try:
            sdk = subprocess.check_output(['xcrun', '--show-sdk-path'], text=True,
                                          stderr=subprocess.STDOUT).strip()
        except subprocess.CalledProcessError as error:
            raise RuntimeError('Darwin C++ SDK is unavailable; level 3 was not computed: '
                               + error.output.strip()) from error
        command.extend(['-isystem', sdk + '/usr/include/c++/v1'])
    return command + [str(SOURCE), '-o', str(exe)]


def compile_kernel(directory):
    exe = Path(directory) / 'fern_third_kernel'
    command = compiler_command(exe)
    try:
        completed = subprocess.run(command, capture_output=True, text=True, check=False)
    except OSError as error:
        raise RuntimeError(f'C++ compiler could not start; level 3 was not computed: {error}') from error
    if completed.returncode:
        detail = (completed.stderr or completed.stdout).strip()
        raise RuntimeError('C++17 kernel compilation failed; level 3 was not computed. '
                           f'Command: {command}\n{detail}')
    return exe


class CPPKernel:
    """Persistent single-thread process, so its orbit layout is built only once."""

    def __init__(self, executable):
        self.process = subprocess.Popen([str(executable)], stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                        text=True, bufsize=1)
        self.last_mass = None

    def entropy(self, classes):
        if len(classes) != 20:
            raise ValueError('the production kernel expects 20 level-two classes')
        lines = ['20\n']
        lines.extend('{:.17g} {:.17g} {:.17g} {:.17g} {:.17g}\n'.format(
            weight, *row) for weight, row in classes)
        self.process.stdin.write(''.join(lines))
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        if not line:
            error = self.process.stderr.read().strip()
            raise ArithmeticError(f'C++ kernel stopped: {error}')
        fields = line.split()
        if len(fields) != 3:
            raise ArithmeticError(f'invalid C++ kernel response: {line!r}')
        value, mass = float(fields[0]), float(fields[1])
        orbits = int(fields[2])
        self.last_mass = mass
        if orbits != orbit_count(20):
            raise ArithmeticError(f'wrong C++ orbit count: {orbits}')
        if abs(mass - 1.0) > 3e-12:
            raise ArithmeticError(f'C++ orbit probability loss: {mass}')
        return value

    def close(self):
        if self.process.stdin and not self.process.stdin.closed:
            self.process.stdin.close()
        try:
            self.process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        message = self.process.stderr.read().strip()
        self.process.stderr.close()
        self.process.stdout.close()
        if self.process.returncode:
            raise ArithmeticError(f'C++ kernel exited with {self.process.returncode}: {message}')

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def rounding_edge(exe):
    """Certify H>1 at the lower endpoint of the printed p interval."""
    from fractions import Fraction
    unit = 1 << 61
    # Sum 24 positive terms for ln(2), then bound the rest geometrically.
    ln2 = sum(Fraction(2, j*3**j) for j in range(1,49,2))
    ln2 += Fraction(2,49*3**49)*Fraction(9,8)
    p = (Fraction(str(REFERENCE[3]))-Fraction(5,10**9))/100
    n,den = p.numerator,p.denominator
    raw = fa.enumerate_joint('five',(den-3*n,n,n,n))
    indices,shifts,_ = level_one_layout()
    one = [[0]*4 for _ in range(2)]
    for row,i,s in zip(raw,indices,shifts,strict=True):
        for j in range(4):
            one[i][j] += row[j^s]
    records,count = level_two_layout()
    merged = [[0]*4 for _ in range(count)]
    for item,group in itertools.groupby(records,lambda r:r[0]):
        rows = syndrome_rows(convolve([one[k] for k in item]))
        for _,syndrome,i,s in group:
            for j in range(4):
                merged[i][j] += rows[syndrome][j^s]
    assert sum(map(sum,merged))==den**25
    data = [str(math.ceil(ln2*unit))]
    for row in merged:
        mass = sum(row)
        data.append(' '.join(map(str,[mass*unit//den**25]+[v*unit//mass for v in row])))
    lower = int(subprocess.check_output([exe,'--lower'],text=True,input='\n'.join(data)+'\n'))
    return dict(p_percent=str(100*p),scale=unit,entropy_lower_numerator=lower,
                residual_lower_bits=(lower-unit)/unit,above_one=lower>unit)


def display_checks(target):
    """Post-hoc display hypotheses on all eleven distinct roots, including hashing."""
    from decimal import Decimal, ROUND_HALF_UP, ROUND_HALF_EVEN
    archive = SOURCE.parents[1]/'results/fern-adaptive-20261217/comparison.csv'
    with archive.open() as stream:
        rows = [r for r in csv.DictReader(stream) if r['level']!='0' or r['code']=='five']
    rows.append(target)
    out = []
    for r in rows:
        x = Decimal(str(r['calculated']))
        paper = Decimal(str(r['paper']))
        nine = x.quantize(Decimal('1e-9'),rounding=ROUND_HALF_UP)
        candidates = {'direct':x,'nine_half_up':nine,'nine_even':nine}
        for digits in (10,11,12):
            width = Decimal('20')  # probability [0,0.2] expressed in percent
            while width>Decimal(100)*Decimal(10)**(-digits):
                width /= 2
            high = (x//width+1)*width
            candidates[f'upper_{digits}'] = high
            candidates[f'mid_{digits}'] = high-width/2
        display = {k:v.quantize(Decimal('1e-8'),rounding=(
            ROUND_HALF_EVEN if k=='nine_even' else ROUND_HALF_UP)) for k,v in candidates.items()}
        out.append(dict(table=r['table'],code=r['code'],level=int(r['level']),
                        paper=str(paper),root=str(x),display={k:str(v) for k,v in display.items()}))
    return dict(post_hoc=True,rows=out,count=len(out),
                matched={key:sum(Decimal(r['display'][key])==Decimal(r['paper']) for r in out)
                         for key in candidates})


def calculate():
    rows = lower_comparisons()
    with tempfile.TemporaryDirectory(prefix='fern-third-build-') as directory:
        exe = compile_kernel(directory)
        edge = rounding_edge(exe)
        with CPPKernel(exe) as kernel:
            def residual(p):
                classes = level_two_posteriors(p)
                return kernel.entropy(classes) - 1.0

            calculated, value, calls = bracketed_root(residual)
            rows.append(comparison_row(3, calculated, value, calls))
            probability_sum = kernel.last_mass
    return dict(
        paper='Jesse Fern, Correctable noise of quantum error correcting codes under adaptive concatenation',
        paper_version='arXiv:quant-ph/0703258v3',
        source_url='https://arxiv.org/pdf/quant-ph/0703258v3#page=4',
        source_pages='Table III p.4; Section IX',
        model='iid (I,X,Y,Z)=(1-3p,p,p,p); all syndromes retained; probability-weighted conditional logical entropy',
        metric='physical p (%) at the low-noise root H=1 bit',
        units='percent', tolerance_percentage_points=TOLERANCE,
        training_steps=0, sampling='none; exhaustive deterministic summation',
        implementation='20 XOR-shift posterior classes; D5 position orbits; C++17 single-thread XOR convolution',
        level_two_classes=20, level_three_orbits=orbit_count(20),
        level_three_probability_sum=probability_sum,
        display_checks=display_checks(rows[-1]),
        lower_rounding_edge=edge, root_bracket=list(BRACKET), cells_total=1,
        cells_passed=int(rows[-1]['passed']),
        validation_cells_passed=sum(row['passed'] for row in rows[:-1]),
        target_reproduced=rows[-1]['passed'], paper_reproduced=False,
        comparisons=rows)


def write_results(output, result):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    fields = ['table', 'code', 'level', 'role', 'condition', 'paper', 'calculated',
              'delta', 'residual', 'tolerance', 'passed', 'root_evaluations']
    with (output.parent / 'comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for row in result['comparisons']:
            writer.writerow({key: (f'{row[key]:+.12e}' if key in ('delta', 'residual')
                                   else row[key]) for key in fields})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True,
                        help='metrics.json path; comparison.csv is written beside it')
    args = parser.parse_args()
    try:
        result = calculate()
    except (RuntimeError, ArithmeticError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f'fern_third: {error}\n')
    write_results(args.output, result)


if __name__ == '__main__':
    main()
