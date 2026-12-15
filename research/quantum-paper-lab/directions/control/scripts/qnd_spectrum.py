#!/usr/bin/env python3
"""qnd_spectrum: reverse-infer K / SQL normalisation from the Fig. 4 fixed-angle
spectrum.

Paper: Kimble, Levin, Matsko, Thorne & Vyatchanin, "Conversion of conventional
gravitational-wave interferometers into quantum nondemolition interferometers
by modifying their input and/or output optics", Phys. Rev. D 65, 022002 (2002);
arXiv:gr-qc/0008026v2.

Scope
-----
The dashed "fixed" curve of Fig. 4 (Eq. 52 region) is the only Fig. 4 curve
that the project reproduces at > 3 % (27.48 % max, 14/101 points).  Earlier
runs excluded a frequency-independent input covariance (qnd-fixed, qnd-minimax
global bound 13.4957 %) and every writing/reading of the Eq. (52) angle
(qnd-phase).  This script does NOT repeat those searches.  It uses the two-part
power law (low/high frequency) and the minimum of the fixed-angle spectrum to
decide whether the plotted curve was drawn with a different optomechanical
coupling K (frequency power, arm-cavity pole, power p) or a different
normalisation to the SQL, then evaluates new physically-readable closed-form
candidates.  The tracking fractions are exploratory. Test the full interval separately.

Cross-constraints from the same figures: the Fig. 4 SQL curve is exactly 1/x,
and the conventional/si/vo/sv curves are reproduced with the standard K and the
/x normalisation at 0.02-2.90 %, pinning the figure-wide plotting convention.

Conventions (identical to qnd_fixed / qnd_phase)
------------------------------------------------
x = Omega/gamma, p = I0/ISQL = 1, s = e^{-2R} = 0.1,
K = 2p/[x^2(1+x^2)], A = sqrt(W)/x, W = Sh/h_SQL^2 (power units).

Outputs
-------
--output DIR/metrics.json   : diagnostics + per-candidate pass/max/mean/worst.
DIR/comparison.csv          : long table, 101 points x candidates.

Pure Python 3 standard library.  Run with ``python3 -B``.
"""

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

# ---------------------------------------------------------------- protocol ---
P_FIG4 = 1.0                 # p = I0/ISQL used for the Fig. 4 fixed-angle curve
S_DEFAULT = 0.1              # s = e^{-2R} squeezed-noise power factor
TOL = 0.03                   # 3 % relative-AMPLITUDE tolerance (Fig. 4 norm)
REFERENCE_SHA256 = "4e6f21a7773bbd626054ca89f7172cf90084cf1b5a3c1152362d999757b6cb2a"
# windows for the two-part power law (finite-window slopes, not exact limits)
LOW_WINDOW = (0.40, 0.70)    # low-frequency branch
HIGH_WINDOW = (3.0, 10.1)    # high-frequency branch

# ------------------------------------------------------------------ theory ---
def Kc(x, p=P_FIG4):
    """K = 2p/[x^2(1+x^2)], Eq. (19)."""
    return 2.0 * p / (x * x * (1.0 + x * x))


def arccot(K):
    """Principal arccot, in (0, pi/2), for K > 0."""
    return math.atan(1.0 / K)


def W_eq52(K, s=S_DEFAULT):
    """Eq. (52) fixed-angle noise power, direct writing."""
    return (s * (K + 1.0) ** 2 + (K - 1.0) ** 2 / s) / (4.0 * K)


def A_eq52(x, s=S_DEFAULT, p=P_FIG4):
    """Fig. 4 amplitude of the paper's Eq. (52) model at x."""
    return math.sqrt(W_eq52(Kc(x, p), s)) / x


def amp_builder(Kfn, Wfn=W_eq52, norm="x", s=S_DEFAULT):
    """Build a Fig. 4 amplitude A=sqrt(W)/norm(x) for a custom K(x)."""
    norms = {"x": lambda x: x, "x2": lambda x: x * x,
             "one": lambda x: 1.0,
             "x_sqrt1x2": lambda x: x * math.sqrt(1.0 + x * x),
             "x_1x2": lambda x: x * (1.0 + x * x)}
    d = norms[norm]
    def amp(x):
        K = Kfn(x)
        w = Wfn(K, s)
        if w < 0.0 or not math.isfinite(w):
            return None
        return math.sqrt(w) / d(x)
    return amp


