"""Physical weight enumerators for the XX-inner, ZZ-outer cat code.

No decoder or syndrome is discarded.  For q=(1-F)/3, the joint
probability is sum_w counts[s,l,w] F**(n-w) q**w.  Logical labels are
commutation labels relative to fixed physical logical operators; changing
the syndrome representative only permutes the four labels within s.
"""

import operator

import numpy as np


def pauli_sources(inner, outer):
    """Return JSON-serializable physical generators (qubits block-major).

    Stabilizer order defines syndrome bits, least significant first.
    Logical labels 0,1,2,3 denote I,X,Z,Y: bit 0 is anticommutation
    with logical Z, bit 1 with logical X. Phases are immaterial.
    Source: quant-ph/9706061v3 p19 (XX inner, ordinary ZZ next level).
    """
    inner, outer = operator.index(inner), operator.index(outer)
    n = inner * outer
    if inner < 1 or outer < 1 or n > 15:
        raise ValueError("positive inner and outer with inner*outer <= 15 required")

    def word(letter, positions):
        chars = ["I"] * n
        for position in positions:
            chars[position] = letter
        return "".join(chars)

    stabilizers = [word("X", (b * inner, b * inner + j))
                   for b in range(outer) for j in range(1, inner)]
    stabilizers += [word("Z", (*range(inner), *range(b * inner, (b + 1) * inner)))
                    for b in range(1, outer)]
    return {"inner": inner, "outer": outer, "stabilizers": stabilizers,
            "logical_x": word("X", range(0, n, inner)),
            "logical_z": word("Z", range(inner))}


def counts(inner, outer):
    """Return exact int64 counts[s, logical, weight], for n <= 15.

    Convolve the four physical Pauli choices at each site by xor of their
    commutation signatures.  At most 4**15 errors occur, safely in int64.
    """
    source = pauli_sources(inner, outer)
    n = source["inner"] * source["outer"]
    probes = [source["logical_z"], source["logical_x"], *source["stabilizers"]]
    states = np.arange(1 << (n + 1), dtype=np.int64)
    current = np.zeros((len(states), n + 1), dtype=np.int64)
    current[0, 0] = 1
    for site in range(n):
        updated = current.copy()  # I has zero signature and zero weight.
        for error in "XYZ":
            signature = sum((1 << bit) for bit, probe in enumerate(probes)
                            if probe[site] != "I" and probe[site] != error)
            updated[:, 1:site + 2] += current[states ^ signature, :site + 1]
        current = updated
    return current.reshape(1 << (n - 1), 4, n + 1)
