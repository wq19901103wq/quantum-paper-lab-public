"""Coherent matching sums for Arlt, Krenn & Gu, arXiv:2511.04648v1."""

import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from math import prod
from pathlib import Path
import sys

DATA = Path(__file__).resolve().parents[1] / 'references/nonlocal-gates.json'
CASES = {
    '1f': ('I', (2,)),
    '1g': ('I', (4,)),
    '1h': ('I', (8,)),
    '2e': ('SWAP', (3, 3)),
    '3d': ('CX', (2, 2)),
    '3e23': ('CX', (2, 3)),
    '3e24': ('CX', (2, 4)),
    '3e33': ('CX', (3, 3)),
    '3f22': ('CX', (2, 2)),
    '3f24': ('CX', (2, 4)),
    '4a': ('CCX', (2, 2, 2)),
    '4b': ('CCX', (2, 2, 3)),
    '4c': ('CSWAP', (2, 2, 2)),
}


def ideal(gate, dims):
    for x in product(*map(range, dims)):
        if gate == 'I':
            y = x
        elif gate == 'SWAP':
            y = x[::-1]
        elif gate == 'CX':
            y = (x[0], (x[0] + x[1]) % dims[1])
        elif gate == 'CCX':
            y = (*x[:2], (x[2] + x[0] * x[1]) % dims[2])
        elif gate == 'CSWAP':
            y = (1, x[2], x[1]) if x[0] else x
        else:
            raise ValueError(gate)
        yield x + y


def covers(edges, required, free=()):
    """Exactly one hit at each required port, arbitrary multiplicity at free ports."""
    if not required:
        yield ()
        return
    first = min(required)
    for e in edges:
        ends = set(e[:2])
        if first in ends and ends - set(free) <= required:
            for rest in covers(edges, required - ends, free):
                yield (e,) + rest


def boundary(cover, n):
    return tuple(sorted((v, mode) for u, w, a, b, _ in cover for v, mode in ((u, a), (w, b)) if v < 2 * n))


def author_check(th, edges, local, free=()):
    """Compare actual multisets of colored edge sets, before summing amplitudes."""
    raw = [e[:4] for e in edges]
    if free:
        required = set(range(6)) - set(free)  # Fig. 3d only
        candidates = th.findEdgeCovers(raw, nodes_left=required, edges_left=3)
        remote = [c for c in candidates if all(sum(v in e[:2] for e in c) == 1 for v in required)]
    else:
        remote = th.findPerfectMatchings(raw)

    def signature(collection):
        return Counter(tuple(sorted(e[:4] for e in c)) for c in collection)

    if signature(local) != signature(remote):
        raise ValueError('PyTheus disagrees with the independent enumeration')


def amplitudes(matches, n, unsigned=False):
    out = Counter()
    for c in matches:
        modes = tuple(m for _, m in boundary(c, n))
        out[modes] += 1 if unsigned else prod(e[-1] for e in c)
    return out


def compare(amps, target):
    scale = amps[target[0]]
    errors = [amps[k] - scale for k in target]
    errors.extend(v for k, v in amps.items() if k not in target)
    return dict(
        scale=scale,
        max_abs_delta=max(map(abs, errors)),
        exact=bool(scale) and not any(errors),
        target_amplitudes=[amps[k] for k in target],
        off_target=[[list(k), v] for k, v in sorted(amps.items()) if v and k not in target],
    )


def evaluate(edges, gate, dims, th=None):
    n = len(dims)
    vertices = set(range(1 + max(e[1] for e in edges)))
    outputs = set(range(n, 2 * n))
    # Mode 0 only at every auxiliary port. No input-input or output-output edges,
    # no direct transmission from one logical line into another.
    for u, v, a, b, weight in edges:
        assert 0 <= u < v and abs(weight) == 1
        assert not (v < n or {u, v} <= outputs)
        assert not (u < n and v in outputs and u + n != v)
        for port, m in ((u, a), (v, b)):
            assert 0 <= m < (dims[port % n] if port < 2 * n else 1)
    assert len({e[:4] for e in edges}) == len(edges)
    pm = list(covers(edges, vertices))
    if th:
        author_check(th, edges, pm)
    target = list(ideal(gate, dims))
    amps = amplitudes(pm, n)
    # Keep the total output count fixed, but remove the per-rail projection.
    loose = [c for c in covers(edges, vertices - outputs, outputs) if len(c) * 2 == len(vertices)]
    if th and gate == 'CX' and dims == (2, 2) and len(vertices) == 6:
        author_check(th, edges, loose, outputs)
    collisions = Counter()
    for c in loose:
        key = boundary(c, n)
        if len({p for p, _ in key}) < 2 * n:
            collisions[key] += prod(e[-1] for e in c)
    # A cyclic mode shift on each rail preserves its total occupation. Compare
    # postselecting before this continuation to postselecting at the very end.
    late = Counter()
    for c in loose:
        modes = tuple((m + 1) % dims[p % n] if p in outputs else m for p, m in boundary(c, n))
        if {p for p, _ in boundary(c, n)} == set(range(2 * n)):
            late[modes] += prod(e[-1] for e in c)
    shifted = [k[:n] + tuple((v + 1) % d for v, d in zip(k[n:], dims)) for k in target]
    deferred = compare(late, shifted)
    return dict(
        gate=gate,
        dimensions=dims,
        ancillas=len(vertices) - 2 * n,
        edges=len(edges),
        negatives=sum(e[-1] < 0 for e in edges),
        matchings=len(pm),
        inputs=len(target),
        elements=len(target) ** 2,
        **compare(amps, target),
        deferred_shift_exact=deferred['exact'] and deferred['scale'] == amps[target[0]],
        cancelled=sum(v == 0 for v in amps.values()),
        unsigned_exact=compare(amplitudes(pm, n, True), target)['exact'],
        fixed_total_covers=len(loose),
        collision_terms=sum(v != 0 for v in collisions.values()),
    )


