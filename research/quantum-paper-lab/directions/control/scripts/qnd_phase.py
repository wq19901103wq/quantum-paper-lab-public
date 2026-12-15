#!/usr/bin/env python3
"""qnd_phase: compare readings of the Fig. 4 fixed-angle squeezed-input curve.

Paper: Kimble, Levin, Matsko, Thorne & Vyatchanin, "Conversion of conventional
gravitational-wave interferometers into quantum nondemolition interferometers
by modifying their input and/or output optics", Phys. Rev. D 65, 022002 (2002);
arXiv:gr-qc/0008026v2.

Scope
-----
The earlier qnd-optics / qnd-fixed / qnd-minimax runs fixed the *covariance*
of the dashed "fixed-angle" curve of Fig. 4 (Eq. (52) region) and searched for
a frequency-independent Gaussian input that reproduces all 101 archived
vertices.  The present script does NOT repeat that covariance search.  It only
varies the *writing of the angle* (rotation/phase convention) inside the
Eq. (52) model and a small set of paper-based alternatives, and compares each
candidate against the same archived vertices with the same 3 % amplitude
tolerance.

All candidates are deterministic closed forms: no training, no sampling, no
point-by-point fitting and no parameter search.  Every angle and squeeze
factor comes either from the paper's text/equations or is explicitly marked
"local".  Pure Python 3 standard library only.

Conventions (identical to qnd_fixed)
-------------------------------------
x     = Omega / gamma,  p = I0/ISQL = 1,  s = e^{-2R} = 0.1,
K     = 2p / (x^2 (1+x^2)),  A = sqrt(W) / x  (Fig. 4 amplitude),
W     = Sh / h_SQL^2 in power units; for a fixed input covariance
        W = (a K^2 - 2 g K + b) / (2 K).

A pure squeezed vacuum has, in vacuum units,
    a = cosh 2R - sinh 2R cos 2lambda,   b = cosh 2R + sinh 2R cos 2lambda,
    g = sinh 2R sin 2lambda.
The physical law derived in qnd-fixed relates the paper's printed angle to the
local basis by lambda_local = -lambda_paper (cross-correlation g has the
opposite sign).  The paper's fixed angle is printed lambda = -pi/4, hence the
local value is +pi/4; this sign convention is printed in the report.

Outputs
-------
--outdir DIR/metrics.json   : per-scheme pass / max / mean / worst point,
                              the Eq. (52) three-writings consistency check,
                              and the qnd-optics reading baseline.
DIR/comparison.csv          : long table, 101 points x 15 candidates.

Run (in the directions/control directory, relative paths kept):
    python3 -B scripts/qnd_phase.py --outdir results/qnd-phase-20261215
    python3 -B -m unittest discover -s tests -p 'test_qnd_phase.py'
"""

import argparse
import csv
import json
import math
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Fixed protocol (locked before the run; mirrored in the protocol/report)
# ---------------------------------------------------------------------------
P_FIG4 = 1.0            # p = I0/ISQL used for the Fig. 4 fixed-angle curve
S_DEFAULT = 0.1         # s = e^{-2R} squeezed-noise power factor
TOL = 0.03              # 3 % relative-AMPLITUDE tolerance (the Fig. 4 norm)
REFERENCE_SHA256 = "4e6f21a7773bbd626054ca89f7172cf90084cf1b5a3c1152362d999757b6cb2a"

# Scheme organisations: (name, basis, model-description, amplitude).
#   basis = "paper"  -> directly supported by the paper's text or equations;
#   basis = "local"  -> local-only reading, kept only as a contrast.


def Kc(x):
    """K = 2p/[x^2(1+x^2)], Eq. (19), with the fixed Fig. 4 power p=1."""
    return 2.0 * P_FIG4 / (x * x * (1.0 + x * x))


def arccot(K):
    """Principal arccot, in (0, pi/2), for K>0."""
    return math.atan(1.0 / K)


def squeeze_R_from_s(s):
    """R = -ln(s)/2."""
    return -0.5 * math.log(s)


def cov_from_squeeze(lam, s=S_DEFAULT):
    """(a, b, g) in vacuum units for a pure squeezed vacuum at angle lam."""
    R = squeeze_R_from_s(s)
    ch = math.cosh(2.0 * R)
    sh = math.sinh(2.0 * R)
    c2 = math.cos(2.0 * lam)
    s2 = math.sin(2.0 * lam)
    return ch - sh * c2, ch + sh * c2, sh * s2


