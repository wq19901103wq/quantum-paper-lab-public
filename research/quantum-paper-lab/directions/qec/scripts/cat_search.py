"""Search [[n,1]] stabilizers on an i.i.d. depolarizing channel (n <= 5)."""
import argparse
import csv
import itertools
import json
import math
import random
from pathlib import Path

import numpy as np

import cat_capacity as cat

TRIALS = 4096
SEED = 20261214
TIE = 1e-12


def graphs(n):
    """Graph state |G> and Z^word|G> span the code. Include disconnected graphs."""
    edges = list(itertools.combinations(range(n), 2))
    for mask in range(1 << len(edges)):
        rows = [0] * n
        for i, (u, v) in enumerate(edges):
            if mask >> i & 1:
                rows[u] |= 1 << v
                rows[v] |= 1 << u
        yield rows


def graph_counts(rows):
    """Joint coset weight enumerators for every nonzero word on one graph."""
    n = len(rows)
    size = 1 << n
    parity = np.array([v.bit_count() % 2 for v in range(size)])
    weight = np.array([v.bit_count() for v in range(size)])
    x, z = divmod(np.arange(size**2), size)
    # X^x Z^z maps the two words to b and b XOR word with relative sign (-1)^(x.word).
    b = z.copy()
    for i, row in enumerate(rows):
        b ^= parity[x & row] << i
    for word in range(1, size):
        # Group both b values into a single syndrome. The two signs give four cosets.
        index = (2*b + parity[x & word]) * (n+1) + weight[x | z]
        bins = np.bincount(index, minlength=2*size*(n+1)).reshape(size, 2, n+1)
        left = np.arange(size)
        left = left[left < (left ^ word)]
        yield word, np.concatenate((bins[left], bins[left ^ word]), axis=1)


def fingerprint(counts):
    """Sort within, then between syndromes. This preserves H(L|s) for every F."""
    # For n<=5 each coset has <=16 errors. Encode its coefficients in base 32.
    if counts.shape[-1] > 6:
        raise ValueError("fingerprints only support up to five qubits")
    packed = counts @ (32 ** np.arange(counts.shape[-1]))
    packed.sort(axis=1)
    return tuple(sorted(map(tuple, packed.tolist())))


def evaluator(counts):
    """Return signed coherent information per physical channel use."""
    n = counts.shape[-1] - 1
    total = [math.comb(n, w) * 3**w for w in range(n+1)]
    if (counts.shape != (1 << (n-1), 4, n+1) or np.any(counts < 0)
            or not np.array_equal(counts.sum(axis=(0, 1)), total)
            or not np.all(counts.sum(axis=2) == 1 << (n-1))):
        raise ValueError('incorrect Pauli weights or coset sizes')
    weights = np.arange(n+1)

    def rate(f):
        if not 0 <= f <= 1:
            raise ValueError("F must lie in [0,1]")
        masses = counts @ (f**(n-weights) * ((1-f)/3)**weights)
        denom = masses.sum(axis=1, keepdims=True)
        norm = np.divide(masses, denom, out=np.ones_like(masses), where=denom > 0)
        logs = np.log2(norm, out=np.zeros_like(norm), where=norm > 0)
        return float(1 + (masses * logs).sum()) / n

    return rate


def search(n):
    import cat_monte_carlo as mc

    classes = {}
    for graph in graphs(n):
        for word, counts in graph_counts(graph):
            key = fingerprint(counts)
            if key not in classes:
                rate = evaluator(counts)
                classes[key] = dict(profile=f'{n}.{len(classes)+1}', n=n, graph_rows=graph,
                                    word=word, graphs=0, draws=0,
                                    first_draw=None, checks=None, threshold=cat.threshold(rate),
                                    entropy_081=1-n*rate(.81), rate_081=rate(.81),
                                    entropy_082=1-n*rate(.82), rate_082=rate(.82))
            classes[key]['graphs'] += 1

    rng = random.Random(SEED+n)
    for trial in range(1, TRIALS+1 if n > 1 else 1):
        checks = mc.sample_checks(n, rng)
        row = classes[fingerprint(mc.counts(n, checks))]
        if not row['draws']:
            row.update(first_draw=trial, checks=checks)
        row['draws'] += 1
    return list(classes.values())


