"""Pointwise tests against the original curves, shared by the two models."""
import argparse
import csv
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from read_optics_curves import SHA256, extract, full_scale, write_csv

FOLDERS = {"boozer": "boozer-laser-20261215", "qnd": "qnd-optics-20261215"}
FILTERS = ("xi1", "xi2", "d1", "d2")
TABLE = {"conv": (1., 1.), "si": (.32, 1.), "vo": (.32, 10.), "sv": (.18, 3.2)}


def read_curves(path):
    groups = {}
    with path.open() as f:
        for fig, name, x, y in csv.reader(f):
            if fig != "figure":
                groups.setdefault(fig, {}).setdefault(name, []).append((float(x), float(y)))
    return groups


def qnd_value(model, fig, name, x):
    if fig == "4":
        return 1/x if name == "SQL" else model.fig4_curve(x, name)
    if fig == "10":
        return model.filters(x)[FILTERS.index(name)]
    if fig == "12":
        return model.universal(x)
    if fig == "13":
        return model.fig13_curve(x, float(name))
    if fig == "14":
        return 1/math.sqrt(x) if name == "SQL" else model.fig14_curve(x, float(name))
    raise ValueError(fig)


def qnd_checks(model, curves, out):
    rows = []
    for mode, ref in TABLE.items():
        mu, p = model.minimum(mode)
        rows.append((mode, ref[0], mu, mu-ref[0], ref[1], p, p-ref[1], model.noise(1, 1, mode),
                     abs(mu-ref[0]) <= .005 and abs(p-ref[1]) <= .05))
    write_csv(out/"table.csv", "mode paper_mu mu delta_mu paper_p p delta_p fixed_p1 pass", rows)
    zs = sorted({z for pairs in curves["10"].values() for z, _ in pairs})
    errors = [model.modpi_error(model.restored_angle(z, x), model.arccot(model.Kc(x, z/2)))
              for z in zs for x in np.geomspace(.1, 10, 101)]
    return dict(table_rows=len(rows), table_passed=sum(r[-1] for r in rows),
                phase_count=len(errors), max_angle_error_rad=max(errors),
                angle_passed=bool(max(errors) <= 1e-11))


def converged_state(model, i, f, kappa, pump=0., cavity=0.):
    kwargs = dict(kappa_mhz=kappa, pump_mhz=pump, cavity_mhz=cavity)
    a, b = (model.quantum(i, f, nmax=n, **kwargs) for n in (8, 10))
    change = max(abs(a[k]-b[k]) for k in model.METRICS)
    return a, change


def laser_grid(model, out):
    states, diagnostics = {}, []
    for number, f in [("7", 1.), ("8", 1/99)]:
        for i in model.I3_POINTS:
            for kappa in (4.2, 4.):
                a, change = converged_state(model, i, f, kappa)
                a["semiclassical"] = model.semiclassical_state(i, f, kappa_mhz=kappa)["normalized"]
                states[number, i, kappa] = a
                diagnostics.append((number, i, kappa, a["trace"], a["min_eigenvalue"], a["residual"],
                                    a["balance_residual"], a["hermiticity"], a["top_probability"], change))
    write_csv(out/"convergence.csv",
              "figure I3 kappa_MHz trace min_eigenvalue residual balance hermiticity top_probability max_change_8_10",
              diagnostics)
    change = max(row[-1] for row in diagnostics)
    return states, dict(max_change_8_10=change, convergence_passed=change <= 1e-6,
                        max_residual=max(row[5] for row in diagnostics))


