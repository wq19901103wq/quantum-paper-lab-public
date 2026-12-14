"""Numerical reproduction of Duan, Wang & Kimble (2005), PRA 72, 032333
(quant-ph/0505054), fixed-coupling reflection gate, Fig. 3A-C.

Model (formally from page 3, Eqs. 1-2 with kappa = 1 and gamma_s = 1 in the
text's -i*gamma_s convention, i.e. a = 1).  A single temporal mode f(t),
L2-normalised on [0, T], is reflected off a one-sided standing-wave cavity
containing N atoms prepared in |+>^N.  The linearised amplitude equations for
one Fock branch with n atoms in |1> are real:

    dc/dt   = -c/2 - sum_i g_i b_i - f          (cavity amplitude)
    db_i/dt =  g_i c - a b_i                     (atomic amplitudes)

All atoms in a branch are symmetric (identical amplitude b, identical g_i = g),
so the branch closes on two real amplitudes using the normalised collective
amplitude B = sqrt(n) b and the collective coupling gn = sqrt(n) g:

    dc/dt = -c/2 - gn B - f
    dB/dt =  gn c - a B

The reflected field (output) is r = f + c (signed, not re-normalised).  The
spontaneous-loss rate is 2 a sum_i b_i^2 = 2 a B^2, so the integrated loss is

    loss = int_0^T 2 a B(t)^2 dt.

The linear energy balance follows exactly from the equations above:

    int f^2 dt = int (f+c)^2 dt + int 2aB^2 dt + (c^2 + B^2)(T)

and "balance" is the residual of that conservation law with the final cavity /
atomic residual included (target < 1e-6 with a fine grid).

The gate builds on the branch dynamics: |+>^N decomposes into binomial(N,n)
branches of weight binomial(N,n)/2^N; the ideal CPHASE-like transformation
maps the all-zero branch to -1 and every other branch to +1.  The fidelity is
therefore ( sum_n w_n eta_n O_n )^2 with O_n the *normalised* (per-branch)
signed overlap of the reflected field with the input and eta_0 = -1, eta_n = +1.
The empirical comparator is the paper's original form
sum_{n>=1} binomial(N,n)/2^N * 1/(1 + n g^2)  (n = 0 excluded).

Only the Python standard library is used (RK4 integration, trapezoid
quadrature).
"""

import math

__all__ = ["branch", "gate", "TOL"]


def _raw_pulse(t, T):
    """Unnormalised Gaussian pulse f = exp(-((t-T/2)/(T/5))^2)."""
    z = (t - 0.5 * T) / (0.2 * T)
    return math.exp(-z * z)


def _trap(y, h):
    """Composite trapezoid integral of samples y on a uniform grid step h."""
    n = len(y)
    if n < 2:
        return 0.0
    return h * (0.5 * (y[0] + y[-1]) + sum(y[1:-1]))


