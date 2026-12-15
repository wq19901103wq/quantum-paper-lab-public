"""Effective-loss discrimination for Kimble et al. Table II and Figs. 13-14.

Kimble, Levin, Matsko, Thorne and Vyatchanin, Phys. Rev. D 65, 022002
(2002), arXiv:gr-qc/0008026v2.  Pure Python 3.11 standard library.
"""
import argparse
import csv
import json
import math
from pathlib import Path

import qnd_optics as q

S = 0.1
MU_TOL = 0.005
P_TOL = 0.05
FIG_TOL = 0.03
HYPOTHESES = (0.0010, 0.0096, 0.01)
MODES = ("conv", "si", "vo", "sv")
PRINTED = {"conv": (1.0, 1.0), "si": (0.32, 1.0),
           "vo": (0.32, 10.0), "sv": (0.18, 3.2)}
REFERENCE = (Path(__file__).resolve().parents[1] / "results" /
             "qnd-optics-20261215" / "reference.csv")


def analytic_minimum(mode, loss, s=S):
    """Closed-form (mu, p) for the four Table II schemes."""
    if loss <= 0.0:
        raise ValueError("loss must be > 0")
    if mode == "conv":
        return 1.0, 1.0
    if mode == "si":
        return math.sqrt(s), 1.0
    if mode == "vo":
        return loss ** 0.25, loss ** -0.5
    if mode == "sv":
        return (s * loss) ** 0.25, math.sqrt(s / loss)
    raise ValueError(mode)


def loss_interval(mode, quantity, printed, tol):
    """Monotone inversion of a printed mu or p for the admissible loss."""
    if quantity == "mu":
        if mode == "vo":
            return (printed - tol) ** 4, (printed + tol) ** 4
        if mode == "sv":
            return (printed - tol) ** 4 / S, (printed + tol) ** 4 / S
    elif quantity == "p":
        if mode == "vo":
            return 1.0 / (printed + tol) ** 2, 1.0 / (printed - tol) ** 2
        if mode == "sv":
            return S / (printed + tol) ** 2, S / (printed - tol) ** 2
    raise ValueError((mode, quantity))


def table_analysis():
    """Three loss hypotheses and interval inversion of all printed Table II values."""
    minima = {}
    for eps in HYPOTHESES:
        block = {}
        for mode in MODES:
            mu, p = q.minimum(mode, s=S, loss=eps)
            am, ap = analytic_minimum(mode, eps)
            block[mode] = {
                "mu": mu, "p": p, "analytic_mu": am, "analytic_p": ap,
                "mu_minus_analytic": mu - am, "p_minus_analytic": p - ap,
            }
        minima["%.4f" % eps] = block

    constraints = []
    intervals = []
    for mode in MODES:
        pm, pp = PRINTED[mode]
        for qty, val, tol in (("mu", pm, MU_TOL), ("p", pp, P_TOL)):
            if mode in ("vo", "sv"):
                lo, hi = loss_interval(mode, qty, val, tol)
                intervals.append((lo, hi))
                constraints.append({
                    "scheme": mode, "quantity": qty, "printed": val,
                    "tolerance": tol, "contains_loss": True,
                    "monotone": "increasing" if qty == "mu" else "decreasing",
                    "interval": [lo, hi],
                })
            else:
                if mode == "conv":
                    model_value = 1.0
                else:
                    model_value = math.sqrt(S) if qty == "mu" else 1.0
                delta = model_value - val
                constraints.append({
                    "scheme": mode, "quantity": qty, "printed": val,
                    "tolerance": tol, "contains_loss": False,
                    "model_value": model_value, "delta": delta,
                    "within_tolerance": abs(delta) <= tol,
                })

    lo = max(a for a, _ in intervals)
    hi = min(b for _, b in intervals)
    compatible = [e for e in HYPOTHESES if lo <= e <= hi]

    checks = {}
    for eps in HYPOTHESES:
        failures = []
        for mode in MODES:
            mu, p = analytic_minimum(mode, eps)
            pm, pp = PRINTED[mode]
            if abs(mu - pm) > MU_TOL:
                failures.append(mode + ".mu")
            if abs(p - pp) > P_TOL:
                failures.append(mode + ".p")
        checks["%.4f" % eps] = {
            "failures": failures, "passed": 8 - len(failures),
            "compatible_with_all_printed": not failures,
        }

    inversion = {
        "s": S, "mu_tolerance": MU_TOL, "p_tolerance": P_TOL,
        "constraints": constraints, "intersection": [lo, hi],
        "intersection_nonempty": lo <= hi,
        "compatible_hypotheses": compatible,
        "hypothesis_checks": checks,
    }
    return minima, inversion


