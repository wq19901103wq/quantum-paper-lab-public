"""Uniform random [[n,1]] stabilizers for the search in quant-ph/9706061v3 p. 20.

Encode each generator as X in the low n bits and Z in the next n bits.
The author sample count and seed are unknown. See cat_search for the local run.
"""

import random

import numpy as np


def _symp(a: int, b: int, n: int) -> int:
    """Binary symplectic inner product ``<a, b>`` over GF(2)."""
    mask = (1 << n) - 1
    xa, za = a & mask, a >> n
    xb, zb = b & mask, b >> n
    return ((xa & zb).bit_count() ^ (za & xb).bit_count()) & 1


def sample_checks(n: int, rng: random.Random) -> tuple[int, ...]:
    """Draw one uniform random (n-1)-dimensional isotropic subspace of GF(2)^(2n).

    With rank r there are 2**(2*n-r) - 2**r admissible extensions.
    This depends only on r, so the ordered bases are uniform. Each
    isotropic space has the same number of such bases.
    """
    if not 2 <= n <= 5:
        raise ValueError("expected 2 <= n <= 5")
    span = {0}
    nbits = 2 * n
    gens: list[int] = []
    while len(gens) < n - 1:
        v = rng.getrandbits(nbits)
        if v in span:
            continue
        # v must be symplectically orthogonal to the current isotropic span
        if any(_symp(v, g, n) for g in gens):
            continue
        span |= {v ^ g for g in span}
        gens.append(v)
    return tuple(gens)


def counts(n: int, checks: tuple[int, ...]) -> np.ndarray:
    """Joint syndrome / logical-coset / Pauli-weight histogram for an [[n,1]] code.

    Within each syndrome use its first error as origin. The four cosets
    of the stabilizer in its normalizer are in arbitrary order.
    """
    if not 1 <= n <= 5 or len(checks) != n-1:
        raise ValueError("expected n-1 generators with 1 <= n <= 5")
    m = n - 1  # number of generators = number of syndrome bits
    mask = (1 << n) - 1
    n_errors = 1 << (2 * n)

    # All 4**n Pauli error integers, low n bits X, high n bits Z.
    errors = np.arange(n_errors, dtype="<u2")
    err_bytes = errors.view(np.uint8).reshape(n_errors, errors.dtype.itemsize)
    bits = np.unpackbits(err_bytes, axis=1, bitorder="little")
    bits = bits[:, : 2 * n].astype(np.intp)
    xbits = bits[:, :n]
    zbits = bits[:, n : 2 * n]

    # Pauli weight = popcount(x | z).
    weights = (xbits | zbits).sum(axis=1)

    # Bit vectors (LSB first) of every generator's X and Z parts.
    gx_bits = np.zeros((m, n), dtype=np.intp)
    gz_bits = np.zeros((m, n), dtype=np.intp)
    for i, g in enumerate(checks):
        for j in range(n):
            gx_bits[i, j] = (g & mask) >> j & 1
            gz_bits[i, j] = (g >> n) >> j & 1

    # symp[e, i] = <E, g_i>;  syndrome = sum_i symp[e, i] << i.
    symp = ((xbits @ gz_bits.T) + (zbits @ gx_bits.T)) & 1  # (n_errors, m)
    syndrome = (symp * (1 << np.arange(m, dtype=np.intp))).sum(axis=1)

    # Stabilizer subgroup S = span(checks), as Python ints.
    stab = {0}
    for g in checks:
        if not 0 < g < n_errors or g in stab or np.any(symp[g]):
            raise ValueError("expected independent commuting Paulis")
        stab |= {v ^ g for v in stab}

    # Normalizer N(S) = symplectic dual of S.
    ok = np.all(symp == 0, axis=1)
    n_list = errors[ok].tolist()

    # Coset basis of N(S)/S:  N(S) = S | a+S | b+S | a+b+S.
    a = next(w for w in n_list if w not in stab)
    b = next(w for w in n_list if w not in stab and (w ^ a) not in stab)

    label_of = np.zeros(n_errors, dtype=np.intp)
    for w in n_list:
        if w in stab:
            lab = 0
        elif (w ^ a) in stab:
            lab = 1
        elif (w ^ b) in stab:
            lab = 2
        else:
            lab = 3
        label_of[w] = lab

    # Reference error per syndrome (first error of that syndrome in the
    # enumeration order); the logical labels are relative to that reference.
    _, first = np.unique(syndrome, return_index=True)
    coset = label_of[errors ^ errors[first[syndrome]]]

    flat = syndrome * (4 * (n + 1)) + coset * (n + 1) + weights
    hist = np.bincount(flat, minlength=(1 << m) * 4 * (n + 1))
    return hist.astype(np.int64).reshape(1 << m, 4, n + 1)
