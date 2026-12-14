#!/usr/bin/env python3
"""qnd_fixed: independent analysis of the Fig. 4 fixed-angle dashed curve.

Paper: Kimble, Levin, Matsko, Thorne & Vyatchanin, "Conversion of conventional
gravitational-wave interferometers into quantum nondemolition interferometers
by modifying their input and/or output optics", Phys. Rev. D 65, 022002 (2002);
arXiv:gr-qc/0008026v2.

Object of study
---------------
The dashed curve in Fig. 4 of the paper, captioned as a squeezed-input
interferometer with *fixed* input squeeze angle, p = I0/ISQL = 1,
s = e^{-2R} = 0.1, drawn using the paper's Eq. (52) area.  The curve plotted
by the authors was digitized into ``reference.csv`` (curve name "fixed",
101 vertices).  The present script asks, independently of the earlier
Eq. (52) implementation:

  1. Is there ANY frequency-independent input covariance (or, equivalently,
     any fixed squeezing angle and squeeze factor) that reproduces the whole
     dashed curve within the 3 % amplitude tolerance used for the other
     Fig. 4 curves ?
  2. What interval boundaries / counterexample follow from the physics ?
  3. Does any residual deviate because of the Eq. (52) angle or a numerical
     factor, and by how much ?

Model
-----
For a Gaussian input carrying a fixed (frequency-independent) covariance
matrix V = [[a, g], [g, b]] (in vacuum units, vacuum = [[1, 0], [0, 1]]),
the output strain-noise power is

    W(K) = (a K^2 - 2 g K + b) / (2 K),

where K = 2p/[x^2(1+x^2)] is the optomechanical coupling, x = Omega/gamma,
and p = I0/ISQL.  The Fig. 4 plotted amplitude is sqrt(W(K))/x.  Therefore
    amplitude^2 * 2 K x^2 = a K^2 - 2 g K + b          (quadratic in K).

A physical (i.e. realisable Gaussian) input satisfies
    a > 0, b > 0,  a b - g^2 >= 1      (Heisenberg-Robertson bound).

A pure squeezed vacuum has a b - g^2 = 1 and is parametrised by (R, lambda):
    a = cosh 2R - sinh 2R cos 2lambda
    b = cosh 2R + sinh 2R cos 2lambda
    g = sinh 2R sin 2lambda
The paper's Eq. (52) / fixed-angle case is s = e^{-2R} = 0.1 with lambda
such that the multiplier at K=1 equals s (the implemented curve).  Model
evaluations are closed-form, fits are numerical; there is no training, sampling or selection.

Outputs
-------
--output <dir>/metrics.json   : summary machine-readable metrics.
<dir>/comparison.csv          : per-point original value, this value, delta,
                                condition, plus K and best-fit context.

Pure Python 3 standard library only.  Run with ``python3 -B``.
"""

import argparse
import csv
import json
import math
from fractions import Fraction
from itertools import combinations
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Fixed protocol (locked before the run; mirrored in QND_FIXED_COMPARISON.md)
# ---------------------------------------------------------------------------
P_FIG4 = 1.0       # p = I0/ISQL used for the fixed-angle curve in Fig. 4
S_DEFAULT = 0.1    # s = e^{-2R} squeezed-noise power factor
TOL = 0.03         # 3 % relative-AMPLITUDE tolerance (the Fig. 4 norm)
LO = (1.0 - TOL) ** 2     # 0.9409  power lower bound
HI = (1.0 + TOL) ** 2     # 1.0609  power upper bound

# ---------------------------------------------------------------------------
# Basic theory helpers
# ---------------------------------------------------------------------------

def Kc(x, p=P_FIG4):
    """K = 2p / (x^2 (1+x^2)), Eq. (19)."""
    if x <= 0.0 or p <= 0.0:
        raise ValueError("Kc requires x > 0 and p > 0")
    return 2.0 * p / (x * x * (1.0 + x * x))


def arccot(K):
    """Principal arccot, in (0, pi/2)."""
    if K <= 0.0:
        raise ValueError("arccot requires K > 0")
    return math.atan(1.0 / K)


def squeeze_R_from_s(s):
    """R = -ln(s)/2."""
    return -0.5 * math.log(s)


