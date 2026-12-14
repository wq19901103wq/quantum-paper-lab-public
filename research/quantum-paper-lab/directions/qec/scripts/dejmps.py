"""Ideal two-copy density-matrix purification. Qubit order A0, B0, A1, B1."""
import numpy as np

import bbpssw


# Rows are Phi+, Psi-, Psi+, Phi- in the order of Deutsch et al. (7).
BELL = np.array([[1, 0, 0, 1], [0, 1, -1, 0], [0, 1, 1, 0], [1, 0, 0, -1]]) / np.sqrt(2)
I = np.eye(2)
X = np.array([[0, 1], [1, 0]])
RX = (I - 1j * X) / np.sqrt(2)
OPPOSITE = np.kron(RX, RX.conj())
# Each control bit flips its own target bit, (c,t) -> (c,t XOR c).
BXOR = np.eye(16)[[i ^ (i >> 2) for i in range(16)]]


def rotate(rho, unitary):
    return unitary @ rho @ unitary.conj().T


def populations(rho):
    return np.diag(rotate(rho, BELL)).real


def purify(control, target):
    joint = np.kron(rotate(control, OPPOSITE), rotate(target, OPPOSITE))
    out = rotate(joint, BXOR).reshape(4, 4, 4, 4)
    kept = out[:, 0, :, 0] + out[:, 3, :, 3]
    prob = np.trace(kept).real
    if prob <= 0:
        raise ValueError("no accepted branch")
    return kept / prob, prob


def trajectory(initial, rounds, *, bennett=False):
    """Yield Bell populations, conditional acceptance and cumulative pairs per input."""
    if not 0 <= initial <= 1 or rounds < 0:
        raise ValueError("invalid input fidelity or round count")
    if bennett:
        rho = bbpssw.werner(initial)
    else:
        weights = np.full(4, (1 - initial) / 3)
        weights[0] = initial
        rho = rotate(np.diag(weights), BELL.T)
    fraction = 1.
    yield populations(rho), None, fraction
    for _ in range(rounds):
        if bennett:
            prob, rho = bbpssw.step(rho)
        else:
            rho, prob = purify(rho, rho)
        fraction *= prob / 2
        yield populations(rho), prob, fraction
