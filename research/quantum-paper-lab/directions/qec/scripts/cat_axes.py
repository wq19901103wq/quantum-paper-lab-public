"""All effective single-qubit Clifford axes, retaining all syndrome flags.

Only Python's standard library is used. Axis names are images of X,Y,Z;
the existing cat coordinates index probabilities as I,Z,X,Y (2*x+z).
"""
import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path

from cat_capacity import cat_flags, conditional_information, hashing, single_rate, threshold

AXES = tuple(''.join(p) for p in itertools.permutations('XYZ'))
PAULI = {'I': 0, 'Z': 1, 'X': 2, 'Y': 3}
BASE = Path(__file__).resolve().parents[1] / 'results/cat-capacity-20261214'
REFERENCE_SHA = 'fdb3a789f22cb5c16f0df75bc87d3683b157bd49e263f4ebd7873c17c16ab53c'
CANDIDATES = ((3, 3), (3, 5), (5, 3), (5, 5))


def permute(channel, axes):
    if axes not in AXES:
        raise ValueError('axes must be a permutation of XYZ')
    result = [channel[0], 0.0, 0.0, 0.0]
    for old, new in zip('XYZ', axes):
        result[PAULI[new]] = channel[PAULI[old]]
    return tuple(result)


def flags(inner, outer, f, axes):
    """Weight classes of inner syndromes, then multisets of outer blocks.

    Each class contains C(inner-1,w) distinct retained flags with identical
    joint logical masses. Summing their entropy contributions with this
    multiplicity does not discard a flag. Outer blocks can be permuted:
    reanchoring their reference x only relabels syndrome/logical cosets.
    """
    if not isinstance(outer, int) or outer < 1 or axes not in AXES:
        raise ValueError('positive integer outer and valid axes required')
    base = [(m, permute(p, axes)) for m, p in cat_flags(inner, f)]
    for indices in itertools.combinations_with_replacement(range(inner), outer):
        mult = math.factorial(outer)
        for i in range(inner):
            mult //= math.factorial(indices.count(i))
        channels = []
        for i in indices:
            m, p = base[i]
            mult *= m
            channels.append(p)
        for bits in itertools.product((0, 1), repeat=outer-1):
            pattern = (0,) + bits
            values = []
            for logical_x in (0, 1):
                total = contrast = 1.0
                for channel, bit in zip(channels, pattern):
                    x = bit ^ logical_x
                    a, b = channel[2*x:2*x+2]
                    total *= a+b
                    contrast *= a-b
                values.extend(((total+contrast)/2, (total-contrast)/2))
            yield mult, tuple(values)


def rate(inner, outer, f, axes):
    return conditional_information(flags(inner, outer, f, axes))/(inner*outer)


def mixed_flags(inner, outer, f, fixed_z_blocks):
    """All blockwise axes modulo inner X/Y symmetry and outer local S.

    A block has just two classes: fix old Z (XYZ), or move it (ZYX).
    Permuting blocks makes only their counts relevant. Within each group
    compress the retained inner flags into multisets, not averaged channels.
    """
    if (not isinstance(outer, int) or outer < 1 or
            not isinstance(fixed_z_blocks, int) or not 0 <= fixed_z_blocks <= outer):
        raise ValueError('positive outer and fixed_z_blocks in [0,outer] required')
    base = cat_flags(inner, f)

    def group(size, axis):
        channels = [(m, permute(p, axis)) for m, p in base]
        for indices in itertools.combinations_with_replacement(range(inner), size):
            mult = math.factorial(size)
            for i in range(inner):
                mult //= math.factorial(indices.count(i))
            for i in indices:
                mult *= channels[i][0]
            yield mult, [channels[i][1] for i in indices]

    left = list(group(fixed_z_blocks, 'XYZ'))
    right = list(group(outer-fixed_z_blocks, 'ZYX'))
    for (ml, cl), (mr, cr) in itertools.product(left, right):
        channels = cl+cr
        for bits in itertools.product((0, 1), repeat=outer-1):
            pattern = (0,)+bits
            values = []
            for logical_x in (0, 1):
                total = contrast = 1.0
                for channel, bit in zip(channels, pattern):
                    x = bit ^ logical_x
                    a, b = channel[2*x:2*x+2]
                    total *= a+b
                    contrast *= a-b
                values.extend(((total+contrast)/2, (total-contrast)/2))
            yield ml*mr, tuple(values)


