"""Bennett et al., quant-ph/9511027v2. Basis |source A,B; target A,B>."""
from itertools import product

import numpy as np

I = np.eye(2)
X, Y, Z = np.array([[0, 1], [1, 0]]), np.array([[0, -1j], [1j, 0]]), np.diag([1, -1])
PHIP, PHIM, PSIP, SINGLET = np.array([
    [1, 0, 0, 1], [1, 0, 0, -1], [0, 1, 1, 0], [0, 1, -1, 0]
]) / np.sqrt(2)
CHANGE = np.kron(Y, I)
ROTATIONS = [np.kron(r, r) for r in [(I + 1j*p)/np.sqrt(2) for p in (X, Y, Z)]]
DEPHASE = [np.kron(p, p) for p in (I, X, Y, Z)]
# BXOR is its own inverse. The two source bits control their respective targets.
BXOR = [4*s + (s ^ t) for s in range(4) for t in range(4)]


def projector(ket):
    return np.outer(ket, ket.conj())


def werner(f):
    if not 0 <= f <= 1:
        raise ValueError("F must be a probability")
    singlet = projector(SINGLET)
    return f*singlet + (1-f)/3 * (np.eye(4) - singlet)


def apply(u, rho):
    return u @ rho @ u.conj().T


def twirl(rho):
    """Discrete twirl from the 1997 erratum, including off-diagonal inputs."""
    diagonal = sum(apply(u, rho) for u in DEPHASE)/4
    return sum(apply(u, diagonal) for u in ROTATIONS)/3


def step(rho, modified=False):
    pair = apply(CHANGE, rho)
    joint = np.kron(pair, pair)[np.ix_(BXOR, BXOR)]
    # A2: sum the two unnormalized branches with parallel target spins.
    keep = joint[0::4, 0::4] + joint[3::4, 3::4]
    success = keep.trace().real
    restored = apply(CHANGE, keep/success)
    return success, apply(ROTATIONS[0], restored) if modified else twirl(restored)


def entropy(rho):
    p = np.linalg.eigvalsh(rho)
    p = p[p > 0]
    return -np.dot(p, np.log2(p))


def formation(f):
    """Eq. (10): mix eight purifications and trace out Bob for each entropy."""
    mix = np.zeros((4, 4), complex)
    entanglements = []
    for a, b, c in product((-1, 1), repeat=3):
        psi = np.sqrt(f)*SINGLET + np.sqrt((1-f)/3)*(a*PSIP + b*PHIM + 1j*c*PHIP)
        mix += projector(psi)/8
        u = psi.reshape(2, 2)
        entanglements.append(entropy(u @ u.conj().T))
    return np.array(entanglements), mix


def optimal(f, modified):
    """Maximize the asymptotic yield over integer stopping rounds."""
    rho = werner(f)
    remaining, best, stop = 1., 0., 0
    for n in range(65):
        net = remaining*(1-entropy(rho))
        if net > best:
            best, stop = net, n
        if remaining/2 <= best:
            return best, stop
        success, rho = step(rho, modified)
        remaining *= success/2
    raise ArithmeticError("Tail bound not reached")


def simulate(f, method):
    if not .5 < f <= 1:
        raise ValueError("Use the distillable range 1/2 < F <= 1")
    if method == "E":
        return formation(f)[0].mean(), None
    if method == "D0":
        return max(0., 1-entropy(werner(f))), 0
    if method in ("DR", "DM"):
        return optimal(f, modified=method == "DM")
    raise ValueError(method)
