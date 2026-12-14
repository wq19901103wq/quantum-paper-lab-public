#!/usr/bin/env python3
"""Compare Zhang et al. PRA 67, 033802, Figs. 2–5 against arXiv v1 EPS vertices."""
import argparse
import csv
from dataclasses import replace
import hashlib
import json
import math
from pathlib import Path
import re

from zhang_teleport import FIGURES, IDEAL, Optics, decibels, evaluate, linear

REFERENCE = Path(__file__).resolve().parents[1] / "results/zhang-curves-20261214/vertices.csv"
VERTICES_SHA256 = "e25dc0cc8188b8fb25d15e393515fedc57405a139339c2e2877a6220cf3e3a26"
SPLITTER = replace(IDEAL, reflectivity=.99)
DIAGNOSTIC = ((2, "Victor ideal"), (3, "Ideal"))
SOURCES = {
    2: ("fig02_Vic_A1.eps", "2f257ae03be0e11a6b34690d9cbd1c2d1caba76f58b502835b0cf970f8fc3746"),
    3: ("fig03_Fidelity_squeezing.eps", "1c2896d916838b883985d853d43f10848fb827a6f5f57d24ab8834a7bc79f43a"),
    4: ("fig04_Fidelity_visibility.eps", "bacf703faa1f218991f6f1f5c1e9020486d78181c9bfe94d56a6c9d2f479520f"),
    5: ("fig05_QT_phases.eps", "f60828566af46ed689606b13c6c30a42217bbecadfbaa38cb7eff0be6f1ee427"),
}
# Outermost labelled ticks (EPS start, EPS end, physical start, physical end).
AXES = {
    2: ((38.63, 371., 0., 10.), (170.75, 11.13, 0., 5.)),
    3: ((49.63, 371., 0., 10.), (163.50, 18.38, .5, .9)),
    4: ((55.13, 371., .9, 1.), (197.37, 11.13, .45, .80)),
    5: ((87., 338.5, -4., 4.), (169.75, 11.13, 2.95, 3.30)),
}
CURVES = {
    2: ("Victor nonideal", "Alice nonideal", "Victor ideal", "Alice ideal"),
    3: ("Nonideal", "Ideal"),
    4: ("0 dB", "2 dB", "3 dB", "4 dB", "5 dB"),
    5: ("0°", "2°", "4°", "6°"),
}


def read_vertices(path=REFERENCE):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != VERTICES_SHA256:
        raise ValueError("Unexpected EPS coordinate archive")
    return list(csv.reader(raw.decode("utf-8").splitlines()))[1:]


def extract_eps(directory):
    """Read numeric coordinates only. Never execute PostScript."""
    for fig, (name, digest) in SOURCES.items():
        raw = (directory / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"Expected the quant-ph/0207076v1 version of {name}")
        paths = []
        for line in raw.decode("latin1").splitlines():
            match = re.fullmatch(r"(?:newpath )?([\d.]+) ([\d.]+) ([ML])", line)
            if not match:
                continue
            x, y, command = match.groups()
            if command == "M":
                if paths and paths[-1][-1] == (x, y):
                    continue  # mstroke, then a repeated starting point
                paths.append([])
            paths[-1].append((x, y))
        if len(paths) != len(CURVES[fig]):
            raise ValueError(f"Unexpected path count in {name}")
        for label, points in zip(CURVES[fig], paths):
            for x, y in points:
                yield fig, label, x, y


def rescale(position, axis):
    start, stop, low, high = axis
    return low + (position - start) / (stop - start) * (high - low)


def phase_noise(angle, rms_degrees):
    """Eqs. (13)–(14), ideal optics and only the EPR lock fluctuating."""
    s, a = linear(-3), linear(7)
    vp = 1 + 2*s
    vx = vp + 2*math.radians(rms_degrees)**2*(a - s)
    return decibels(vx*math.cos(angle)**2 + vp*math.sin(angle)**2)