def double_teleport(edges, d):
    # Route the two outputs to opposite ends. Restrict Fig. 1g to modes 0,1,2 for d=3.
    size = max(e[1] for e in edges) - 1
    result = []
    for i in range(2):
        ports = [i, 3 - i] + list(range(4 + i * size, 4 + (i + 1) * size))
        for u, v, a, b, w in edges:
            if max(a, b) < d:
                result.append((ports[u], ports[v], a, b, w))
    return result


def blocks(d):
    """Fig. 3f repeated motif. For odd d omit the unused input and its shifted output."""
    edges = [(0, 2, 0, 0, 1)] + [(1, 3, i, i, 1) for i in range(d)]
    for t in range(0, d, 2):
        r, l, s, m = range(4 + 2 * t, 8 + 2 * t)
        edges += [(r, l, 0, 0, -1), (r, m, 0, 0, 1), (l, s, 0, 0, -1), (s, m, 0, 0, 1)]
        for left in (l, m):
            edges += [(0, left, 1, 0, 1), (2, left, 1, 0, -1)]
        edges += [(1, s, t, 0, 1), (3, r, (t + 1) % d, 0, 1)]
        if t + 1 < d:
            edges += [(1, r, t + 1, 0, -1), (3, s, (t + 2) % d, 0, -1)]
    return sorted(edges)


def cascade(edges, th=None):
    """Two copies of Fig. 3d. Keep exactly two photons at the interface."""

    def paths(first):
        free = {2, 3} if first else {0, 1}
        choices = [c for c in covers(edges, set(range(6)) - free, free) if len(c) == 3]
        if th:
            author_check(th, edges, choices, free)
        for c in choices:
            ext = [m for p, m in boundary(c, 2) if p not in free]
            mid = [(p % 2, m) for p, m in boundary(c, 2) if p in free]
            yield ext, mid, prod(e[-1] for e in c)

    result = []
    for (x, left, a), (y, right, b) in product(paths(True), paths(False)):
        if left == right:
            # All surviving paths here use distinct modes, so no factorials are needed.
            assert len(set(left)) == 2
            result.append(
                dict(
                    input=x,
                    intermediate=left,
                    output=y,
                    amplitude=a * b,
                    one_per_rail=left[0][0] != left[1][0],
                )
            )
    return result


def run(th=None):
    graphs = {
        key: list(map(tuple, values)) for key, values in json.loads(DATA.read_text())['graphs'].items()
    }
    assert graphs.keys() == CASES.keys()
    results = {name: evaluate(graphs[name], gate, dims, th) for name, (gate, dims) in CASES.items()}
    for d in (2, 4):
        assert blocks(d) == graphs[f'3f2{d}']
    # Remove the two green extension ancillas and mode 2 from 2e, closing the gaps in the labels.
    ports = [0, 1, 2, 3, 4, 5, 7, 9]
    base = [
        (ports.index(u), ports.index(v), a, b, w)
        for u, v, a, b, w in graphs['2e']
        if max(a, b) < 2 and {u, v}.isdisjoint({6, 8})
    ]
    checks = {
        '2cd': evaluate(double_teleport(graphs['1f'], 2), 'SWAP', (2, 2), th),
        '2e_without_add_on': evaluate(base, 'SWAP', (2, 2), th),
        'independent_qutrit': evaluate(double_teleport(graphs['1g'], 3), 'SWAP', (3, 3), th),
    }
    extension = {}
    for d in (3, 5, 6, 7, 8):
        row = evaluate(blocks(d), 'CX', (2, d))
        extension[d] = {
            k: row[k] for k in ('inputs', 'ancillas', 'matchings', 'scale', 'exact', 'collision_terms')
        }
    return dict(
        figures=results, comparisons=checks, local_extension=extension, cascade_3d=cascade(graphs['3d'], th)
    )


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pytheus', type=Path, help='optional checkout of PyTheus at 845af31')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    backend = None
    if args.pytheus:
        sys.path.insert(0, str(args.pytheus.resolve()))
        from pytheus import theseus as backend

        if (
            sha256(Path(backend.__file__).read_bytes()).hexdigest()
            != 'cac1b54a056f1a0bfc6e07bb8e520cf47e6dc4658e5c21a7578b6fd82c97e12a'
        ):
            raise ValueError('unrecognized theseus.py')
    data = run(backend)
    args.output.write_text(json.dumps(data, indent=2) + '\n')
    print('PyTheus cross-check' if backend else 'Independent enumeration', 'complete')
