#!/usr/bin/env python3
"""Pump, classical gain and fidelity in Zhang et al., quant-ph/0207076v1."""
import argparse
import bisect
import csv
from dataclasses import replace
import math
from pathlib import Path

from opo_spectrum import checked, comparison, quadratures, save, write_table
from zhang_curves import rescale
from zhang_teleport import Optics, decibels, fidelity, linear, victor_variance

REFERENCE = Path(__file__).resolve().parents[1] / "results/zhang-pump-20261214/vertices.csv"
DIGEST = "574b16c18784cfd0ef5325ece025e61a0d9f993134275256213a13a99800f3df"
SOURCES = {
    7: ("fig07_loss.eps", "8594f9d54a7b66864a3f7830272435ceba6e56e845d89ebf05099271bf116c30"),
    8: ("fig08_gain.eps", "4bbb33fb8f63f17f7895fa12ffc016dc027715e85604c240fe4b325d1d11756d"),
    10: ("fig10_squeez_pump.eps", "d63d77f9cac2e055e18714efcdf7997ab8ea58de2813e0f78458e7e84962ef07"),
    15: ("fig15_victor_change_gain.eps", "92ac8e1e7eb284113aa3f5135783b29f7a5b6c3e9edd6ddf77f2ba7699316015"),
    18: ("fig18_Vic_pump.eps", "aa6f0b8089721807f3647996a64d5a32967591a4273dafa9b46dfde1d66f1d0e"),
    19: ("fig19_Fidelity_pump.eps", "a372946af4057911f55add2e80c960016ab6dcb22ca800d915a1acf0a75565c3"),
}
AXES = {
    7: ((52.63, 368, 0, 160), (167.75, 11.13, 0, .025)),
    8: ((63.50, 368, 20, 160), (147.25, 11.13, 20, 140)),
    10: ((52.63, 343.75, 0, 120), (198.75, 11.13, -6, 14)),
    15: ((77.75, 337.38, -6, 6), (239.75, 15.63, 0, 40)),
    18: ((41.63, 368, 0, 80), (167.75, 11.13, 0, 5)),
    19: ((58.13, 368, 0, 60), (187.75, 11.13, .48, .72)),
}
# File line numbers (inclusive), spacing, vertical marker radius.
PATHS = {
    7: [("loss", 625, 661, 3, 0)],
    8: [("measured", 625, 655, 5, 3), ("gain", 662, 694, 1, 0)],
    10: [("observed_a", 728, 749, 3, 0), ("observed_s", 810, 859, 7, 2.5),
         ("anti", 868, 875, 1, 0), ("squeezed", 880, 887, 1, 0)],
    15: [("24.8", 867, 914, 1, 0), ("14.8", 919, 966, 1, 0),
         ("0", 971, 1018, 1, 0), ("classical", 1024, 1038, 1, 0),
         ("7", 1044, 1088, 1, 0)],
    18: [("victor", 601, 607, 1, 0)],
    19: [("circle", 643, 648, 1, 0), ("square", 674, 680, 1, 0),
         ("triangle", 709, 715, 1, 0)],
}


def extract(folder):
    rows = []
    for fig, (file, digest) in SOURCES.items():
        lines = checked(folder / file, digest)
        for name, start, end, stride, radius in PATHS[fig]:
            for n in range(start, end+1, stride):
                parts = lines[n-1].removeprefix("newpath ").split()
                x, y = map(float, parts[:2])
                if fig == 7:
                    x, y = (x+float(parts[2]))/2, (y+float(parts[3]))/2
                rows.append(dict(figure=fig, name=name, line=n, eps_x=x, eps_y=y+radius))
    return rows


def coordinates(rows):
    data = {}
    for r in rows:
        fig = int(r["figure"])
        x, y = AXES[fig]
        data.setdefault((fig, r["name"]), []).append(
            (rescale(float(r["eps_x"]), x), rescale(float(r["eps_y"]), y)))
    return {key: sorted(points) for key, points in data.items()}


def interpolate(points, x):
    index = max(1, min(bisect.bisect_left(points, (x,)), len(points)-1))
    (a, first), (b, last) = points[index-1:index+1]
    return rescale(x, (a, b, first, last))


def normalized(power_mw, loss, nonlinearity):
    threshold_w = (.10+loss)**2 / (4*nonlinearity)
    x = math.sqrt(.001*power_mw/threshold_w)
    if x >= 1:
        raise ValueError("outside the subthreshold model")
    return x


def pump_db(power_mw, loss, variable):
    x = normalized(power_mw, loss, .019)
    ratio = (4*math.pi*1.475e6*.48/(299792458*(.10+loss)) if variable else 1.475/5.4)
    eta = .988*.990**2*.943*.10/(.10+loss)
    return tuple(map(decibels, quadratures(x, eta, ratio)))


