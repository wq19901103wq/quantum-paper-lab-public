"""Kimble et al. gr-qc/0008026v2 Figs. 5-9: lossless noise ellipses.

Pure Python 3.11 standard library.  Uses the archived 117-vertex fixed-angle
x-grid, p=1, s=e^{-2R}=0.1, K=2p/[x^2(1+x^2)] and the lossless shear
b1=a1, b2=a2-K a1.  Outputs summaries only; no pixel data are used.
"""

import argparse
import csv
import hashlib
import json
import math
from decimal import Decimal, localcontext
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "results"
SOURCE = ROOT / "qnd-source-20261216/source.csv"
SOURCE_SHA256 = "0aa03016d2fb2c41ef09cb15c75cf51e64d7be27e74e11456959fa81de30d57f"
S = 0.1
P = 1.0
N_BOUNDARY = 64
TOL = 1e-9
N_POINTS = 117
SQ_S = math.sqrt(S)
INV_SQ_S = 1.0 / SQ_S
FIGURES = ("fig5", "fig6", "fig7", "fig8", "fig9")
FORMULAS = {
    "fig5": "(1+K^2)/(2K)",
    "fig6": "s(1+K^2)/(2K)",
    "fig7": "1/(2K)",
    "fig8": "1/(2K)",
    "fig9": "s/(2K)",
}


def k_of_x(x):
    return 2.0 * P / (x * x * (1.0 + x * x))


def arccot(k):
    return math.atan2(1.0, k)


def minor_axis_angle(k):
    """phi=arccot(K/2)/2 = atan2(2,K)/2, stable for all K>0."""
    return 0.5 * math.atan2(2.0, k)


def target_spectrum(name, k):
    if name == "fig5":
        return (1.0 + k * k) / (2.0 * k)
    if name == "fig6":
        return S * (1.0 + k * k) / (2.0 * k)
    if name in ("fig7", "fig8"):
        return 1.0 / (2.0 * k)
    return S / (2.0 * k)


def readout(name, k):
    """Return (zeta, cos zeta, sin zeta)."""
    if name in ("fig5", "fig6", "fig8"):
        return math.pi / 2.0, 0.0, 1.0
    phi = arccot(k)
    r = math.hypot(k, 1.0)
    return phi, k / r, 1.0 / r


def input_factor(name, k):
    """L with V_in=L L^T in the paper's lambda convention."""
    if name in ("fig5", "fig7"):
        return ((1.0, 0.0), (0.0, 1.0))
    if name == "fig6":
        # lambda=-Phi: cos Phi=K/r, sin(-Phi)=-1/r; L=R(lambda)diag(sqrt(s),1/sqrt(s))
        r = math.hypot(k, 1.0)
        return ((k * SQ_S / r, INV_SQ_S / r), (-SQ_S / r, k * INV_SQ_S / r))
    if name == "fig8":
        # M^{-1}, so V_in=M^{-1}M^{-T}
        return ((1.0, 0.0), (k, 1.0))
    # fig9: lambda=pi/2, squeezed axis along a2
    return ((0.0, -INV_SQ_S), (SQ_S, 0.0))


def stable_g(name, k):
    """G=M L written without subtracting nearly equal terms."""
    if name in ("fig5", "fig7"):
        return ((1.0, 0.0), (-k, 1.0))
    if name == "fig6":
        r = math.hypot(k, 1.0)
        return ((k * SQ_S / r, INV_SQ_S / r), (-r * SQ_S, 0.0))
    if name == "fig8":
        return ((1.0, 0.0), (0.0, 1.0))
    return ((0.0, -INV_SQ_S), (SQ_S, k * INV_SQ_S))


def covariance_from_g(g):
    return (
        g[0][0] ** 2 + g[0][1] ** 2,
        g[0][0] * g[1][0] + g[0][1] * g[1][1],
        g[1][0] ** 2 + g[1][1] ** 2,
    )


def principal(v, det=None):
    """Eigenvalues and major-axis line angle in [0, pi)."""
    a, c, b = v
    tr = a + b
    if det is None:
        det = a * b - c * c
    spread = math.hypot(a - b, 2.0 * c)
    lmax = 0.5 * (tr + spread)
    if spread <= 1e-12 * tr:
        return det / lmax if lmax > 0.0 else 0.0, lmax, None
    lmin = det / lmax if lmax > 0.0 else 0.0
    axis = (0.5 * math.atan2(2.0 * c, a - b)) % math.pi
    return lmin, lmax, axis