def eq52_multiplier(K, s=S_DEFAULT):
    """Multiplier M of the implemented fixed-angle formula (Eq. 52 area).

    M = (cosh R cos Phi - sinh R sin Phi)^2
      + (cosh R sin Phi - sinh R cos Phi)^2
      = cosh 2R - sinh 2R sin(2 Phi),  Phi = arccot K.
    """
    R = squeeze_R_from_s(s)
    Phi = arccot(K)
    ch, sh = math.cosh(R), math.sinh(R)
    ca = ch * math.cos(Phi) - sh * math.sin(Phi)
    cb = ch * math.sin(Phi) - sh * math.cos(Phi)
    return ca * ca + cb * cb


def W_eq52(K, s=S_DEFAULT):
    """Noise power of the implemented fixed-angle model, W = M (1/K+K)/2."""
    return eq52_multiplier(K, s) * (1.0 / K + K) / 2.0


def cov_of_eq52(s=S_DEFAULT):
    """Exact covariance (a, g, b) that reproduces the Eq. (52) model.

    Because W = (a K^2 - 2 g K + b)/(2K) with W = M(1/K+K)/2 and
    M = cosh 2R - sinh 2R sin 2Phi, comparison gives
    a = b = cosh 2R, g = + sinh 2R (lambda = +pi/4 in the vacuum-unit
    convention; the opposite sign is the same physics).  This is a pure
    squeezed state: a b - g^2 = 1.
    """
    R = squeeze_R_from_s(s)
    ch = math.cosh(2.0 * R)
    sh = math.sinh(2.0 * R)
    return ch, ch, sh   # (a, b, g)


def W_cov(K, a, b, g):
    """W(K) for a general fixed input covariance (vacuum units)."""
    return (a * K * K - 2.0 * g * K + b) / (2.0 * K)


def cov_from_squeeze(R, lam):
    """Covariance (a, b, g) of a pure squeezed vacuum, vacuum-unit basis."""
    ch = math.cosh(2.0 * R)
    sh = math.sinh(2.0 * R)
    c2 = math.cos(2.0 * lam)
    s2 = math.sin(2.0 * lam)
    return ch - sh * c2, ch + sh * c2, sh * s2


def det_cov(a, b, g):
    """Determinant a b - g^2 (>= 1 physical, = 1 pure squeezed)."""
    return a * b - g * g


def amplitude_from_cov(x, a, b, g, p=P_FIG4):
    """Fig. 4 amplitude sqrt(W)/x for a fixed covariance model."""
    K = Kc(x, p)
    w = W_cov(K, a, b, g)
    if w < 0.0:
        return None
    return math.sqrt(w) / x


def amplitude_eq52(x, s=S_DEFAULT, p=P_FIG4):
    """Fig. 4 amplitude of the implemented Eq. (52) fixed-angle model."""
    K = Kc(x, p)
    return math.sqrt(W_eq52(K, s)) / x


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

def load_fixed(path):
    """Load the Fig. 4 'fixed' curve points as (x, y), sorted by x."""
    pts = []
    with open(path, newline="") as f:
        for row in csv.reader(f):
            if len(row) >= 4 and row[0] == "4" and row[1] == "fixed":
                pts.append((float(row[2]), float(row[3])))
    pts.sort(key=lambda r: r[0])
    return pts


# ---------------------------------------------------------------------------
# Error helpers
# ---------------------------------------------------------------------------

def max_rel_err(points, a, b, g, p=P_FIG4):
    """Max over the points of |model - y|/y for a covariance model.

    Invalid (negative-power) points return a huge error.
    """
    worst = 0.0
    for x, y in points:
        m = amplitude_from_cov(x, a, b, g, p)
        if m is None:
            return float("inf")
        err = abs(m - y) / y
        if err > worst:
            worst = err
    return worst


def all_rel_errs(points, a, b, g, p=P_FIG4):
    """List of (rel_err, x, y, model) sorted by rel_err descending."""
    out = []
    for x, y in points:
        m = amplitude_from_cov(x, a, b, g, p)
        if m is None:
            out.append((float("inf"), x, y, None))
        else:
            out.append((abs(m - y) / y, x, y, m))
    out.sort(reverse=True, key=lambda r: r[0])
    return out


# ---------------------------------------------------------------------------
# Deterministic minimax routines (pure Python, no random numbers)
# ---------------------------------------------------------------------------