def K_power(x, a, b, p=P_FIG4):
    """K = 2p/[x^a (1+x^2)^b]: altered frequency power (a) and pole power (b)."""
    return 2.0 * p / (x ** a * (1.0 + x * x) ** b)


def K_pole(x, c, p=P_FIG4):
    """K = 2p/[x^2 (1+(x/c)^2)]: arm-cavity pole at x = c (gamma*c)."""
    return 2.0 * p / (x * x * (1.0 + (x / c) ** 2))


CH = math.cosh(2.0 * (-0.5 * math.log(S_DEFAULT)))   # cosh 2R
SH = math.sinh(2.0 * (-0.5 * math.log(S_DEFAULT)))   # sinh 2R
S_PLUS_1S = S_DEFAULT + 1.0 / S_DEFAULT              # s + 1/s


def angle_track(x, t):
    """Partial-tracking input angle lambda=(1-t)pi/4 + t*Phi, phase readout.

    t=0 is the fixed Eq.-52 angle, t=1 is the frequency-optimal SI angle.
    W = (1+K^2)/(2K) [cosh2R - sinh2R cos2(lambda-Phi)], Phi=arccot K.
    """
    K = Kc(x)
    Phi = arccot(K)
    lam = (1.0 - t) * math.pi / 4.0 + t * Phi
    W = (1.0 + K * K) / (2.0 * K) * (CH - SH * math.cos(2.0 * (lam - Phi)))
    return math.sqrt(W) / x

# ------------------------------------------------------------ candidates ----
def _candidates():
    """(key, basis, model, amplitude(x)).  basis: paper/local/diagnostic."""
    c = []

    def add(key, basis, model, amp):
        c.append((key, basis, model, amp))

    add("eq52", "paper",
        "Eq. (52) fixed angle, K=2/[x^2(1+x^2)], A=sqrtW/x", A_eq52)

    # ---- altered frequency power / arm-cavity pole of K --------------------
    add("kp_omega1", "local",
        "K=2/[x(1+x^2)] (one power of Omega)", amp_builder(lambda x: K_power(x, 1, 1)))
    add("kp_nopole", "local",
        "K=2/x^2 (arm-cavity pole dropped)", amp_builder(lambda x: K_power(x, 2, 0)))
    add("kp_polehalf", "local",
        "K=2/[x^2 sqrt(1+x^2)] (half pole)", amp_builder(lambda x: K_power(x, 2, 0.5)))
    add("kp_pole2", "local",
        "K=2/[x^2(1+x^2)^2] (double pole)", amp_builder(lambda x: K_power(x, 2, 2)))
    add("pole_halfg", "local",
        "K=2/[x^2(1+4x^2)] (pole at 0.5 gamma)", amp_builder(lambda x: K_pole(x, 0.5)))
    add("pole_2g", "local",
        "K=2/[x^2(1+x^2/4)] (pole at 2 gamma)", amp_builder(lambda x: K_pole(x, 2.0)))

    # ---- power p -------------------------------------------------------------
    add("p_0p5", "local", "p=0.5 (half power, K scaled)",
        lambda x: A_eq52(x, p=0.5))
    add("p_1p5", "local", "p=1.5 (50% more power, K scaled)",
        lambda x: A_eq52(x, p=1.5))

    # ---- normalisation to the SQL --------------------------------------------
    add("norm_local", "local", "A=sqrtW (local-SQL normalisation, no /x)",
        amp_builder(lambda x: Kc(x), norm="one"))
    add("norm_x2", "local", "A=sqrtW/x^2 (SQL folded as 1/x^2)",
        amp_builder(lambda x: Kc(x), norm="x2"))
    add("norm_sqrt1x2", "local", "A=sqrtW/[x sqrt(1+x^2)] (pole folded into norm)",
        amp_builder(lambda x: Kc(x), norm="x_sqrt1x2"))
    add("norm_pole", "local", "A=sqrtW/[x(1+x^2)] (pole folded into norm)",
        amp_builder(lambda x: Kc(x), norm="x_1x2"))

    # ---- two-term allocation of Eq. (52) ------------------------------------
    add("tt_noconst", "local",
        "W=(s+1/s)(K+1/K)/4 (constant (s-1/s)/2 dropped)",
        amp_builder(lambda x: Kc(x),
                    Wfn=lambda K, s: S_PLUS_1S * (K + 1.0 / K) / 4.0))
    add("tt_swap", "local",
        "W=[s(K-1)^2+(K+1)^2/s]/(4K) (s swapped to the other term)",
        amp_builder(lambda x: Kc(x),
                    Wfn=lambda K, s: (s * (K - 1.0) ** 2 + (K + 1.0) ** 2 / s) / (4.0 * K)))
    add("tt_sboth", "local",
        "W=s(1/K+K)/2 (s on both terms; equals Eq. (48) SI optimum)",
        amp_builder(lambda x: Kc(x),
                    Wfn=lambda K, s: s * (K + 1.0 / K) / 2.0))
    add("tt_asym_s", "diagnostic",
        "W=[0.1(K+1)^2+(K-1)^2/0.1429]/(4K); asym squeeze, det V=0.70<1 "
        "(unphysical)",
        amp_builder(lambda x: Kc(x),
                    Wfn=lambda K, s: (0.1 * (K + 1.0) ** 2
                                      + (K - 1.0) ** 2 / 0.1429) / (4.0 * K)))

    # ---- angle-tracking diagnostic (not a K / normalisation change) ----------
    add("angle_track_0p225", "diagnostic",
        "partial-tracking angle t=0.225 (lambda=(1-t)pi/4+t arccotK); exploratory",
        lambda x: angle_track(x, 0.225))
    add("angle_track_0p200", "diagnostic",
        "partial-tracking angle t=0.200",
        lambda x: angle_track(x, 0.200))
    return c

