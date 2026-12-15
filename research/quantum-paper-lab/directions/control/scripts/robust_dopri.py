"""Standard-library DP5(4) replay of signed, digitized Appendix A controls."""

import argparse
import bisect
import csv
import hashlib
import json
import math
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "results/robust-waveforms-20261215"
METRICS = ("c0_sq", "cx_sq", "cy_sq", "cz_sq", "log10_error")
LEVELS = ((1e-8, 1e-10), (1e-10, 1e-12), (1e-12, 1e-14))
# Dormand-Prince tableau; last row is the fifth-order solution.
C = (0, 1 / 5, 3 / 10, 4 / 5, 8 / 9, 1, 1)
A = (
    (),
    (1 / 5,),
    (3 / 40, 9 / 40),
    (44 / 45, -56 / 15, 32 / 9),
    (19372 / 6561, -25360 / 2187, 64448 / 6561, -212 / 729),
    (9017 / 3168, -355 / 33, 46732 / 5247, 49 / 176, -5103 / 18656),
    (35 / 384, 0, 500 / 1113, 125 / 192, -2187 / 6784, 11 / 84),
)
B4 = (5179 / 57600, 0, 7571 / 16695, 393 / 640, -92097 / 339200, 187 / 2100, 1 / 40)
B5 = A[-1] + (0,)


def interpolate(curve, t):
    x, y = curve
    i = max(0, min(len(x) - 2, bisect.bisect_right(x, t) - 1))
    return y[i] + (y[i + 1] - y[i]) * (t - x[i]) / (x[i + 1] - x[i])


def load_controls(source=SOURCE):
    curves = {(k, v): ([], []) for k in range(11) for v in ("A", "phase")}
    with (source / "pulse.csv").open() as f:
        for r in csv.DictReader(f):
            x, y = curves[int(r["k"]), r["variable"]]
            x.append(float(r["time_over_T"]))
            y.append(float(r["value"]))
    for x, y in curves.values():
        if len(x) < 2 or any(b <= a for a, b in zip(x, x[1:])):
            raise ValueError("Invalid pulse grid")
        if abs(x[0] + 0.5) > 1e-4 or abs(x[-1] - 0.5) > 1e-4:
            raise ValueError("Incomplete pulse")
    return curves


def rhs(curves, k, delta):
    def f(t, y):
        amp = interpolate(curves[k, "A"], t)
        phase = interpolate(curves[k, "phase"], t) + delta * 2 * math.pi * t
        z = math.pi * amp * complex(math.cos(phase), math.sin(phase))
        return (-1j * z.conjugate() * y[1], -1j * z * y[0])

    return f


def integrate(f, rtol=1e-10, atol=1e-12, hmax=1 / 64):
    """Integrate first SU(2) column on t/T in [-.5,.5]; no projections."""
    t, y, h = -0.5, (1 + 0j, 0j), min(1 / 256, hmax)
    stats = dict(
        accepted=0,
        rejected=0,
        nfev=0,
        min_step=1.0,
        max_step=0.0,
        max_accepted_scaled_error=0.0,
        max_accepted_local_error=0.0,
    )
    for attempt in range(200000):
        h = min(h, hmax, 0.5 - t)
        if h < 1e-15:
            raise ArithmeticError("Step underflow")
        stages = []
        for c, row in zip(C, A):
            state = tuple(
                y[j] + h * sum(a * s[j] for a, s in zip(row, stages)) for j in range(2)
            )
            stages.append(f(t + c * h, state))
        stats["nfev"] += 7
        high = tuple(
            y[j] + h * sum(b * s[j] for b, s in zip(B5, stages)) for j in range(2)
        )
        err = tuple(
            h * sum((b - d) * s[j] for b, d, s in zip(B5, B4, stages)) for j in range(2)
        )
        # RMS over four real components, as for a real-valued ODE state.
        scaled = []
        for j in range(2):
            for part in ("real", "imag"):
                scale = atol + rtol * max(
                    abs(getattr(y[j], part)), abs(getattr(high[j], part))
                )
                scaled.append((getattr(err[j], part) / scale) ** 2)
        norm = math.sqrt(sum(scaled) / 4)
        if norm <= 1:
            y, t = high, t + h
            stats["accepted"] += 1
            stats["min_step"] = min(stats["min_step"], h)
            stats["max_step"] = max(stats["max_step"], h)
            stats["max_accepted_scaled_error"] = max(
                stats["max_accepted_scaled_error"], norm
            )
            stats["max_accepted_local_error"] = max(
                stats["max_accepted_local_error"], *(abs(e) for e in err)
            )
            if t >= 0.5:
                return (y[0].real, -y[1].imag, y[1].real, -y[0].imag), stats
        else:
            stats["rejected"] += 1
        h *= min(5.0, max(0.2, 0.9 * norm ** (-0.2))) if norm else 5.0
    raise ArithmeticError("Step budget exceeded")


def observables(q, k):
    norm = math.sqrt(sum(x * x for x in q))
    unit = tuple(x / norm for x in q)
    target = (math.sqrt(1 - k / 10), math.sqrt(k / 10), 0.0, 0.0)
    # Signed trace fidelity; normalization removes ODE norm drift only.
    inf = sum((x - y) ** 2 for x, y in zip(unit, target)) / 2
    vals = dict(zip(METRICS, [*(x * x for x in unit), math.log10(max(inf, 1e-300))]))
    raw_inf = 1 - sum(x * y for x, y in zip(q, target))
    return vals, inf, abs(norm * norm - 1), abs(raw_inf - inf)


def bands(row):
    return [
        (float(row["low" + s]), float(row["high" + s]))
        for s in ("", "2")
        if row["low" + s]
    ]


def inside(value, intervals):
    return any(lo <= value <= hi for lo, hi in intervals)


