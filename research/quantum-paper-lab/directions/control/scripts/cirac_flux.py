"""Independent standard-library generator and probability-flux audit of Cirac Fig. 3."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/cirac-loss-1997-20261214/comparison.csv"
TOL = 34.015762 / (2 * 8452)
MODES = ("printed", "diagonal", "conjugate")


def pulse(t):
    if t >= 0:
        return 1.
    z = -t
    c, v = math.cos(math.sqrt(3)*z/2), math.sin(math.sqrt(3)*z/2)/math.sqrt(3)
    a = math.exp(-z/2)*(c-v)/2
    b = -math.exp(-z/2)*(c+v)/math.sqrt(2)
    return -(math.sqrt(2)*b+a)/math.sqrt(1-a*a-b*b)


def coefficients(gamma, mode):
    if mode not in MODES:
        raise ValueError(mode)
    c = 1/(1+1j*gamma*(.5 if mode == "printed" else 1))
    f, r = {"printed": (c, c), "diagonal": (1, 1),
            "conjugate": (c, c.conjugate())}[mode]
    return c, f, r


def node(a, b, u, c, f, r):
    shift = 1j*(c-1)
    return -u*f*b-shift*u*u*a/2, u*r*a-2*shift*b


def channel_flux(a, b, u, c, mode):
    d = -c.imag
    if mode == "printed":
        return 2*d*abs(u*a/math.sqrt(2)-1j*math.sqrt(2)*b)**2
    return d*u*u*abs(a)**2+4*d*abs(b)**2


def rhs(t, y, x, gamma, mode):
    c, f, r = coefficients(gamma, mode)
    u, v = pulse(t), pulse(-t)
    a, z, b, w = y[:4]
    da, db = node(a, b, u, c, f, r)
    dz, dw = node(z, w, v, c, f, r)
    out = 2*abs(b+w)**2
    cavity = 2*x*(abs(b)**2+abs(w)**2)
    spontaneous = channel_flux(a, b, u, c, mode)+channel_flux(z, w, v, c, mode)
    # The old printed jump expression is intentionally also accumulated.
    legacy = channel_flux(a, b, u, c, "printed")+channel_flux(z, w, v, c, "printed")
    return (da, dz, db-(1+x)*b, dw-(1+x)*w-2*b,
            out, cavity, spontaneous, legacy)


def integrate(x, gamma, mode, h=.005, window=40):
    y = [1+0j, 0j, 0j, 0j, 0., 0., 0., 0.]
    n = round(2*window/h)
    h = 2*window/n
    max_balance = 0.
    for k in range(n):
        t = -window+k*h
        k1 = rhs(t, y, x, gamma, mode)
        k2 = rhs(t+h/2, [a+h*b/2 for a, b in zip(y, k1)], x, gamma, mode)
        k3 = rhs(t+h/2, [a+h*b/2 for a, b in zip(y, k2)], x, gamma, mode)
        k4 = rhs(t+h, [a+h*b for a, b in zip(y, k3)], x, gamma, mode)
        y = [a+h*(b+2*c+2*d+e)/6 for a, b, c, d, e in zip(y, k1, k2, k3, k4)]
        max_balance = max(max_balance, abs(sum(abs(a)**2 for a in y[:4])+sum(y[4:7])-1))
    return y, max_balance


def overlap(y):
    return abs(1+y[1])**2/4


def run():
    with SOURCE.open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 150:
        raise ValueError("expected all 150 points")
    keys = {"printed": "equal_overlap", "diagonal": "double_gamma_overlap_diagonal",
            "conjugate": "double_gamma_overlap_conjugate"}
    summary = {}
    for mode, key in keys.items():
        errors = [abs(float(r[key])-float(r["paper"])) for r in rows]
        summary[mode] = dict(points=150, within=sum(e <= TOL for e in errors),
                             max_abs=max(errors), mean_abs=sum(errors)/150)
    fixed = []
    for mode in MODES:
        for gamma in (0., .01, .05):
            for x in (0., .5):
                y, balance = integrate(x, gamma, mode)
                coarse, _ = integrate(x, gamma, mode, h=.01)
                old = next(r for r in rows if float(r["gamma"]) == gamma and float(r["kappa_extra"]) == x)
                paper = float(old["paper"])
                window_delta = None
                if mode == "printed":
                    wide, _ = integrate(x, gamma, mode, window=60)
                    window_delta = abs(abs(wide[1])**2-abs(y[1])**2)
                fixed.append(dict(mode=mode, gamma=gamma, kappa_extra=x, paper=paper,
                    probability=abs(y[1])**2, probability_delta=abs(y[1])**2-paper,
                    equal_overlap=overlap(y), overlap_delta=overlap(y)-paper,
                    old_overlap=float(old[keys[mode]]),
                    old_delta=overlap(y)-float(old[keys[mode]]),
                    output=y[4], cavity=y[5], spontaneous=y[6],
                    max_balance=balance,
                    legacy_balance=sum(abs(a)**2 for a in y[:4])+y[4]+y[5]+y[7]-1,
                    step_delta=max(abs(a-b) for a, b in zip(y, coarse)),
                    window_delta=window_delta))
    return dict(tolerance=TOL, physical_tolerance=1e-8,
        source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        archived_150_points=summary, fixed_points=fixed,
        max_balance=max(r["max_balance"] for r in fixed),
        max_step_delta=max(r["step_delta"] for r in fixed),
        max_old_delta=max(abs(r["old_delta"]) for r in fixed),
        paper_reproduced=False), fixed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    metrics, rows = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    with args.output.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
