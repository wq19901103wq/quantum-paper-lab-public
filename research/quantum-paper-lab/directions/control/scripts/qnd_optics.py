"""Theory models for Kimble, Levin, Matsko, Thorne and Vyatchanin.

"Conversion of conventional gravitational-wave interferometers into quantum
nondemolition interferometers by modifying their input and/or output optics",
Phys. Rev. D 65, 022002 (2002); arXiv:gr-qc/0008026v2.

Pure Python 3 standard library (``math`` only).  The routines implement the
analytic input/output relations of the paper and are meant to be called
directly and checked against the published curves (Figs. 4, 10, 12-14 and
Table II).  There is no training and no fitting: every function is a direct
evaluation of the closed forms.

Conventions (all dimensionless, same as the paper)
---------------------------------------------------
x     = Omega / gamma                  (signal frequency in arm half-bandwidths)
p     = I_o / I_SQL                    (power reaching the beam splitter)
K     = 2p / (x^2 (1 + x^2))           (optomechanical coupling, Eq. 19)
s     = e^{-2R}                        (squeezed-noise power factor, default 0.1)
loss  = epsilon*                       (effective loss parameter, default 0.01)

``noise(...)`` returns sqrt(Sh(Omega))/h_SQL(Omega), i.e. the *amplitude*
noise ratio (not the power spectral density ratio).
"""

import math

__all__ = [
    "Kc",
    "arccot",
    "noise",
    "fig4_curve",
    "filters",
    "sideband_phase",
    "restored_angle",
    "filter_phase_sum",
    "modpi_error",
    "minimum",
    "universal",
    "scaled",
    "fig13_curve",
    "fig14_curve",
]

# Paper parameter defaults.
S_DEFAULT = 0.1     # s = e^{-2R}: squeezed-noise power factor (s = 0.1 in text)
LOSS_DEFAULT = 0.01  # epsilon*: effective loss (0.0012/2 + 0.009 ~ 0.01)

# Homodyne / variational-output reference angle (Eq. 81 and the filters test).
THETA = math.pi / 2.0

# Scheme names accepted by noise().
_MODES = ("conv", "si", "vo", "sv", "fixed")


def Kc(x, p):
    """Dimensionless optomechanical coupling K = 2p/(x^2(1+x^2)), Eq. (19).

    Parameters
    ----------
    x : float, > 0
        Omega/gamma.
    p : float, > 0
        I_o/I_SQL.

    Returns
    -------
    float
    """
    if x <= 0.0 or p <= 0.0:
        raise ValueError("Kc requires x > 0 and p > 0")
    return 2.0 * p / (x * x * (1.0 + x * x))


def arccot(K):
    """Principal arccotangent for K>0 (in (0, pi/2))."""
    if K <= 0.0:
        raise ValueError("arccot requires K > 0")
    return math.atan(1.0 / K)


def _squeeze_multiplier(K, s):
    """Eq. (52) multiplier for a fixed squeeze angle lambda = -pi/4.

    M = (cosh R cos Phi - sinh R sin Phi)^2
      + (cosh R sin Phi - sinh R cos Phi)^2,
    with Phi = arccot K and R = -ln(s)/2.
    """
    R = -0.5 * math.log(s)
    Phi = arccot(K)
    ch, sh = math.cosh(R), math.sinh(R)
    ca = ch * math.cos(Phi) - sh * math.sin(Phi)
    cb = ch * math.sin(Phi) - sh * math.cos(Phi)
    return ca * ca + cb * cb


def noise(x, p, mode, s=S_DEFAULT, loss=LOSS_DEFAULT, fig4=False):
    """Amplitude noise ratio sqrt(Sh(Omega))/h_SQL(Omega).

    Parameters
    ----------
    x : float, > 0
        Omega/gamma.
    p : float, > 0
        I_o/I_SQL.
    mode : str
        One of ``'conv'`` (conventional), ``'si'`` (squeezed input),
        ``'vo'`` (variational output), ``'sv'`` (squeezed + variational) or
        ``'fixed'`` (fixed input angle lambda = -pi/4, Eq. 52).
    s : float, optional
        Squeezed-noise power factor, e^{-2R}.  Default 0.1.
    loss : float, optional
        Effective loss epsilon*.  Default 0.01; use ``loss=0`` for the
        lossless Fig. 4 curves.  Not used by ``'conv'``, ``'si'`` and
        ``'fixed'`` whose approximate loss forms keep the (1/K+K)/2
        dependence (Table II of the note).
    fig4 : bool, optional
        If True, additionally divide by ``x`` (the Fig. 4 plotting
        normalization).  The Fig. 4 powers themselves are chosen separately:
        p = 10 for ``'vo'``/``'sv'`` and p = 1 for the other modes.

    Returns
    -------
    float
        The square root of Sh(Omega)/h_SQL^2(Omega), i.e. the amplitude.
    """
    if x <= 0.0 or p <= 0.0:
        raise ValueError("noise requires x > 0 and p > 0")
    if loss < 0.0:
        raise ValueError("loss (epsilon*) must be >= 0")
    mode = str(mode).lower()
    if mode not in _MODES:
        raise ValueError("unknown mode %r (use one of %s)" % (mode, _MODES))

    K = Kc(x, p)
    if mode == "conv":
        base = (1.0 / K + K) / 2.0
    elif mode == "si":
        base = s * (1.0 / K + K) / 2.0
    elif mode == "vo":
        base = (1.0 / K + loss * K) / 2.0
    elif mode == "sv":
        base = (s / K + loss * K) / 2.0
    else:  # fixed: Eq. (52) multiplier on the conventional vacuum noise
        base = _squeeze_multiplier(K, s) * (1.0 / K + K) / 2.0

    val = math.sqrt(base)
    if fig4:
        val = val / x
    return val


