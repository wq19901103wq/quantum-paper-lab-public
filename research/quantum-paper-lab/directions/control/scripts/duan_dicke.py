"""Collective excitation and phase conventions, Duan & Kimble (2003), Eqs. 5–6."""

import math
import numpy as np

TOL = 1e-10


def unit(x):
    return x / np.linalg.norm(x)


def c(n, k):
    return 1 / math.sqrt(math.factorial(n) * math.factorial(k) * math.factorial(n - k))


def forward(n, factors):
    # k counts |0> atoms; m-k counts |1>; remaining atoms occupy |g>.
    v = np.ones(1, complex)
    for m, (a, b) in enumerate(factors):
        w = np.zeros(m + 2, complex)
        for k, z in enumerate(v):
            w[k + 1] += a * z * math.sqrt((n - m) * (k + 1))
            w[k] += b * z * math.sqrt((n - m) * (m - k + 1))
        v = w
    return v


def design(t):
    """Factor the homogeneous target polynomial in the two raising operators."""
    n = len(t) - 1
    p = np.array([t[k] * c(n, k) for k in range(n + 1)])
    d = int(np.flatnonzero(p != 0)[-1])
    # Missing leading powers give pure S1 factors.
    f = [(0j, 1 + 0j)] * (n - d)
    f += [tuple(unit(np.array([1, -r], complex))) for r in np.roots(p[: d + 1][::-1])]
    return f


def channel(theta, phi, mu, printed=False):
    co, si = math.cos(theta), math.sin(theta)
    if printed:
        return (co, -si * np.exp(1j * phi)) if mu == 0 else (si * np.exp(-1j * phi), co)
    # Photon amplitudes <h|R and <v|R.
    return (co, -si * np.exp(-1j * phi)) if mu == 0 else (si * np.exp(1j * phi), co)


def angles(a, b, mu):
    """Invert the printed P operator up to a common phase."""
    if mu == 0:
        return math.atan2(abs(b), abs(a)), float(np.angle(-b) - np.angle(a))
    return math.atan2(abs(a), abs(b)), float(np.angle(b) - np.angle(a))


def fidelity(x, y):
    return float(abs(np.vdot(unit(x), unit(y))) ** 2)


def full(n, factors):
    v = {(2,) * n: 1 + 0j}
    for a, b in factors:
        w = {}
        for s, z in v.items():
            for i in range(n):
                if s[i] == 2:
                    for bit, q in enumerate((a, b)):
                        t = s[:i] + (bit,) + s[i + 1 :]
                        w[t] = w.get(t, 0) + q * z
        v = w
    out = np.zeros(n + 1, complex)
    for s, z in v.items():
        k = s.count(0)
        out[k] += z / math.sqrt(math.comb(n, k))
    return out


def state_rows():
    rows = []
    for n in range(2, 11):
        ghz = np.zeros(n + 1, complex)
        ghz[0] = ghz[n] = 1 / math.sqrt(2)
        j = np.arange(n + 1)
        fixed = unit((j + 1) * np.exp(1j * (0.37 * j + 0.19 * j * j)))
        targets = [("dicke", k, np.eye(n + 1)[k]) for k in range(n + 1)]
        targets += [("ghz", -1, ghz), ("complex", -1, fixed)]
        for kind, k, t in targets:
            f = design(t)
            v = forward(n, f)
            # Independent commuting-polynomial coefficient calculation.
            p = np.ones(1, complex)
            for a, b in f:
                p = np.convolve(p, [b, a])
            ref = np.array([p[q] / c(n, q) for q in range(n + 1)])
            err = abs(np.vdot(v, v).real - np.vdot(ref, ref).real)
            err /= max(1.0, np.vdot(ref, ref).real)
            row = dict(
                n=n, kind=kind, k=k, fidelity=fidelity(v, t), norm_error=float(err)
            )
            for mu in (0, 1):
                settings = [angles(a, b, mu) for a, b in f]
                printed = [channel(th, ph, mu, True) for th, ph in settings]
                physical = [channel(th, ph, mu) for th, ph in settings]
                corrected = [channel(th, -ph, mu) for th, ph in settings]
                row["printed" + str(mu)] = fidelity(forward(n, printed), t)
                row["physical" + str(mu)] = fidelity(forward(n, physical), t)
                row["corrected" + str(mu)] = fidelity(forward(n, corrected), t)
            rows.append(row)
    return rows
