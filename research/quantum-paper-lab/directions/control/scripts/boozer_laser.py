"""Boozer quant-ph/0309133v2 Eqs.1–6, Fig.7–8, 10 (pure standard library).

Amplitude-rate convention D[L]=2LrhoL†-{L†L,rho}; I4=3, gamma=1.
Eq.1 H3 repeated indices are read as g4/e4 per Fig.1. No fitting/training.
"""
import math

I3_POINTS = (1, 2, 3, 5, 10, 15, 20, 25, 30, 35, 40, 45, 48)
LEVELS = ('g3', 'g4', 'e3', 'e4')
RATES = ((0, 2, .75), (1, 2, .25), (1, 3, 7/12), (0, 3, 5/12))
METRICS = ('n', 'normalized', 'g2', 'Q', 'R') + LEVELS


def _solve(a, b):
    """Complex Gaussian elimination with partial pivoting."""
    a = [list(row)+[complex(rhs)] for row, rhs in zip(a, b)]
    size = len(b)
    for k in range(size):
        p = max(range(k, size), key=lambda j: abs(a[j][k]))
        if abs(a[p][k]) < 1e-14:
            raise ArithmeticError('Singular stationary system')
        a[k], a[p] = a[p], a[k]
        row = a[k]
        for j in range(k+1, size):
            if a[j][k] == 0:
                continue
            factor = a[j][k]/row[k]
            a[j][k] = 0j
            for l in range(k+1, size+1):
                a[j][l] -= factor*row[l]
    x = [0j]*size
    for k in range(size-1, -1, -1):
        x[k] = (a[k][-1]-sum(a[k][j]*x[j] for j in range(k+1, size)))/a[k][k]
    return x


def _stationary(h, jumps, charges):
    """Equal-charge density blocks. Jump columns must be orthogonal.

    Each jump maps source -> (destination, complex amplitude).
    H preserves charge and each jump changes it by a definite amount.
    """
    d = len(h)
    pairs = [(i, j) for i in range(d) for j in range(d) if charges[i] == charges[j]]
    index = {p: k for k, p in enumerate(pairs)}
    size = len(pairs)
    a = [[0j]*size for _ in pairs]
    for col, (i, j) in enumerate(pairs):
        for k in range(d):
            if h[k][i]:
                a[index[k, j]][col] -= 1j*h[k][i]
            if h[j][k]:
                a[index[i, k]][col] += 1j*h[j][k]
        for jump in jumps:
            if i in jump:
                a[col][col] -= abs(jump[i][1])**2
            if j in jump:
                a[col][col] -= abs(jump[j][1])**2
            if i in jump and j in jump:
                u, x = jump[i]
                v, y = jump[j]
                a[index[u, v]][col] += 2*x*y.conjugate()
    original = a[0][:]
    a[0] = [complex(i == j) for i, j in pairs]
    x = _solve(a, [1]+[0]*(size-1))
    residual = max(abs(sum(row[k]*x[k] for k in range(size))) for row in [original]+a[1:])
    rho = [[0j]*d for _ in range(d)]
    for (i, j), value in zip(pairs, x):
        rho[i][j] = value
    return rho, residual


def _minimum_eigenvalue(block):
    """Hermitian eigenvalue bisection using positive-definite LDL."""
    n = len(block)
    bound = max(sum(abs(v) for v in row) for row in block)+1
    lo, hi = -bound, bound
    for _ in range(55):
        shift = (lo+hi)/2
        l = [[0j]*n for _ in range(n)]
        diag = []
        positive = True
        for i in range(n):
            v = block[i][i].real-shift-sum(abs(l[i][k])**2*diag[k] for k in range(i))
            if v <= 0:
                positive = False
                break
            diag.append(v)
            for j in range(i+1, n):
                l[j][i] = (block[j][i]-sum(l[j][k]*l[i][k].conjugate()*diag[k] for k in range(i)))/v
        if positive:
            lo = shift
        else:
            hi = shift
    return (lo+hi)/2


def _validate(i3, f):
    if not math.isfinite(i3) or i3 < 0 or not math.isfinite(f) or f <= 0:
        raise ValueError('Require finite I3>=0 and f>0')


