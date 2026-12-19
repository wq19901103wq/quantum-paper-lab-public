"""Independent loss at every Zhang Fig. 10 pump, plus Fig. 7 forward controls."""
import argparse
import csv
import json
from math import pi, sqrt
from pathlib import Path

from zhang_loss import B, C, T, interp, load, spectrum, tolerance
from zhang_transfer import VICTOR, at_port, decibels, linear

H = 4*pi*1.475e6*.48/299792458


def bounds(p, s, a, e):
    """Return raw b² and (bq)² ranges before imposing nonnegativity."""
    k = 2*sqrt(e*p/1000)
    ends = []
    q_min = float("inf")
    for d in (tolerance(10), -tolerance(10)):
        u, v = 1-linear(s+d), linear(a+d)-1
        q = C*T*(1/u-1/v)
        if not (q > max(k, T) and 0 < u < v):
            raise ValueError("rectangle crosses a physical boundary")
        q_min = min(q_min, q)
        h2 = 4*C*T*k/v - (q-k)**2
        ends.append((h2/q**2, h2))
    # h² increases with anti reciprocal and decreases with squeezed reciprocal.
    # For b² this also needs q*k+h² > 0, including negative raw endpoints.
    if q_min*k + ends[0][1] <= 0:
        raise ValueError("nonmonotone reciprocal interval")
    return tuple(zip(*ends))


def constraints(pairs, e):
    intervals = [bounds(p, s, a, e) for p, s, a in pairs]
    result = {}
    for i, (name, candidates) in enumerate((
            ("b2", {"HWHM": B**2, "FWHM": (B/2)**2}),
            ("h2", {"length": H**2}))):
        ranges = [entry[i] for entry in intervals]
        result[name] = dict(common=[max(0, max(lo for lo, hi in ranges)),
                                    min(hi for lo, hi in ranges)],
                            ranges=ranges, excluded_mw={
                                label: [p for (p, _, _), (lo, hi) in zip(pairs, ranges)
                                        if not lo <= value <= hi]
                                for label, value in candidates.items()})
    return result


def score(fig, points):
    p, ref, model = max(points, key=lambda r: abs(r[2]-r[1]))
    return dict(passed=sum(abs(y-z) <= tolerance(fig) for _, y, z in points),
                total=len(points), worst_mw=p, paper=ref, model=model, delta=model-ref,
                points=points)


def forward(data, pairs, e, twice):
    def loss(p):
        value = interp(data[7, "loss"], p, extrapolate=True)
        return 1-(1-value)**2 if twice else value

    def gain(p):
        x = 2*sqrt(e*p/1000)/(T+loss(p))
        if x >= 1:
            raise ValueError("above threshold")
        return (1-x)**-2

    gains = data[8, "gain"]
    result = dict(gain=score(8, [(p, g, gain(p)) for p, g in gains[:-1]]),
                  clipped=[*gains[-1], gain(gains[-1][0])])
    for name, b in (("HWHM", B), ("FWHM", B/2), ("length", None)):
        spectra = {round(p): spectrum(p, loss(p), e, b or H/(T+loss(p)))
                   for p, _, _ in pairs}
        spectra[0] = (1., 1.)
        result[name] = {
            label: score(10, [(p, row[i], decibels(spectra[round(p)][i]))
                              for p, *row in pairs])
            for i, label in enumerate(("squeezed", "anti"))}
        result[name]["triangle"] = score(19, [
            (p, f, at_port(spectra[round(p)], VICTOR, 1.))
            for p, f in data[19, "triangle"]])
    return result


def calculate():
    data = load()
    pairs = []
    for (p, s), (r, a) in zip(data[10, "squeezed"], data[10, "anti"], strict=True):
        if p != r:
            raise ValueError("mismatched pump coordinates")
        pairs.append((p, s, a))
    if (len(pairs) != 8 or len({round(p) for p, _, _ in pairs}) != 8
            or len(data[8, "gain"]) != 33 or len(data[7, "loss"]) != 13
            or len(data[19, "triangle"]) != 7):
        raise ValueError("unexpected EPS points")
    return dict(paper_reproduced=False, pump_mw=[p for p, _, _ in pairs],
                b2=B**2, fwhm_b2=(B/2)**2, h2=H**2,
                extrapolated_gain_mw=[p for p, _ in data[8, "gain"]
                                      if p > data[7, "loss"][-1][0]],
                models={str(e): dict(independent=constraints(pairs, e),
                                     fig7=forward(data, pairs, e, False),
                                     doubled=forward(data, pairs, e, True))
                        for e in (.019, .021)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    path = parser.parse_args().output
    metrics = calculate()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["E_per_W", "loss", "width", "figure", "series", "pump_mW",
                    "paper", "model", "delta", "tolerance", "passed"])
        for e, models in metrics["models"].items():
            for loss in ("fig7", "doubled"):
                column = models[loss]
                for width in ("HWHM", "FWHM", "length", "none"):
                    series = column[width] if width != "none" else {"gain": column["gain"]}
                    for name, result in series.items():
                        fig = {"triangle": 19, "gain": 8}.get(name, 10)
                        tol = tolerance(fig)
                        for p, y, z in result.pop("points"):
                            w.writerow([e, loss, width, fig, name, p, y, z, z-y, tol, abs(z-y) <= tol])
    path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False)+"\n",
                    encoding="utf-8")
