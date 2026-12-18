"""Braunstein & Kimble, PRA 61 042302. Rates in nats per use."""
import argparse
import csv
import json
from decimal import Decimal as D, localcontext
from math import asinh, exp, fsum, log, log1p, sinh, sqrt
from pathlib import Path

# Printed strings retain the displayed precision. Eq. (17) fixes n exactly.
TARGETS = {
    "thermal": (14, ("1.884", "0.7809", "6.78"), ("0.0005", "0.00005", "0.005")),
    "squeezed": (17, ("1", "0.5493", "4.77"), ("1e-9", "0.00005", "0.005")),
}


def budget(r):
    return ((2*r).exp()-1)/2


def gap(r, name):
    """Eq. (9) along the optimum, before substituting the dense capacity."""
    gain = (2*r).exp()
    n = budget(r)
    modulation = n - (gain-1)**2/(4*gain)
    dense = (1+modulation*gain).ln()
    baseline = ((1+n)*(1+n).ln()-n*n.ln() if name == "thermal"
                else (1+2*n).ln())
    return dense-baseline


def crossing(name):
    equation, refs, limits = TARGETS[name]
    with localcontext() as ctx:
        ctx.prec = 50
        lo, hi = D("1.2").ln()/2, D(9).ln()/2
        if not gap(lo, name) < 0 < gap(hi, name):
            raise ArithmeticError("Positive crossing not bracketed")
        for _ in range(120):
            mid = (lo+hi)/2
            if gap(mid, name) < 0:
                lo = mid
            else:
                hi = mid
        r = (lo+hi)/2
        n = budget(r)
        scale = 20/D(10).ln()
        shown_r = r.quantize(D(refs[1]))
        back = budget(shown_r)
        # Eq. (17) states n=1 independently, before giving r.
        display = (back if equation == 14 else n, shown_r, scale*shown_r)
        rows = []
        for key, x, y, ref, tol in zip(("n", "r", "dB"), (n, r, scale*r),
                                       display, refs, limits):
            delta = x-D(ref)
            rows.append(dict(equation=equation, metric=key, paper=ref, actual=str(x),
                             delta=str(delta), tolerance=tol, passed=abs(delta)<=D(tol),
                             physical_print=str(x.quantize(D(ref))),
                             narrative_print=str(y.quantize(D(ref)))))
        sides = [gap((1+2*(n+offset)).ln()/2, name)
                 for offset in (D("-1e-5"), D("0"), D("1e-5"))]
        return dict(values=rows, n=float(n), gaps=list(map(str, sides)),
                    solved=sides[0]<0<sides[2] and abs(sides[1])<=D("1e-9"),
                    from_display_r=dict(n=str(back), dB=str(scale*shown_r),
                                        gap=str(gap(shown_r, name))))


def optimum(n, squeezed=False):
    """Optimize the scalar SNR factor shared by both Gaussian channels."""
    end = asinh(sqrt(n))

    def score(r):
        return max(0., n-sinh(r)**2)*exp(2*r)

    lo, hi = 0., end
    for _ in range(200):
        if hi-lo <= 1e-12:
            break
        a, b = (2*lo+hi)/3, (lo+2*hi)/3
        if score(a) < score(b):
            lo = a
        else:
            hi = b
    else:
        raise ArithmeticError("Optimization did not converge")
    r = max((0., (lo+hi)/2, end), key=score)
    return (log1p(4*score(r))/2 if squeezed else log1p(score(r))), r


def coherent(n):
    """Two quadratures. Two-node normal quadrature integrates the quadratic log ratio."""
    terms = []
    for x in (-1, 1):
        for noise in (-1, 1):
            y = sqrt(n)*x + noise
            conditional = exp(-noise**2/2)
            marginal = exp(-y*y/(2*(1+n)))/sqrt(1+n)
            terms.append(log(conditional/marginal))
    return 2*fsum(terms)/4


def grid(thermal_root):
    errors = dict.fromkeys(("dense", "thermal", "coherent", "squeezed", "r", "squeezed_r"), 0.)
    thresholds = dict(thermal=thermal_root, coherent=0., squeezed=1.)
    order = dict.fromkeys(thresholds, True)
    for i in range(201):
        n = i/20
        dense, r = optimum(n)
        sq, sr = optimum(n, True)
        probabilities = ((n/(1+n))**k/(1+n) for k in range(512))
        rates = dict(dense=dense, squeezed=sq, thermal=fsum(-p*log(p) for p in probabilities if p),
                     coherent=coherent(n), r=r, squeezed_r=sr)
        paper = dict(dense=log1p(n+n*n), squeezed=log1p(2*n), coherent=log1p(n),
                     thermal=log1p(n)+n*log1p(1/n) if n else 0.,
                     r=log1p(2*n)/2, squeezed_r=log1p(2*n)/2)
        for key in errors:
            errors[key] = max(errors[key], abs(rates[key]-paper[key]))
        for key, threshold in thresholds.items():
            diff = dense-rates[key]
            order[key] &= (abs(diff)<=1e-9 if n in (0., threshold) else diff*(n-threshold)>0)
    return dict(points=201, max_abs_delta=errors, order=order,
                passed=all(order.values()) and all(
                    v <= (1e-6 if k in ("r", "squeezed_r") else 1e-9)
                    for k, v in errors.items()))


def archived_optics():
    path = Path(__file__).resolve().parents[1]/"results/dense-coding-20261214/integrals.csv"
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    errors = []
    pairs = set()
    for row in rows:
        r, s = float(row["r"]), float(row["sigma2"])
        pairs.add((r, s))
        for key in ("integral", "optics", "paired", "phase_only", "swap_only"):
            sign = -1 if key.endswith("_only") else 1
            errors.append(abs(float(row[key])-log1p(s*exp(sign*2*r))))
    expected = {(r, s) for r in (0, .5, 1) for s in (.25, 1, 3)}
    return dict(cases=len(rows), max_abs_delta=max(errors),
                passed=len(rows)==9 and pairs==expected and all(e<=1e-9 for e in errors))


def asymptotes():
    points = []
    for r in (2, 4, 6, 8):
        n = exp(r)*sinh(r)
        dense = log1p((n-sinh(r)**2)*exp(2*r))
        thermal = log1p(n)+n*log1p(1/n)
        points.append(dict(r=r, dense=dense, thermal=thermal, ratio=dense/thermal))
    slopes = {k: (points[-1][k]-points[-2][k])/2 for k in ("dense", "thermal")}
    closer = all(abs(b["ratio"]-2)<abs(a["ratio"]-2) for a,b in zip(points, points[1:]))
    return dict(points=points, slopes=slopes,
                passed=closer and abs(slopes["dense"]-4)<.001 and abs(slopes["thermal"]-2)<.001)


def evaluate():
    roots = {k: crossing(k) for k in TARGETS}
    parts = dict(grid=grid(roots["thermal"]["n"]), archived_optics=archived_optics(),
                 asymptotes=asymptotes())
    checks = {k: v["passed"] for k,v in parts.items()}
    for name, root in roots.items():
        checks[name] = root["solved"] and all(row["passed"] for row in root["values"])
    return dict(source="10.1103/PhysRevA.61.042302", unit="nat/use", crossings=roots,
                **parts, checks=checks, paper_reproduced=all(checks.values()))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    path = parser.parse_args().output
    result = evaluate()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    rows = [row for root in result["crossings"].values() for row in root["values"]]
    with path.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