def refine_1d(f, lo, hi, steps=2000):
    """Grid search then golden-section on the best bracket (1-D)."""
    best_x, best_v = hi, f(hi)
    for i in range(steps + 1):
        x = lo + (hi - lo) * i / steps
        v = f(x)
        if v < best_v:
            best_v, best_x = v, x
    # golden-section refinement around the best grid point
    gr = (math.sqrt(5.0) - 1.0) / 2.0
    a = max(lo, best_x - (hi - lo) / steps)
    b = min(hi, best_x + (hi - lo) / steps)
    c = b - gr * (b - a) if b - a > 1e-14 else best_x
    d = a + gr * (b - a) if b - a > 1e-14 else best_x
    for _ in range(120):
        if abs(b - a) < 1e-14:
            break
        fc, fd = f(c), f(d)
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - gr * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a + gr * (b - a)
    x = 0.5 * (a + b)
    return x, f(x)


def grid_2d(f, x0, x1, n1, y0, y1, n2):
    """Coarse 2-D grid returning all candidate minima (param, value)."""
    best = []
    best_v = float("inf")
    for i in range(n1 + 1):
        x = x0 + (x1 - x0) * i / n1
        for j in range(n2 + 1):
            y = y0 + (y1 - y0) * j / n2
            v = f(x, y)
            if v < best_v - 1e-12:
                best_v = v
                best = [(x, y)]
            elif abs(v - best_v) <= 1e-12:
                best.append((x, y))
    return best, best_v


def refine_nm(f, x0, steps, iters=600, tol=1e-12):
    """Deterministic Nelder-Mead simplex refinement from a starting point."""
    n = len(x0)
    simplex = [list(x0)]
    for i in range(n):
        p = list(x0)
        p[i] += steps[i]
        simplex.append(p)
    vals = [f(*p) for p in simplex]
    for _ in range(iters):
        order = sorted(range(len(simplex)), key=lambda k: vals[k])
        if vals[order[-1]] - vals[order[0]] < tol:
            break
        # centroid of all but worst
        cen = [0.0] * n
        for k in order[:-1]:
            for i in range(n):
                cen[i] += simplex[k][i]
        for i in range(n):
            cen[i] /= (len(simplex) - 1)
        worst = order[-1]
        # reflect
        reflected = [cen[i] + (cen[i] - simplex[worst][i]) for i in range(n)]
        vr = f(*reflected)
        if vals[order[0]] <= vr < vals[order[-2]]:
            simplex[worst] = reflected
            vals[worst] = vr
            continue
        if vr < vals[order[0]]:
            # expand
            expanded = [cen[i] + 2.0 * (reflected[i] - cen[i]) for i in range(n)]
            ve = f(*expanded)
            if ve < vr:
                simplex[worst] = expanded
                vals[worst] = ve
            else:
                simplex[worst] = reflected
                vals[worst] = vr
            continue
        # contract
        contracted = [cen[i] + 0.5 * (simplex[worst][i] - cen[i]) for i in range(n)]
        vc = f(*contracted)
        if vc < vals[worst]:
            simplex[worst] = contracted
            vals[worst] = vc
        else:
            # shrink towards best
            bestp = simplex[order[0]]
            for k in range(len(simplex)):
                if k == order[0]:
                    continue
                for i in range(n):
                    simplex[k][i] = 0.5 * (simplex[k][i] + bestp[i])
                vals[k] = f(*simplex[k])
    order = sorted(range(len(simplex)), key=lambda k: vals[k])
    return tuple(simplex[order[0]]), vals[order[0]]


# ---------------------------------------------------------------------------
def pair_bound(points, tol=TOL, p=P_FIG4):
    """Necessary determinant bound for all pairs, exact for decimal inputs.

    Rows of M are (K_i,-1). Each diagonal of M V M^T is bounded by
    (1+tol)^2 R_i. Its determinant is at most their product.
    """
    power = Fraction(str(p))
    pairs = []
    for x, y in points:
        x, y = Fraction(str(x)), Fraction(str(y))
        k = 2*power / (x*x*(1+x*x))
        pairs.append((k, 2*k*(x*y)**2))
    bound, indices = min((r*t/(k-h)**2, (i,j))
                         for (i,(k,r)), (j,(h,t)) in combinations(enumerate(pairs),2)
                         if k != h)
    upper = bound*(1+Fraction(str(tol)))**4
    return dict(upper=float(upper), excluded=upper < 1,
                necessary_max_error=max(0, float(bound)**(-.25)-1),
                witnesses=[dict(x=points[i][0], paper=points[i][1],
                                K=float(pairs[i][0]), R=float(pairs[i][1]))
                           for i in indices])


