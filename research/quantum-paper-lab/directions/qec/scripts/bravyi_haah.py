"""Single-output error channels and concatenation, arXiv:1209.2426v1 §§V–VIII."""
from collections import Counter
from dataclasses import dataclass
from itertools import combinations
import math

import numpy as np

from bravyi_kitaev import X, Y, Z, fifteen_to_one, weight_sums


@dataclass
class Channel:
    """Counts of accepted patterns and the subset with one specified output wrong."""
    k: int
    accepted: list[int]
    wrong: list[int]

    @property
    def n(self):
        return len(self.accepted) - 1

    @property
    def distance(self):
        return next(w for w, count in enumerate(self.wrong) if count)

    def step(self, p):
        # Positive terms avoid subtracting two nearly equal numbers at tiny p.
        odds = p / (1 - p)
        a = np.polynomial.polynomial.polyval(odds, np.asarray(self.accepted, float))
        b = np.polynomial.polynomial.polyval(odds, np.asarray(self.wrong, float))
        return a * (1 - p)**self.n, b / a

    def threshold(self):
        lo, hi = 1e-5, 0.25
        assert self.step(lo)[1] < lo and self.step(hi)[1] > hi
        for _ in range(55):
            p = (lo + hi) / 2
            if self.step(p)[1] < p:
                lo = p
            else:
                hi = p
        return (lo + hi) / 2


