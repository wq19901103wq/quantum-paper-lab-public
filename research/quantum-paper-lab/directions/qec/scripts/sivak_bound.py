"""Bound Fig. 5b d=3 ideal failure for every allowed pair of gate-class rates."""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.stats import beta, binom

from sivak_joint import ARCHIVE, pattern, setup
from sivak_scaling import read, write_csv
from sivak_static import per_cycle

MAX_FAULTS, SHOTS, SEED = 6, 2**17, 913618
STRATA = sum(n+1 for n in range(2, MAX_FAULTS+1))


def signatures(c):
    """One row per site, little-endian detector bits followed by one observable."""
    nd = c.num_detectors
    if nd % 8 or c.num_observables != 1:
        raise ValueError('Expected byte-aligned detectors and a single observable')
    regions = np.zeros((c.num_ticks, c.num_qubits, nd+1), dtype=np.uint8)
    for t, support in c.without_noise().detecting_regions(targets=['D', 'L']).items():
        for tick, pauli in support.items():
            regions[tick, :, t.val if t.is_relative_detector_id() else nd] = list(pauli)
    tick, single, pairs = 0, [], []
    for op in c.flattened():
        if op.name == 'TICK':
            tick += 1
        if op.name not in ('DEPOLARIZE1', 'DEPOLARIZE2'):
            continue
        qubits = [t.value for t in op.targets_copy()]
        local = regions[tick, qubits, None, :]
        paulis = np.arange(4)[None, :, None]
        flips = (local != 0) & (paulis != 0) & (local != paulis)
        if op.name == 'DEPOLARIZE1':
            single.extend(flips[:, 1:])
        else:
            both = flips[::2, :, None, :] ^ flips[1::2, None, :, :]
            pairs.extend(both.reshape(-1, 16, nd+1)[:, 1:])
    return tuple(np.packbits(group, axis=-1, bitorder='little') for group in (single, pairs))


def parity(a, b, i, j):
    # A nontrivial Pauli anticommutes with 2 (8) of the single (pair) generators.
    return -.5*np.expm1((i/2)*np.log1p(-4*a/3) + (j/8)*np.log1p(-16*b/15))


def multiplicities(groups, dem, a, b):
    """Compare every merged signature with Stim, including the observable flip."""
    width = groups[0].shape[-1]
    left, right = [Counter(map(bytes, g.reshape(-1, width))) for g in groups]
    expected = {s: (left[s], right[s]) for s in left.keys() | right.keys() if any(s)}
    merged = {}
    for op in dem:
        if op.type != 'error':
            continue
        mask = 0
        for t in op.targets_copy():
            if not t.is_separator():
                mask ^= 1 << (t.val if t.is_relative_detector_id() else 8*(width-1))
        key = mask.to_bytes(width, 'little')
        p, q = merged.get(key, 0.), op.args_copy()[0]
        merged[key] = p+q-2*p*q
    if merged.keys() != expected.keys():
        raise ValueError('DEM support changed')
    errors = [abs(parity(a, b, i, j)-merged[s]) for s, (i, j) in expected.items()]
    if max(errors) > 1e-12:
        raise ValueError('Injected Paulis do not reproduce the forward DEM')
    return Counter(expected.values()), max(errors)


def sample(group, count, rng, shots=SHOTS):
    """Uniform ordered distinct positions, independent uniform nonidentity Paulis."""
    sites, types, _ = group.shape
    positions = rng.integers(sites, size=(shots, count))
    for col in range(1, count):
        while True:
            dup = (positions[:, col, None] == positions[:, :col]).any(axis=1)
            if not dup.any():
                break
            positions[dup, col] = rng.integers(sites, size=dup.sum())
    types = rng.integers(types, size=positions.shape)
    return np.bitwise_xor.reduce(group[positions, types], axis=1)