def predict(fig, label, x, ideal=IDEAL):
    if fig == 5:
        return phase_noise(x, int(label[:-1]))
    if fig == 4:
        db = int(label.split()[0])
        return evaluate(-db, db, Optics(x, x, x, x, x))["fidelity"]
    optics = FIGURES if "nonideal" in label.lower() else ideal
    values = evaluate(-x, x, optics)
    if fig == 3:
        return values["fidelity"]
    return values["alice_x_db" if label.startswith("Alice") else "noise_x_db"]


def backpropagation():
    """Two interpretations of IV D. Neither supplies inputs for Figs. 2–5."""
    cases = {}
    for name, overlap in (("detector_only", 1.), ("detector_then_epr_overlap", .985)):
        inputs = []
        for measured, paper, tol in ((-3.73, -3.97, .005), (6.9, 7., .05)):
            excess = (linear(measured) - 1) / (.972**2 * .988)
            db = decibels(1 + overlap**2*excess)
            inputs.append(dict(measured_db=measured, paper_db=paper, inferred_db=db,
                                    delta_db=db-paper, tolerance_db=tol, passed=abs(db-paper) <= tol))
        bob = evaluate(*(point["inferred_db"] for point in inputs), replace(Optics(), xi5=1, alpha_v=1))
        noise, fidelity = bob["noise_x_db"], bob["fidelity"]
        cases[name] = dict(inputs=inputs, bob_noise_db=noise, bob_fidelity=fidelity,
                           noise_delta_db=noise-2.82, fidelity_delta=fidelity-.69,
                           passed=abs(noise-2.82) <= .005 and abs(fidelity-.69) <= .005)
    return cases


def compare(rows):
    groups = {(f, label): [] for f in CURVES for label in CURVES[f]}
    for fig, label, u, v in rows:
        fig = int(fig)
        xaxis, yaxis = AXES[fig]
        x = rescale(float(u), xaxis)
        paper = rescale(float(v), yaxis)
        model = predict(fig, label, x)
        half = 1. if (fig, label) == (5, "0°") else .5
        tol = half * abs((yaxis[3]-yaxis[2]) / (yaxis[1]-yaxis[0]))
        delta = model - paper
        group = groups[fig, label]
        if group and x <= group[-1]["x"]:
            raise ValueError(f"Non-increasing x in {fig}, {label}")
        group.append(dict(figure=fig, curve=label, x=x, paper=paper, model=model,
                          delta=delta, tolerance=tol, passed=abs(delta) <= tol))
        if (fig, label) in DIAGNOSTIC:
            alternate = predict(fig, label, x, SPLITTER)
            group[-1].update(model_99=alternate, delta_99=alternate-paper,
                             passed_99=abs(alternate-paper) <= tol)
    return groups


def summarize(groups):
    result = {"doi": "10.1103/PhysRevA.67.033802", "reference": "quant-ph/0207076v1",
              "criterion": "vertical error at EPS x <= half stroke width, all vertices",
              "training_steps": 0, "paper_reproduced": False, "curves": [],
              "diagnostic_iv_d": backpropagation()}
    for (fig, label), points in groups.items():
        worst = max(points, key=lambda p: abs(p["delta"]))
        item = dict(figure=fig, curve=label, count=len(points),
                    passed=sum(p["passed"] for p in points), worst=worst)
        if (fig, label) in DIAGNOSTIC:
            item["splitter_diagnostic"] = dict(
                reflectivity=SPLITTER.reflectivity, passed=sum(p["passed_99"] for p in points),
                worst=max(points, key=lambda p: abs(p["delta_99"])))
        if fig == 5:
            db = int(label[:-1])
            span = max(p["paper"] for p in points) - min(p["paper"] for p in points)
            model = phase_noise(0, db) - phase_noise(math.pi/2, db)
            item.update(paper_range_db=span, model_range_db=model, range_delta_db=model-span)
            if db == 6:
                item.update(text_db=.2, text_delta_db=model-.2, text_passed=abs(model-.2) <= .05)
        else:
            tol = .1 if fig == 2 else .01
            item.update(visual_tolerance=tol, visual_passed=sum(abs(p["delta"]) <= tol for p in points))
        result["curves"].append(item)
    curves = result["curves"]
    result["totals"] = dict(vertices=sum(c["count"] for c in curves),
                            passed=sum(c["passed"] for c in curves),
                            curves_passed=sum(c["passed"] == c["count"] for c in curves),
                            visual_passed_fig2_to_4=sum(c.get("visual_passed", 0) for c in curves),
                            passed_with_splitter=sum(c.get("splitter_diagnostic", c)["passed"] for c in curves))
    return result