# ---------------------------------------------------------------------------
# The three writings of Eq. (52) (fixed local angle lam = +pi/4, phase readout)
# ---------------------------------------------------------------------------
def _eq52_hyper(s=S_DEFAULT):
    R = squeeze_R_from_s(s)
    return math.cosh(2.0 * R), math.sinh(2.0 * R)


def W_eq52_direct(K, s=S_DEFAULT):
    """W = [s(K+1)^2 + (K-1)^2/s] / (4K), the direct Eq. (52) writing."""
    return (s * (K + 1.0) ** 2 + (K - 1.0) ** 2 / s) / (4.0 * K)


def W_eq52_rotated(K, lam=math.pi / 4.0, s=S_DEFAULT):
    """W = (1+K^2)/(2K) [cosh2R - sinh2R cos2(lam - Phi)], Phi = arccot K.

    This is the rotation/phase-writing form of Eq. (52): the fixed input
    squeeze angle lam written relative to the frequency-dependent phase
    Phi = arccot K acquired by the interferometer.
    """
    ch, sh = _eq52_hyper(s)
    Phi = arccot(K)
    return (1.0 + K * K) / (2.0 * K) * (ch - sh * math.cos(2.0 * (lam - Phi)))


def W_eq52_multiplier(K, s=S_DEFAULT):
    """W = [cosh2R - sinh2R sin2Phi] (1/K + K)/2, the multiplier writing."""
    ch, sh = _eq52_hyper(s)
    Phi = arccot(K)
    return (ch - sh * math.sin(2.0 * Phi)) * (1.0 / K + K) / 2.0


# ---------------------------------------------------------------------------
# General two-angle model used by the local "confusion" candidates.
#
# A(x; lam(x), theta(x)) = sqrt( Wnum / (2K sin^2 theta) ) / x, with
#     Wnum = (cos theta - K sin theta)^2 a + sin^2 theta b
#          + 2 sin theta (cos theta - K sin theta) g,
# where (a,b,g) is the input covariance, possibly frequency dependent through
# lam(x).  theta = pi/2 reduces to the phase readout Wnum = aK^2 - 2gK + b.
# ---------------------------------------------------------------------------
def amplitude_general(x, cov_fn, theta_fn):
    """Fig. 4 amplitude for an input covariance cov_fn(x) -> (a,b,g) and a
    homodyne readout angle theta_fn(x).  theta must not be 0 (mod pi)."""
    K = Kc(x)
    a, b, g = cov_fn(x)
    th = theta_fn(x)
    st = math.sin(th)
    if abs(st) < 1e-14:
        raise ValueError("degenerate readout angle (signal vanishes)")
    ct = math.cos(th)
    Wnum = (ct - K * st) ** 2 * a + st * st * b + 2.0 * st * (ct - K * st) * g
    return math.sqrt(Wnum / (2.0 * K * st * st)) / x


def _const_vacuum(x):
    return 1.0, 1.0, 0.0   # (a, b, g) for the vacuum input