def check_figures():
    """Re-evaluate every archived Fig. 13/14 point with the original model."""
    rows = []
    panels = {}
    with REFERENCE.open(encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        next(reader)
        for fig, name, xs, ys in reader:
            if fig not in ("13", "14"):
                continue
            x, paper = float(xs), float(ys)
            if fig == "13":
                model = q.fig13_curve(x, float(name))
            elif name == "SQL":
                model = 1.0 / math.sqrt(x)
            else:
                model = q.fig14_curve(x, float(name))
            delta = model - paper
            rel = abs(delta) / abs(paper)
            ok = rel <= FIG_TOL
            rows.append((fig, name, x, paper, model, delta, rel, FIG_TOL, ok))
            info = panels.setdefault(fig, {
                "count": 0, "passed": 0, "max_relative_error": 0.0,
                "curves": {},
            })
            info["count"] += 1
            info["passed"] += int(ok)
            info["max_relative_error"] = max(info["max_relative_error"], rel)
            c = info["curves"].setdefault(name, {
                "count": 0, "passed": 0, "max_relative_error": 0.0,
            })
            c["count"] += 1
            c["passed"] += int(ok)
            c["max_relative_error"] = max(c["max_relative_error"], rel)
    return rows, panels


def figure_loss_constraints():
    """Respect caption parameters; invert only the loss-bearing amplitude scale."""
    scale = 0.18
    lo = (scale - MU_TOL) ** 4 / S
    hi = (scale + MU_TOL) ** 4 / S
    exact = scale ** 4 / S
    return {
        "13": {
            "nominal_sigma": [0.32, 1.0, 3.2],
            "loss_constraint": None,
            "reason": "normalized to unit minimum; sigma are nominal shape parameters",
        },
        "14": {
            "nominal_sigma": [0.32, 0.56, 1.0, 3.2],
            "nominal_scale": scale,
            "weighting": "0.18/sqrt(x)",
            "sql": "1/sqrt(x)",
            "loss_constraint": {
                "quantity": "mu_sv=(s*eps*)^(1/4)",
                "tolerance": MU_TOL,
                "interval": [lo, hi],
                "compatible_hypotheses": [e for e in HYPOTHESES if lo <= e <= hi],
                "exact_scale_loss": exact,
            },
            "reason": ("only the 0.18 prefactor is mu_sv; sigma, SQL and the "
                       "thermal-noise dashed background are not inverted"),
        },
    }


def build():
    minima, inversion = table_analysis()
    rows, panels = check_figures()
    figs = figure_loss_constraints()
    for key in ("13", "14"):
        figs[key].update(panels[key])
    metrics = {
        "experiment": {
            "id": "control-qnd-loss", "direction": "control",
            "script": "scripts/qnd_loss.py",
        },
        "status": "passed",
        "scope": "Table II loss interpretations, printed-value inversion, Fig. 13/14 recheck",
        "paper_reproduced": False,
        "parameters": {
            "s": S, "mu_tolerance": MU_TOL, "p_tolerance": P_TOL,
            "figure_relative_tolerance": FIG_TOL,
            "loss_hypotheses": list(HYPOTHESES),
            "printed_table2": {m: {"mu": PRINTED[m][0], "p": PRINTED[m][1]}
                                 for m in MODES},
        },
        "table_minima": minima,
        "table2_inversion": inversion,
        "figures": figs,
        "monotonicity": {
            "vo_mu": "d/dloss loss^(1/4) = (1/4) loss^(-3/4) > 0",
            "sv_mu": "d/dloss (s loss)^(1/4) = (1/4) s^(1/4) loss^(-3/4) > 0",
            "vo_p": "d/dloss loss^(-1/2) = -(1/2) loss^(-3/2) < 0",
            "sv_p": "d/dloss sqrt(s) loss^(-1/2) = -(1/2) sqrt(s) loss^(-3/2) < 0",
        },
        "limitations": [
            "Table II printed numbers are rounded; inversion uses original absolute tolerances 0.005 and 0.05.",
            "Fig. 14 scale 0.18 alone admits both 0.0096 and 0.01; exact use gives 0.0104976.",
            "Fig. 13 curves are normalized and give no constraint on effective loss.",
            "Other loss measures and the thermal-noise dashed curve are not the effective quantum loss.",
            "Overall paper reproduction remains partial because of the Fig. 4 fixed-angle curve; not revisited here.",
        ],
    }
    return metrics, rows


def write_outputs(metrics, rows, output):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(metrics, indent=2, ensure_ascii=False,
                           allow_nan=False) + "\n")
    with (output.parent / "comparison.csv").open(
            "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["figure", "curve", "x", "paper", "model", "delta",
                    "relative_error", "tolerance", "pass"])
        w.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    metrics, rows = build()
    write_outputs(metrics, rows, args.output)
    inv = metrics["table2_inversion"]
    print("compatible loss:", inv["compatible_hypotheses"],
          "interval:", inv["intersection"],
          "figure points:", len(rows))


if __name__ == "__main__":
    main()