def fig4_curve(x, mode, p=None, s=S_DEFAULT):
    """Fig. 4 curve value: lossless noise divided by x.

    Per the drawing convention of Fig. 4 the lossless (``loss=0``) amplitude
    is additionally divided by ``x``, and the power is p = 1 except for
    ``'vo'`` and ``'sv'`` which use p = 10.

    Parameters
    ----------
    x : float, > 0
        Omega/gamma.
    mode : str
        One of the five schemes.
    p : float, optional
        Power I_o/I_SQL.  Default: 10 for ``'vo'``/``'sv'``, 1 otherwise.
    s : float, optional
        Squeezed-noise power factor.

    Returns
    -------
    float
    """
    if p is None:
        p = 10.0 if mode in ("vo", "sv") else 1.0
    return noise(x, p, mode, s=s, loss=0.0) / x


def filters(z):
    """Two filter-cavity parameters for realizing a frequency-dependent angle.

    Input
    -----
    z : float in [0.3, 30]
        z = (Lambda/gamma)^4 = 2 p, the dimensionless power parameter of the
        variational/squeezed designs (Fig. 10 and Eq. 89).

    Returns
    -------
    (xi1, xi2, d1, d2) : tuple of floats
        ``xi1``, ``d1``: detuning (in units of its own half bandwidth) and half bandwidth
        (in units of gamma) of cavity 1; ``xi2``, ``d2`` the same for cavity 2.
        ``xi1 > 0 > xi2`` and ``d1, d2 > 0``.

    Notes
    -----
    Eq. (89): P = 4z, Q = (1+sqrt(1+P^2))/2, A+- = (Q +- sqrt(Q))/P,
    xi1 = 1/(2A+) + sqrt(1 + 1/(2A+)^2),
    xi2 = 1/(2A-) - sqrt(1 + 1/(2A-)^2),
    d1  = sqrt(P/(8 xi1 sqrt(Q))),
    d2  = sqrt(P/(-8 xi2 sqrt(Q))).
    """
    if not (0.3 <= z <= 30.0):
        raise ValueError("filters defined for z in [0.3, 30]; got %r" % (z,))
    P = 4.0 * z
    Q = (1.0 + math.sqrt(1.0 + P * P)) / 2.0
    sqQ = math.sqrt(Q)
    Aplus = (Q + sqQ) / P
    Aminus = (Q - sqQ) / P
    tplus = 1.0 / (2.0 * Aplus)
    tminus = 1.0 / (2.0 * Aminus)
    xi1 = tplus + math.sqrt(1.0 + tplus * tplus)
    xi2 = tminus - math.sqrt(1.0 + tminus * tminus)
    d1 = math.sqrt(P / (8.0 * xi1 * sqQ))
    d2 = math.sqrt(P / (-8.0 * xi2 * sqQ))
    return xi1, xi2, d1, d2


def sideband_phase(x, xi, d):
    """Phase (rad) of one sideband pair through a single filter cavity.

    Upper sideband (theta_+): atan(xi + x/d).
    Lower sideband (theta_-): atan(xi - x/d).
    """
    return math.atan(xi + x / d), math.atan(xi - x / d)


def filter_phase_sum(z, x):
    """Sum of the four sideband phases of the two-cavity filter, Eq. (81).

    Returns theta_+(1) + theta_-(1) + theta_+(2) + theta_-(2).
    """
    xi1, xi2, d1, d2 = filters(z)
    u1p, u1m = sideband_phase(x, xi1, d1)
    u2p, u2m = sideband_phase(x, xi2, d2)
    return u1p + u1m + u2p + u2m


def restored_angle(z, x, theta=THETA):
    """Frequency-dependent angle restored by the two-cavity filter.

    theta - (alpha_+ + alpha_-)/2  (Eq. 81) with each per-cavity sideband
    phase equal to atan(xi +- x/d).  For the cavities of ``filters(z)`` this
    equals arccot K(x) to machine precision (checked mod pi in the tests).
    """
    return theta - filter_phase_sum(z, x)


def modpi_error(a, b):
    """Circular (mod pi) absolute difference between two angles in radians."""
    d = (a - b) % math.pi
    return min(d, math.pi - d)