# ---------------------------------------------------------------------------
# Candidate schemes
# ---------------------------------------------------------------------------
def _schemes():
    def amp_eq52_direct(x):
        return math.sqrt(W_eq52_direct(Kc(x))) / x

    def amp_eq52_rotated(x):
        return math.sqrt(W_eq52_rotated(Kc(x))) / x

    def amp_eq52_multiplier(x):
        return math.sqrt(W_eq52_multiplier(Kc(x))) / x

    def amp_si(x):
        """Eq. (48): squeezed input, frequency-optimal angle, phase readout."""
        return math.sqrt(S_DEFAULT * (1.0 / Kc(x) + Kc(x)) / 2.0) / x

    def amp_vo(x):
        """Eq. (58): vacuum input, variational output zeta = Phi (no loss)."""
        return math.sqrt(1.0 / (2.0 * Kc(x))) / x

    def amp_sv(x):
        """Eq. (73): fixed input lam = +pi/2 local, variational output."""
        return math.sqrt(S_DEFAULT / (2.0 * Kc(x))) / x

    def amp_rot_lambda_minus(x):
        """Rotated writing with lam = -pi/4 (the other sign reading)."""
        return math.sqrt(W_eq52_rotated(Kc(x), lam=-math.pi / 4.0)) / x

    def amp_angle_beta(x):
        """Rotated writing with Phi replaced by beta = arctan x."""
        ch, sh = _eq52_hyper()
        beta = math.atan(x)
        W = (1.0 + Kc(x) ** 2) / (2.0 * Kc(x)) * (ch - sh * math.sin(2.0 * beta))
        return math.sqrt(W) / x

    def amp_angle_beta_comp(x):
        """Rotated writing with Phi replaced by pi/2 - beta = arccot x."""
        ch, sh = _eq52_hyper()
        beta = math.atan(x)
        W = (1.0 + Kc(x) ** 2) / (2.0 * Kc(x)) * (
            ch - sh * math.sin(2.0 * (math.pi / 2.0 - beta)))
        return math.sqrt(W) / x

    def amp_angle_one_over_K(x):
        """Rotated writing with Phi replaced by its low-frequency leading
        term 1/K (arccot K ~ 1/K for large K)."""
        ch, sh = _eq52_hyper()
        phi = 1.0 / Kc(x)
        W = (1.0 + Kc(x) ** 2) / (2.0 * Kc(x)) * (ch - sh * math.sin(2.0 * phi))
        return math.sqrt(W) / x

    # --- local fixed-readout / fixed-input "confusion" candidates ----------
    def amp_conf_readout_pi4_vac(x):
        """Vacuum input, fixed homodyne readout theta = pi/4."""
        return amplitude_general(x, _const_vacuum, lambda u: math.pi / 4.0)

    def amp_conf_sq_readout_pi4(x):
        """Squeezed input at the frequency-optimal angle, readout theta=pi/4."""
        def cov(x):
            Phi = arccot(Kc(x))
            return cov_from_squeeze(Phi)          # local lambda = +Phi
        return amplitude_general(x, cov, lambda u: math.pi / 4.0)

    def amp_conf_input_pi4_varread(x):
        """Fixed input lam = +pi/4, variational readout zeta = Phi."""
        def cov(x):
            return cov_from_squeeze(math.pi / 4.0)
        return amplitude_general(x, cov, lambda u: arccot(Kc(u)))

    def amp_lf_input_lambda0(x):
        """Input lam fixed at the low-frequency optimal lam = 0, phase readout."""
        def cov(x):
            return cov_from_squeeze(0.0)
        return amplitude_general(x, cov, lambda u: math.pi / 2.0)

    def amp_lf_eq52_angle0(x):
        """Rotated writing with the frequency-dependent phase fixed to 0."""
        ch, sh = _eq52_hyper()
        W = (1.0 + Kc(x) ** 2) / (2.0 * Kc(x)) * ch
        return math.sqrt(W) / x

    return [
        ("eq52_direct", "paper", "Eq. (52) fixed lam=-pi/4 (paper) / +pi/4 "
         "(local), phase readout; direct writing W=[s(K+1)^2+(K-1)^2/s]/4K",
         amp_eq52_direct),
        ("eq52_rotated", "paper", "same curve, rotated/phase writing "
         "W=(1+K^2)/2K [cosh2R - sinh2R cos2(lam-Phi)], lam=+pi/4 local",
         amp_eq52_rotated),
        ("eq52_multiplier", "paper", "same curve, multiplier writing "
         "W=[cosh2R - sinh2R sin2Phi] (1/K+K)/2", amp_eq52_multiplier),
        ("si_p1", "paper", "Eq. (48) squeezed input & frequency-optimal angle "
         "(paper lam=-Phi, local +Phi), phase readout, p=1",
         amp_si),
        ("vo_p1", "paper", "Eq. (58) vacuum input & variational output "
         "zeta=Phi, lossless, p=1", amp_vo),
        ("sv_p1", "paper", "Eq. (73) fixed input lam=pi/2 & variational "
         "output zeta=Phi, p=1", amp_sv),
        ("rot_lambda_minus", "local", "rotated writing with the opposite "
         "sign reading lam=-pi/4", amp_rot_lambda_minus),
        ("rot_angle_beta", "local", "rotated writing with Phi replaced by the "
         "arm-cavity phase beta = arctan x", amp_angle_beta),
        ("rot_angle_beta_comp", "local", "rotated writing with Phi replaced "
         "by pi/2-beta = arccot x (complement angle); sin2Phi is invariant "
         "under the exchange, so this must coincide with rot_angle_beta",
         amp_angle_beta_comp),
        ("rot_angle_one_over_K", "local", "rotated writing with Phi replaced "
         "by the low-frequency leading term 1/K", amp_angle_one_over_K),
        ("conf_readout_pi4_vac", "local", "fixed readout confusion: vacuum "
         "input, homodyne readout theta=pi/4", amp_conf_readout_pi4_vac),
        ("conf_sq_readout_pi4", "local", "fixed readout confusion: squeezed "
         "input at frequency-optimal angle, readout theta=pi/4",
         amp_conf_sq_readout_pi4),
        ("conf_input_pi4_varread", "local", "fixed input confusion: lam=+pi/4 "
         "input, variational readout zeta=Phi", amp_conf_input_pi4_varread),
        ("lf_input_lambda0", "local", "low-frequency phase: input lam fixed "
         "at the low-frequency optimum lam=0, phase readout",
         amp_lf_input_lambda0),
        ("lf_eq52_angle0", "local", "low-frequency phase: rotated writing "
         "with the frequency-dependent phase fixed to 0", amp_lf_eq52_angle0),
    ]


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------
def load_fixed(path):
    """Load all 101 Fig. 4 'fixed' vertices as (x, paper), sorted by x."""
    pts = []
    with open(path, newline="") as f:
        for row in csv.reader(f):
            if len(row) >= 4 and row[0] == "4" and row[1] == "fixed":
                pts.append((float(row[2]), float(row[3])))
    pts.sort(key=lambda r: r[0])
    return pts