def strata(groups, decoder):
    rng = np.random.default_rng(SEED)
    for n in range(MAX_FAULTS+1):
        for k in range(n+1):
            if n == 0:
                packed = np.zeros((1, 11), dtype=np.uint8)
            elif n == 1:
                packed = groups[1-k].reshape(-1, 11)
            else:
                packed = sample(groups[0], k, rng) ^ sample(groups[1], n-k, rng)
            pred = decoder.decode_batch(packed[:, :10].copy(), bit_packed_shots=True)
            fail = int(np.count_nonzero(pred.ravel() != packed[:, 10]))
            p = fail/len(packed)
            upper = p if n <= 1 or p == 1 else beta.isf(.01/STRATA, fail+1, SHOTS-fail)
            yield dict(k=k, l=n-k, failures=fail, shots=len(packed), exact=int(n <= 1),
                       p=p, upper=upper)


def weights(sites, lo, hi):
    # Binomial PMF has its maximum at count/sites or the closest endpoint.
    k = np.arange(MAX_FAULTS+1)[:, None]
    maximum = binom.pmf(k, sites, np.clip(k/sites, lo, hi))
    return maximum, binom.pmf(k, sites, hi)


def envelope(sizes, rows, a, b):
    """Probability bounds for Cartesian products of closed a and b intervals."""
    ma, pa = weights(sizes[0], *a)
    mb, pb = weights(sizes[1], *b)
    upper = np.zeros((MAX_FAULTS+1, MAX_FAULTS+1))
    mean = np.zeros_like(upper)
    for row in rows:
        k, l = row['k'], row['l']
        mean[k, l], upper[k, l] = row['p'], row['upper']
    # P(k+l > MAX_FAULTS) is nondecreasing in each rate.
    indices = np.arange(MAX_FAULTS+1)
    covered = np.add.outer(indices, indices) <= MAX_FAULTS
    tail = np.maximum(0, 1-pa.T @ covered @ pb)
    return pa.T @ mean @ pb, ma.T @ upper @ mb + tail, tail


def continuous(sizes, rows, counts, denominator, x500, ref, cells=512):
    edges = np.linspace(0, .01, cells+1)
    lo, hi = edges[:-1], edges[1:]
    # Merging repeated signatures by parity can only decrease the sum of probabilities.
    # Keep the UNMERGED denominator, so this is a lower bound on x.
    x_min = sum(m*parity(lo[:, None], lo, i, j) for (i, j), m in sorted(counts.items())) / denominator
    _, upper, tail = envelope(sizes, rows, (lo, hi), (lo, hi))
    result = []
    for limit in (x500, 1.05*x500):
        keep = x_min <= limit+1e-13
        r, s = np.unravel_index(np.where(keep, upper, -1).argmax(), upper.shape)
        f = upper[r, s]+1e-12
        ler = per_cycle(f) if f < .5 else .5
        result.append(dict(x_limit=limit, boxes=int(keep.sum()), a=[lo[r], hi[r]],
                      b=[lo[s], hi[s]], f_upper=f, tail=tail[r, s], L_upper=ler,
                      paper_L=ref, relative_upper=ler/ref-1, min_acceptable=.8*ref,
                      excluded=bool(ler < .8*ref)))
    return result


def direct(sizes, rows):
    previous = read(ARCHIVE, 'floor')
    for record in previous[(previous.d == 3) & (previous.epoch == -1)]:
        if record.case == 'original':
            continue  # heterogeneous
        a = np.array([.001*record.factor])
        b = a*(2 if record.case.startswith('github') else 1)
        mean, upper, tail = envelope(sizes, rows, (a, a), (b, b))
        ler = per_cycle(mean.item())
        yield dict(case=record.case, a=a.item(), b=b.item(), direct=record.ler, lo=record.lo,
                   hi=record.hi, conditional_truncated=ler, delta=ler-record.ler,
                   tail=tail.item(), conditional_upper=per_cycle(upper.item()))


def stratum_intervals(rows):
    """Simultaneous two-sided 95% limits for the conditional failure rates."""
    k, n = rows.failures, rows.shots
    tail_alpha = .025/STRATA
    low = np.where(rows.exact, rows.p, beta.ppf(tail_alpha, np.maximum(1, k), n-k+1))
    high = np.where(rows.exact, rows.p, beta.isf(tail_alpha, k+1, np.maximum(1, n-k)))
    low[k == 0], high[k == n] = 0., 1.
    return low, high