# ------------------------- Table II: minimum over frequency -------------------------

def _minimize_noise_over_x(p, mode, s, loss, a=1.0e-3, b=1.0e3, tol=1.0e-12):
    """Golden-section search for argmin_x noise(x, p, mode, s, loss)."""
    gr = (math.sqrt(5.0) - 1.0) / 2.0
    c = b - gr * (b - a)
    d = a + gr * (b - a)
    fc = noise(c, p, mode, s, loss)
    fd = noise(d, p, mode, s, loss)
    while b - a > tol:
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - gr * (b - a)
            fc = noise(c, p, mode, s, loss)
        else:
            a, c, fc = c, d, fd
            d = a + gr * (b - a)
            fd = noise(d, p, mode, s, loss)
    xstar = 0.5 * (a + b)
    return xstar, noise(xstar, p, mode, s, loss)


def _power_for_min_at_one(mode, s, loss):
    """Bisection on p such that the noise minimum is placed at x = 1.

    g(p) = x*(p) - 1 is monotone increasing, so a log scan brackets the root
    and bisection refines it.  Purely numerical (Table II requirement).
    """
    def g(p):
        return _minimize_noise_over_x(p, mode, s, loss)[0] - 1.0

    lo = hi = None
    prev_p = prev_g = None
    for j in range(-6, 7):
        p = 10.0 ** (j / 2.0)  # 0.001 ... 1000, log spaced
        val = g(p)
        if val >= 0.0 and lo is None:
            lo = prev_p
            hi = p
            break
        prev_p, prev_g = p, val
    if lo is None or hi is None:
        raise RuntimeError("could not bracket x*(p)=1 for mode %r" % mode)

    glo, ghi = g(lo), g(hi)
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        gmid = g(mid)
        if gmid < 0.0:
            lo, glo = mid, gmid
        else:
            hi, ghi = mid, gmid
        if hi - lo < 1.0e-12:
            break
    return 0.5 * (lo + hi)


def minimum(mode, s=S_DEFAULT, loss=LOSS_DEFAULT):
    """Table II optimized-amplitude minimum and its power.

    For the four Table II schemes ('conv', 'si', 'vo', 'sv'), numerically
    optimize the frequency (via golden-section) to get mu = min_x sqrt(Sh)/h_SQL
    and solve for the power p that places that minimum at x = Omega/gamma = 1.

    Parameters
    ----------
    mode : str
        One of ``'conv'``, ``'si'``, ``'vo'``, ``'sv'``.
    s : float
        Squeezed-noise power factor (default 0.1).
    loss : float
        Effective loss epsilon* (default 0.01).  Must be > 0.

    Returns
    -------
    (mu, p) : tuple of floats
        mu = min over frequency of the amplitude noise ratio; p = I_o/I_SQL
        placing the minimum at x = 1.

    Notes
    -----
    Analytic closure (used only as an independent check in the tests):
    conv -> (1, 1); si -> (sqrt(s), 1); vo -> (loss^{1/4}, 1/sqrt(loss));
    sv -> ((s loss)^{1/4}, sqrt(s/loss)).  The fixed-x=1 values are reported
    separately (see ``noise`` with x=1).
    """
    mode = str(mode).lower()
    if mode not in ("conv", "si", "vo", "sv"):
        raise ValueError(
            "Table II minimum() supports conv/si/vo/sv, not %r" % mode
        )
    if loss <= 0.0:
        raise ValueError("minimum() requires loss (epsilon*) > 0")
    p = _power_for_min_at_one(mode, s, loss)
    _, mu = _minimize_noise_over_x(p, mode, s, loss)
    return mu, p


# ------------------------ Universal curve, Figs. 12-14 ------------------------

def scaled(x):
    """Eq. (130) frequency variable Omega* = x sqrt((1+x^2)/2)."""
    if x <= 0.0:
        raise ValueError("scaled requires x > 0")
    return x * math.sqrt((1.0 + x * x) / 2.0)


def universal(u):
    """Fig. 12 normalized amplitude sqrt(((Omega*/sigma)^2+(sigma/Omega*)^2)/2).

    ``u = Omega*/sigma``.  At u = 1 the curve is minimal (value 1).
    """
    if u <= 0.0:
        raise ValueError("universal requires u > 0")
    return math.sqrt((u * u + 1.0 / (u * u)) / 2.0)


def fig13_curve(x, sigma=1.0):
    """Fig. 13 curve: universal(scaled(x)/sigma), sigma in {.32, 1, 3.2}."""
    return universal(scaled(x) / sigma)


def fig14_curve(x, sigma=1.0):
    """Fig. 14 curve: Fig. 13 curve times 0.18/sqrt(x) (sigma adds 0.56)."""
    return fig13_curve(x, sigma) * 0.18 / math.sqrt(x)


if __name__ == "__main__":
    import sys
    from compare_optics import main
    main("qnd", sys.modules[__name__])