def fit_pure_squeeze(points, tol=TOL, p=P_FIG4):
    """Candidate (R, lambda) pure squeezed vacuum; returns params and max error."""
    def obj(R, lam):
        a, b, g = cov_from_squeeze(R, lam)
        return max_rel_err(points, a, b, g, p)
    # broad grid
    cands, best_v = grid_2d(obj, 0.05, 3.5, 60, 0.0, math.pi, 90)
    refined = []
    for (R0, L0) in cands[:4]:
        rr = 0.05
        ll = math.pi / 90.0
        best3, v3 = refine_nm(obj, (R0, L0), (rr, ll), iters=700)
        refined.append((v3, best3))
    refined.sort()
    v, par = refined[0]
    return par, v


def fit_physical_cov(points, tol=TOL, p=P_FIG4):
    """Candidate physical (a, g, b) with a b - g^2 >= 1; returns params/error."""
    def obj(a, g, b):
        if a <= 0.0 or b <= 0.0 or det_cov(a, b, g) < 1.0:
            return 1e12
        return max_rel_err(points, a, b, g, p)
    # seed from pure-squeeze fit and from a rough grid
    seeds = []
    (R, lam), v = fit_pure_squeeze(points, tol, p)
    a0, b0, g0 = cov_from_squeeze(R, lam)
    seeds.append(((a0, g0, b0), v))
    # additional seeds near the anchor-reconstruction (stored as (a,g,b))
    for a0 in (2.0, 3.0, 3.6, 4.5):
        for b0 in (2.0, 3.0, 3.5, 4.5):
            for g0 in (2.0, 3.0, 3.5, 4.5):
                if det_cov(a0, b0, g0) >= 1.0:
                    seeds.append(((a0, g0, b0),
                                  max_rel_err(points, a0, b0, g0)))
    seeds.sort(key=lambda s: s[1])
    best_v = seeds[0][1]
    best_par = seeds[0][0]
    for (a0, g0, b0), _ in seeds[:12]:
        bp, v2 = refine_nm(obj, (a0, g0, b0), (0.2, 0.2, 0.2), iters=700)
        if v2 < best_v:
            best_v = v2
            best_par = bp
    return best_par, best_v


def fit_angle_fixed_s(points, s=S_DEFAULT, tol=TOL, p=P_FIG4):
    """Candidate fixed lambda for the paper's s = 0.1 (the 'angle hypothesis')."""
    def obj(lam):
        a, b, g = cov_from_squeeze(squeeze_R_from_s(s), lam)
        return max_rel_err(points, a, b, g, p)
    par, v = refine_1d(obj, 0.0, math.pi, steps=2400)
    return par, v


def fit_scale_factor(points, tol=TOL, p=P_FIG4):
    """Candidate constant factor f multiplying the Eq. (52) amplitude curve."""
    base = [amplitude_eq52(x, s=S_DEFAULT, p=p) for x, _ in points]
    def obj(f):
        worst = 0.0
        for (x, y), m in zip(points, base):
            err = abs(f * m - y) / y
            if err > worst:
                worst = err
        return worst
    par, v = refine_1d(obj, 0.4, 1.6, steps=2400)
    return par, v


def best_quadratic_fit(points, p=P_FIG4):
    """Least-squares quadratic Q(K) = a K^2 - 2gK + b fitted to the targets
    R_i = 2 K_i y_i^2 x_i^2.  Unconstrained (may be unphysical).  Used to
    decide whether the plotted dashed curve is itself a fixed-covariance
    model (residuals ~ reading precision) or a different function.
    """
    n = len(points)
    # normal equations solved exactly (3x3) via Cramer / Gaussian elim.
    # columns: K^2, -2K, 1  -> targets R
    Ks = [Kc(x, p) for x, _ in points]
    Rs = [2.0 * K * y * y * x * x for (x, y), K in zip(points, Ks)]
    X = [[K * K for K in Ks], [-2.0 * K for K in Ks], [1.0] * n]
    A = [[0.0] * 3 for _ in range(3)]
    rhs = [0.0] * 3
    for i in range(3):
        for j in range(3):
            A[i][j] = sum(X[i][t] * X[j][t] for t in range(n))
        rhs[i] = sum(X[i][t] * Rs[t] for t in range(n))
    sol = _solve3(A, rhs)
    a, g, b = sol[0], -0.5 * sol[1], sol[2]
    resid = []
    for K, R in zip(Ks, Rs):
        q = a * K * K - 2.0 * g * K + b
        resid.append(abs(q - R))
    max_res = max(resid)
    rms_res = math.sqrt(sum(r * r for r in resid) / n)
    return dict(a=a, b=b, g=g, max_abs_residual=max_res, rms_residual=rms_res,
                n=n)


