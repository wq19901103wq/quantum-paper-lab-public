"""Dense coding for continuous variables (Braunstein & Kimble, PRA 61 042302).

Simulation of the Gaussian dense-coding channel in the phase-space picture.

The shared two-mode squeezed state (paper Eq. (3)) is passed through the
balanced beam splitter *before* homodyne detection, so it is most naturally
represented in the beam-splitter-output basis ``(X+, X-, P+, P-)`` where::

    X+ = (x1 + x2)/sqrt(2)   (sum beam x)
    X- = (x1 - x2)/sqrt(2)   (difference beam x)
    P+ = (p1 + p2)/sqrt(2)   (sum beam p)
    P- = (p1 - p2)/sqrt(2)   (difference beam p)

In that basis the EPR-state covariance is exactly diagonal::

    V_out = 1/4 diag( e^{-2r}, e^{2r}, e^{2r}, e^{-2r} )

Quadratures are normalized so the vacuum variance is ``1/4`` per axis.  Alice
encodes a displacement ``alpha = x + i p`` on beam 1, each quadrature being an
independent Gaussian of variance ``sigma2/2`` (so the alphabet mean photon
number is ``sigma2``).  Bob measures the sum-beam x and the difference-beam p.

The mutual information is computed from the propagated covariances.
"""

import numpy as np

__all__ = ["channel", "information"]

# Input order (x1, x2, p1, p2). H / sqrt(2) is the balanced splitter.
_H = np.kron(np.eye(2), [[1., 1.], [1., -1.]])
_DISPLACEMENT_OUT = _H[:, [0, 2]] / np.sqrt(2.)


def _epr_output_covariance(r, flip=False):
    """Propagate Eq. (3) in its independent sum and difference coordinates."""
    small, large = np.exp(-2*r)/4, np.exp(2*r)/4
    variances = np.diag([small, large, large, small])
    # Map independent fluctuations back to the two beams, optionally flip
    # beam 2, then apply Bob's splitter. Compose the maps before weighting
    # by the variances to avoid subtracting cosh(2r) and sinh(2r) at large r.
    sign = -1. if flip else 1.
    transform = _H @ np.diag([1., sign, 1., sign]) @ _H.T / 2
    return transform @ variances @ transform.T


# Homodyne selections in the output basis ``(X+, X-, P+, P-)``.
#   base: sum-beam x and difference-beam p  -> (X+, P-)
#   swap: difference-beam x and sum-beam p   -> (X-, P+)
_SELECT_BASE = np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 1.0]])
_SELECT_SWAP = np.array([[0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0]])


def channel(r, sigma2, *, flip=False, swap=False):
    """Simulate the dense-coding Gaussian channel.

    Parameters
    ----------
    r : float
        Squeezing parameter of the shared two-mode squeezed state.
    sigma2 : float
        Mean squared complex displacement. Each quadrature has variance sigma2/2.
    flip : bool
        Apply a pi phase flip to the second beam (mode 2) before the beam
        splitter.
    swap : bool
        Measure difference-beam x and sum-beam p instead of sum-beam x and
        difference-beam p.

    Returns
    -------
    gain : ndarray, shape (2, 2)
        Conditional mean ``E[m | s] = gain @ s`` of the measured vector ``m``
        given the encoded displacement ``s = (x_s, p_s)``.
    noise : ndarray, shape (2, 2)
        Conditional covariance of ``m`` given ``s`` (state / measurement
        quantum noise).
    marginal : ndarray, shape (2, 2)
        Total covariance of the measured vector, including the encoded
        displacement variance.
    """
    v_out = _epr_output_covariance(r, flip=flip)
    select = _SELECT_SWAP if swap else _SELECT_BASE

    # Conditional covariance of the measured output given the displacement:
    # quantum (EPR state) noise only.
    noise = select @ (v_out @ select.T)

    gain = select @ _DISPLACEMENT_OUT
    marginal = noise + (sigma2 / 2) * (gain @ gain.T)
    return gain, noise, marginal


def information(r, sigma2, *, flip=False, swap=False):
    """Mutual information (in nats/symbol) of the dense-coding channel.

    Computed from the simulated covariance matrices of the Gaussian channel
    ``m = gain @ s + quantum_noise``:

        I = 1/2 ln( det(marginal) / det(noise) ).

    Returns
    -------
    float
    """
    _, noise, marginal = channel(r, sigma2, flip=flip, swap=swap)
    # 2x2 explicit determinant: stable and dependency free.
    det_marg = marginal[0, 0] * marginal[1, 1] - marginal[0, 1] * marginal[1, 0]
    det_noise = noise[0, 0] * noise[1, 1] - noise[0, 1] * noise[1, 0]
    return 0.5 * np.log(det_marg / det_noise)