def boundary_stats(name, k, g, w0, w1):
    """Unit-circle boundary samples through L then M, returning V and projection."""
    l = input_factor(name, k)
    aa = ab = bb = q = 0.0
    for i in range(N_BOUNDARY):
        th = 2.0 * math.pi * i / N_BOUNDARY
        u0, u1 = math.cos(th), math.sin(th)
        a0 = l[0][0] * u0 + l[0][1] * u1
        a1 = l[1][0] * u0 + l[1][1] * u1
        b0 = a0
        b1 = a1 - k * a0
        aa += b0 * b0
        ab += b0 * b1
        bb += b1 * b1
        z = w0 * b0 + w1 * b1
        q += z * z
    inv = 2.0 / N_BOUNDARY  # uniform circle boundary second moment is V/2
    return (aa * inv, ab * inv, bb * inv), q * inv


def evaluate(name, x):
    k = k_of_x(x)
    g = stable_g(name, k)
    v = covariance_from_g(g)
    zeta, w0, w1 = readout(name, k)
    r0 = w0 * g[0][0] + w1 * g[1][0]
    r1 = w0 * g[0][1] + w1 * g[1][1]
    q = r0 * r0 + r1 * r1
    spec = q / (2.0 * k * w1 * w1)
    lmin, lmax, axis = principal(v, 1.0)
    vs, qs = boundary_stats(name, k, g, w0, w1)
    specs = qs / (2.0 * k * w1 * w1)
    return dict(
        k=k,
        g=g,
        v=v,
        zeta=zeta,
        w0=w0,
        w1=w1,
        q=q,
        spec=spec,
        spec_sample=specs,
        sample=vs,
        lmin=lmin,
        lmax=lmax,
        axis=axis,
    )


def relerr(a, b):
    return abs(a / b - 1.0)


def line_diff(a, b):
    d = abs(a - b) % math.pi
    return min(d, math.pi - d)


def frob(v):
    return math.sqrt(v[0] ** 2 + 2.0 * v[1] ** 2 + v[2] ** 2)


def dec_atan(z, eps):
    term = z
    total = z
    z2 = z * z
    n = 1
    while True:
        term *= -z2
        add = term / (2 * n + 1)
        total += add
        if abs(add) < eps:
            return total
        n += 1


def dec_cov(name, kd):
    one = Decimal(1)
    sd = Decimal(str(S))
    if name in ("fig5", "fig7"):
        return one, -kd, one + kd * kd
    if name == "fig6":
        den = one + kd * kd
        return (kd * kd * sd + one / sd) / den, -kd * sd, sd * den
    if name == "fig8":
        return one, Decimal(0), one
    return one / sd, -kd / sd, sd + kd * kd / sd


def dec_spectrum(name, kd):
    one = Decimal(1)
    sd = Decimal(str(S))
    if name == "fig5":
        return (one + kd * kd) / (2 * kd)
    if name == "fig6":
        return sd * (one + kd * kd) / (2 * kd)
    if name in ("fig7", "fig8"):
        return one / (2 * kd)
    return sd / (2 * kd)