def implied_quadratic(points, anchor_idx, p=P_FIG4):
    """Exact quadratic Q(K)=aK^2-2gK+b through the targets R_i of three
    chosen anchor points (the 'counterexample' covariance the dashed curve
    would imply when interpreted as a fixed input covariance).

    Returns the parameters, determinant (must be >= 1 to be physical), and
    the residuals of that quadratic at all points.
    """
    anchors = []
    for i in anchor_idx:
        x, y = points[i]
        K = Kc(x, p)
        R = 2.0 * K * y * y * x * x
        anchors.append((K, R))
    # solve 3x3 linear system: a K^2 - 2g K + b = R
    # unknowns (a, g, b)
    A = []
    rhs = []
    for K, R in anchors:
        A.append([K * K, -2.0 * K, 1.0])
        rhs.append([R])
    sol = _solve3(A, [r[0] for r in rhs])
    a, g, b = sol[0], sol[1], sol[2]
    res = []
    for x, y in points:
        K = Kc(x, p)
        R = 2.0 * K * y * y * x * x
        res.append(abs((a * K * K - 2.0 * g * K + b) - R))
    return dict(a=a, b=b, g=g, det=det_cov(a, b, g),
                max_abs_residual=max(res), rms_residual=math.sqrt(
                    sum(r * r for r in res) / len(res)))


def reading_baseline(comparison_path):
    """Per-curve max relative amplitude errors of the *other* Fig. 4 curves
    already written by the earlier qnd-optics run.  These quantify how well
    the extraction machinery reproduces curves drawn from the same PDF, i.e.
    the figure-reading + model noise floor."""
    out = {}
    try:
        with open(comparison_path, newline="") as f:
            for row in csv.reader(f):
                if len(row) >= 8 and row[0] == "4" and row[1] != "fixed":
                    err = float(row[6])
                    key = row[1]
                    out[key] = max(err, out.get(key, 0.0))
    except OSError:
        return None
    return out