def sensitivity(states, rows, out):
    """Post hoc checks, each changing just one assumption of Figs. 7 and 8."""
    results = []
    for fig, name, x, ref, value, _, _, limit, _ in rows:
        if ref is None:
            continue
        other = states[fig[0], x, 4.][name]
        rounded = value
        if name in ("normalized", "semiclassical"):
            f, n0 = (1., .013) if fig[0] == "7" else (1/99, .000131)
            rounded *= f/(2*(16/2.6)**2*n0)
        threshold = full_scale(fig)*limit
        results.append((fig, name, x, ref, other, other-ref, abs(other-ref) <= threshold,
                        rounded, rounded-ref, abs(rounded-ref) <= threshold))
    write_csv(out/"sensitivity.csv",
              "figure curve I3 paper kappa4 delta4 pass4 printed_n0 delta_printed pass_printed", results)
    return dict(count=len(results), kappa4_passed=sum(int(r[6]) for r in results),
                printed_n0_passed=sum(int(r[-1]) for r in results))


def detuning_scan(model, group, out):
    """Fig. 10 tests both linewidths with each detuning convention separately."""
    rows, stats = [], {}
    fig, axes = plt.subplots(1, 3, figsize=(12, 4), layout="constrained")
    cases = [("eq1", 4.2), ("eq1", 4.), ("co_shift", 4.2), ("co_shift", 4.)]
    for ax, (label, pairs) in zip(axes, group.items()):
        xs, ys = np.array(pairs).T
        ax.plot(xs, ys, lw=2, color="black", label="paper")
        for (mode, kappa), marker in zip(cases, ("o", "+", "s", "x")):
            key = f"{mode}_{kappa}"
            info = stats.setdefault(key, dict(count=0, passed=0, max_change_8_10=0., max_error=0.))
            values = []
            for x in range(-36, 37, 4):
                if not xs[0] <= x <= xs[-1]:
                    raise ValueError("Missing detuning data")
                ref = np.interp(x, xs, ys)
                a, change = converged_state(model, float(label), 1., kappa, x, 0 if mode == "eq1" else x)
                n = a["n"]
                error = abs(n-ref)/full_scale("10")
                rows.append((label, x, mode, kappa, ref, n, n-ref, error, error <= .02, change))
                values.append(n)
                info["count"] += 1
                info["passed"] += int(error <= .02)
                info["max_change_8_10"] = max(info["max_change_8_10"], change)
                info["max_error"] = max(info["max_error"], error)
            ax.plot(range(-36, 37, 4), values, marker, ms=5, mfc="none",
                    label=f"{'Eq. 1' if mode == 'eq1' else 'co-shift'}  {kappa} MHz")
        ax.set(title=f"$I_3$ = {label}", xlabel="Pump detuning (MHz)", ylabel="Mean photon number")
        ax.grid(alpha=.18)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncol=5)
    fig.suptitle("Boozer et al.   |   Fig. 10    Vacuum-Rabi splitting")
    fig.savefig(out/"detuning.png", dpi=160)
    plt.close(fig)
    write_csv(out/"detuning.csv",
              "I3 pump_MHz mode kappa_MHz paper n delta error pass max_change_8_10", rows)
    for item in stats.values():
        item["convergence_passed"] = item["max_change_8_10"] <= 1e-6
    return stats


def compare(paper, model, curves, out):
    laser = paper == "boozer"
    if laser:
        states, stats = laser_grid(model, out)
        stats["fig10"] = detuning_scan(model, curves["10"], out)
        curves = {k:v for k,v in curves.items() if k != "10"}
    else:
        stats = qnd_checks(model, curves, out)
    rows, panels = [], {}
    for fig, group in curves.items():
        info = panels[fig] = dict(passed=0, count=0, curves={})
        for name, pairs in group.items():
            xs, ys = np.array(pairs).T
            errors = []
            for x in (model.I3_POINTS if laser else xs):
                if laser:
                    value = states[fig[0], x, 4.2][name]
                    if not xs[0] <= x <= xs[-1]:
                        rows.append((fig, name, x, None, value, None, None, None, None))
                        continue
                    ref = np.interp(x, xs, ys)
                    scale, limit = full_scale(fig), .02
                else:
                    value = qnd_value(model, fig, name, x)
                    ref = ys[len(errors)]
                    scale, limit = (1., .02) if fig == "10" else (abs(ref), .03)
                error = abs(value-ref)/scale
                errors.append(error)
                passed = bool(error <= limit)
                rows.append((fig, name, x, ref, value, value-ref, error, limit, passed))
                info["count"] += 1
                info["passed"] += passed
            info["curves"][name] = dict(count=len(errors), passed=sum(int(v <= limit) for v in errors),
                                        max_error=max(errors))
    write_csv(out/"comparison.csv", "figure curve x paper simulation delta error tolerance pass", rows)
    if laser:
        stats["post_hoc"] = sensitivity(states, rows, out)
    stats.update(pdf_sha256=SHA256[paper], panels=panels, paper_reproduced=False,
                 point_count=sum(d["count"] for d in panels.values()),
                 points_passed=sum(d["passed"] for d in panels.values()))
    return stats, rows