def draw(groups, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    colors = ("#125f92", "#cf571b", "#078373", "#8b4487", "#89661c")
    fig, axes = plt.subplots(3, 2, figsize=(11, 10), height_ratios=[1, 1, .63])
    titles = ("2   Alice and Victor", "3   Teleportation fidelity",
              "4   Optical mode overlap", "5   EPR phase noise")
    for i, ax in enumerate(axes[:2].flat, 2):
        for j, label in enumerate(CURVES[i]):
            data = groups[i, label]
            x = [p["x"] for p in data]
            ax.plot(x, [p["model"] for p in data], color=colors[j], lw=1.7, label=label)
            ax.plot(x, [p["paper"] for p in data], "o", markevery=20 if i != 4 else 12,
                    ms=3.8, mfc="white", mew=.95, mec=colors[j])
        ax.set_title(titles[i-2], loc="left", weight="bold", fontsize=12)
        ax.set_xlabel({4: "Visibility", 5: "Victor LO phase (rad)"}.get(i, "Squeezing (dB)"))
        ax.set_ylabel("Noise (dB)" if i in (2, 5) else "Fidelity")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=.18)
        if i == 5:
            ax.set_ylim(top=3.27)
        ax.legend(frameon=False, fontsize=8, ncol={2: 2, 5: 4}.get(i, 1),
                  loc="upper center" if i in (2, 5) else "upper left")
    for ax, key, unit in zip(axes[2], DIAGNOSTIC, ("Noise error (dB)", "Fidelity error")):
        points = groups[key]
        tol = points[0]["tolerance"]
        ax.axhspan(-tol, tol, color="#078373", alpha=.12, label="Half stroke")
        ax.axhline(0, color="#64748b", lw=.6)
        for name, title, color in (("delta", "100%", colors[1]), ("delta_99", "99%", colors[0])):
            ax.plot([p["x"] for p in points], [p[name] for p in points],
                    color=color, label=title, lw=1.3)
        ax.set_title(f"{key[0]}   Ideal detection, varying Bob’s reflectivity", loc="left",
                     weight="bold", fontsize=11)
        ax.set_xlabel("Squeezing (dB)")
        ax.set_ylabel(unit)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(loc="upper right" if key[0] == 2 else "lower right", ncol=3,
                  frameon=False, fontsize=8)
    fig.legend([Line2D([], [], marker="o", color="#27394e", mfc="white", ls=""),
                Line2D([], [], color="#27394e")],
               ["Paper vertices (subset shown)", "Initial simulation (all vertices)"],
               ncol=2, loc="lower center", frameon=False)
    fig.tight_layout(rect=(0, .055, 1, 1), h_pad=2, w_pad=2)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--eps-dir", type=Path, help="Optional unpacked arXiv v1 source")
    parser.add_argument("--output", type=Path, required=True, help="Output metrics.json")
    args = parser.parse_args()
    dest = args.output.parent
    dest.mkdir(parents=True, exist_ok=True)
    if args.eps_dir:
        rows = list(extract_eps(args.eps_dir))
        with (dest / "vertices.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(["figure", "curve", "eps_x", "eps_y"])
            writer.writerows(rows)
    else:
        rows = read_vertices()
    groups = compare(rows)
    with (dest / "comparison.csv").open("w", newline="", encoding="utf-8") as f:
        fields = list(groups[DIAGNOSTIC[0]][0])
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for points in groups.values():
            writer.writerows(points)
    draw(groups, dest / "curves.png")
    args.output.write_text(json.dumps(summarize(groups), ensure_ascii=False, indent=2,
                                      allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