def _solve3(A, r):
    """Solve the 3x3 system by Cramer's rule (determinants explicit)."""
    def det3(M):
        return (M[0][0] * (M[1][1] * M[2][2] - M[1][2] * M[2][1])
                - M[0][1] * (M[1][0] * M[2][2] - M[1][2] * M[2][0])
                + M[0][2] * (M[1][0] * M[2][1] - M[1][1] * M[2][0]))
    D = det3(A)
    if abs(D) < 1e-14:
        raise ArithmeticError("singular normal equations")
    out = []
    for col in range(3):
        M = [row[:] for row in A]
        for i in range(3):
            M[i][col] = r[i]
        out.append(det3(M) / D)
    return out


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--output", required=True, metavar="DIR/metrics.json",
                    help="path of metrics.json to write; comparison.csv is "
                         "written to the same directory")
    ap.add_argument("--reference", default=None,
                    help="reference.csv path (default: the qnd-optics run)")
    args = ap.parse_args(argv)

    out_path = Path(args.output)
    out_dir = out_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    ref = Path(args.reference) if args.reference else (
        Path(__file__).resolve().parents[1] / "results/qnd-optics-20261215/reference.csv")

    points = load_fixed(ref)
    if len(points) == 0:
        sys.exit("no 'fixed' points found in %s" % ref)
    tol = TOL

    # ---- implemented Eq. (52) model -------------------------------------
    eq52_errs = all_rel_errs(points, *cov_of_eq52(S_DEFAULT))
    eq52_max = eq52_errs[0][0]
    eq52_pass = sum(1 for e, _, _, _ in eq52_errs if e <= tol)

    # ---- amplitude^2 * 2 K x^2 is a quadratic in K: verify the Eq-52 model
    # ---- exact quadratic identity and the projection of the principal axes
    quad_check = []
    for x, y in points:
        K = Kc(x, P_FIG4)
        m = amplitude_eq52(x, S_DEFAULT, P_FIG4)
        lhs = m * m * 2.0 * K * x * x            # A^2 * 2K x^2 from model
        q = W_eq52(K, S_DEFAULT) * 2.0 * K          # quadratic value
        quad_check.append(abs(lhs - q))
    max_quad_consistency = max(quad_check)

    # ---- least-squares quadratic to the paper targets --------------------
    quadfit = best_quadratic_fit(points, P_FIG4)
    # relative residual scale (compare to the target magnitudes)
    Ks = [Kc(x, P_FIG4) for x, _ in points]
    Rs = [2.0 * K * y * y * x * x for (x, y), K in zip(points, Ks)]
    rel_quad = quadfit["max_abs_residual"] / max(abs(r) for r in Rs)

    # ---- feasibility over the three anchors ------------------------------
    # anchor set: smallest K, point with K closest to 1, largest K
    n = len(points)
    i_lo = min(range(n), key=lambda i: Kc(points[i][0], P_FIG4))       # largest x
    i_hi = max(range(n), key=lambda i: Kc(points[i][0], P_FIG4))       # smallest x
    i_mid = min(range(n), key=lambda i: abs(Kc(points[i][0], P_FIG4) - 1.0))
    anchors = [i_lo, i_mid, i_hi]
    bound = pair_bound(points, tol)
    # exact quadratic through the three anchor targets (the covariance the
    # dashed curve itself would imply if it were a fixed-covariance model)
    implied = implied_quadratic(points, anchors, P_FIG4)
    # anchor coordinates for the report
    anchor_rows = []
    for i in anchors:
        x, y = points[i]
        anchor_rows.append({
            "x": x, "y": y, "K": Kc(x, P_FIG4),
            "R2Kxy2": 2.0 * Kc(x, P_FIG4) * y * y * x * x})
    baseline = reading_baseline(
        Path(__file__).resolve().parents[1] /
        "results/qnd-optics-20261215/comparison.csv")

    # ---- minimax fits -----------------------------------------------------
    sq_par, sq_err = fit_pure_squeeze(points, tol, P_FIG4)
    a0, b0, g0 = cov_from_squeeze(*sq_par)
    phys_par, phys_err = fit_physical_cov(points, tol, P_FIG4)
    aP, bP, gP = phys_par[0], phys_par[2], phys_par[1]
    ang_par, ang_err = fit_angle_fixed_s(points, S_DEFAULT, tol, P_FIG4)
    aA, bA, gA = cov_from_squeeze(squeeze_R_from_s(S_DEFAULT), ang_par)
    fac_par, fac_err = fit_scale_factor(points, tol, P_FIG4)

    # ---- figure vs model vs numerical precision ---------------------------
    rel_errs_of_best = all_rel_errs(points, aP, bP, gP)

    # ---- write comparison.csv --------------------------------------------
    rows = []
    for x, y in points:
        K = Kc(x, P_FIG4)
        m52 = amplitude_eq52(x, S_DEFAULT, P_FIG4)
        diff = m52 - y
        rel = abs(diff) / y
        mbest = amplitude_from_cov(x, aP, bP, gP)
        mbrel = "nan" if mbest is None else "%.14g" % (abs(mbest - y) / y)
        mbest_s = "nan" if mbest is None else "%.14g" % mbest
        rows.append((x, K, y, m52, diff, rel, rel <= tol, mbest_s, mbrel))
    cmp_path = out_dir / "comparison.csv"
    with open(cmp_path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["figure", "curve", "x", "K", "paper", "eq52", "delta",
                    "rel_error", "pass_3pct", "candidate_physical", "rel_physical"])
        for x, K, y, m52, diff, rel, ok, mbest_s, mbrel in rows:
            w.writerow([4, "fixed", "%.14g" % x, "%.12g" % K, "%.14g" % y,
                        "%.14g" % m52, "%.14g" % diff, "%.14g" % rel,
                        "True" if ok else "False", mbest_s, mbrel])

    # ---- metrics -----------------------------------------------------------
    worst_eq52 = eq52_errs[0]
    metrics = {
        "subject": "Fig. 4 fixed-angle (dashed) curve, gr-qc/0008026v2",
        "protocol": {
            "p": P_FIG4, "s": S_DEFAULT,
            "tolerance_amplitude": tol,
            "power_bounds": [LO, HI],
            "unit": "amplitude sqrt(Sh)/h_SQL after the Fig. 4 /x division",
            "covariance_units": "vacuum input = [[1,0],[0,1]] (so vacuum "
                                "noise W=(1/K+K)/2)",
            "selection": "all 101 PDF-polyline vertices of the 'fixed' curve",
            "model": "W=(aK^2-2gK+b)/(2K), physical means a>0, b>0, "
                     "ab-g^2>=1",
        },
        "point_count": len(points),
        "eq52": {
            "model": "implemented Eq. (52) multiplier, s=0.1, lambda=-pi/4 in paper, +pi/4 in cov_from_squeeze "
                     "in vacuum units",
            "max_rel_error": eq52_max,
            "passed_within_3pct": eq52_pass,
            "worst_point": {"x": worst_eq52[1], "paper": worst_eq52[2],
                            "model": worst_eq52[3], "rel_error": worst_eq52[0]},
        },
        "quadratic_in_K": {
            "statement": "A^2 * 2K x^2 is exactly a quadratic in K for any "
                         "fixed covariance; verified for the Eq-52 model",
            "max_abs_consistency_deviation": max_quad_consistency,
            "quadratic_fit_to_paper_targets": {
                "a": quadfit["a"], "b": quadfit["b"], "g": quadfit["g"],
                "max_abs_residual": quadfit["max_abs_residual"],
                "rms_residual": quadfit["rms_residual"],
                "rel_max_residual_to_max_target": rel_quad,
            },
        },
        "determinant": {
            "physical_minimum": 1.0,
            "eq52_value": det_cov(*cov_of_eq52(S_DEFAULT)),
            "pair_bound": bound,
            "anchors": anchor_rows,
            "implied_quadratic_through_anchors": {
                "a": implied["a"], "b": implied["b"], "g": implied["g"],
                "det": implied["det"],
                "max_abs_residual_all_points": implied["max_abs_residual"],
                "rms_residual_all_points": implied["rms_residual"],
                "note": "Interpolation only. The pair bound tests feasibility.",
            },
        },
        "reading_baseline": baseline,
        "numerical_candidates": {
            "pure_squeeze": {
                "R": sq_par[0], "lambda": sq_par[1],
                "a": a0, "b": b0, "g": g0,
                "max_rel_error": sq_err,
                "within_tolerance": sq_err <= tol,
            },
            "physical_covariance": {
                "a": aP, "b": bP, "g": gP,
                "det": det_cov(aP, bP, gP),
                "max_rel_error": phys_err,
                "within_tolerance": phys_err <= tol,
                "worst_point": {
                    "x": rel_errs_of_best[0][1], "paper": rel_errs_of_best[0][2],
                    "model": rel_errs_of_best[0][3],
                    "rel_error": rel_errs_of_best[0][0]},
            },
            "angle_fixed_s": {
                "lambda": ang_par, "a": aA, "b": bA, "g": gA,
                "max_rel_error": ang_err,
                "within_tolerance": ang_err <= tol,
            },
            "scale_factor": {
                "factor": fac_par,
                "max_rel_error": fac_err,
                "within_tolerance": fac_err <= tol,
                "implied_det": fac_par ** 4.0,
            },
        },
        "conclusion": {
            "fixed_covariance_excluded": bound["excluded"],
            "criterion": "det(V) >= 1 is necessary. An upper bound below 1 rules it out.",
        },
        "sources": {
            "paper": "Phys. Rev. D 65, 022002 (2002)",
            "arxiv": "https://arxiv.org/abs/gr-qc/0008026v2",
            "doi": "https://doi.org/10.1103/PhysRevD.65.022002",
            "reference_csv": "results/qnd-optics-20261215/reference.csv",
        },
        "rerun": [
            "python3 -B scripts/qnd_fixed.py --output out/metrics.json",
            "python3 -B -m unittest discover -s tests -p test_qnd_fixed.py",
        ],
    }

    with open(out_path, "w") as f:
        json.dump(metrics, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write("\n")
    print("wrote %s" % out_path)
    print("wrote %s" % cmp_path)
    print("eq52 max rel err %.5f (passed %d/%d)"
          % (eq52_max, eq52_pass, len(points)))
    print("pair upper bound %.5f (physical needs >= 1)" % bound["upper"])
    print("candidate physical covariance max rel err %.5f" % phys_err)
    print("candidate pure squeeze max rel err %.5f" % sq_err)
    print("candidate fixed-s angle max rel err %.5f  (lambda=%.4f rad)"
          % (ang_err, ang_par))
    print("candidate scale factor %.4f -> max rel err %.5f" % (fac_par, fac_err))


if __name__ == "__main__":
    main()