def branch(n, g, T, a, dt):
    """Solve one Fock branch and return observables.

    Parameters
    ----------
    n : int
        Number of atoms in |1> for this branch (collective coupling sqrt(n) g).
    g : float
        Per-atom coupling strength in units of kappa = 1.
    T : float
        Pulse/dynamics horizon, t in [0, T].
    a : float
        Atomic decay parameter (a = 1 matches the non-Hermitian -i*gamma_s
        text value; a = 0.5 is the diagnostic variant).
    dt : float
        RK4 step size (the grid is adjusted so T/dt is integral).

    Returns
    -------
    dict with keys
        t         : time grid [0..T], both endpoints included
        incident  : L2-normalised input f on the grid
        reflected : signed output f + c on the grid (not re-normalised)
        overlap   : <f, r> / ||r||  (normalised signed inner product)
        loss      : int 2 a B^2 dt  (spontaneous loss)
        balance   : energy-conservation residual incl. final residual
    """
    if n < 0:
        raise ValueError("branch: n must be non-negative")
    if T <= 0.0 or dt <= 0.0:
        raise ValueError("branch: T and dt must be positive")
    steps = int(round(T / dt))
    if steps < 1:
        steps = 1
    h = T / steps
    gn = math.sqrt(n) * g if n else 0.0

    t = [i * h for i in range(steps + 1)]
    raw = [_raw_pulse(ti, T) for ti in t]
    norm = math.sqrt(_trap([x * x for x in raw], h))
    if norm == 0.0:
        raise ValueError("branch: input pulse has zero energy")
    inv = 1.0 / norm
    f = [x * inv for x in raw]

    # RK4 for (c, B), real amplitudes, zero initial conditions.
    c = 0.0
    B = 0.0
    cs = [0.0] * (steps + 1)
    Bs = [0.0] * (steps + 1)
    hn = 0.5 * h
    h6 = h / 6.0

    for i in range(steps):
        ti = t[i]
        fm = f[i]
        k1c = -0.5 * c - gn * B - fm
        k1B = gn * c - a * B

        tm = ti + hn
        fm = _raw_pulse(tm, T) * inv
        c2 = c + hn * k1c
        B2 = B + hn * k1B
        k2c = -0.5 * c2 - gn * B2 - fm
        k2B = gn * c2 - a * B2

        c3 = c + hn * k2c
        B3 = B + hn * k2B
        k3c = -0.5 * c3 - gn * B3 - fm
        k3B = gn * c3 - a * B3

        fm = f[i + 1]
        c4 = c + h * k3c
        B4 = B + h * k3B
        k4c = -0.5 * c4 - gn * B4 - fm
        k4B = gn * c4 - a * B4

        c = c + h6 * (k1c + 2.0 * k2c + 2.0 * k3c + k4c)
        B = B + h6 * (k1B + 2.0 * k2B + 2.0 * k3B + k4B)
        cs[i + 1] = c
        Bs[i + 1] = B

    ref = [f[i] + cs[i] for i in range(steps + 1)]

    ff = _trap([x * x for x in f], h)
    rr = _trap([x * x for x in ref], h)
    fr = _trap([f[i] * ref[i] for i in range(steps + 1)], h)
    loss = _trap([2.0 * a * x * x for x in Bs], h)
    final = cs[-1] * cs[-1] + Bs[-1] * Bs[-1]
    overlap = fr / math.sqrt(rr) if rr > 0.0 else 0.0
    balance = ff - rr - loss - final

    return {
        "t": t,
        "incident": f,
        "reflected": ref,
        "overlap": overlap,
        "loss": loss,
        "balance": balance,
    }


def gate(N, g, T, a, dt):
    """Full |+>^N reflection gate: binomial-weight the Fock branches.

    Returns a dict with keys
        fidelity  : ( sum_n w_n eta_n O_n )^2, w_n = binom(N,n)/2^N,
                    eta_0 = -1, eta_{n>0} = +1
        loss      : sum_n w_n loss_n
        empirical : sum_{n>=1} w_n/(1 + n g^2)  (paper's original form, n=0 out)
        balance   : sum_n w_n balance_n (energy residual, diagnostic)
    """
    if N < 0:
        raise ValueError("gate: N must be non-negative")
    if not isinstance(N, int):
        raise ValueError("gate: N must be an integer")
    w = [math.comb(N, n) / (1 << N) for n in range(N + 1)]  # 2**N
    tot = 0.0
    loss = 0.0
    emp = 0.0
    bal = 0.0
    for n in range(N + 1):
        res = branch(n, g, T, a, dt)
        eta = -1.0 if n == 0 else 1.0
        tot += w[n] * eta * res["overlap"]
        loss += w[n] * res["loss"]
        bal += w[n] * res["balance"]
        if n >= 1:
            emp += w[n] / (1.0 + n * g * g)
    return {
        "fidelity": tot * tot,
        "loss": loss,
        "empirical": emp,
        "balance": bal,
    }


# Reference tolerance used by the test suite (energy residual and convergence).
TOL = 1e-6
