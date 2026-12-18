"""Takeno quant-ph/0702139v1. SI rates, degrees, shot-noise variances."""
import argparse
import cmath
import csv
import hashlib
import json
import math
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "results/takeno-opo-20261214/vertices.csv"
SHA = "d1f43e4e63f7df248ee22c7dbce87a5138058631571d3577efae0e021867dda3"
T, RT, F = .123, .5 / 299792458, 1e6
DET, N = .998 * .988**2 * .99, 10**(-21.7 / 10)
DU, LU = 32 / 1693, .01 / (165.445 - 2.70557)
OMEGA = math.tau * F


def db(v):
    return 10 * math.log10(v)


def fit(x):
    return .00249 + .00222 * x


def bisect(fn, lo, hi):
    """Increasing through zero."""
    if not fn(lo) <= 0 <= fn(hi):
        raise ValueError("unbracketed")
    for _ in range(55):
        mid = (lo + hi) / 2
        if fn(mid) < 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def passive(loss):
    r = math.sqrt((1 - T) * (1 - loss))

    def power(f):
        field = 0j
        step = r * cmath.exp(-1j * math.tau * f * RT)
        for _ in range(640):
            field = 1 + field * step
        return abs(field * (1 - r))**2

    half = bisect(lambda f: .5 - power(f), 0, .5 / RT)
    gamma = (T + loss) / RT
    return dict(roundtrip_s=RT, gamma=gamma, field_rate=gamma / 2,
                hwhm_Hz=gamma / (2 * math.tau), fwhm_Hz=gamma / math.tau,
                discrete_hwhm_Hz=half, discrete_power=power(half),
                discrete_energy_rate=-2 * math.log(r) / RT)


def response(rate, omega, steps):
    if not steps:
        return 1 / (rate + 1j * omega)
    # y' = drive - rate*y. One step with drive starting at 1.
    # Enforce y(h) = exp(i*omega*h)*y(0), even for a neutral pole.
    if omega != OMEGA:
        raise ValueError("time stepping uses the physical drive period")
    h = 1 / (steps * F)
    mid = cmath.exp(1j * math.pi / steps)
    end = mid * mid

    def advance(y):
        a = 1 - rate * y
        b = mid - rate * (y + h * a / 2)
        c = mid - rate * (y + h * b / 2)
        d = end - rate * (y + h * c)
        return y + h * (a + 2*b + 2*c + d) / 6

    forced = advance(0)
    return forced / (end - (advance(1) - forced))


def gaussian_leakage(t):
    """E[sin²(phi)] for zero-mean normal phi with standard deviation t radians."""
    return -.5 * math.expm1(-2*t*t)


def spectrum(x, angle, loss, omega=OMEGA, noise=N, steps=0, gaussian=False):
    external, internal = T / RT, loss / RT
    pole = (external + internal) / 2
    variances = []
    for factor in (1+x, 1-x):
        chi = response(pole * factor, omega, steps)
        v = abs(1 - external * chi)**2 + external * internal * abs(chi)**2
        variances.append(1 + DET * (v - 1))
    s, a = variances
    t = math.radians(angle)
    shift = (a - s) * (gaussian_leakage(t) if gaussian else math.sin(t)**2)
    return tuple(db((v + noise) / (1 + noise)) for v in (s + shift, a - shift))


def fixed(angle, loss, omega):
    t = math.tan(math.radians(abs(angle)))
    k = (1 + t) / (1 - t)
    b = 2 * omega * RT / (T + loss)
    return min(1., k - math.sqrt(max(0., k*k - 1 - b*b)))


def minimum(fn):
    # Bracket every sampled trough, refine, include both boundaries.
    grid = [i / 128 for i in range(129)]
    values = list(map(fn, grid))
    candidates = [0., 1.]
    for i, value in enumerate(values):
        left, right = max(0, i-1), min(128, i+1)
        if values[left] >= value <= values[right]:
            lo, hi = grid[left], grid[right]
            for _ in range(60):
                a, b = (2*lo + hi)/3, (lo + 2*hi)/3
                if fn(a) < fn(b):
                    hi = b
                else:
                    lo = a
            candidates.append((lo + hi)/2)
    return min(candidates, key=fn)


def path(angle, omega):
    return minimum(lambda x: spectrum(x, angle, fit(x), omega)[0])


def offline():
    s, a = [(1+N)*10**(y/10)-N for y in (-9.01, 15.12)]
    q = math.sin(math.radians(1.5))**2
    leak = (a-s)*q/(1-2*q)
    u, v = 1-s+leak, a+leak-1
    return [("correct_s", -9.22, db(s), .15), ("correct_a", 15.15, db(a), .14),
            ("unmix_s", -10.12, db(1-u), .18), ("unmix_a", 15.15, db(1+v), .14),
            ("loss", .0709, 1-u*v/(v-u), .0045),
            ("device", .0645, 1-DET*T/(T+.0038), None)]


