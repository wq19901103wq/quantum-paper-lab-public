"""Fixed-coordinate inner flag loss; Python 3.11 standard library only."""
import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path

from cat_axes import BASE, REFERENCE_SHA, permute
from cat_capacity import cat_flags, conditional_information, threshold, two_rate

CODES = ((3, 5), (5, 3), (5, 5))
TOLERANCE = 5e-6
NUMERIC = 2e-12


def partitions(n):
    """Canonical restricted-growth enumeration, with no label duplicates."""
    if not isinstance(n, int) or n < 1:
        raise ValueError('positive integer required')

    def visit(labels):
        if len(labels) == n:
            yield tuple(tuple(i for i, v in enumerate(labels) if v == k)
                        for k in range(max(labels)+1))
            return
        for k in range(max(labels)+2):
            yield from visit(labels+[k])
    yield from visit([0])


def validate(n, groups):
    flat = [w for group in groups for w in group]
    if (not groups or any(not g for g in groups) or
            any(type(w) is not int for w in flat) or
            sorted(flat) != list(range(n))):
        raise ValueError('groups must partition weights 0..n-1')


def group_name(groups):
    return '|'.join(','.join(map(str, g)) for g in groups)


def refines(fine, coarse):
    return all(any(set(g) <= set(h) for h in coarse) for g in fine)


def grouped_channels(n, f, groups):
    validate(n, groups)
    base = cat_flags(n, f)
    # Sum joint masses with concrete syndrome multiplicities BEFORE Hadamard.
    return [permute(tuple(math.fsum(base[w][0]*base[w][1][j] for w in g)
                          for j in range(4)), 'ZYX') for g in groups]


def flags(n, m, f, groups):
    if not isinstance(m, int) or m < 1:
        raise ValueError('positive integer outer required')
    base = grouped_channels(n, f, groups)
    for indices in itertools.combinations_with_replacement(range(len(base)), m):
        mult = math.factorial(m)
        for i in range(len(base)):
            mult //= math.factorial(indices.count(i))
        channels = [base[i] for i in indices]
        for bits in itertools.product((0, 1), repeat=m-1):
            values = []
            for logical_x in (0, 1):
                total = contrast = 1.0
                for p, bit in zip(channels, (0,)+bits):
                    a, b = p[2*(bit ^ logical_x):2*(bit ^ logical_x)+2]
                    total *= a+b
                    contrast *= a-b
                values.extend(((total+contrast)/2, (total-contrast)/2))
            yield mult, tuple(values)


def rate(n, m, f, groups):
    return conditional_information(flags(n, m, f, groups))/(n*m)


def calculate():
    raw = (BASE/'reference.csv').read_bytes()
    if hashlib.sha256(raw).hexdigest() != REFERENCE_SHA:
        raise ValueError('reference.csv version mismatch')
    refs = {r['method']: r for r in csv.DictReader(raw.decode().splitlines())}
    rows, summaries = [], {}
    for n, m in CODES:
        method = f'cat_{n}x{m}'
        reference = refs[method]
        paper = float(reference['paper'])
        groups_list = list(partitions(n))
        full = tuple((i,) for i in range(n))
        main_root = threshold(lambda f: two_rate(n, m, f))
        points = sorted(set((0.25, 0.75, 0.81, paper, 0.9, 1.0)))
        entropies = []
        matches = []
        for groups in groups_list:
            root = threshold(lambda f: rate(n, m, f, groups))
            if root < main_root-NUMERIC:
                raise ArithmeticError('flag loss improved threshold')
            h = [1-n*m*rate(n, m, f, groups) for f in points]
            entropies.append(h)
            main = groups == full
            if main and abs(root-main_root) > NUMERIC:
                raise ArithmeticError('weight flags differ from complete record')
            name = group_name(groups)
            passed = abs(root-paper) <= TOLERANCE
            if passed:
                matches.append(name)
            rows.append(dict(method=method, partition=name,
                             model='full_record' if main else 'local_diagnostic',
                             groups=len(groups), paper=paper, calculated=root,
                             delta=root-paper, tolerance=TOLERANCE, passed=passed,
                             source=reference['source'],
                             threshold_increase=root-main_root,
                             rate_at_paper=rate(n, m, paper, groups),
                             entropy_at_paper=h[points.index(paper)]))
        # Include all strict refinement pairs, not only complete vs forgotten.
        gaps = [entropies[j][k]-entropies[i][k]
                for i, fine in enumerate(groups_list)
                for j, coarse in enumerate(groups_list)
                if fine != coarse and refines(fine, coarse)
                for k in range(len(points))]
        if min(gaps) < -NUMERIC:
            raise ArithmeticError('conditional entropy decreased after information loss')
        these = rows[-len(groups_list):]
        summaries[method] = dict(partitions=len(groups_list),
                                 complete_record_threshold=main_root,
                                 forgotten_threshold=these[0]['calculated'],
                                 matching_partitions=matches, fidelity_points=points,
                                 refinement_comparisons=len(gaps),
                                 minimum_entropy_increase=min(gaps),
                                 entropy_non_decrease=True)
    return dict(source_url='https://arxiv.org/pdf/quant-ph/9706061v3',
                reference_sha256=REFERENCE_SHA, root_iterations=44,
                root_bracket=[0.75, 1.0], threshold_tolerance=TOLERANCE,
                numeric_tolerance=NUMERIC, training_steps=0,
                model='iid depolarizing; fixed coordinates; Hadamard; all outer flags',
                complete_record_is_main_model=True, paper_reproduced=False,
                summaries=summaries, comparisons=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2,
                                     allow_nan=False)+'\n', encoding='utf-8', newline='\n')
    with args.output.with_name('comparison.csv').open(
            'w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(result['comparisons'][0]),
                                lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['comparisons'])
    print(json.dumps(result['summaries'], sort_keys=True))


if __name__ == '__main__':
    main()