def compare_intervals(out):
    """Include both sampling errors when comparing direct and conditional estimates."""
    rows = read(out, 'strata')
    sizes = json.loads((out/'bound.json').read_text())['sites']
    low, high = stratum_intervals(rows)
    results = []
    for stem in ('direct', 'boundary'):
        for point in read(out, stem):
            weight = binom.pmf(rows.k, sizes[0], point.a)*binom.pmf(rows.l, sizes[1], point.b)
            if abs(1-weight.sum()-point.tail) > 1e-12:
                raise ValueError('Inconsistent tail probability')
            results.append(dict(source=stem, a=point.a, b=point.b, direct=point.direct,
                                lo=point.lo, hi=point.hi, conditional=per_cycle(weight @ rows.p),
                                conditional_lo=per_cycle(weight @ low),
                                conditional_hi=per_cycle(weight @ high+point.tail)))
    write_csv(out/'intervals.csv', results)


def axis_checks(out):
    """Reuse the strata. Only the horizontal statistic and boundary locations change."""
    env, extra, first, last = setup(3)
    groups = signatures(env.noisy(pattern(env, 2)))
    sizes = list(map(len, groups))
    rows = read(out, 'strata')
    checks, bounds = [], []
    for decompose in (False, True):
        for flatten in (False, True):
            def dem(rates):
                return env.noisy(rates).detector_error_model(
                    decompose_errors=decompose, flatten_loops=flatten).flattened()

            def rates(a, b):
                return np.where(np.arange(env.n) < 17, a, b)

            def mean_x(model):
                return np.mean([op.args_copy()[0] for op in model if op.type == 'error'])

            a = 1e-5
            b = brentq(lambda v: mean_x(dem(rates(a, v)))-last.physical, 1e-6, .01)
            model = dem(rates(a, b))
            n = model.num_errors
            errors = []
            for x, y in [(a, b), (.001, .002), (.01, .01), (.01, a), (a, .01)]:
                other = dem(rates(x, y))
                counts, err = multiplicities(groups, other, x, y)
                errors.append(err)
                if other.num_errors != n:
                    raise ValueError('Axis denominator changed')
            if dem(rates(a, b)+extra).num_errors != n:
                raise ValueError('Axis denominator changed at initialization')
            label = dict(decompose=int(decompose), flatten=int(flatten), instructions=n)
            for result in continuous(sizes, rows, counts, n, last.physical, first.floor):
                bounds.append(dict(**label, **result))
            sample = env.measure(rates(a, b), -1, 917000+2*decompose+flatten)
            av, bv = np.array([a]), np.array([b])
            mean, upper, tail = envelope(sizes, rows, (av, av), (bv, bv))
            ler = per_cycle(mean.item())
            checks.append(dict(**label, a=a, b=b, x=mean_x(model), max_dem_error=max(errors),
                          seed=sample['seed'], shots=sample['shots'], failures=sample['failures'],
                          direct=sample['ler'], lo=sample['lo'], hi=sample['hi'],
                          conditional_truncated=ler, delta=ler-sample['ler'], tail=tail.item(),
                          conditional_upper=per_cycle(upper.item())))
    write_csv(out/'boundary.csv', checks)
    (out/'axes.json').write_text(json.dumps(bounds, indent=2, allow_nan=False)+'\n')
    compare_intervals(out)


def run(out):
    out.mkdir(exist_ok=True, parents=True)
    env, _, first, last = setup(3)
    c = env.noisy(pattern(env, 2))
    groups = signatures(c)
    sizes = list(map(len, groups))
    counts, err = multiplicities(groups, c.detector_error_model(flatten_loops=True), .001, .002)
    denominator = c.detector_error_model().flattened().num_errors
    rows = list(strata(groups, env.decoder))
    write_csv(out/'strata.csv', rows)
    write_csv(out/'direct.csv', list(direct(sizes, rows)))
    result = dict(sites=sizes, merged=sum(counts.values()), instructions=denominator,
                  max_dem_error=err, seed=SEED, confidence=.99, sampled_strata=STRATA,
                  samples=STRATA*SHOTS, cells_per_axis=512, rate_limit=.01,
                  bounds=continuous(sizes, rows, counts, denominator, last.physical, first.floor))
    (out/'bound.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--axes', action='store_true', help='Compare DEM conventions using saved strata')
    args = parser.parse_args()
    (axis_checks if args.axes else run)(args.output)