def run(output):
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != SHA:
        raise ValueError("unexpected EPS vertices")
    output.parent.mkdir(parents=True, exist_ok=True)
    with SOURCE.open() as f, output.with_name("comparison.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow("model series line angle loss pump paper value delta tolerance pass uncertainty within".split())
        metrics = compare(csv.DictReader(f), writer)
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n")
    return metrics


def compare(vertices, writer):
    groups = {}
    metrics = dict(source_sha256=SHA, passive=passive(.0038), groups=groups, paper_reproduced=False,
                   rk4_max_db=0., gain_x=1-1/math.sqrt(18.7), caption_gain=(1-math.sqrt(100/180))**-2)

    def add(model, series, paper, value, tol, angle="", loss="", x="", line="", error=None):
        delta = value - paper
        ok = delta < 0 if tol == "<" else abs(delta) <= tol
        writer.writerow([model, series, line, angle, loss, x, paper, value, delta, tol, ok,
                         error, None if error is None else abs(delta) <= error])
        group = "levels" if series.startswith("level_") else series
        g = groups.setdefault(model + "/" + group, dict(n=0, passed=0))
        g["n"] += 1
        g["passed"] += ok
        if "delta" not in g or abs(delta) > abs(g["delta"]):
            g.update(line=line, paper=paper, value=value, delta=delta, tolerance=tol,
                     angle=angle, loss=loss, pump=x)

    modes = [("printed", F), ("physical", OMEGA)]
    # Aoki et al., quant-ph/0511239v1, Eq. (4). Their cavity, not Takeno's.
    for model, frequency in modes:
        add(model, "aoki_omega", .028, frequency * .214 / (299792458 * (.15 + .011)), .0005)
    for row in vertices:
        name, line = row["series"], row["line"]
        px, py = float(row["eps_x"]), float(row["eps_y"])
        for model, w in modes:
            if name.startswith(("level_", "ridge")):
                angle = (px-35.812)*5/(221.844-35.812)
                loss = (165.445-py)*LU
                if name == "ridge":
                    label = "ridge" if angle >= 0 else "outside"
                    l0 = bisect(lambda l: l-fit(fixed(angle, l, w)), 0, .01)
                    add(model, label, loss, l0, .336*LU, angle, l0, fixed(angle, l0, w), line)
                    x = path(angle, w)
                    add(model+"_path", label, loss, fit(x), .336*LU, angle, fit(x), x, line)
                else:
                    x = fixed(angle, loss, w)
                    add(model, name, float(name[6:]), spectrum(x, angle, loss, w)[0],
                        .125, angle, loss, x, line)
                continue
            paper = -10 + (1968-py)*DU
            branch = int(name.endswith("_a"))
            if name.startswith("100_"):
                for suffix, x in [("", math.sqrt(100/180)), ("_gain", metrics["gain_x"])]:
                    add(model+suffix, name, paper, spectrum(x, 1.5, .0038, w)[branch],
                        14*DU, 1.5, .0038, x, line)
                continue
            x, angle = (px-606)/2308, float(name.split("_")[0])
            if w == OMEGA:
                add("gaussian", name, paper, spectrum(x, angle, fit(x), gaussian=True)[branch],
                    2.5*DU, angle, fit(x), x, line)
            for suffix, noise in [("", N), ("_quiet", 0)]:
                y = spectrum(x, angle, fit(x), w, noise)[branch]
                if w == OMEGA and noise:
                    numeric = spectrum(x, angle, fit(x), steps=1024)[branch]
                    metrics["rk4_max_db"] = max(metrics["rk4_max_db"], abs(y-numeric))
                    y = numeric
                add(model+suffix, name, paper, y, 2.5*DU, angle, fit(x), x, line)

    for model, w in modes:
        for angle, bound in [(1.5, -9), (0, -10)]:
            x = fixed(angle, .0038, w)
            add(model, "star" if angle else "zero", bound, spectrum(x, angle, .0038, w)[0],
                "<", angle, .0038, x)
        for angle in (1.5, 3.9):
            x = path(angle, w)
            metrics[f"{model}_path_{angle}"] = dict(x=x, loss=fit(x), db=spectrum(x, angle, fit(x), w)[0],
                                                     db_at_082=spectrum(.82, angle, fit(.82), w)[0])
    for angle, ref in [(3.9, -8.66), (1.5, -12.81)]:
        t = math.radians(angle)
        q = gaussian_leakage(t)
        add("gaussian", str(angle), ref, db(2*math.sqrt(q*(1-q))), .005, angle, 0)
        for model, b, small in [("ideal", 0., False), ("sideband", 2*OMEGA*RT/T, False),
                                ("small", 0., True)]:
            def mixed(x):
                v = ((1-x)**2+b*b)/((1+x)**2+b*b)
                if not v:
                    return math.inf
                return v+t*t/v if small else v*math.cos(t)**2+math.sin(t)**2/v
            x = minimum(mixed)
            y = db(mixed(x))
            if abs(y-db(2*t if small else math.sin(2*t))) >= 1e-12:
                raise ArithmeticError("ideal minimum")
            add(model, str(angle), ref, y, .005, angle, 0, x)
    for key, ref, y, error in offline():
        add("offline", key, ref, y, .00005 if ref < 1 and ref > 0 else .005, error=error)
    if metrics["rk4_max_db"] >= 1e-6:
        raise ArithmeticError("sideband integration")
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
