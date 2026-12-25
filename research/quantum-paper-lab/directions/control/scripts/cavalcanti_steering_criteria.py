"""Cavalcanti, Jones, Wiseman & Reid, PRA 80, 032112 (2009): experimental criteria for steering and the EPR paradox."""
import argparse
import base64
import csv
import hashlib
import json
import math
import re
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/cavalcanti-steering-criteria-20261220"

# Fig. 2 of the arXiv source (2-CV_mu.eps) is a GIMP-exported RGB raster
# (704x561, pure colors, no anti-aliasing) embedded as per-scanline ASCII85 +
# RunLengthDecode strings. Axis calibration comes from the inward tick marks.
FIG2_EPS_SHA256 = "2c8eeef82f9870d60b99becea867a30d3bb0c81d65a8793a24c831b3a140199d"
FIG2_TOL_PX = 4.0  # raster line-center tolerance
FIG2_WIN_PX = 3.0  # x-window half-width mapping pixel quantization to the band
FIG2_MIN_RUNS = {"red": 500, "green": 300, "blue": 300}  # curve-presence minimums


def cv_variances(nbar, mu):
    """Eqs. (69), (73): symmetric two-mode Gaussian CM with [x,p]=2i (vacuum variance 1)."""
    gamma = 1.0 + 2.0 * nbar
    delta = 2.0 * mu * math.sqrt(nbar * (1.0 + nbar))
    v_minus = 2.0 * (gamma - delta)  # Delta^2(x_A - x_B) = Delta^2(p_A + p_B)
    return v_minus


def cv_boundaries(nbar):
    """Eqs. (71), (74), (77): entanglement, additive steering, multiplicative steering boundaries."""
    sep = nbar / math.sqrt(nbar * (1.0 + nbar))
    add = (1.0 + 4.0 * nbar) / (4.0 * math.sqrt(nbar * (1.0 + nbar)))
    mult = math.sqrt((1.0 + 2.0 * nbar) / (2.0 * (1.0 + nbar)))
    return sep, add, mult


def decode_gimp_raster_eps(raw):
    """Decode the GIMP raster inside 2-CV_mu.eps to a (H, W, 3) uint8 array."""
    m = re.search(rb"% Image geometry\n(\d+) (\d+) 8\n", raw)
    if not m:
        raise ValueError("not a GIMP raster EPS: geometry header missing")
    w, h = int(m.group(1)), int(m.group(2))
    start = raw.index(b"colorimage\n") + len(b"colorimage\n")
    end = raw.index(b"%%EndData")
    compact = re.sub(rb"\s+", b"", raw[start:end])
    decoded = b"".join(
        base64.a85decode(chunk + b"~>", adobe=True)
        for chunk in compact.split(b"~>")
        if chunk
    )
    pos = 0
    img = np.zeros((h, w, 3), dtype=np.uint8)
    for row in range(h):
        for ch in range(3):
            out = bytearray()
            while True:
                n = decoded[pos]
                pos += 1
                if n == 128:  # RunLengthDecode EOD terminates each channel string
                    break
                if n < 128:
                    out += decoded[pos : pos + n + 1]
                    pos += n + 1
                else:
                    out += decoded[pos : pos + 1] * (257 - n)
                    pos += 1
            if len(out) != w:
                raise ValueError(f"scanline {row} channel {ch}: {len(out)} bytes")
            img[row, :, ch] = np.frombuffer(bytes(out), dtype=np.uint8)
    return img


FIG2_CURVE_RGB = {
    "red": (255, 0, 0),
    "green": (0, 128, 0),
    "blue": (0, 0, 255),
}
FIG2_FORMULAS = {
    "red": (lambda n: (1 + 4 * n) / (4 * math.sqrt(n * (1 + n))), "additive steering (Eq. 74)"),
    "green": (lambda n: n / math.sqrt(n * (1 + n)), "entanglement (Eq. 71)"),
    "blue": (lambda n: math.sqrt((1 + 2 * n) / (2 * (1 + n))), "EPR-Reid steering (Eq. 77)"),
}


