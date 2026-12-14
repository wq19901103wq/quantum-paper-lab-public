"""Lossless identical-NOPA swapping, van Loock et al., PRA 62 022309.

Equation (68) supplies four independent vacuum amplitudes per quadrature.
No training is involved. Numerical gain minimization includes both endpoints;
equations (69)--(71) are used only by the tests as an independent reference.
"""

import math
from numbers import Real


def _real(value, name):
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a finite real number")
    try:
        value = float(value)
    except (OverflowError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite real number") from exc
    if not math.isfinite(value):
        raise ValueError(f"{name} must be a finite real number")
    return value


def _ratio(epsilon, omega):
    epsilon = _real(epsilon, "epsilon")
    omega = _real(omega, "omega")
    if not 0.0 <= epsilon <= 1.0:
        raise ValueError("epsilon must be in [0, 1]")
    # r = |S-| = 1/|S+|; hypot avoids overflow in squared frequency.
    return math.hypot(1.0 - epsilon, omega) / math.hypot(1.0 + epsilon, omega)


def _noise(r, gain, scaled=False):
    """Euclidean norm of the four X amplitudes (P has the same norm).

    Multiplying every amplitude by r preserves the gain minimizer and
    avoids overflow during optimization arbitrarily close to threshold.
    """
    plus = gain - 1.0 if scaled else (gain - 1.0) / r
    minus = (gain + 1.0) * r * r if scaled else (gain + 1.0) * r
    root_two = math.sqrt(2.0)
    x = (plus / root_two, -minus / root_two,
         -plus / root_two, -minus / root_two)
    return math.hypot(*x)


def fidelity(epsilon, omega, gain):
    """Unit-gain coherent-state fidelity at a real swapping gain.

    At epsilon=1, omega=0 take the fixed-gain threshold limit: unity
    for gain=1 and zero otherwise. Vx=Vp=sum(abs(amplitude)**2).
    """
    r = _ratio(epsilon, omega)
    gain = _real(gain, "gain")
    if r == 0.0:
        return 1.0 if gain == 1.0 else 0.0
    noise = _noise(r, gain)
    # Equal quadrature variances reduce the specified square-root formula.
    inverse_width = 1.0 / math.hypot(1.0, noise / math.sqrt(2.0))
    return inverse_width * inverse_width


def optimum(epsilon, omega):
    """Return (gain, fidelity) from bounded numerical amplitude minimization."""
    r = _ratio(epsilon, omega)
    left, right = 0.0, 1.0
    fraction = (math.sqrt(5.0) - 1.0) / 2.0
    a = right - fraction * (right - left)
    b = left + fraction * (right - left)
    fa, fb = _noise(r, a, True), _noise(r, b, True)
    while right - left > 1e-14:
        if fa <= fb:
            right, b, fb = b, a, fa
            a = right - fraction * (right - left)
            fa = _noise(r, a, True)
        else:
            left, a, fa = a, b, fb
            b = left + fraction * (right - left)
            fb = _noise(r, b, True)
    gain = min((0.0, 1.0, (left + right) / 2.0),
               key=lambda g: _noise(r, g, True))
    return gain, fidelity(epsilon, omega, gain)
