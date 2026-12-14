"""Duan & Kimble PRL 90, 253601 (2003) two-cavity entanglement preparation.

Each cavity emits (g0|0,h> + g1|1,v>)/sqrt(|g0|^2+|g1|^2)  (Eq. (3)).
The two photons are recombined on a polarising beam splitter with an h<->v
swap convention on the right photon (no relative minus sign); the PBS
transmits h and reflects v.  Conditioning on one photon leaving each PBS
output port yields in the original (pre-swap) labels the entangled state
(Eq. (4)):

    (|01,hv> + |10,vh>)/sqrt(2).

Reading each output port in the 45-degree +/- basis projects the two cavities
onto (|01> +/- |10>)/sqrt(2); a known local phase correction recovers the
Bell state (|01> + |10>)/sqrt(2)  (Eq. (1)).

Only the Python standard library is used.
"""

from __future__ import annotations

import math

# Joint basis: (c1, c2, p1, p2) with
#   c in {0,1} : cavity bit (|0>, |1>)
#   p in {0,1} : photon polarisation (0 = h, 1 = v)
#   index = ((c1*2 + c2)*2 + p1)*2 + p2


def _idx(c1, c2, p1, p2):
    return ((c1 * 2 + c2) * 2 + p1) * 2 + p2


def _single_amp(g0, g1, norm, c, p):
    """Amplitude of one cavity after Eq. (3) normalisation."""
    if c == 0 and p == 0:
        return g0 / norm
    if c == 1 and p == 1:
        return g1 / norm
    return 0j


def _build_joint(g0, g1):
    """Tensor product of the two single-cavity states of Eq. (3)."""
    norm = math.sqrt(abs(g0) ** 2 + abs(g1) ** 2)
    st = [0j] * 16
    for c1 in (0, 1):
        for c2 in (0, 1):
            for p1 in (0, 1):
                for p2 in (0, 1):
                    st[_idx(c1, c2, p1, p2)] = _single_amp(
                        g0, g1, norm, c1, p1
                    ) * _single_amp(g0, g1, norm, c2, p2)
    return st


def _swap_photon2(st):
    """Swap h<->v of the right (second) photon, convention: no relative sign."""
    out = [0j] * 16
    for c1 in (0, 1):
        for c2 in (0, 1):
            for p1 in (0, 1):
                for p2 in (0, 1):
                    out[_idx(c1, c2, p1, p2)] = st[_idx(c1, c2, p1, 1 - p2)]
    return out


def _norm2(st):
    """Squared norm <st|st>."""
    return sum(abs(a) ** 2 for a in st)


def _fidelity(a, b):
    """Fidelity |<a|b>|^2 / (<a|a><b|b>) for two state vectors."""
    na = _norm2(a)
    nb = _norm2(b)
    if na == 0.0 or nb == 0.0:
        return 0.0
    ov = sum(a[i].conjugate() * b[i] for i in range(len(a)))
    return abs(ov) ** 2 / (na * nb)


def _project_coin(st):
    """PBS coincidence: one photon at each output port.

    Given the h<->v swap convention this selects the two photons to have
    equal polarisations, i.e. (p1, p2) in {(h,h), (v,v)}.
    """
    out = [0j] * 16
    for c1 in (0, 1):
        for c2 in (0, 1):
            for p in (0, 1):
                out[_idx(c1, c2, p, p)] = st[_idx(c1, c2, p, p)]
    return out


def _eq4_original():
    """Ideal Eq. (4): (|01,hv> + |10,vh>)/sqrt(2) in original labels."""
    v = [0j] * 16
    v[_idx(0, 1, 0, 1)] = 1.0 / math.sqrt(2.0)
    v[_idx(1, 0, 1, 0)] = 1.0 / math.sqrt(2.0)
    return v


def _target_eq1():
    """Ideal Eq. (1): (|01> + |10>)/sqrt(2) over the two cavity qubits."""
    v = [0.0j] * 4  # index c1*2 + c2
    v[0 * 2 + 1] = 1.0 / math.sqrt(2.0)
    v[1 * 2 + 0] = 1.0 / math.sqrt(2.0)
    return v