def extract_fig2_runs(img):
    """Locate the plot frame and ticks, then digitize the three colored curves.

    Returns a dict with the frame, tick pixels, linear calibration, per-color
    run centers as [nbar, mu, npix] and per-color counts of runs skipped
    because they touch the top frame (clipped divergent strokes), so the
    comparison denominator is explicit.
    """
    h, w, _ = img.shape

    def color_mask(rgb):
        return (
            (img[:, :, 0] == rgb[0])
            & (img[:, :, 1] == rgb[1])
            & (img[:, :, 2] == rgb[2])
        )

    black = color_mask((0, 0, 0))
    # Frame spines: rows/cols with the longest black runs.
    def longest_run_1d(flags):
        best = cur = 0
        for f in flags:
            cur = cur + 1 if f else 0
            best = max(best, cur)
        return best

    row_best = np.array([longest_run_1d(black[y]) for y in range(h)])
    col_best = np.array([longest_run_1d(black[:, x]) for x in range(w)])
    y_top = int(np.argmax(row_best))
    y_bot = int(np.argmax(np.where(np.arange(h) == y_top, 0, row_best)))
    x_right = int(np.argmax(col_best))
    x_left = int(np.argmax(np.where(np.arange(w) == x_right, 0, col_best)))
    if not (row_best[y_top] > w // 2 and row_best[y_bot] > w // 2):
        raise ValueError("frame spines (top/bottom) not found")
    if not (y_top < y_bot and x_left < x_right):
        raise ValueError("frame orientation ambiguous")
    # Inward tick marks just inside the spines (labels live outside the frame).
    x_tick_cols = [
        x
        for x in range(x_left, x_right + 1)
        if black[y_bot - 10 : y_bot, x].sum() >= 6
    ]
    y_tick_rows = [
        y
        for y in range(y_top, y_bot + 1)
        if black[y, x_left + 1 : x_left + 11].sum() >= 6
    ]
    if len(x_tick_cols) != 6 or len(y_tick_rows) != 11:
        raise ValueError(
            f"tick detection failed: {len(x_tick_cols)} x ticks, {len(y_tick_rows)} y ticks"
        )
    # Linear calibration from ticks: x ticks at nbar = 0..5, y ticks at mu = 1..0.
    xt = np.array(x_tick_cols, dtype=float)
    yt = np.array(y_tick_rows, dtype=float)
    ax_x, bx_x = np.polyfit(np.arange(6), xt, 1)  # px = a*nbar + b
    ax_y, bx_y = np.polyfit(1.0 - np.arange(11) / 10.0, yt, 1)  # px = a*mu + b
    x_resid = float(np.abs(xt - (ax_x * np.arange(6) + bx_x)).max())
    y_resid = float(np.abs(yt - (ax_y * (1.0 - np.arange(11) / 10.0) + bx_y)).max())
    if x_resid > 1.5 or y_resid > 1.5:
        raise ValueError(f"tick calibration poor: x {x_resid:.2f} px, y {y_resid:.2f} px")

    def nbar_of(px):
        return (px - bx_x) / ax_x

    extracted = {
        "image_size": [w, h],
        "frame": [x_left, x_right, y_top, y_bot],
        "x_tick_px": x_tick_cols,
        "y_tick_px": y_tick_rows,
        "tick_fit_max_residual_px": [x_resid, y_resid],
        "points": {},
        "clipped_runs": {},
    }
    for name, rgb in FIG2_CURVE_RGB.items():
        mask = color_mask(rgb)
        pts = []
        n_clipped = 0
        for x in range(x_left + 1, x_right):
            ys = np.flatnonzero(mask[y_top + 1 : y_bot, x]) + y_top + 1
            if len(ys) == 0:
                continue
            ys = np.sort(ys)
            splits = np.flatnonzero(np.diff(ys) > 2) + 1
            for run in np.split(ys, splits):
                if run.min() <= y_top + 1:  # clipped by the top frame
                    n_clipped += 1
                    continue
                yc = float(run.mean())
                # store mu via the tick-fit calibration so evaluate_fig2's
                # roundtrip yc = row_of_mu(mu) reproduces the pixel row exactly
                pts.append([float(nbar_of(x)), (yc - bx_y) / ax_y, int(len(run))])
        extracted["points"][name] = pts
        extracted["clipped_runs"][name] = n_clipped
    return extracted


def evaluate_fig2(extracted, tol=None, win=None, min_runs=None):
    """Compare digitized run centers against Eqs. (71), (74), (77).

    Criterion: every run center must lie within `tol` px of the analytic
    curve evaluated over an x-window of +/-`win` px (the band handles
    near-vertical strokes near the origin; endpoint rows are clamped to the
    plot frame), and each curve must keep at least `min_runs` runs. The
    calibration is refit from the stored tick pixels on every call, and
    `None` parameters resolve to the current module constants, so both the
    source path and the cached-JSON path recompute the verdict with the
    current criterion and a stale cached pass cannot survive a tightened
    criterion.
    """
    if tol is None:
        tol = FIG2_TOL_PX
    if win is None:
        win = FIG2_WIN_PX
    if min_runs is None:
        min_runs = FIG2_MIN_RUNS
    x_left, x_right, y_top, y_bot = extracted["frame"]
    # Refit the linear calibration from the stored tick pixels (same fit as
    # extract_fig2_runs), so the cached path judges with the tick calibration,
    # not the frame span.
    xt = np.array(extracted["x_tick_px"], dtype=float)
    yt = np.array(extracted["y_tick_px"], dtype=float)
    ax_x, bx_x = np.polyfit(np.arange(6), xt, 1)  # px = a*nbar + b
    ax_y, bx_y = np.polyfit(1.0 - np.arange(11) / 10.0, yt, 1)  # px = a*mu + b

    def px_of_nbar(n):
        return ax_x * n + bx_x

    def row_of_mu(mu):
        return ax_y * mu + bx_y

    report = {
        "tolerance_px": tol,
        "window_px": win,
        "min_runs": dict(min_runs),
        "curves": {},
    }
    all_passed = True
    for name, (fn, desc) in FIG2_FORMULAS.items():
        n_runs = 0
        n_pass = 0
        worst = 0.0
        for nbar, mu, _npix in extracted["points"][name]:
            xc = px_of_nbar(nbar)
            yc = row_of_mu(mu)
            n_lo = max(nbar - win / ax_x, 1e-9)
            n_hi = nbar + win / ax_x
            r1, r2 = row_of_mu(fn(n_lo)), row_of_mu(fn(n_hi))
            lo = max(min(r1, r2), y_top) - tol
            hi = min(max(r1, r2), y_bot) + tol
            n_runs += 1
            if lo <= yc <= hi:
                n_pass += 1
            else:
                worst = max(worst, min(abs(yc - lo), abs(yc - hi)))
        ok = n_runs >= min_runs[name] and n_pass == n_runs
        all_passed = all_passed and ok
        report["curves"][name] = {
            "description": desc,
            "runs": n_runs,
            "passed": n_pass,
            "clipped_runs_skipped": extracted["clipped_runs"][name],
            "worst_excess_px": worst,
            "agrees": ok,
        }
    report["all_curves_agree"] = all_passed
    return report


def parse_fig2_eps(path):
    """Decode the arXiv source EPS and return extraction plus the evaluated verdict."""
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != FIG2_EPS_SHA256:
        raise ValueError("2-CV_mu.eps does not match the published arXiv source")
    extracted = extract_fig2_runs(decode_gimp_raster_eps(raw))
    report = dict(extracted)
    report["sha256"] = FIG2_EPS_SHA256
    report.update(evaluate_fig2(extracted))
    return report


def werner_steering_values(mu):
    """Direct evaluation of steering criteria LHS/RHS for rho_W = mu|psi-><psi-| + (1-mu)I/4."""
    singlet = np.array([0.0, 1.0, -1.0, 0.0], dtype=complex) / math.sqrt(2.0)
    rho = mu * np.outer(singlet, singlet) + (1.0 - mu) * np.eye(4) / 4.0
    sx = np.array([[0.0, 1.0], [1.0, 0.0]], dtype=complex)
    sy = np.array([[0.0, -1j], [1j, 0.0]], dtype=complex)
    sz = np.diag([1.0, -1.0]).astype(complex)
    # Optimal linear inference on Bob: g_A = -Cov(A,B)/Var(A); residual variance = Var(B) - Cov(A,B)^2/Var(A)
    residual_variances = []
    corrs = []
    for s in (sx, sy, sz):
        A = np.kron(s, np.eye(2))
        B = np.kron(np.eye(2), s)
        vA = float(np.trace(rho @ A @ A).real - np.trace(rho @ A).real ** 2)
        vB = float(np.trace(rho @ B @ B).real - np.trace(rho @ B).real ** 2)
        cov = float(np.trace(rho @ (A @ B + B @ A) / 2.0).real - np.trace(rho @ A).real * np.trace(rho @ B).real)
        residual_variances.append((vB - cov * cov / vA) / 4.0)
        corrs.append(float(np.trace(rho @ A @ B).real))
    # Eq. (39): inference of x and y, with the conditional z spin setting the bound.
    lhs39 = sum(residual_variances[:2])
    rhs39 = abs(corrs[2]) / 2.0
    # Eq. (57): sum of three inferred spin variances, with spin-1/2 bound 1/2.
    lhs57 = sum(residual_variances)
    rhs57 = 0.5
    # Eq. (66): three-setting linear criterion.
    lhs66 = abs(sum(corrs)) / 4.0
    rhs66 = math.sqrt(3.0) / 4.0
    # Eq. (64): 2 settings -> mu > 1/sqrt(2)
    lhs64 = abs(corrs[0] + corrs[2]) / 4.0
    rhs64 = math.sqrt(2.0) / 4.0
    ppt_min = float(np.linalg.eigvalsh(rho.reshape(2, 2, 2, 2).transpose(0, 3, 2, 1).reshape(4, 4))[0])
    return dict(ppt_min=ppt_min, lhs39=lhs39, rhs39=rhs39, lhs57=lhs57, rhs57=rhs57, lhs66=lhs66, rhs66=rhs66, lhs64=lhs64, rhs64=rhs64)


def werner_ratios(mu):
    values = werner_steering_values(mu)
    return {
        f"v{eq}": values[f"lhs{eq}"] / values[f"rhs{eq}"] if values[f"rhs{eq}"] else math.inf
        for eq in (39, 57, 66, 64)
    }


def werner_thresholds():
    return {
        "ineq39": (math.sqrt(5.0) - 1.0) / 2.0,
        "ineq57_66": 1.0 / math.sqrt(3.0),
        "ineq64": 1.0 / math.sqrt(2.0),
        "separability_ppt": 1.0 / 3.0,
        "theoretical_steering": 0.5,
    }


def threshold_from_gap(gap):
    """Locate a sign change on the physical Werner interval by bisection."""
    lo, hi = 0.0, 1.0
    initial = gap(lo)
    if initial * gap(hi) >= 0.0:
        return None
    for _ in range(48):
        mid = (lo + hi) / 2
        if gap(mid) * initial > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def run(output, plot=False, source=None):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. Fig. 2 CV boundaries vs direct covariance-matrix evaluation
    cv_rows = []
    for nbar in (0.1, 0.25, 0.5, 1.0, 2.0):
        sep, add, mult = cv_boundaries(nbar)
        # Eq. (74): (1 + 4*nbar) / (4*sqrt(nbar*(1+nbar))).
        v_add = cv_variances(nbar, add)
        v_sep = 2.0 * cv_variances(nbar, sep)
        diff_add = abs(2.0 * v_add - 2.0)
        diff_sep = abs(v_sep - 4.0)
        # Multiplicative Reid criterion: Delta_inf^2(x)*Delta_inf^2(p) = (gamma - delta**2/gamma)**2 >= 1
        gamma = 1.0 + 2.0 * nbar
        delta = 2.0 * mult * math.sqrt(nbar * (1.0 + nbar))
        inf_var = gamma - delta * delta / gamma
        diff_mult = abs(inf_var * inf_var - 1.0)
        cv_rows.append(dict(nbar=nbar, sep=sep, add=add, mult=mult, diff_add=diff_add, diff_sep=diff_sep, diff_mult=diff_mult))
        rows.append(dict(section="cv_boundary", nbar=nbar, sep=sep, add=add, mult=mult))
    max_cv_diff = max(max(r["diff_add"], r["diff_sep"], r["diff_mult"]) for r in cv_rows)
    # Ordering of violation thresholds: sep < mult < add for nbar > 0
    ordering_ok = all(r["sep"] < r["mult"] < r["add"] for r in cv_rows)

    # Fig. 2: pointwise comparison of the published boundary curves (arXiv source EPS)
    fig2 = None
    if source and (Path(source) / "2-CV_mu.eps").exists():
        fig2 = parse_fig2_eps(Path(source) / "2-CV_mu.eps")
        (BASE / "fig2-eps.json").write_text(json.dumps(fig2, ensure_ascii=False, indent=2))
    elif (BASE / "fig2-eps.json").exists():
        cached = json.loads((BASE / "fig2-eps.json").read_text())
        # Recompute the verdict from the cached extraction with the current
        # criterion: a stale pass must not survive a tightened tolerance.
        fig2 = dict(cached)
        fig2.update(evaluate_fig2(cached))

    # 2. Discrete Werner state thresholds (Eqs. 39, 57, 64, 66, 78)
    th = werner_thresholds()
    w_rows = []
    for mu in (0.3, 0.5, 0.577, 0.6, 0.65, 0.7, 0.8):
        ratios = werner_ratios(mu)
        w_rows.append(dict(mu=mu, **ratios))
        rows.append(dict(section="werner", mu=mu, v39=ratios["v39"], v66=ratios["v66"], v64=ratios["v64"]))
    for eq, reference in ((39, "ineq39"), (57, "ineq57_66"), (66, "ineq57_66"), (64, "ineq64")):
        def gap(mu):
            values = werner_steering_values(mu)
            return values[f"lhs{eq}"] - values[f"rhs{eq}"]

        th[f"ineq{eq}_computed"] = threshold_from_gap(gap)
    th["ineq57_66_computed"] = th["ineq66_computed"]
    th["separability_ppt_computed"] = threshold_from_gap(
        lambda mu: werner_steering_values(mu)["ppt_min"]
    )
    werner_ok = all(
        th[computed] is not None and abs(th[computed] - th[reference]) < 1e-12
        for computed, reference in (
            ("ineq39_computed", "ineq39"), ("ineq57_computed", "ineq57_66"),
            ("ineq66_computed", "ineq57_66"), ("ineq64_computed", "ineq64"),
            ("separability_ppt_computed", "separability_ppt"),
        )
    )
    endpoints = {str(mu): werner_steering_values(mu) for mu in (0.0, 1.0)}
    endpoints_ok = all(
        (endpoints["0.0"][f"lhs{eq}"] - endpoints["0.0"][f"rhs{eq}"]) * sign < 0
        and (endpoints["1.0"][f"lhs{eq}"] - endpoints["1.0"][f"rhs{eq}"]) * sign > 0
        for eq, sign in ((39, -1), (57, -1), (66, 1), (64, 1))
    )

    fig2_ok = bool(fig2 is not None and fig2["all_curves_agree"])
    metrics = dict(
        paper_reproduced=bool(max_cv_diff < 1e-12 and ordering_ok and werner_ok and endpoints_ok and fig2_ok),
        local_checks_passed=bool(max_cv_diff < 1e-12 and ordering_ok and werner_ok and endpoints_ok and fig2_ok),
        werner_endpoints=endpoints,
        cv_boundaries=cv_rows,
        cv_max_variance_diff=max_cv_diff,
        cv_ordering_sep_lt_mult_lt_add=ordering_ok,
        werner_thresholds=th,
        werner_samples=w_rows,
        fig2_report={k: v for k, v in (fig2 or {}).items() if k != "points"},
        note="CV CM uses [x,p]=2i (vacuum variance 1): Eq. (74) is (1+4*nbar)/(4*sqrt(nbar*(1+nbar))) and Eq. (77) is sqrt((1+2*nbar)/(2*(1+nbar))). Eq. (57) and linear 3-setting (66) share the 1/sqrt(3) threshold on Werner states. The theoretical steering threshold mu=1/2 on Werner states is a reference quoted from Wiseman 2007, not derived in this paper, and is excluded from the reproduced scope. Fig. 2 comparison: pure-color raster EPS digitized with tick calibration; every contiguous colored run lies within 4 px of the analytic curve over an x-window of +/-3 px (band clamped to the frame).",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["section", "nbar", "sep", "add", "mult", "mu", "v39", "v66", "v64"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        nb = np.linspace(0.02, 5.0, 400)
        seps, adds, mults = zip(*(cv_boundaries(float(x)) for x in nb))
        ax1.plot(nb, seps, "g:", lw=2, label="Entanglement (Eq. 71)")
        ax1.plot(nb, mults, "b--", lw=2, label="EPR-Reid steering (Eq. 77)")
        ax1.plot(nb, adds, "r-", lw=2, label="Additive steering (Eq. 74)")
        ax1.set(xlabel="Mean photon number nbar", ylabel="Mixing parameter mu", ylim=(0, 1.2), title="Cavalcanti et al. Fig. 2: CV steering")
        if fig2 is not None:
            for name, style in (("green", "g."), ("blue", "b."), ("red", "r.")):
                pts = np.array(fig2["points"][name])
                if len(pts):
                    ax1.plot(pts[:, 0], pts[:, 1], style, ms=1.5, alpha=0.4)
        ax1.legend(fontsize=7.5)
        mus = np.linspace(0, 1, 200)
        ratios = [werner_ratios(float(mu)) for mu in mus]
        for eq, style, label in (
            (39, "-", "Eq. (39), 2 settings"),
            (57, "-.", "Eq. (57), 3 settings"),
            (66, "--", "Eq. (66), 3 settings"),
            (64, ":", "Eq. (64), 2 settings"),
        ):
            # Eq. (39) has a vanishing bound at mu=0.
            ax2.plot(mus, [r[f"v{eq}"] for r in ratios], style, label=label)
        ax2.axhline(1.0, color="black", ls="--", lw=0.8)
        for key, col in (("ineq39", "#1f77b4"), ("ineq57_66", "#2ca02c"), ("ineq64", "#9467bd")):
            ax2.axvline(th[key], color=col, ls=":", lw=0.8)
        ax2.set(xlabel="Werner parameter mu", ylabel="Criterion LHS / bound", title="Werner state steering thresholds")
        ax2.set_ylim(0, 2)
        ax2.legend(fontsize=7.5)
        fig.tight_layout()
        fig.savefig(output.with_name("comparison.png"), dpi=150)
        plt.close(fig)
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, default=BASE / "metrics.json")
    ap.add_argument("--source", type=Path, default=None,
                    help="directory with the arXiv source EPS (2-CV_mu.eps)")
    ap.add_argument("--plot", action="store_true")
    args = ap.parse_args()
    res = run(args.output, plot=args.plot, source=args.source)
    print(json.dumps(res, ensure_ascii=False, indent=2))