def sha256_of(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def reading_baseline(comparison_path):
    """Per-curve max relative amplitude error of the *other* Fig. 4 curves
    already reproduced by qnd-optics.  This is the figure-reading + model
    noise floor of the same extraction machinery."""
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


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------
def evaluate(points, amp):
    """Return dict(pass_3pct, max_rel_error, mean_rel_error, worst_point)."""
    worst = 0.0
    worst_pt = None
    total = 0.0
    passed = 0
    for x, y in points:
        m = amp(x)
        e = abs(m - y) / y
        total += e
        if e <= TOL:
            passed += 1
        if e > worst:
            worst = e
            worst_pt = {"x": x, "paper": y, "model": m, "rel_error": e}
    return {"pass_3pct": passed,
            "max_rel_error": worst,
            "mean_rel_error": total / len(points),
            "worst_point": worst_pt}


def eq52_consistency(points):
    """Max relative spread of the three Eq. (52) writings across the points."""
    max_spread = 0.0
    for x, _ in points:
        vals = [math.sqrt(W(Kc(x))) / x for W in
                (W_eq52_direct, W_eq52_rotated, W_eq52_multiplier)]
        base = max(vals)
        spread = max(abs(v - base) / base for v in vals)
        max_spread = max(max_spread, spread)
    return max_spread


def max_pair_difference(points, amp_a, amp_b):
    """Max relative difference between two candidate curves (checks identity)."""
    worst = 0.0
    for x, _ in points:
        a = amp_a(x)
        b = amp_b(x)
        base = max(abs(a), abs(b))
        if base > 0:
            worst = max(worst, abs(a - b) / base)
    return worst


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    dest = ap.add_mutually_exclusive_group(required=True)
    dest.add_argument("--output", type=Path, help="Path to metrics.json")
    dest.add_argument("--outdir", metavar="DIR",
                    help="output directory for metrics.json and comparison.csv")
    ap.add_argument("--reference", default=None,
                    help="reference.csv path (default: qnd-optics archive)")
    args = ap.parse_args(argv)

    out_dir = args.output.parent if args.output else Path(args.outdir)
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

    schemes = _schemes()
    results = {}
    for name, basis, model, amp in schemes:
        results[name] = evaluate(points, amp)
        results[name]["basis"] = basis
        results[name]["model"] = model

    # ---- Eq. (52) three-writings consistency and the angle-pair identity --
    cons = eq52_consistency(points)
    beta_beta_comp = max_pair_difference(
        points,
        [amp for n, _, _, amp in schemes if n == "rot_angle_beta"][0],
        [amp for n, _, _, amp in schemes if n == "rot_angle_beta_comp"][0])

    # ---- reading noise floor (other Fig. 4 curves, from qnd-optics) -------
    cmp_path = ref.parent / "comparison.csv"
    baseline = reading_baseline(cmp_path)

    # ---- write comparison.csv (long format) -------------------------------
    cmp_out = out_dir / "comparison.csv"
    with open(cmp_out, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["figure", "curve", "x", "paper", "key", "basis", "model",
                    "simulation", "delta", "rel_error", "pass_3pct"])
        for x, y in points:
            for name, basis, model, amp in schemes:
                m = amp(x)
                w.writerow([4, "fixed", "%.14g" % x, "%.14g" % y, name, basis,
                            model, "%.14g" % m, "%.14g" % (m - y),
                            "%.14g" % (abs(m - y) / y),
                            "True" if abs(m - y) / y <= TOL else "False"])

    # ---- write metrics.json ----------------------------------------------
    metrics = {
        "subject": "Fig. 4 fixed-angle (dashed) curve, gr-qc/0008026v2: "
                   "which writing of the Eq. (52) angle reproduces the curve",
        "protocol": {
            "p": P_FIG4,
            "s": S_DEFAULT,
            "tolerance_amplitude": TOL,
            "tolerance_unit": "relative amplitude |A/paper - 1|",
            "unit": "amplitude sqrt(Sh)/h_SQL after the Fig. 4 /x division",
            "selection": "all 101 archived PDF-polyline vertices (curve "
                         "'fixed')",
            "reference_sha256": REFERENCE_SHA256,
            "verification_sha256_on_load": chk,
            "sign_convention": "local lambda = -paper lambda; paper fixed "
                               "lambda=-pi/4 ~ local +pi/4; paper SI optimum "
                               "lambda=-Phi ~ local +Phi",
            "no_fitting": "closed-form evaluation only; no point-by-point "
                          "fitting, no parameter search, no covariance "
                          "search (see qnd-fixed / qnd-minimax)",
        },
        "point_count": len(points),
        "eq52_writings": {
            "direct": "W=[s(K+1)^2+(K-1)^2/s]/(4K)",
            "rotated": "W=(1+K^2)/(2K)[cosh2R - sinh2R cos2(lam-Phi)], "
                       "lam=+pi/4 local",
            "multiplier": "W=[cosh2R - sinh2R sin2Phi](1/K+K)/2",
            "max_relative_spread_across_writings": cons,
        },
        "schemes": results,
        "angle_pair_identity": {
            "rot_angle_beta_vs_beta_comp_max_relative_difference":
                beta_beta_comp,
            "statement": "sin2Phi = sin(2(pi/2-Phi)), so replacing Phi by "
                         "beta = arctan x or by pi/2-beta = arccot x in the "
                         "rotated writing gives the identical curve",
        },
        "reading_baseline": baseline,
        "conclusion": {
            "best_paper_writing_max_rel_error": results["eq52_direct"]["max_rel_error"],
            "best_paper_passed": results["eq52_direct"]["pass_3pct"],
            "best_local_max_rel_error": min(
                rs["max_rel_error"] for rs in results.values()
                if rs["basis"] == "local"),
            "none_within_tolerance": all(
                results[n]["max_rel_error"] > TOL for n in results),
            "criterion": "3 % relative amplitude over all 101 points; the "
                         "qnd-minimax global bound 13.4957 % already excludes "
                         "any fixed covariance model",
        },
        "sources": {
            "paper": "Phys. Rev. D 65, 022002 (2002)",
            "arxiv": "https://arxiv.org/abs/gr-qc/0008026v2",
            "doi": "https://doi.org/10.1103/PhysRevD.65.022002",
            "reference_csv": "results/qnd-optics-20261215/reference.csv",
        },
        "rerun": [
            "python3 -B scripts/qnd_phase.py --outdir results/qnd-phase-20261215",
            "python3 -B -m unittest discover -s tests -p 'test_qnd_phase.py'",
        ],
    }

    mout = args.output or out_dir / "metrics.json"
    with open(mout, "w") as f:
        json.dump(metrics, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write("\n")

    print("wrote %s" % mout)
    print("wrote %s" % cmp_out)
    print("Eq. (52) direct:        max rel err %.5f (%d/101 pass)"
          % (results["eq52_direct"]["max_rel_error"],
             results["eq52_direct"]["pass_3pct"]))
    print("rot_angle_beta:         max rel err %.5f (%d/101 pass)"
          % (results["rot_angle_beta"]["max_rel_error"],
             results["rot_angle_beta"]["pass_3pct"]))
    print("Eq. (52) writings max relative spread: %.3g" % cons)
    print("beta vs beta_comp max relative difference: %.3g" % beta_beta_comp)


if __name__ == "__main__":
    main()