def g_matrix(k):
    """Return even checks, odd logical rows of Eqs. (24)–(25) as bit masks."""
    if k < 2 or k % 2:
        raise ValueError("k must be positive and even")
    checks = [int(a * 2 + b * (k // 2), 2)
              for a, b in zip(("0101", "0011", "1111"), ("101101", "011011", "000000"))]
    logical = [(15 << (3*k)) | (7 << (3*j)) for j in reversed(range(k))]
    return checks, logical


def dual_counts(n, spectrum):
    """MacWilliams transform via the binary Krawtchouk recurrence, all exact."""
    total = [0] * (n + 1)
    for t, m in spectrum.items():
        previous, current = 0, 1
        for w in range(n + 1):
            total[w] += m * current
            previous, current = current, ((n-2*t)*current - (n-w+1)*previous) // (w+1)
    size = sum(spectrum.values())
    assert all(x >= 0 and x % size == 0 for x in total)
    return [x // size for x in total]


def code_channel(n, checks, logical):
    rows = checks + logical
    assert all(0 < a < 1 << n for a in rows)
    # The published matrices have binary column multiplicities, with no
    # column zero on G_0 (Sec. IX). Row parities below check Eqs. (27)-(29).
    columns = {tuple((a >> j) & 1 for a in rows) for j in range(n)}
    assert len(columns) == n and all(any(x[:len(checks)]) for x in columns)
    assert all(a.bit_count() % 2 == 0 for a in checks)
    assert all(a.bit_count() % 2 == 1 for a in logical)
    assert all((a & b).bit_count() % 2 == 0 for a, b in combinations(rows, 2))
    assert all((a & b & c).bit_count() % 2 == 0 for a, b, c in combinations(rows, 3))
    space = [0]
    for a in checks:
        space += [a ^ b for b in space]
    spectrum = Counter(b.bit_count() for b in space)
    assert spectrum[0] == 1
    cosets = [Counter((a ^ b).bit_count() for b in space) for a in logical]
    assert all(c == cosets[0] for c in cosets)
    extended = spectrum + cosets[0]
    accepted = dual_counts(n, spectrum)
    correct = dual_counts(n, extended)
    wrong = [a - c for a, c in zip(accepted, correct)]
    assert min(wrong) >= 0
    return Channel(len(logical), accepted, wrong), spectrum, extended


def from_projection(k, probabilities):
    counts = weight_sums(np.asarray(probabilities))
    np.testing.assert_allclose(counts, counts.round(), rtol=0, atol=1e-9)
    good, bad = counts.round().astype(int)
    return Channel(k, (good + bad).tolist(), bad.tolist())


def mek_projection():
    """MEK Figs. 3(b), 4(a). Each column is one of 1024 input Y-error strings."""
    H = (X + Z) / np.sqrt(2)
    S = np.diag([1, 1j])
    basis = np.arange(32)
    errors = np.arange(1024)
    state = np.zeros((32, len(errors)), complex)
    state[0] = 1

    def gate(matrix, target, control=None, fault=None):
        mask = 1 << target
        low = basis[(basis & mask) == 0]
        if control is not None:
            low = low[(low & (1 << control)) != 0]
        columns = errors if fault is None else errors[(errors & (1 << fault)) != 0]
        i, j = np.ix_(low, columns)
        a, b = state[i, j], state[i + mask, j]
        state[i, j] = matrix[0, 0]*a + matrix[0, 1]*b
        state[i + mask, j] = matrix[1, 0]*a + matrix[1, 1]*b

    def noisy_ch(target, first):
        gate(H, target, 0)
        gate(Z, 0, fault=first)
        gate(Y, target, fault=first)
        gate(Y, target, fault=first + 1)

    c, s = math.cos(math.pi/8), math.sin(math.pi/8)
    h_basis = np.array([[c, s], [s, -c]])
    for q in (0, 4):
        gate(H, q)
    for bit, q in enumerate((1, 3)):
        gate(h_basis, q)
        gate(Y, q, fault=bit)
    encoder = [(4, 1), (3, 2), (1, 2), (4, 3)]
    for control, target in encoder:
        gate(X, target, control)
    noisy_ch(2, 2)
    noisy_ch(4, 4)
    gate(H, 2)
    gate(H, 3)
    gate(S, 2)
    gate(S.conj(), 4)
    gate(Z, 4, 2)
    gate(Z, 2, 0)
    gate(Y, 3, 2)
    gate(H, 2)
    gate(Y, 3, 4)
    gate(Z, 4, 0)
    noisy_ch(2, 6)
    noisy_ch(4, 8)
    for control, target in reversed(encoder):
        gate(X, target, control)
    for q in (0, 4):
        gate(H, q)
    for q in (1, 3):
        gate(h_basis, q)
    np.testing.assert_allclose(np.sum(abs(state)**2, axis=0), 1, atol=1e-13, rtol=0)
    # X+ on wires 0,4 and Z+ on wire 2. Bin the remaining two in the H basis.
    return abs(state[[0, 2, 8, 10]])**2


def baselines():
    m = mek_projection()
    first = from_projection(2, [m[0] + m[2], m[1] + m[3]])
    second = from_projection(2, [m[0] + m[1], m[2] + m[3]])
    assert first == second
    return {"5": first, "15": from_projection(1, fifteen_to_one())}


def protocols(matrix49):
    """Build Sec. VIII's 23 channels using only the published code definition."""
    channels = baselines()
    spectra = {}
    for k in range(2, 41, 2):
        channel, even, extended = code_channel(3*k + 8, *g_matrix(k))
        channels[str(k)] = channel
        spectra[str(k)] = even, extended
    checks = [int(row, 2) for row in matrix49]
    channel, even, extended = code_channel(49, checks, [(1 << 49) - 1])
    channels["49"] = channel
    spectra["49"] = even, extended
    return channels, spectra


def optimize(channels, rounds=5):
    """Evaluate every ordered sequence. Keep only previous levels in memory."""
    targets = 10.0**-np.arange(3, 31, dtype=float)
    best = {}
    labels = list(channels)
    inputs, costs = np.array([.01]), np.array([1.])
    checked = 0
    for depth in range(1, rounds + 1):
        next_inputs, next_costs = [], []
        for label, channel in channels.items():
            ps, q = channel.step(inputs)
            cost = costs * channel.n / (channel.k * ps)
            checked += len(q)
            if depth < rounds:
                next_inputs.append(q)
                next_costs.append(cost)
            # Each prefix index encodes the last protocol as its high digit.
            for delta, limit in enumerate(targets, 3):
                candidate = np.where(q <= limit, cost, np.inf)
                i = int(candidate.argmin())
                if candidate[i] >= best.get(delta, (math.inf,))[0]:
                    continue
                path = []
                index = i
                for _ in range(depth - 1):
                    index, digit = divmod(index, len(labels))
                    path.append(labels[digit])
                best[delta] = (cost[i], q[i], "-".join(path + [label]))
        if depth < rounds:
            inputs, costs = np.concatenate(next_inputs), np.concatenate(next_costs)
    return best, checked