def quantum(i3, f=1.0, nmax=8, *, kappa_mhz=4.2, pump_mhz=0., cavity_mhz=0.):
    """Return n, normalized=n/n0, g2, Q, R, populations and diagnostics.

    Largest retained photon number is nmax (inclusive); fixed default 8.
    convergence() compares nmax with nmax+2. At zero output g2/R are NaN.
    pump_mhz and cavity_mhz set the e3 and photon diagonal terms (MHz).
    Conserved charge is n + projector onto (g3,e3).
    """
    _validate(i3, f)
    if not isinstance(nmax, int) or nmax < 2:
        raise ValueError('nmax must be an integer >=2')
    g = 16/2.6/math.sqrt(f)
    kappa = kappa_mhz/2.6/f
    n0 = 1/(2*g*g)
    d = 4*(nmax+1)
    h = [[0j]*d for _ in range(d)]
    def couple(i, j, value):
        h[i][j] = h[j][i] = value
    for n in range(nmax+1):
        for s in range(4):
            h[4*n+s][4*n+s] = (n*cavity_mhz + (s == 2)*pump_mhz)/2.6
        couple(4*n, 4*n+2, math.sqrt(i3))
        couple(4*n+1, 4*n+3, math.sqrt(3))
        if n < nmax:
            couple(4*n+2, 4*(n+1)+1, g*math.sqrt(n+1))
    jumps = [{4*n+s: (4*(n-1)+s, complex(math.sqrt(kappa*n)))
              for n in range(1, nmax+1) for s in range(4)}]
    for target, source, rate in RATES:
        jumps.append({4*n+source: (4*n+target, complex(math.sqrt(rate))) for n in range(nmax+1)})
    charges = [n+int(s in (0, 2)) for n in range(nmax+1) for s in range(4)]
    rho, residual = _stationary(h, jumps, charges)
    probs = [rho[i][i].real for i in range(d)]
    mean = sum((i//4)*p for i, p in enumerate(probs))
    factorial = sum((i//4)*(i//4-1)*p for i, p in enumerate(probs))
    pop = [sum(probs[s::4]) for s in range(4)]
    g2 = factorial/mean**2 if mean > 0 else math.nan
    result = dict(zip(LEVELS, pop))
    result.update(n=mean, normalized=mean/n0, g2=g2, Q=mean*(g2-1),
                  R=kappa*mean/(.25*pop[2]) if pop[2] > 0 else math.nan,
                  nmax=nmax, trace=sum(probs), residual=residual,
                  hermiticity=max(abs(rho[i][j]-rho[j][i].conjugate()) for i in range(d) for j in range(d)),
                  top_probability=sum(probs[-4:]))
    blocks = [[i for i, q in enumerate(charges) if q == c] for c in sorted(set(charges))]
    result['min_eigenvalue'] = min(_minimum_eigenvalue([[rho[i][j] for j in inds] for i in inds]) for inds in blocks)
    # Population balance independently follows from the e3/g3 subspace flux.
    result['balance_residual'] = abs(kappa*mean+.25*pop[2]-(5/12)*pop[3])
    return result


def convergence(i3, f=1.0, nmax=8):
    """Absolute changes of every requested observable, nmax to nmax+2."""
    a, b = quantum(i3, f, nmax), quantum(i3, f, nmax+2)
    return {key: abs(a[key]-b[key]) for key in METRICS}


def semiclassical_state(i3, f=1.0, *, kappa_mhz=4.2, i4=3.):
    """Solve the 4x4 atomic steady state and real-alpha field balance.

    Nonzero lasing branch when small-signal gain exceeds loss, else zero.
    Bisection variable x=g*alpha is invariant under cavity-length scaling.
    """
    _validate(i3, f)
    g = 16/2.6/math.sqrt(f)
    kappa = kappa_mhz/2.6/f
    target = kappa/g**2
    def atom(x):
        h = [[0j]*4 for _ in range(4)]
        for i, j, v in ((0, 2, math.sqrt(i3)), (1, 3, math.sqrt(i4)), (1, 2, x)):
            h[i][j] = h[j][i] = v
        return _stationary(h, [{s: (t, complex(math.sqrt(r)))} for t, s, r in RATES], [0]*4)
    def gain(x):
        rho, _ = atom(x)
        # <|g4><e3|>=rho[e3,g4], real(-i<sigma>)=Im(rho[e3,g4]).
        return rho[2][1].imag/x
    low = 1e-6
    if gain(low) <= target:
        x = 0.0
    else:
        high = 1.0
        while gain(high) > target:
            high *= 2
            if high > 1e6:
                raise ArithmeticError('Could not bracket lasing branch')
        for _ in range(65):
            mid = (low+high)/2
            if gain(mid) > target:
                low = mid
            else:
                high = mid
        x = (low+high)/2
    rho, residual = atom(x)
    result = dict(zip(LEVELS, (rho[s][s].real for s in range(4))))
    result.update(normalized=2*x*x, alpha=x/g, n=(x/g)**2,
                  field_residual=abs(-kappa*x/g+g*rho[2][1].imag), residual=residual)
    return result


def semiclassical(i3):
    """Return |alpha|²/n0 for I4=3 (independent of f)."""
    return semiclassical_state(i3)['normalized']


if __name__ == "__main__":
    import sys
    from compare_optics import main
    main("boozer", sys.modules[__name__])
