"""Broadband teleportation variances. P. van Loock et al., PRA 62 022309, Fig.5/7, Eq.74-78."""
import math

__all__ = ["direct"]


def direct(epsilon, omega, beta=1.0, eta2=1.0):
    """Return (Vx, Vp, F). epsilon in [0,1]; beta, eta2 in (0,1]; omega real."""
    if not all(isinstance(x, (int, float)) and math.isfinite(x)
               for x in (epsilon, omega, beta, eta2)):
        raise ValueError("all parameters must be finite numbers")
    if not 0.0 <= epsilon <= 1.0:
        raise ValueError("epsilon must be in [0,1]")
    if not 0.0 < beta <= 1.0:
        raise ValueError("beta must be in (0,1]")
    if not 0.0 < eta2 <= 1.0:
        raise ValueError("eta2 must be in (0,1]")
    # Cancel (1-epsilon-i*omega) in Eq. (74) before taking the threshold limit.
    # a = G-g and b = Gbar-gbar, beta is the escape efficiency.
    denominator = 1 + epsilon - 1j*omega
    a = (2*beta - 1 - epsilon + 1j*omega) / denominator
    b = 2*math.sqrt(beta*(1-beta)) / denominator
    c = math.sqrt((1-eta2)/eta2)  # Bell detector loss
    vx, vp = (math.fsum(abs(z)**2 for z in modes)
              for modes in ((-a, a, -b, b, c, c), (a, a, b, b, c, c)))
    if not math.isfinite(vx + vp):
        raise ValueError("non-finite variance")
    return vx, vp, 1 / (math.sqrt(1+vx/2) * math.sqrt(1+vp/2))
