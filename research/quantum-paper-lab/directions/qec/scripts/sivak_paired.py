"""Paired Fig. 5b diagnostics. Keep the data, decoder and DEM accounting distinct."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from pathlib import Path
import re

import numpy as np
import pymatching
import stim

from sivak_floor import match
from sivak_joint import pattern, setup
from sivak_scaling import DATA, DISTANCES, read, write_csv
from sivak_static import CYCLES, interval, per_cycle
from sivak_stim import dependencies

JOINT = DATA.parent / 'rl-qec-joint-20261213'
MODES = ('arity', 'gate', 'channel')


def previous(d):
    table = read(JOINT, 'joint')
    return table[(table.ratio == 2) & (table.d == d)]


def replay_rates(env, extra, ref):
    rates = np.where(np.arange(env.n) < 2*env.d**2-1, ref.a, ref.b)
    if ref.epoch == 0:
        rates += ref.extra_factor*extra
    return rates


def extend_prior(prior, p):
    """Add ResonatorIdle to active neighbours of concurrent M or R (SI1000 Table 1)."""
    result = stim.Circuit()
    active, mr = set(), set()
    added = 0
    for op in prior:
        if isinstance(op, stim.CircuitRepeatBlock):
            if active or mr:
                raise ValueError('Repeat splits a time step')
            body, n = extend_prior(op.body_copy(), p)
            result.append(stim.CircuitRepeatBlock(op.repeat_count, body))
            added += n*op.repeat_count
            continue
        if op.name in ('H', 'X', 'Y', 'Z', 'CZ'):
            active.update(t.value for t in op.targets_copy())
        elif op.name in ('M', 'R'):
            mr.update(t.value for t in op.targets_copy())
        elif op.name == 'TICK':
            if mr and active - mr:
                result.append('DEPOLARIZE1', sorted(active - mr), 2*p)
                added += len(active - mr)
            active.clear()
            mr.clear()
        result.append(op)
    if active or mr:
        raise ValueError('Expected final TICK')
    return result, added


def paired(d):
    env, extra, _, _ = setup(d)
    circuit, noise, _ = dependencies()
    ideal = circuit.surface_code_XZZX(d, CYCLES, 'X')
    prior, n = extend_prior(noise.add_si1000_noise(ideal, .001), .001)
    if n != (CYCLES-1)*d**2:
        raise ValueError('Unexpected number of simultaneous gates')
    alt = pymatching.Matching.from_detector_error_model(prior.detector_error_model(decompose_errors=True))
    rows = []
    for ref in previous(d):
        rates = replay_rates(env, extra, ref)
        sampler = env.noisy(rates).compile_detector_sampler(seed=int(ref.seed))
        old = lost = fixed = 0
        if ref.shots % 8192:
            raise ValueError('Original run must contain whole 8192-shot batches')
        for _ in range(ref.shots//8192):
            det, obs = sampler.sample(8192, separate_observables=True, bit_packed=True)
            a, b = (m.decode_batch(det, bit_packed_shots=True) != obs for m in (env.decoder, alt))
            old += np.count_nonzero(a)
            fixed += np.count_nonzero(a & ~b)
            lost += np.count_nonzero(b & ~a)
        if old != ref.failures:
            raise ValueError(f'Original failures did not replay: {old} vs {ref.failures}')
        k = old+lost-fixed
        ler = per_cycle(k/ref.shots)
        lo, hi = interval(k, ref.shots)
        rows.append(dict(d=d, epoch=ref.epoch, added=n, seed=ref.seed, shots=ref.shots,
                         physical=ref.physical, old=old, fixed=fixed, lost=lost, failures=k,
                         old_L=ref.ler, ler=ler, lo=lo, hi=hi, paper_L=ref.paper_L,
                         delta=ler-ref.paper_L, relative_L=ler/ref.paper_L-1))
    print('paired', d, flush=True)
    return rows


def tagged(env, mode):
    """Reuse the upstream rate placeholders, including the original REPEAT blocks."""
    out = copy(env)
    lines = []
    gate = None
    for line in env.template.splitlines():
        name = line.split()[0]
        if name in ('H', 'X', 'Y', 'Z', 'CZ'):
            gate = name
        if name.startswith('DEPOLARIZE'):
            op, index = re.fullmatch(r'(DEPOLARIZE[12])\(\{(\d+)\}\)', name).groups()
            if gate is None or (op[-1] == '2') != (gate == 'CZ'):
                raise ValueError('Unexpected gate for channel')
            label = dict(arity=op[-1], gate=gate, channel=index)[mode]
            line = line.replace(op, f'{op}[{label}]')
        lines.append(line)
    out.template = '\n'.join(lines)
    return out


def records(c):
    return [(i.tag, tuple(i.targets_copy()), i.args_copy()[0])
            for i in c.detector_error_model().flattened() if i.type == 'error']


def combined(items):
    """Discard source only for the equivalence test, never for the plotted average."""
    result = {}
    for _, targets, p in items:
        prev = result.get(targets, 0.)
        result[targets] = p+prev-2*p*prev
    return result


def verify(c, source, plain):
    if source.without_tags() != c:
        raise ValueError('Tags changed a physical instruction')
    items = records(source)
    a, b = combined(plain), combined(items)
    if a.keys() != b.keys() or not all(tag for tag, _, _ in items):
        raise ValueError('Unexpected label or detector support')
    error = max(abs(a[k]-b[k]) for k in a)
    if error > 1e-12:
        raise ValueError('Different detector probabilities')
    return items, error


def limits(d):
    env, extra, _, last = setup(d)
    modes = [tagged(env, mode) for mode in MODES]
    rows = []
    for ref in previous(d):
        rates = replay_rates(env, extra, ref)
        c = env.noisy(rates)
        plain = records(c)
        if abs(np.mean([p for _, _, p in plain])-ref.physical) > 1e-13:
            raise ValueError('Original DEM did not replay')
        for mode, variant in zip(MODES, modes):
            items, error = verify(c, variant.noisy(rates), plain)
            x = np.mean([p for _, _, p in items])
            rows.append(dict(d=d, epoch=ref.epoch, mode=mode, old_n=len(plain), n=len(items),
                             old_x=ref.physical, x=x, factor=ref.physical/x, max_error=error,
                             unchanged_L=ref.ler))
    ceiling = [match(v, 0*extra, pattern(env, 2), last.physical)[1] for v in modes]
    print('limits', d, flush=True)
    return rows, ceiling


def spans(job):
    d, floors = job
    env, extra, first, _ = setup(d)
    return [[match(tagged(env, mode), f*pattern(env, 2), extra, t*first.physical)[1]
             for t in (.95, 1.05)] for mode, f in zip(MODES, floors)]


def simulate(job):
    d, floors, factors = job
    env, extra, first, last = setup(d)
    rows = []
    for j, (mode, f, m) in enumerate(zip(MODES, floors, factors)):
        v = tagged(env, mode)
        floor = f*pattern(env, 2)
        base = None
        for epoch, rates in [(-1, floor), (0, floor+m*extra)]:
            c = env.noisy(rates)
            items, err = verify(c, v.noisy(rates), records(c))
            x = np.mean([p for _, _, p in items])
            if epoch == -1:
                base, x_floor = items, x
                if x > last.physical+1e-13:
                    raise ValueError('Infeasible floor')
                if d > 7:
                    continue
            elif len(base) != len(items) or any(u[:2] != w[:2] or u[2] > w[2]+1e-14
                                               for u, w in zip(base, items)):
                raise ValueError('DEM support or probability order changed')
            seed = 61_000_000+d*1000+10*j+epoch
            row = env.measure(rates, epoch, seed)
            plain_x = row.pop('physical')
            ref = first.floor if epoch == -1 else first.ler
            rows.append(dict(mode=mode, a=floor[0], b=floor[-1], extra_factor=m, **row,
                             paper_L=ref, delta=row['ler']-ref, relative_L=row['ler']/ref-1,
                             x_floor=x_floor, x500=last.physical, n=len(items), max_error=err,
                             plain_x=plain_x, physical=x, paper_x0=first.physical,
                             relative_x0=x/first.physical-1 if epoch == 0 else ''))
    print('measured', d, flush=True)
    return rows


def run(out, workers, prior=True):
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(workers) as pool:
        if prior:
            write_csv(out/'prior.csv', [r for group in pool.map(paired, DISTANCES) for r in group])
        replay, ceilings = zip(*pool.map(limits, DISTANCES))
        write_csv(out/'representation.csv', [r for group in replay for r in group])
        floors = np.min(ceilings, axis=0)-1e-9
        ranges = np.array(list(pool.map(spans, [(d, floors) for d in DISTANCES])))
        low, high = ranges[:, :, 0].max(axis=0), ranges[:, :, 1].min(axis=0)
        factors = (low+high)/2
        write_csv(out/'ranges.csv', [dict(d=d, mode=mode, max_a=.001*ceilings[i][j],
                  a=.001*floors[j], low=ranges[i,j,0], high=ranges[i,j,1], common_low=low[j],
                  common_high=high[j], extra_factor=factors[j])
                  for i, d in enumerate(DISTANCES) for j, mode in enumerate(MODES)])
        jobs = [(d, floors, factors) for d in DISTANCES]
        write_csv(out/'joint.csv', [r for group in pool.map(simulate, jobs) for r in group])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--workers', type=int, default=3)
    parser.add_argument('--skip-prior', action='store_true')
    args = parser.parse_args()
    run(args.output, args.workers, not args.skip_prior)