# ------------------------------------------------------------------ data ----
def load_fixed(path):
    """Load the Fig. 4 'fixed' vertices as (x, paper), sorted by x."""
    pts = []
    with open(path, newline="") as f:
        for row in csv.reader(f):
            if len(row) >= 4 and row[0] == "4" and row[1] == "fixed":
                pts.append((float(row[2]), float(row[3])))
    pts.sort(key=lambda r: r[0])
    return pts


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def interp(curve, x):
    """Linear interpolation on a sorted curve (x, y)."""
    xs = [p[0] for p in curve]
    if x <= xs[0]:
        return curve[0][1]
    if x >= xs[-1]:
        return curve[-1][1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            x0, y0 = curve[i]
            x1, y1 = curve[i + 1]
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return float("nan")


def reading_baseline(comparison_path):
    """Per-curve max relative amplitude error of the *other* Fig. 4 curves."""
    out = {}
    try:
        with open(comparison_path, newline="") as f:
            for row in csv.reader(f):
                if len(row) >= 8 and row[0] == "4" and row[1] != "fixed":
                    err = float(row[6])
                    out[row[1]] = max(err, out.get(row[1], 0.0))
    except OSError:
        return None
    return out

# ------------------------------------------------------------ diagnostics ----
def logslope(pts, lo, hi):
    """Log-log least-squares slope over the points in [lo, hi]."""
    sel = [p for p in pts if lo <= p[0] <= hi]
    n = len(sel)
    if n < 2:
        return None, n
    lx = [math.log(p[0]) for p in sel]
    ly = [math.log(p[1]) for p in sel]
    mx = sum(lx) / n
    my = sum(ly) / n
    num = sum((a - mx) * (b - my) for a, b in zip(lx, ly))
    den = sum((a - mx) ** 2 for a in lx)
    return (num / den, n)


def spectrum_minimum():
    # A² = a[2/(u²(1+u))+(1+u)/2] + b/u, u=x². One positive stationary root.
    a, b = S_PLUS_1S/4, (S_DEFAULT-1/S_DEFAULT)/2
    lo, hi = 1., 2.
    for _ in range(60):
        u = (lo+hi)/2
        derivative = a*(.5-2*(2+3*u)/(u**3*(1+u)**2))-b/u**2
        if derivative < 0:
            lo = u
        else:
            hi = u
    x = math.sqrt((lo+hi)/2)
    return dict(x=x, amp=A_eq52(x))


def tracking_interval(x, y):
    # cos(2 (1-t) (pi/4-Phi)) increases on t in [0,1].
    k = Kc(x)
    angle = 2*abs(math.pi/4-arccot(k))
    low, high = y*(1-TOL), y*(1+TOL)
    if angle_track(x, 0) < low or angle_track(x, 1) > high:
        return None
    if angle == 0:
        return 0., 1.

    def invert(amplitude):
        w = (amplitude*x)**2
        cosine = (CH-2*k*w/(1+k*k))/SH
        return min(1., max(0., 1-math.acos(min(1., max(-1., cosine)))/angle))

    return (0. if angle_track(x, 0) <= high else invert(high),
            1. if angle_track(x, 1) >= low else invert(low))


def common_tracking(points):
    intervals = [(x, tracking_interval(x,y)) for x,y in points]
    empty = [x for x,bounds in intervals if bounds is None]
    if empty:
        return dict(feasible=False, individually_impossible=empty)
    lo, xlo = max((v[0],x) for x,v in intervals)
    hi, xhi = min((v[1],x) for x,v in intervals)
    return dict(feasible=lo<=hi, lower=lo, upper=hi, lower_x=xlo, upper_x=xhi)


def analyze(points):
    """Two-part power law, minimum, and fixed/vs-conventional asymptote."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    model_pts = [(x, A_eq52(x)) for x, _ in points]

    lo = LOW_WINDOW
    hi = HIGH_WINDOW
    p_lo, n_lo = logslope(zip(xs, ys), lo[0], lo[1])
    p_hi, n_hi = logslope(zip(xs, ys), hi[0], hi[1])
    m_lo, _ = logslope(model_pts, lo[0], lo[1])
    m_hi, _ = logslope(model_pts, hi[0], hi[1])

    minimum = spectrum_minimum()
    imin = min(range(len(ys)), key=lambda i: ys[i])

    # high-frequency fixed/conv ratio from the paper data (conv interpolated)
    conv = load_all("conv")
    xmax = xs[-1]
    fixed_at_xmax = ys[-1]
    conv_at_xmax = interp(conv, xmax)
    ratio_paper = fixed_at_xmax / conv_at_xmax
    Khi = Kc(xmax)
    ratio_model = (math.sqrt(W_eq52(Khi)) / xmax) / \
        (math.sqrt((1.0 / Khi + Khi) / 2.0) / xmax)
    r2 = ratio_paper * ratio_paper
    s_hi = r2 - math.sqrt(max(0.0, r2 * r2 - 1.0))   # small root, (s+1/s)/2=r^2
    return {
        "window_low": list(lo), "window_high": list(hi),
        "paper_slope_low": p_lo, "paper_low_n": n_lo,
        "paper_slope_high": p_hi, "paper_high_n": n_hi,
        "eq52_slope_low": m_lo, "eq52_slope_high": m_hi,
        "asymptotic_low_power": -2.0, "asymptotic_high_power": 1.0,
        "paper_minimum": {"x": xs[imin], "amp": ys[imin]},
        "eq52_minimum_analytic": minimum,
        "tracking_interval": common_tracking(points),
        "x_of_min_shift_pct": 100.0 * (xs[imin] / minimum["x"] - 1.0),
        "fixed_conv_ratio_paper_highfreq": ratio_paper,
        "fixed_conv_ratio_eq52_highfreq": ratio_model,
        "inferred_effective_s_highfreq": s_hi,
    }


_curve_cache = {}

def load_all(curve):
    """Cache a reference curve by name (for cross-constraints)."""
    if curve not in _curve_cache:
        ref = Path(__file__).resolve().parents[1] / \
            "results/qnd-optics-20261215/reference.csv"
        pts = []
        with open(ref, newline="") as f:
            for row in csv.reader(f):
                if len(row) >= 4 and row[0] == "4" and row[1] == curve:
                    pts.append((float(row[2]), float(row[3])))
        pts.sort(key=lambda r: r[0])
        _curve_cache[curve] = pts
    return _curve_cache[curve]


def sql_check():
    """Max |x*A - 1| over the archived Fig. 4 SQL curve (should be ~0)."""
    worst = 0.0
    for x, y in load_all("SQL"):
        worst = max(worst, abs(x * y - 1.0))
    return worst

# ---------------------------------------------------------------- evaluate ----
def evaluate(points, amp):
    worst = 0.0
    worst_pt = None
    passed = 0
    total = 0.0
    for x, y in points:
        m = amp(x)
        if m is None or not math.isfinite(m):
            return {"pass_3pct": passed, "max_rel_error": float("inf"),
                    "mean_rel_error": float("inf"),
                    "worst_point": {"x": x, "paper": y, "model": None,
                                    "rel_error": float("inf")}}
        e = abs(m - y) / y
        total += e
        if e <= TOL:
            passed += 1
        if e > worst:
            worst = e
            worst_pt = {"x": x, "paper": y, "model": m, "rel_error": e}
    return {"pass_3pct": passed, "max_rel_error": worst,
            "mean_rel_error": total / len(points), "worst_point": worst_pt}

# ------------------------------------------------------------------- main ----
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
        Path(__file__).resolve().parents[1] /
        "results/qnd-optics-20261215/reference.csv")

    points = load_fixed(ref)
    if len(points) != 101:
        print("warning: '%s' has %d fixed points, expected 101"
              % (ref, len(points)), file=sys.stderr)
    chk = sha256_of(ref)
    if chk != REFERENCE_SHA256:
        print("warning: reference.csv SHA256 %s differs from archived %s"
              % (chk, REFERENCE_SHA256), file=sys.stderr)

    candidates = _candidates()
    results = {}
    for name, basis, model, amp in candidates:
        results[name] = evaluate(points, amp)
        results[name]["basis"] = basis
        results[name]["model"] = model

    diag = analyze(points)
    sql = sql_check()
    baseline = reading_baseline(ref.parent / "comparison.csv")

    # ---- comparison.csv ------------------------------------------------------
    cmp_out = out_dir / "comparison.csv"
    with open(cmp_out, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["figure", "curve", "candidate", "basis", "model",
                    "x", "paper", "simulation", "delta", "rel_error",
                    "pass_3pct"])
        for x, y in points:
            for name, basis, model, amp in candidates:
                m = amp(x)
                if m is None:
                    m = float("nan")
                e = abs(m - y) / y if math.isfinite(m) else float("inf")
                w.writerow([4, "fixed", name, basis, model,
                            "%.14g" % x, "%.14g" % y, "%.14g" % m,
                            "%.14g" % (m - y), "%.14g" % e,
                            "True" if e <= TOL else "False"])

    # ---- metrics.json ----------------------------------------------------------
    metrics = {
        "subject": "Fig. 4 fixed-angle (dashed) curve, gr-qc/0008026v2: "
                   "reverse-inference of K / SQL normalisation from the "
                   "two-part power law and the minimum",
        "protocol": {
            "p": P_FIG4, "s": S_DEFAULT, "tolerance_amplitude": TOL,
            "unit": "amplitude sqrt(Sh)/h_SQL after the Fig. 4 /x division",
            "selection": "all 101 archived PDF-polyline vertices (curve "
                         "'fixed')",
            "reference_sha256": REFERENCE_SHA256,
            "verification_sha256_on_load": chk,
            "no_fitting": "closed-form evaluation only; no point-by-point "
                          "fitting. Two exploratory tracking fractions and an interval test. No covariance search "
                          "(qnd-fixed/minimax), no phase scan (qnd-phase)",
        },
        "point_count": len(points),
        "power_law": diag,
        "cross_constraints": {
            "sql_curve_max_abs(x*A-1)": sql,
            "other_curves_max_rel_amplitude": baseline,
            "statement": "SQL curve = 1/x to reading precision and "
                         "conv/si/vo/sv match standard K + /x normalisation, "
                         "pinning the figure-wide plotting convention",
        },
        "candidates": results,
        "conclusion": {
            "none_within_tolerance": all(
                results[n]["max_rel_error"] > TOL for n in results),
            "scope": "19 candidates. See tracking_interval for the continuous tracking test.",
        },
        "sources": {
            "paper": "Phys. Rev. D 65, 022002 (2002)",
            "arxiv": "https://arxiv.org/abs/gr-qc/0008026v2",
            "doi": "https://doi.org/10.1103/PhysRevD.65.022002",
            "reference_csv": "results/qnd-optics-20261215/reference.csv",
        },
        "rerun": [
            "python3 -B scripts/qnd_spectrum.py --output "
            "results/qnd-spectrum-20261215/metrics.json",
            "python3 -B -m unittest discover -s tests -p "
            "test_qnd_spectrum.py",
        ],
    }

    with open(out_path, "w") as f:
        json.dump(metrics, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write("\n")

    print("wrote %s" % out_path)
    print("wrote %s" % cmp_out)
    print("paper high-freq slope %.3f, eq52 %.3f" % (diag["paper_slope_high"],
                                                     diag["eq52_slope_high"]))
    print("paper min x=%.4f A=%.4f vs min A=%.4f"
          % (diag["paper_minimum"]["x"], diag["paper_minimum"]["amp"],
             diag["eq52_minimum_analytic"]["amp"]))
    print("fixed/conv high-freq ratio paper %.3f vs eq52 %.3f"
          % (diag["fixed_conv_ratio_paper_highfreq"],
             diag["fixed_conv_ratio_eq52_highfreq"]))
    print("eq52 baseline: max rel err %.5f (%d/101)"
          % (results["eq52"]["max_rel_error"], results["eq52"]["pass_3pct"]))


if __name__ == "__main__":
    main()