def _project_photons_plusminus(phi, s1, s2):
    """Project both photon ports onto the +/- basis.

    s = +1 for '+', -1 for '-'.  |+> = (|h>+|v>)/sqrt2,
    |-> = (|h>-|v>)/sqrt2, so <r|h>=1/sqrt2 and <r|v>=s/sqrt2.
    Returns the unnormalised two-cavity state (index c1*2 + c2).
    """
    cav = [0j] * 4
    for c1 in (0, 1):
        for c2 in (0, 1):
            amp_hh = phi[_idx(c1, c2, 0, 0)]
            amp_vv = phi[_idx(c1, c2, 1, 1)]
            cav[c1 * 2 + c2] = 0.5 * (amp_hh + s1 * s2 * amp_vv)
    return cav


def _fidelity_to_eq1(cav):
    """Fidelity of a two-cavity state to Eq. (1)."""
    n2 = _norm2(cav)
    if n2 == 0.0:
        return 0.0
    psi1 = _target_eq1()
    ov = sum(psi1[i].conjugate() * cav[i] for i in range(4))
    return abs(ov) ** 2 / n2


def _phase_correct_fidelity(cav, s1, s2):
    """Fidelity to Eq. (1) after the local phase correction.

    For outcomes with opposite signs (+-, -+) the measured state is
    (|01>-|10>)/sqrt2; a sigma_z on cavity two maps it back onto
    (|01>+|10>)/sqrt2.
    """
    corrected = list(cav)
    if s1 * s2 < 0:
        corrected = [(-x) if i % 2 == 1 else x for i, x in enumerate(cav)]
    return _fidelity_to_eq1(corrected)


def _check_inputs(g0, g1, eta):
    m0 = abs(g0)
    m1 = abs(g1)
    if not all(math.isfinite(float(x)) for x in (m0, m1, eta)):
        raise ValueError("g0, g1, eta must all be finite")
    if m0 == 0 and m1 == 0:
        raise ValueError("g0 and g1 are both zero: no state")
    if m0 == 0 or m1 == 0:
        raise ValueError(
            "g0 or g1 is zero: zero generation amplitude, no valid conditional state"
        )
    if not (0 < eta <= 1):
        raise ValueError("eta must satisfy 0 < eta <= 1")


def pair(g0, g1, eta):
    """Two-cavity entanglement probabilities and fidelities.

    Returns a JSON-serialisable dict with keys:
      four_fidelity : fidelity of the conditional Eq. (4) GHZ state
      single        : probability that both ports register '+'  (++ outcome)
      total         : total probability of collecting all four readouts
      outcomes      : list over ++, +-, -+, --, each with
                      signs, probability, fidelity (phase-corrected to Eq. (1))
                      and raw_fidelity (fidelity to Eq. (1) before correction)

    Raises ValueError for inputs with no valid conditional state.
    """
    _check_inputs(g0, g1, eta)

    joint = _build_joint(g0, g1)
    swapped = _swap_photon2(joint)
    coin = _project_coin(swapped)
    p_coin = _norm2(coin)
    if p_coin <= 0.0:
        raise ValueError("no valid conditional state: zero coincidence amplitude")

    # Normalised conditional state (post-swap labels).
    inv = 1.0 / math.sqrt(p_coin)
    phi = [a * inv for a in coin]

    # Eq. (4) fidelity: compare against the ideal conditional GHZ state
    # expressed in the same (post-swap) labels.
    target4 = _swap_photon2(_eq4_original())
    four_fidelity = _fidelity(phi, target4)

    eta2 = eta * eta
    outcomes = []
    for s1 in (1, -1):
        for s2 in (1, -1):
            signs = ("+" if s1 == 1 else "-") + ("+" if s2 == 1 else "-")
            cav = _project_photons_plusminus(phi, s1, s2)
            cav_n2 = _norm2(cav)
            prob = p_coin * eta2 * cav_n2
            outcomes.append(
                {
                    "signs": signs,
                    "probability": float(prob),
                    "fidelity": float(_phase_correct_fidelity(cav, s1, s2)),
                    "raw_fidelity": float(_fidelity_to_eq1(cav)),
                }
            )

    total = sum(o["probability"] for o in outcomes)
    single = outcomes[0]["probability"]  # ++ outcome

    return {
        "four_fidelity": float(four_fidelity),
        "single": float(single),
        "total": float(total),
        "outcomes": outcomes,
    }