def plot(paper, curves, stats, rows, out):
    laser = paper == "boozer"
    fig, axes = plt.subplots(2, 4 if laser else 3, figsize=(15 if laser else 12, 7),
                             layout="constrained")
    for ax, panel in zip(axes.flat, stats["panels"]):
        group = curves[panel]
        for j, (name, pairs) in enumerate(group.items()):
            xs, ys = np.array(pairs).T
            color = ["#176295", "#c34520", "#178668", "#79439b", "#a37707", "#505963"][j]
            ax.plot(xs, ys, lw=1.65, color=color, label=name, alpha=.85)
            points = [r for r in rows if r[:2] == (panel, name)]
            ax.scatter([r[2] for r in points], [r[4] for r in points], s=14, linewidths=.8,
                       facecolors="white", edgecolors=color, zorder=3)
        info = stats["panels"][panel]
        ax.set_title(f"Fig. {panel}    {info['passed']}/{info['count']} within tolerance", fontsize=10)
        if laser:
            ax.set_xlabel(r"$I_3$")
        else:
            ax.set_xscale("log")
            if panel != "10":
                ax.set_yscale("log")
            ax.set_xlabel({"10": "z", "12": r"$\Omega_*/\sigma$"}.get(panel, r"$\Omega/\gamma$"))
        ax.grid(alpha=.18)
        ax.legend(fontsize=8, ncol=2, framealpha=.9, loc="best")
    if not laser:
        ax = axes.flat[-1]
        ax.axis("off")
        with (out/"table.csv").open() as f:
            table = [[r["mode"]]+[f"{float(r[k]):.4f}" for k in ("paper_mu","mu","paper_p","p")]
                     for r in csv.DictReader(f)]
        ax.table(cellText=table, colLabels=["mode", "paper μ", "sim μ", "paper p", "sim p"],
                 cellLoc="center", bbox=(0, .15, 1, .65))
        ax.set_title("Table II    Minimum and required power", fontsize=10)
    title = "Boozer et al.   |   Four-level laser" if laser else "Kimble et al.   |   QND interferometers"
    fig.suptitle(title + "      /      Lines: paper     Circles: simulation", fontsize=14)
    fig.savefig(out/"comparison.png", dpi=160)
    plt.close(fig)


def main(paper, model):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--pdf", type=Path, help="Rebuild the reference from the original arXiv PDF")
    args = parser.parse_args()
    out = args.output.parent
    out.mkdir(parents=True, exist_ok=True)
    path = Path(__file__).resolve().parents[1]/"results"/FOLDERS[paper]/"reference.csv"
    if args.pdf:
        path = out/"reference.csv"
        write_csv(path, "figure curve x paper", list(extract(paper, args.pdf)))
    curves = read_curves(path)
    stats, rows = compare(paper, model, curves, out)
    plot(paper, curves, stats, rows, out)
    args.output.write_text(json.dumps(stats, indent=2, allow_nan=False)+"\n")
    print(paper, stats["points_passed"], "/", stats["point_count"])
