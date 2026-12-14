"""Braunstein--Kimble single-mode baselines, in nat/use (no training).

Source: quant-ph/9910010v1, Eqs. (12), (15), (16), catalog source
kimble-publication-ar1s5-xbt97. Vacuum variance is 1/4 per quadrature.
Gaussian channel entropies are integrated by deterministic Gauss--Hermite
quadrature; no Monte Carlo noise or closed-form capacities enter the model.
"""

import math

import numpy as np
from numpy.polynomial.hermite import hermgauss
from scipy.optimize import minimize_scalar


_NODES, _WEIGHTS = hermgauss(32)
_WEIGHTS = _WEIGHTS / math.sqrt(math.pi)
_THERMAL_TERMS = 512


def _energy(n: float) -> float:
    n = float(n)
    if not math.isfinite(n) or not 0 <= n <= 10:
        raise ValueError("mean photon number must be finite and in [0, 10]")
    return n


def _normal_entropy(variance: float) -> float:
    """Integrate -p(x) log p(x) for the modeled Gaussian distribution."""
    x = math.sqrt(2 * variance) * _NODES
    log_density = -0.5 * math.log(2 * math.pi * variance) - x*x/(2*variance)
    return float(-np.dot(_WEIGHTS, log_density))


def thermal(n: float) -> float:
    """Ideal photon-counting entropy, summing the unnormalized geometric law.

    Retain k=0,...,511 with p_k=(1-q)q**k, q=n/(1+n).
    Omitted entropy is exactly q**512 * [log(1+n)-(512+n)log(q)].
    It increases with n on this domain and is <3.4e-20 nat at n=10.
    Renormalizing the retained probabilities would change the model.
    """
    n = _energy(n)
    if n == 0:
        return 0.0
    k = np.arange(_THERMAL_TERMS, dtype=float)
    log_p = -math.log1p(n) + k * math.log(n/(1+n))
    return float(-np.dot(np.exp(log_p), log_p))


def coherent(n: float) -> float:
    """Two independent displacement axes with heterodyne vacuum noise."""
    n = _energy(n)
    # Each displacement has variance n/2. Heterodyne adds another 1/4.
    noise = 0.25 + 0.25
    return 2 * (_normal_entropy(noise + n/2) - _normal_entropy(noise))


def squeezed(n: float) -> tuple[float, float]:
    """Optimize one-axis Gaussian displacement with ideal homodyne detection.

    Squeezing costs sinh(r)**2 photons; the remaining energy is displacement
    variance. Compare both endpoints with the bounded optimizer result.
    """
    n = _energy(n)
    if n == 0:
        return 0.0, 0.0
    upper = math.asinh(math.sqrt(n))

    def capacity(r: float) -> float:
        signal = max(0.0, n - math.sinh(r)**2)
        noise = 0.25 * math.exp(-2*r)
        return _normal_entropy(noise + signal) - _normal_entropy(noise)

    optimum = minimize_scalar(
        lambda r: -capacity(r), bounds=(0.0, upper), method="bounded",
        options={"xatol": 1e-12, "maxiter": 200},
    )
    if not optimum.success:
        raise RuntimeError(f"squeezing optimization failed: {optimum.message}")
    r = max((0.0, float(optimum.x), upper), key=capacity)
    return float(capacity(r)), r
