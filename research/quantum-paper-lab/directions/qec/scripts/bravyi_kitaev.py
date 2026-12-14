"""Bravyi–Kitaev §§V–VI. Project every component of the dephased input."""
from functools import reduce
from itertools import combinations

import numpy as np

I = np.eye(2)
X = np.array([[0, 1], [1, 0]])
Y = np.array([[0, -1j], [1j, 0]])
Z = np.diag([1, -1])


def tensor(ops):
    return reduce(np.kron, ops)


def five_to_one():
    """Rows are P(success and decoded T_j | input string), j = 0, 1."""
    pauli = dict(I=I, X=X, Y=Y, Z=Z)
    projector = np.eye(32)
    for word in ("XZZXI", "IXZZX", "XIXZZ", "ZXIXZ"):
        s = tensor(pauli[p] for p in word)
        projector = (projector + s @ projector) / 2

    zero = projector[:, 0]  # logical Z=+1
    zero = zero / np.linalg.norm(zero)
    code = np.column_stack((zero, tensor([X] * 5) @ zero))
    np.testing.assert_allclose(code @ code.T, projector, atol=1e-14)
    _, basis = np.linalg.eigh((X + Y + Z) / np.sqrt(3))
    basis = basis[:, ::-1]  # T0, T1
    swap = Y @ ((X + Z) / np.sqrt(2))
    amplitudes = basis.conj().T @ swap @ code.T @ tensor([basis] * 5)
    return np.abs(amplitudes) ** 2


def fifteen_to_one():
    """Project in the computational basis, including every corrected Z syndrome."""
    n = 15
    labels = np.arange(1, n + 1)
    linear = (labels >> np.arange(4)[:, None]) & 1
    checks = np.vstack([linear, *(a * b for a, b in combinations(linear, 2))])
    bits = (np.arange(1 << n)[:, None] >> np.arange(n)) & 1

    # Z syndrome 0 leaves 32 computational strings. The X checks average
    # amplitudes over each orbit. Logical Z = -Z^15, X = X^15.
    support = bits[np.all(bits @ checks.T % 2 == 0, axis=1)]
    coeffs = (np.arange(16)[:, None] >> np.arange(4)) & 1
    orbit = coeffs @ linear % 2
    logical = np.vstack((1 - orbit, orbit))
    # Compare sets of whole strings. Enumeration order here is little endian.
    np.testing.assert_equal(len(support), 32)
    np.testing.assert_array_equal(np.unique(logical, axis=0), np.unique(support, axis=0))
    # Each column is the input tensor product |A_u> restricted to this support.
    phases = np.exp(1j * np.pi / 4 * logical.sum(axis=1))
    signs = 1 - 2 * (logical @ bits.T % 2)
    projected = phases[:, None] * signs / np.sqrt(1 << n)
    decoded = projected.reshape(2, len(orbit), -1).sum(axis=1) / np.sqrt(len(orbit))
    basis = np.array([[1, 1], [1, -1]]) * np.array([[1], [np.exp(1j * np.pi / 4)]])
    amplitudes = basis.conj().T @ decoded / np.sqrt(2)
    # A(w) corrects each syndrome and only changes |A_u> by a global sign.
    multiplicity = len(bits) // len(support)
    return multiplicity * np.abs(amplitudes) ** 2


def weight_sums(probabilities):
    """Sum over strings of equal input weight, without a second binomial factor."""
    count = probabilities.shape[1]
    weights = [u.bit_count() for u in range(count)]
    return np.array([np.bincount(weights, weights=row) for row in probabilities])


def distill(sums, epsilon):
    """Return success and conditional output error for a scalar or vector input."""
    n = sums.shape[1] - 1
    k = np.arange(n + 1)
    e = np.asarray(epsilon)[..., None]
    joint = (e**k * (1 - e)**(n - k)) @ sums.T
    success = joint.sum(axis=-1)
    return success, joint[..., 1] / success


def threshold(sums):
    """Find the interior crossing of the no-distillation line."""
    lo, hi = 0.01, 0.49
    if not (distill(sums, lo)[1] < lo and distill(sums, hi)[1] > hi):
        raise ValueError("Interior threshold not bracketed")
    for _ in range(55):
        mid = (lo + hi) / 2
        if distill(sums, mid)[1] < mid:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2
