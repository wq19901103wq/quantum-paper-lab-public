"""Fig. 3D phase-grid comparison for Duan, Wang & Kimble PRA 72, 032333 (2005).

In-phase (common-phase) branches are permutation-symmetric, so the m active
atomic amplitudes collapse to a single bright amplitude coupled to the cavity
by sqrt(m)*g(t); the equal-weight N-atom average follows from binomial weights.
Equal-spaced atomic phases break that symmetry and are integrated over all 2**N
branches.  Only the Python 3 standard library is used.  Deterministic phase
grids are swept and every point reported; nothing is fitted to the author data.
The reference table and tolerance are the archived panel-D values of the
existing neutral-gates comparison.  Run from directions/control:

    python3 -B scripts/neutral_motion_grid.py --output results/neutral-motion-grid-20261215/metrics.json
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "results/neutral-gates-20261214"
CURVES_SHA = "e159e6f48e8d1cb48c55ba07ccd963970bfe81585098f6a9a834c4b01938ce86"
MOTION_SHA = "9632a9bf7f26283fc12590b36790a5aa4b727c667178a79f5df0ed8d2dace076"
T = 210.0
DEFAULT_DT = 0.0125
N_RANGE = (2, 3, 4, 5)
A_MODELS = (("printed", 1.0), ("half", 0.5))
QUARTER = (0.0, math.pi / 2, math.pi, 3 * math.pi / 2)
EIGHTH = tuple(i * math.pi / 4 for i in range(8))
OFFSETS = QUARTER


def load_references():
    """Read panel-D paper values and tolerance from the archived curves.csv."""
    if hashlib.sha256((ARCHIVE / "curves.csv").read_bytes()).hexdigest() != CURVES_SHA:
        raise ValueError("curves.csv SHA-256 mismatch")
    table = {}
    tol = None
    with (ARCHIVE / "curves.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            if row["panel"] != "D":
                continue
            model = row["model"]
            n = int(float(row["x"]))
            if n not in N_RANGE:
                raise ValueError("unexpected panel-D N")
            tol_v = float(row["tolerance"])
            if tol is None:
                tol = tol_v
            elif abs(tol - tol_v) > 1e-18:
                raise ValueError("inconsistent panel-D tolerance")
            key = (model, row["curve"])
            if n in table.setdefault(key, {}):
                if table[key][n] != float(row["paper"]):
                    raise ValueError("duplicate reference")
            else:
                table[key][n] = float(row["paper"])
    moving = {n: table["printed", "moving"][n] for n in N_RANGE}
    static = {n: table["printed", "static"][n] for n in N_RANGE}
    if (table["half", "moving"] != table["printed", "moving"] or
            table["half", "static"] != table["printed", "static"]):
        raise ValueError("printed/half reference mismatch")
    return {"moving": moving, "static": static}, tol


def cited_motion_mean():
    """Equal-weight mean of the archived 32 nested random-phase draws."""
    if hashlib.sha256((ARCHIVE / "motion.csv").read_bytes()).hexdigest() != MOTION_SHA:
        raise ValueError("motion.csv SHA-256 mismatch")
    total = {m: {n: 0.0 for n in N_RANGE} for m, _ in A_MODELS}
    count = {m: {n: 0 for n in N_RANGE} for m, _ in A_MODELS}
    with (ARCHIVE / "motion.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            model, n = row["model"], int(row["N"])
            total[model][n] += float(row["loss"])
            count[model][n] += 1
    return {m: {n: total[m][n] / count[m][n] for n in N_RANGE} for m, _ in A_MODELS}


def _norm_width():
    width = T / 5
    norm = math.sqrt(width * math.sqrt(math.pi / 2) * math.erf(5 / math.sqrt(2)))
    return width, norm


def bright_run(a, dt, m, phase, static=False):
    """Reduced bright-state RK4 for m active atoms; returns (loss, balance)."""
    steps = math.ceil(T / dt)
    h = T / steps
    width, norm = _norm_width()
    y = [0.0, 0.0, 0.0, 0.0]
    for j in range(steps):
        t = j * h
        f = math.exp(-((t - T / 2) / width) ** 2) / norm
        g = 3.0 if static else 3.0 + math.sin(t / 6 + phase)
        c, b, loss, out = y
        k1 = (-c / 2 - math.sqrt(m) * g * b - f,
              math.sqrt(m) * g * c - a * b, 2 * a * b * b, (f + c) ** 2)
        c2, b2, _, _ = (v + h * k / 2 for v, k in zip(y, k1))
        f = math.exp(-((t + h/2 - T/2) / width) ** 2) / norm
        g = 3.0 if static else 3.0 + math.sin((t + h/2) / 6 + phase)
        k2 = (-c2 / 2 - math.sqrt(m) * g * b2 - f,
              math.sqrt(m) * g * c2 - a * b2, 2 * a * b2 * b2, (f + c2) ** 2)
        c3, b3, _, _ = (v + h * k / 2 for v, k in zip(y, k2))
        k3 = (-c3 / 2 - math.sqrt(m) * g * b3 - f,
              math.sqrt(m) * g * c3 - a * b3, 2 * a * b3 * b3, (f + c3) ** 2)
        c4, b4, _, _ = (v + h * k for v, k in zip(y, k3))
        f = math.exp(-((t + h - T/2) / width) ** 2) / norm
        g = 3.0 if static else 3.0 + math.sin((t + h) / 6 + phase)
        k4 = (-c4 / 2 - math.sqrt(m) * g * b4 - f,
              math.sqrt(m) * g * c4 - a * b4, 2 * a * b4 * b4, (f + c4) ** 2)
        y = [v + h * (p + 2 * q + 2 * r + s) / 6
             for v, p, q, r, s in zip(y, k1, k2, k3, k4)]
    c, b, loss, out = y
    return loss, loss + out + c * c + b * b - 1


def common_loss(a, dt, phase, static=False):
    """Binomial-weighted N=2..5 moving/static loss for one common phase."""
    losses = {m: bright_run(a, dt, m, phase, static)[0] for m in range(1, 6)}
    return {n: math.fsum(math.comb(n, m) * losses[m] for m in range(1, n + 1)) / (1 << n)
            for n in N_RANGE}


def branch_system(a, dt, phases, ns):
    """Full ns-branch RK4; returns 8-slot state per subset."""
    steps = math.ceil(T / dt)
    h = T / steps
    width, norm = _norm_width()
    masks = [[i for i in range(5) if s & (1 << i)] for s in range(ns)]
    y = [[0.0] * 8 for _ in range(ns)]
    for j in range(steps):
        t = j * h
        f = math.exp(-((t - T / 2) / width) ** 2) / norm
        gs = [3.0 + math.sin(t / 6 + p) for p in phases]
        fm = math.exp(-((t + h/2 - T/2) / width) ** 2) / norm
        fe = math.exp(-((t + h - T/2) / width) ** 2) / norm
        gm = [3.0 + math.sin((t + h/2) / 6 + p) for p in phases]
        ge = [3.0 + math.sin((t + h) / 6 + p) for p in phases]
        for s, idx in enumerate(masks):
            st = y[s]
            c = st[0]
            bs = st[1:6]
            loss, out = st[6], st[7]
            k1c = -c / 2 - sum(gs[i] * bs[i] for i in idx) - f
            k1b = [0.0] * 5
            for i in idx:
                k1b[i] = gs[i] * c - a * bs[i]
            k1l = 2 * a * sum(bs[i] * bs[i] for i in idx)
            k1o = (f + c) ** 2
            c2 = c + h * k1c / 2
            b2 = [bs[i] + h * k1b[i] / 2 for i in range(5)]
            k2c = -c2 / 2 - sum(gm[i] * b2[i] for i in idx) - fm
            k2b = [0.0] * 5
            for i in idx:
                k2b[i] = gm[i] * c2 - a * b2[i]
            k2l = 2 * a * sum(b2[i] * b2[i] for i in idx)
            k2o = (fm + c2) ** 2
            c3 = c + h * k2c / 2
            b3 = [bs[i] + h * k2b[i] / 2 for i in range(5)]
            k3c = -c3 / 2 - sum(gm[i] * b3[i] for i in idx) - fm
            k3b = [0.0] * 5
            for i in idx:
                k3b[i] = gm[i] * c3 - a * b3[i]
            k3l = 2 * a * sum(b3[i] * b3[i] for i in idx)
            k3o = (fm + c3) ** 2
            c4 = c + h * k3c
            b4 = [bs[i] + h * k3b[i] for i in range(5)]
            k4c = -c4 / 2 - sum(ge[i] * b4[i] for i in idx) - fe
            k4b = [0.0] * 5
            for i in idx:
                k4b[i] = ge[i] * c4 - a * b4[i]
            k4l = 2 * a * sum(b4[i] * b4[i] for i in idx)
            k4o = (fe + c4) ** 2
            y[s] = ([c + h * (k1c + 2 * k2c + 2 * k3c + k4c) / 6] +
                    [bs[i] + h * (k1b[i] + 2 * k2b[i] + 2 * k3b[i] + k4b[i]) / 6
                     for i in range(5)] +
                    [loss + h * (k1l + 2 * k2l + 2 * k3l + k4l) / 6,
                     out + h * (k1o + 2 * k2o + 2 * k3o + k4o) / 6])
    return y


def equal_spaced(a, dt, offset, n):
    """Full-branch equal-weighted moving loss for equal-spaced phases."""
    phases = [offset + i * 2 * math.pi / n for i in range(n)] + [0.0] * (5 - n)
    y = branch_system(a, dt, phases, 1 << n)
    loss = math.fsum(row[6] for row in y) / (1 << n)
    balance = max(abs(row[6] + row[7] + sum(v * v for v in row[:6]) - 1) for row in y)
    return loss, balance


def entry(value, paper, tol):
    return {"value": value, "difference": value - paper,
            "passed": abs(value - paper) <= tol}


def evaluate(dt=DEFAULT_DT, skip_equal=False, step_halving=True):
    if not math.isfinite(dt) or dt <= 0:
        raise ValueError("dt must be positive and finite")
    references, tol = load_references()
    baseline = cited_motion_mean()
    common = {"phases_quarter": list(QUARTER), "phases_eighth": list(EIGHTH),
              "static": {}, "moving_mean_quarter": {}, "moving_mean_eighth": {},
              "per_phase": {}}
    equal = {"offsets": list(OFFSETS), "offset_mean": {}, "per_offset": {},
             "values": {}}
    convergence = {"common_move_max_difference": 0.0, "static_max_difference": 0.0,
                   "equal_spaced_max_difference": 0.0, "max_balance": 0.0}

    for model, a in A_MODELS:
        # Static, one per model (g=3, phase-independent).
        static_vals = common_loss(a, dt, 0.0, static=True)
        static_entry = {n: entry(static_vals[n], references["static"][n], tol)
                        for n in N_RANGE}
        common["static"][model] = static_entry
        common["per_phase"][model] = {n: [] for n in N_RANGE}
        if step_halving:
            fine = common_loss(a, dt / 2, 0.0, static=True)
            convergence["static_max_difference"] = max(
                convergence["static_max_difference"],
                max(abs(fine[n] - static_vals[n]) for n in N_RANGE))
            convergence["max_balance"] = max(
                convergence["max_balance"],
                max(abs(bright_run(a, dt / 2, m, 0.0, True)[1]) for m in range(1, 6)))
        # Reuse the four common phases when refining the phase mesh.
        solutions = {}
        # Common-phase moving grid.
        for grid_name, phases in (("quarter", QUARTER), ("eighth", EIGHTH)):
            mean = {n: 0.0 for n in N_RANGE}
            for ph in phases:
                if ph not in solutions:
                    solutions[ph] = common_loss(a, dt, ph)
                vals = solutions[ph]
                if step_halving and grid_name == "eighth":
                    fine = common_loss(a, dt / 2, ph)
                    convergence["common_move_max_difference"] = max(
                        convergence["common_move_max_difference"],
                        max(abs(fine[n] - vals[n]) for n in N_RANGE))
                    convergence["max_balance"] = max(
                        convergence["max_balance"],
                        max(abs(bright_run(a, dt / 2, m, ph)[1]) for m in range(1, 6)))
                for n in N_RANGE:
                    e = entry(vals[n], references["moving"][n], tol)
                    if grid_name == "eighth":
                        common["per_phase"][model][n].append(dict(phase=ph, **e))
                    mean[n] += vals[n] / len(phases)
            common["moving_mean_" + grid_name][model] = {
                n: entry(mean[n], references["moving"][n], tol) for n in N_RANGE}

        # Equal-spaced grid.
        if not skip_equal:
            mean = {n: 0.0 for n in N_RANGE}
            equal["per_offset"][model] = {n: [] for n in N_RANGE}
            equal["values"][model] = {n: [] for n in N_RANGE}
            for off in OFFSETS:
                for n in N_RANGE:
                    loss, balance = equal_spaced(a, dt, off, n)
                    equal["values"][model][n].append(loss)
                    mean[n] += loss / len(OFFSETS)
                    e = entry(loss, references["moving"][n], tol)
                    equal["per_offset"][model][n].append(dict(offset=off, **e))
                    convergence["max_balance"] = max(convergence["max_balance"],
                                                     balance)
                    if step_halving:
                        fine, fine_balance = equal_spaced(a, dt / 2, off, n)
                        convergence["max_balance"] = max(convergence["max_balance"], fine_balance)
                        convergence["equal_spaced_max_difference"] = max(
                            convergence["equal_spaced_max_difference"],
                            abs(fine - loss))
            equal["offset_mean"][model] = {
                n: entry(mean[n], references["moving"][n], tol) for n in N_RANGE}

    if equal["values"]:
        equal["offset_independent"] = all(
            max(equal["values"][m][n]) - min(equal["values"][m][n]) < 1e-6
            for m, _ in A_MODELS for n in N_RANGE)

    result = {
        "scope": "Fig.3D in-phase and equal-spaced phase grid for "
                 "moving/static spontaneous loss; deterministic grids, no fitting",
        "tolerance": tol, "T": T, "dt": dt, "reference": references,
        "baseline_archived_random_mean": baseline,
        "no_fit": True, "common_phase": common, "equal_spaced": equal,
        "step_halving": step_halving, "equal_grid_run": not skip_equal,
        "convergence": convergence if step_halving else None,
    }
    return result


def render_rows(result):
    rows = []
    for model in dict(A_MODELS):
        base = result["reference"]
        c = result["common_phase"]
        e = result["equal_spaced"]
        for n in N_RANGE:
            for ph_ent in c["per_phase"][model][n]:
                rows.append([model, "moving", "common", ph_ent["phase"], n,
                             base["moving"][n], ph_ent["value"],
                             ph_ent["difference"], result["tolerance"],
                             ph_ent["passed"]])
            for st_ent in [c["static"][model][n]]:
                rows.append([model, "static", "common", "static", n,
                             base["static"][n], st_ent["value"],
                             st_ent["difference"], result["tolerance"],
                             st_ent["passed"]])
        if e["per_offset"]:
            for n in N_RANGE:
                for off_ent in e["per_offset"][model][n]:
                    rows.append([model, "moving", "equal", off_ent["offset"], n,
                                 base["moving"][n], off_ent["value"],
                                 off_ent["difference"], result["tolerance"],
                                 off_ent["passed"]])
    return rows


def run(output, dt=DEFAULT_DT, skip_equal=False, step_halving=True):
    output = Path(output)
    result = evaluate(dt, skip_equal=skip_equal, step_halving=step_halving)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True,
                                 allow_nan=False) + "\n", encoding="utf-8")
    with (output.parent / "comparison.csv").open("w", newline="",
                                                 encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["model", "kind", "grid", "phase", "N", "paper",
                         "value", "difference", "tolerance", "passed"])
        writer.writerows(render_rows(result))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=ROOT / "results/neutral-motion-grid-20261215/metrics.json")
    parser.add_argument("--dt", type=float, default=DEFAULT_DT)
    parser.add_argument("--skip-equal", action="store_true",
                        help="skip the equal-spaced full-branch grid")
    parser.add_argument("--no-step-halving", action="store_true",
                        help="skip the dt/2 convergence rerun")
    args = parser.parse_args()
    run(args.output, dt=args.dt, skip_equal=args.skip_equal,
        step_halving=not args.no_step_halving)
