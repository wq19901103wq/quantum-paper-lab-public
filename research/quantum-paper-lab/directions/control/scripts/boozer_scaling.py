"""Four-level one-atom laser, quant-ph/0309133v2. Frequencies in MHz."""
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve

from boozer_laser import LEVELS, RATES


def sector(i3, i4, f, rate, nmax, delta=0):
    """Restrict L to |i><j| with charge(i)-charge(j)=delta.

    Within each charge q order states as g4,e4 (n=q), g3,e3 (n=q-1).
    Missing end states are removed. Every jump changes both charges equally.
    """
    q = np.arange(nmax + 2)[:, None]
    states = 4*q + np.array([1, 3, -4, -2])
    i = np.repeat(states[delta:], 4, axis=1).ravel()
    j = np.tile(states[:len(states)-delta], (1, 4)).ravel()
    size = 4*(nmax+1)
    keep = (i >= 0) & (j >= 0) & (i < size) & (j < size)
    i, j = i[keep], j[keep]
    cols = np.arange(len(i))
    index = dict(zip(i*size+j, cols))
    rows, columns, entries = [], [], []

    def add(mask, u, v, value):
        rows.extend(index[key] for key in u[mask]*size+v[mask])
        columns.extend(cols[mask])
        entries.extend(np.broadcast_to(value, i.shape)[mask])

    g = 16 / (2.6*np.sqrt(f))
    k = rate / (2.6*f)
    for left, right, h in [(i, j, -1j), (j, i, 1j)]:
        def transition(mask, dest, strength):
            u, v = (dest, right) if h == -1j else (right, dest)
            add(mask, u, v, h*strength)
        transition(slice(None), left ^ 2, np.sqrt(np.where(left % 2, i4, i3)))
        transition((left % 4 == 2) & (left//4 < nmax), left+3, g*np.sqrt(left//4+1))
        transition((left % 4 == 1) & (left//4 > 0), left-3, g*np.sqrt(left//4))
    loss = k*(i//4+j//4)+(i % 4 >= 2)+(j % 4 >= 2)
    add(slice(None), i, j, -loss)
    add((i >= 4) & (j >= 4), i-4, j-4, 2*k*np.sqrt((i//4)*(j//4)))
    for target, source, r in RATES:
        add((i % 4 == source) & (j % 4 == source),
            i+target-source, j+target-source, 2*r)
    return i, j, sparse.csc_matrix((entries, (rows, columns)), shape=(len(i), len(i)))


def solve(i3, i4, f, rate, nmax, frequencies=None):
    i, j, generator = sector(i3, i4, f, rate, nmax)
    diag = i == j
    # L rho + |g3,0><g3,0| Tr(rho) = |g3,0><g3,0|.
    rhs = (diag & (i == 0)).astype(float)
    trace = sparse.csc_matrix((np.ones(diag.sum()), (np.full(diag.sum(), rhs.argmax()),
                                                      np.flatnonzero(diag))), shape=generator.shape)
    x = spsolve(generator+trace, rhs)
    probs = x[diag].real[np.argsort(i[diag])].reshape(-1, 4)
    pop = probs.sum(axis=0)
    pn = probs.sum(axis=1)
    n = np.arange(nmax+1)
    mean = n @ pn
    g2 = (n*(n-1)) @ pn / mean**2
    k = rate / (2.6*f)
    values = dict(zip(LEVELS, pop))
    values.update(n=mean, normalized=2*(16/2.6)**2*mean/f, Q=mean*(g2-1),
                  g2=g2, R=k*mean/(.25*pop[2]))
    blocks = [x[:4].reshape(1, 2, 2), x[4:-4].reshape(-1, 4, 4), x[-4:].reshape(1, 2, 2)]
    checks = dict(trace_error=abs(x[diag].sum()-1), residual=max(abs(generator@x)),
                  flux_error=abs(k*mean+.25*pop[2]-5/12*pop[3]),
                  negative_part=max(0., -min(np.linalg.eigvalsh(b).min() for b in blocks)),
                  hermiticity=max(abs(b-b.conj().transpose(0, 2, 1)).max() for b in blocks))
    if frequencies is not None:
        # Quantum regression, integral of <a†(0) a(t)> exp(i omega t) for t>=0.
        rho = sparse.csr_matrix((x, (i, j)), shape=(4*(nmax+1),)*2)
        u, v, reg = sector(i3, i4, f, rate, nmax, delta=1)
        initial = np.zeros(len(u), dtype=complex)
        keep = v//4 < nmax
        initial[keep] = np.asarray(rho[u[keep], v[keep]+4]).ravel()*np.sqrt(v[keep]//4+1)
        readout = np.sqrt(u//4)*(u == v+4)
        checks['time_zero'] = abs(readout@initial - mean)
        eye = sparse.eye(len(u), format='csc')
        values['spectrum'] = np.array([-np.real(readout@spsolve(reg+1j*w/2.6*eye, initial))
                                       for w in frequencies])
    return values, checks