def run(source, output):
    curves = load_controls(source)
    levels, means, solver = [], [], []
    norm_errors, trace_errors = [], []
    for rtol, atol in LEVELS:
        values, infs, records = {}, [], []
        ne, te = 0.0, 0.0
        for k in range(11):
            for j in range(-8, 9):
                q, st = integrate(rhs(curves, k, j / 20), rtol, atol)
                v, inf, n, tr = observables(q, k)
                values[k, j / 20] = v
                infs.append(inf)
                records.append(st)
                ne, te = max(ne, n), max(te, tr)
        levels.append(values)
        means.append(sum(infs) / 187)
        norm_errors.append(ne)
        trace_errors.append(te)
        solver.append(
            dict(
                rtol=rtol,
                atol=atol,
                h_initial=1 / 256,
                h_max=1 / 64,
                **{
                    key: sum(s[key] for s in records)
                    for key in ("accepted", "rejected", "nfev")
                },
                min_step=min(s["min_step"] for s in records),
                max_step=max(s["max_step"] for s in records),
                max_accepted_scaled_error=max(
                    s["max_accepted_scaled_error"] for s in records
                ),
                max_accepted_local_error=max(
                    s["max_accepted_local_error"] for s in records
                ),
            )
        )
    with (source / "reference.csv").open() as f:
        refs = [r for r in csv.DictReader(f) if abs(float(r["delta"])) <= 0.4]
    with (source / "comparison.csv").open() as f:
        old = {
            (int(r["k"]), float(r["delta"]), r["metric"]): r
            for r in csv.DictReader(f)
            if abs(float(r["delta"])) <= 0.4
        }
    expected = {
        (k, j / 20, m) for k in range(11) for j in range(-8, 9) for m in METRICS
    }
    if (
        len(refs) != 935
        or {(int(r["k"]), float(r["delta"]), r["metric"]) for r in refs} != expected
        or set(old) != expected
    ):
        raise ValueError("Incomplete training grid")
    rows, summary = [], {}
    for m in METRICS:
        total = dict(
            total=187,
            readable=0,
            hits=0,
            midpoint_hits=0,
            changed_vs_midpoint=0,
            changed_on_tightening=0,
            max_change_vs_midpoint=0.0,
            max_tolerance_change=0.0,
            max_previous_tolerance_change=0.0,
            max_center_difference=0.0,
        )
        worst = None
        for k in range(11):
            rs = [r for r in refs if int(r["k"]) == k and r["metric"] == m]
            readable = hits = mhits = changed = tight_changed = 0
            dm = dt = 0.0
            for r in rs:
                d = float(r["delta"])
                vals = [v[k, d][m] for v in levels]
                prior = float(old[k, d, m]["paper_pulse"])
                iv = bands(r)
                dm = max(dm, abs(vals[-1] - prior))
                dt = max(dt, abs(vals[-1] - vals[-2]))
                total["max_previous_tolerance_change"] = max(
                    total["max_previous_tolerance_change"], abs(vals[1] - vals[0])
                )
                if iv:
                    readable += 1
                    hits += inside(vals[-1], iv)
                    mhits += inside(prior, iv)
                    changed += inside(vals[-1], iv) != inside(prior, iv)
                    tight_changed += inside(vals[-1], iv) != inside(vals[-2], iv)
                    center = (iv[0][0] + iv[-1][1]) / 2
                    diff = vals[-1] - center
                    if worst is None or abs(diff) > abs(worst["difference"]):
                        worst = dict(
                            k=k,
                            delta=d,
                            paper=center,
                            dopri=vals[-1],
                            difference=diff,
                            midpoint=prior,
                        )
            rows.append(
                dict(
                    k=k,
                    metric=m,
                    total=17,
                    readable=readable,
                    hits=hits,
                    midpoint_hits=mhits,
                    changed=changed,
                    tightening_changed=tight_changed,
                    max_midpoint_difference=dm,
                    max_tolerance_difference=dt,
                )
            )
            for key, value in (
                ("readable", readable),
                ("hits", hits),
                ("midpoint_hits", mhits),
                ("changed_vs_midpoint", changed),
                ("changed_on_tightening", tight_changed),
            ):
                total[key] += value
            total["max_change_vs_midpoint"] = max(total["max_change_vs_midpoint"], dm)
            total["max_tolerance_change"] = max(total["max_tolerance_change"], dt)
        total["worst_center_point"] = worst
        total["max_center_difference"] = abs(worst["difference"])
        summary[m] = total
    converged = (
        max(summary[m]["max_tolerance_change"] for m in METRICS[:4]) < 1e-7
        and summary["log10_error"]["max_tolerance_change"] < 1e-3
        and all(s["changed_on_tightening"] == 0 for s in summary.values())
    )
    old_metrics = json.loads((source / "metrics.json").read_text())
    old_mean = old_metrics["training_mean_infidelity"]["paper_pulse"]
    result = dict(
        paper_reproduced=False,
        result_kind="digitized_fixed_waveform_replay",
        points=187,
        converged=converged,
        solver=solver,
        results=summary,
        mean_infidelity_by_tolerance=means,
        mean_infidelity=means[-1],
        paper_nominal_mean=1e-5,
        difference_from_paper_nominal=means[-1] - 1e-5,
        midpoint_mean=old_mean,
        difference_from_midpoint_mean=means[-1] - old_mean,
        max_raw_norm_error=norm_errors,
        max_raw_trace_vs_normalized_infidelity=trace_errors,
        inputs_sha256={
            n: hashlib.sha256((source / n).read_bytes()).hexdigest()
            for n in ("pulse.csv", "reference.csv", "comparison.csv")
        },
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    with output.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    run(SOURCE, parser.parse_args().output)