def mixed_rate(inner, outer, f, fixed_z_blocks):
    return conditional_information(mixed_flags(inner, outer, f, fixed_z_blocks))/(inner*outer)


def calculate():
    raw = (BASE/'reference.csv').read_bytes()
    if hashlib.sha256(raw).hexdigest() != REFERENCE_SHA:
        raise ValueError('reference.csv version mismatch')
    refs = {r['method']: r for r in csv.DictReader(raw.decode().splitlines())}
    rows = []

    def add(method, axes, metric, value, fidelity=None):
        ref = refs.get(method) if metric == 'critical_fidelity' else None
        paper = float(ref['paper']) if ref else None
        delta = value-paper if paper is not None else None
        rows.append(dict(method=method, axes=axes, metric=metric, fidelity=fidelity,
                         paper=paper, calculated=value, delta=delta,
                         tolerance=5e-6 if ref else None,
                         passed=abs(delta) <= 5e-6 if ref else None,
                         source=ref['source'] if ref else None,
                         condition='iid depolarizing; all inner/outer syndromes retained',
                         achievable_rate=max(0, value) if fidelity is not None else None))

    for axes in AXES:
        for n, m in CANDIDATES:
            name = f'cat_{n}x{m}'
            add(name, axes, 'critical_fidelity', threshold(lambda f: rate(n, m, f, axes)))
            if name in refs:
                f = float(refs[name]['paper'])
                add(name, axes, 'rate_at_paper_threshold', rate(n, m, f, axes), f)
    add('hashing', 'baseline', 'critical_fidelity', threshold(hashing))
    f = float(refs['hashing']['paper'])
    add('hashing', 'baseline', 'rate_at_paper_threshold', hashing(f), f)
    for n in range(1, 15):
        add(f'cat_{n}', 'single', 'critical_fidelity', threshold(lambda f: single_rate(n, f)))
    def asymptotic(f):
        q = (1-f)/3
        return (f-q)**2/(f+q)-math.sqrt(8*q*(f+q))
    add('cat_inf', 'single', 'critical_fidelity', threshold(asymptotic))
    counts = {a: sum(r['passed'] is True for r in rows if r['axes'] == a) for a in AXES}
    feasible = [a for a in AXES if counts[a] == 3]
    mixed_summary = {}
    for n, m in CANDIDATES:
        name = f'cat_{n}x{m}'
        matches = []
        for k in range(m+1):
            convention = f'blockwise_fixed_Z={k}/{m}'
            value = threshold(lambda f: mixed_rate(n, m, f, k))
            add(name, convention, 'critical_fidelity', value)
            if name in refs:
                f = float(refs[name]['paper'])
                add(name, convention, 'rate_at_paper_threshold', mixed_rate(n, m, f, k), f)
                if abs(value-f) <= 5e-6:
                    matches.append(k)
        mixed_summary[name] = dict(classes=m+1, matching_fixed_z_block_counts=matches,
                                   has_paper_reference=name in refs)
    return dict(source_url='https://arxiv.org/pdf/quant-ph/9706061v3',
                reference_sha256=REFERENCE_SHA, axes_images_of='XYZ',
                cliffords=24, effective_axis_permutations=6, root_iterations=44,
                threshold_tolerance=5e-6, training_steps=0,
                uniform_axes_pass_counts=counts, feasible_uniform_axes=feasible,
                block_dependent_axes_status='complete: all two-class block count patterns',
                block_dependent_axes=mixed_summary,
                paper_reproduced=False, comparisons=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path, help='path to metrics.json')
    args = parser.parse_args()
    result = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    with args.output.with_name('comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(result['comparisons'][0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['comparisons'])
    print(json.dumps(result['uniform_axes_pass_counts'], sort_keys=True))


if __name__ == '__main__':
    main()