def main(output):
    raw = SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError("archived fixed-angle grid hash mismatch")
    rows = [
        r
        for r in csv.DictReader(raw.decode("utf-8").splitlines())
        if r["curve"] == "fixed"
    ]
    rows.sort(key=lambda r: (float(r["x"]), int(r["eps_line"])))
    if len(rows) != N_POINTS:
        raise ValueError("expected 117 fixed-angle vertices")
    xs = [float(r["x"]) for r in rows]
    ref_i = min(range(len(rows)), key=lambda i: abs(xs[i] - 1.0))

    schemes = {}
    ref_major = None
    for name in FIGURES:
        stats = dict(
            max_cov_formula=0.0,
            max_sample_formula=0.0,
            max_paths_spectrum=0.0,
            max_paths_frob=0.0,
            max_eig_min=0.0,
            max_eig_max=0.0,
            max_axis=0.0,
        )
        smin = mmax = None
        slmin = slmax = None
        slmin_hi = slmax_lo = None
        ref = None
        for i, row in enumerate(rows):
            ev = evaluate(name, xs[i])
            k = ev["k"]
            formula = target_spectrum(name, k)
            stats["max_cov_formula"] = max(
                stats["max_cov_formula"], relerr(ev["spec"], formula)
            )
            stats["max_sample_formula"] = max(
                stats["max_sample_formula"], relerr(ev["spec_sample"], formula)
            )
            stats["max_paths_spectrum"] = max(
                stats["max_paths_spectrum"], relerr(ev["spec_sample"], ev["spec"])
            )
            stats["max_paths_frob"] = max(
                stats["max_paths_frob"],
                frob(tuple(ev["sample"][j] - ev["v"][j] for j in range(3)))
                / frob(ev["v"]),
            )
            splmin, splmax, saxis = principal(ev["sample"], None)
            stats["max_eig_min"] = max(stats["max_eig_min"], relerr(splmin, ev["lmin"]))
            stats["max_eig_max"] = max(stats["max_eig_max"], relerr(splmax, ev["lmax"]))
            if ev["axis"] is not None and saxis is not None:
                stats["max_axis"] = max(stats["max_axis"], line_diff(saxis, ev["axis"]))
            smin = ev["spec"] if smin is None else min(smin, ev["spec"])
            mmax = ev["spec"] if mmax is None else max(mmax, ev["spec"])
            slmin = ev["lmin"] if slmin is None else min(slmin, ev["lmin"])
            slmax = ev["lmax"] if slmax is None else max(slmax, ev["lmax"])
            slmin_hi = ev["lmin"] if slmin_hi is None else max(slmin_hi, ev["lmin"])
            slmax_lo = ev["lmax"] if slmax_lo is None else min(slmax_lo, ev["lmax"])
            if i == ref_i:
                ref = dict(
                    eps_line=int(row["eps_line"]),
                    x=xs[i],
                    K=k,
                    v11=ev["v"][0],
                    v12=ev["v"][1],
                    v22=ev["v"][2],
                    lambda_min=ev["lmin"],
                    lambda_max=ev["lmax"],
                    major_axis_deg=None
                    if ev["axis"] is None
                    else math.degrees(ev["axis"]),
                    readout_rad=ev["zeta"],
                    projection_var=ev["q"],
                    spectrum=ev["spec"],
                    formula=formula,
                    delta=ev["spec"] - formula,
                )
                if name == "fig7":
                    ref_major = ev
        schemes[name] = dict(
            formula=FORMULAS[name],
            readout=("zeta=pi/2" if name in ("fig5", "fig6", "fig8") else "zeta=Phi"),
            **stats,
            spectrum_range=[smin, mmax],
            lambda_min_range=[slmin, slmin_hi],
            lambda_max_range=[slmax_lo, slmax],
            ref=ref,
        )

    # Fig. 7 geometry: Phi > phi and phi is the output minor-axis angle.
    all_positive = True
    min_gap = None
    min_gap_x = min_gap_k = None
    axis_phi_diff = 0.0
    for i, x in enumerate(xs):
        ev = evaluate("fig7", x)
        k = ev["k"]
        phi = minor_axis_angle(k)
        gap = arccot(k) - phi
        all_positive = all_positive and gap > 0.0
        if min_gap is None or gap < min_gap:
            min_gap, min_gap_x, min_gap_k = gap, x, k
        minor = (ev["axis"] + math.pi / 2.0) % math.pi
        axis_phi_diff = max(axis_phi_diff, line_diff(minor, phi))

    # Large-K limit with 70-digit Decimal arctangent series.
    large_k = []
    with localcontext() as ctx:
        ctx.prec = 70
        eps = Decimal(10) ** (-60)
        one = Decimal(1)
        two = Decimal(2)
        for kk in (10, 100, 1000):
            kd = Decimal(kk)
            phi_d = dec_atan(two / kd, eps) / two
            gap_d = dec_atan(one / kd, eps) - phi_d
            large_k.append(
                dict(
                    K=kk,
                    gap_float=(math.atan2(1.0, kk) - 0.5 * math.atan2(2.0, kk)),
                    gap=float(gap_d),
                    k3_gap=float(kd**3 * gap_d),
                )
            )

    # High-precision cross-check at both frequency ends (max and min K).
    extreme_rows = [rows[0], rows[-1]]
    hp_eig = hp_spec = 0.0
    hp_x = []
    with localcontext() as ctx:
        ctx.prec = 70
        for row in extreme_rows:
            xd = Decimal(row["x"])
            kd = Decimal(2) / (xd * xd * (Decimal(1) + xd * xd))
            hp_x.append(row["x"])
            for name in FIGURES:
                vd = dec_cov(name, kd)
                tr = vd[0] + vd[2]
                det = vd[0] * vd[2] - vd[1] * vd[1]
                root = (tr * tr - Decimal(4) * det).sqrt()
                lmaxd = (tr + root) / 2
                lmind = det / lmaxd
                ev = evaluate(name, float(row["x"]))
                hp_eig = max(
                    hp_eig,
                    relerr(ev["lmin"], float(lmind)),
                    relerr(ev["lmax"], float(lmaxd)),
                )
                hp_spec = max(
                    hp_spec, relerr(ev["spec"], float(dec_spectrum(name, kd)))
                )

    # IIS (fig8) vs Fig.7: covariance ellipses differ, spectrum coincides.
    frob_diffs = []
    same_spec = 0.0
    for i, x in enumerate(xs):
        k = k_of_x(x)
        e7, e8 = evaluate("fig7", x), evaluate("fig8", x)
        diff = tuple(e7["v"][j] - e8["v"][j] for j in range(3))
        frob_diffs.append(frob(diff))
        same_spec = max(same_spec, relerr(e8["spec"], e7["spec"]))
    iis = dict(
        same_spectrum_max_rel=same_spec,
        ellipse_frobenius_range=[min(frob_diffs), max(frob_diffs)],
        ellipse_ref_frobenius=frob(
            tuple(ref_major["v"][j] - (1.0 if j != 1 else 0.0) for j in range(3))
        ),
        ref_fig7_lambda=[ref_major["lmin"], ref_major["lmax"]],
        ref_fig8_lambda=[1.0, 1.0],
    )

    # Fixed-angle negative controls for Fig. 7 readout.
    controls = {}
    for label, ang in (
        ("fixed_zeta_pi4", math.pi / 4.0),
        ("fixed_zeta_pi2", math.pi / 2.0),
    ):
        w0, w1 = math.cos(ang), math.sin(ang)
        maxrel = minrel = None
        count = 0
        for x in xs:
            k = k_of_x(x)
            q = (w0 - k * w1) ** 2 + w1 * w1
            ratio = q / (w1 * w1)  # control spectrum divided by 1/(2K)
            dr = abs(ratio - 1.0)
            maxrel = dr if maxrel is None else max(maxrel, dr)
            minrel = dr if minrel is None else min(minrel, dr)
            count += int(dr <= TOL)
        kref = k_of_x(xs[ref_i])
        qref = (w0 - kref * w1) ** 2 + w1 * w1
        sref = qref / (2.0 * kref * w1 * w1)
        tref = 1.0 / (2.0 * kref)
        controls[label] = dict(
            angle_rad=ang,
            max_rel_to_fig7=float(maxrel),
            min_rel_to_fig7=float(minrel),
            within_tol=count,
            ref_spectrum=sref,
            ref_target=tref,
            ref_delta=sref - tref,
        )

    # CSV summary (one row per figure/control; large grids stay in memory only).
    out_rows = []
    for name in FIGURES:
        s = schemes[name]
        r = s["ref"]
        out_rows.append(
            [
                name,
                N_POINTS,
                s["readout"],
                s["formula"],
                r["x"],
                r["K"],
                r["lambda_min"],
                r["lambda_max"],
                "" if r["major_axis_deg"] is None else r["major_axis_deg"],
                r["spectrum"],
                r["formula"],
                r["delta"],
                s["max_cov_formula"],
                s["max_sample_formula"],
                s["max_paths_frob"],
                "covariance vs formula; boundary vs formula; path vs path",
            ]
        )
    for label, c in controls.items():
        out_rows.append(
            [
                label,
                N_POINTS,
                "fixed zeta=%s" % ("pi/4" if "pi4" in label else "pi/2"),
                "1/(2K) target",
                xs[ref_i],
                k_of_x(xs[ref_i]),
                "",
                "",
                "",
                c["ref_spectrum"],
                c["ref_target"],
                c["ref_delta"],
                c["max_rel_to_fig7"],
                "",
                "",
                "negative control vs Fig.7 target",
            ]
        )

    result = dict(
        paper_reproduced=False,
        scope=dict(
            paper="arXiv:gr-qc/0008026v2",
            figures="5-9",
            lossless=True,
            p=P,
            s=S,
            R=-0.5 * math.log(S),
            K="2p/[x^2(1+x^2)]",
            grid="results/qnd-source-20261216/source.csv",
            vertices=N_POINTS,
            x_min=xs[0],
            x_max=xs[-1],
            source_sha256=SOURCE_SHA256,
            boundary_samples=N_BOUNDARY,
            relative_tolerance=TOL,
            pixel_data_used=False,
        ),
        schemes=schemes,
        fig7_geometry=dict(
            all_positive=all_positive,
            min_gap=min_gap,
            min_gap_x=min_gap_x,
            min_gap_K=min_gap_k,
            minor_axis_vs_phi_max_rad=axis_phi_diff,
            large_K=large_k,
            large_K_k3_gap_limit=1.0,
        ),
        iis_vs_fig7=iis,
        negative_controls=controls,
        high_precision=dict(
            digits=70,
            x_points=hp_x,
            max_rel_eigenvalue=hp_eig,
            max_rel_spectrum=hp_spec,
        ),
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    with output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "case points readout formula ref_x ref_K ref_lmin ref_lmax "
            "ref_axis_deg ref_spectrum ref_target ref_delta max_rel_cov "
            "max_rel_sample max_rel_paths note".split()
        )
        w.writerows(out_rows)
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    main(ap.parse_args().output)