def summary(rows):
    def best(candidates):
        # Keep the first tie in enumeration or sampling order. Profile IDs
        # link back to the graph word and first sampled generators in the CSV.
        result = {}
        for field in ('threshold', 'entropy_081', 'rate_081', 'entropy_082', 'rate_082'):
            optimum = max if field.startswith('rate') else min
            value = optimum(row[field] for row in candidates)
            winner = next(row for row in candidates if abs(row[field]-value) <= TIE)
            result[field] = winner[field]
            result[field+'_profile'] = winner['profile']
        return result

    # n=1 is the common deterministic hashing baseline. It costs no draws.
    drawn = sorted((r for r in rows if r['draws'] or r['n'] == 1),
                   key=lambda r: (r['n'], r['first_draw']))
    full, sampled = best(rows), best(drawn)
    hits = [r for r in drawn if r['draws'] and r['threshold'] <= full['threshold']+TIE]
    return dict(candidates=sum(r['graphs'] for r in rows), profiles=len(rows),
                sampled_profiles=sum(bool(r['draws']) for r in drawn),
                sampled=sum(r['draws'] for r in drawn),
                best_draws=sum(r['draws'] for r in hits),
                first_best_draw=hits[0]['first_draw'] if hits else None,
                exhaustive=full, monte_carlo=sampled)


def physical(inner, outer, reference):
    import cat_physical_counts as physical_counts

    counts = physical_counts.counts(inner, outer)
    rate = evaluator(counts)
    root = cat.threshold(rate)
    grouped = cat.threshold(lambda f: cat.two_rate(inner, outer, f))
    return dict(**physical_counts.pauli_sources(inner, outer), error_patterns=int(counts.sum()),
                weight_totals=counts.sum(axis=(0, 1)).tolist(), paper=reference,
                threshold=root, delta=root-reference, within_tolerance=abs(root-reference) <= 5e-6,
                rate_at_paper=rate(reference), rate_at_root=rate(root),
                threshold_minus_grouped=root-grouped,
                rate_minus_grouped_at_root=rate(root)-cat.two_rate(inner, outer, root),
                rate_minus_grouped_at_paper=rate(reference)-cat.two_rate(inner, outer, reference))


def five_cat_sampling():
    """Post-hoc probability of missing the local Pauli-axis orbit, ignoring signs."""
    # Each rank-r prefix admits 2^(10-r) commuting vectors minus its own span.
    ordered = math.prod(2**(10-r) - 2**r for r in range(4))
    bases = math.prod(2**4 - 2**r for r in range(4))
    spaces = ordered // bases
    orbit = 3**5  # X, Y or Z at each site, with all even subsets as checks.
    return dict(stabilizer_spaces=spaces, cat_spaces=orbit,
                miss_probability=(1-orbit/spaces)**TRIALS)


def main(directory):
    with (cat.BASE/'reference.csv').open() as f:
        refs = {r['method']: float(r['paper']) for r in csv.DictReader(f)}
    profiles = []
    by_length = {}
    for n in range(1, 6):
        rows = search(n)
        profiles.extend(rows)
        by_length[n] = dict(summary(rows), cat_threshold=cat.threshold(lambda f: cat.single_rate(n, f)),
                            seed=SEED+n if n > 1 else None)
    short = summary(profiles)
    result = dict(paper='quant-ph/9706061v3', paper_reproduced=False, training_steps=0,
                  author_sample_budget=None, draws_per_length=TRIALS, by_length=by_length,
                  posthoc_five_cat_sampling=five_cat_sampling(),
                  short_codes=short, table_I_cat_5=refs['cat_5'],
                  delta_vs_table_I=short['exhaustive']['threshold']-refs['cat_5'],
                  hashing=cat.threshold(cat.hashing), note_36=[
                      physical(i, j, refs[f'cat_{i}x{j}']) for i, j in ((3, 5), (5, 3))])
    directory.mkdir(parents=True, exist_ok=True)
    (directory/'metrics.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    with (directory/'profiles.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=profiles[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(profiles)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    main(parser.parse_args().output)