def signal_db(gain_db, input_db, before_detection=False):
    optics = Optics(xi2=.994, xi3=.994, xi4=.985, xi5=.985)
    gain = 10**(gain_db/20)
    if before_detection:
        gain *= optics.xi5*math.sqrt(optics.alpha_v)
    return decibels(victor_variance(1, 1, optics, gain) + gain**2*(linear(input_db)-1))


def predict_fidelity(pair, xi, bob):
    optics = replace(Optics(), xi5=1, alpha_v=1) if bob else Optics()
    s, a = [1 + (linear(db)-1)*.985**2/(xi**2*.988) for db in pair]
    v = victor_variance(s, a, optics)
    return fidelity(v, v)


def by_power(points):
    values = {round(x): y for x, y in points}
    if len(values) != len(points):
        raise ValueError("ambiguous power match")
    return values


def compare(data):
    losses = data[7, "loss"]
    measured = by_power(data[18, "victor"])
    inputs = {"square": ("observed_s", "observed_a"), "triangle": ("squeezed", "anti")}
    pairs = {key: [by_power(data[10, label]) for label in labels]
             for key, labels in inputs.items()}
    rows = []
    for (fig, name), points in data.items():
        if fig in (7, 18) or name in ("measured", "observed_s", "observed_a"):
            continue
        a, b, low, high = AXES[fig][1]
        tol = abs((high-low)/(b-a)) * (3 if fig == 19 else .5)
        for x, y in points:
            series = f"{fig}_{name}"
            loss = extrapolated = ""
            if fig in (8, 10):
                loss = interpolate(losses, x)
                extrapolated = x > losses[-1][0]
            if fig == 8:
                if math.isclose(y, high):
                    series += "_clipped"
                predictions = {str(e): (1-normalized(x, loss, e))**-2 for e in (.021, .019)}
            elif fig == 10:
                predictions = {key: pump_db(x, loss, variable)[int(name == "anti")]
                               for key, variable in (("HWHM", False), ("length", True))}
            elif fig == 15:
                predictions = {"balanced": decibels(3) if name == "classical"
                               else signal_db(x, float(name))}
                if name != "classical":
                    predictions["before_detection"] = signal_db(x, float(name), True)
            elif name == "circle":
                variance = linear(measured[round(x)])
                predictions = {"offline": fidelity(variance, variance)}
            else:
                pair = [v[round(x)] if round(x) else 0. for v in pairs[name]]
                predictions = {f"{port}-{xi}": predict_fidelity(pair, xi, port == "Bob")
                               for xi in (.972, .990) for port in ("Bob", "Victor")}
            for key, value in predictions.items():
                rows.append(comparison(series, key, x, y, value, tol,
                                       loss=loss, extrapolated=extrapolated))
    return rows


def plot(rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.6), layout="constrained")
    for ax, no, title, unit in zip(axes.flat, (8, 10, 15, 19),
            ("Gain (paper clipped at 140)", "Quadrature noise", "Victor power", "Fidelity"),
            ("Gain", "Noise (dB)", "Power (dB)", "Fidelity")):
        subset = [r for r in rows if r["series"].startswith(f"{no}_") and
                  r["model"] in ("0.021", "HWHM", "balanced", "Bob-0.972", "offline")]
        for i, key in enumerate(dict.fromkeys(r["series"].replace("_clipped", "") for r in subset)):
            group = [r for r in subset if r["series"].replace("_clipped", "") == key]
            x = [r["x"] for r in group]
            ax.plot(x, [r["calculated"] for r in group], color=f"C{i}", label=key.split("_")[1])
            if no == 15 and key != "15_classical":
                alt = [r for r in rows if r["series"] == key and r["model"] == "before_detection"]
                ax.plot(x, [r["calculated"] for r in alt], "--", color="0.25", lw=1,
                        label="Before detection" if i == 0 else None)
            ax.scatter(x, [r["paper"] for r in group], s=16, facecolors="none",
                       edgecolors="black", lw=.7, zorder=3, label="Paper" if i == 0 else None)
        ax.set(title=f"Fig. {no}   {title}", ylabel=unit,
               xlabel="Power gain (dB)" if no == 15 else "Pump (mW)")
        ax.grid(alpha=.18)
        ax.legend(fontsize=8, ncol=2, frameon=False)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="unpacked arXiv v1 source")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.source:
        vertices = extract(args.source)
        write_table(args.output.with_name("vertices.csv"), vertices)
    else:
        vertices = list(csv.DictReader(checked(REFERENCE, DIGEST)))
    rows = compare(coordinates(vertices))
    save(args.output, rows, source="quant-ph/0207076v1", figures=[8, 10, 15, 19],
         primary=["0.021", "HWHM", "balanced", "Bob-0.972"], offline=["19_circle"])
    plot(rows, args.output.with_name("pump.png"))


if __name__ == "__main__":
    main()
