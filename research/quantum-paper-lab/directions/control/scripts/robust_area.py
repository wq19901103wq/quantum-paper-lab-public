"""Fixed-waveform SU(2) area and common drive phase diagnostics; stdlib only."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from robust_dopri import SOURCE, load_controls, interpolate, bands

TAU = 2 * math.pi


def propagate(curves, k, deltas, n):
    states = [(1 + 0j, 0j) for _ in deltas]
    for j in range(n):
        t = (j + 0.5) / n - 0.5
        a = interpolate(curves[k, "A"], t)
        p = interpolate(curves[k, "phase"], t)
        co, si = math.cos(math.pi * a / n), math.sin(math.pi * a / n)
        for i, delta in enumerate(deltas):
            h = (
                -1j
                * si
                * complex(math.cos(p + TAU * delta * t), math.sin(p + TAU * delta * t))
            )
            x, y = states[i]
            states[i] = (co * x - h.conjugate() * y, h * x + co * y)
    out = []
    for a, b in states:
        q = (a.real, -b.imag, b.real, -a.imag)
        norm = math.sqrt(sum(x * x for x in q))
        out.append((tuple(x / norm for x in q), abs(norm * norm - 1)))
    return out


def error(q, k):
    v = (math.sqrt(1 - k / 10), math.sqrt(k / 10), 0.0, 0.0)
    return sum((a - b) ** 2 for a, b in zip(q, v)) / 2


def angle(e):
    return 2 * math.asin(math.sqrt(max(0.0, min(2.0, e)) / 2))


def lower_bounds(e, strokes):
    t = angle(e)
    d = min(max(angle(10**lo) - t, t - angle(10**hi), 0.0) for lo, hi in strokes)
    return 2 * d, 4 * math.sin(d / 2)


def merge(rs):
    out = []
    for a, b in sorted(rs):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def intersect(a, b):
    return merge(
        [(max(x, u), min(y, v)) for x, y in a for u, v in b if max(x, u) <= min(y, v)]
    )


def allowed(a, b, d, strokes):
    """All beta in [0,2pi] with a+b cos(beta)+d sin(beta) in F bands."""
    r = math.hypot(b, d)
    if r == 0:
        return (
            [[0.0, TAU]]
            if any(1 - 10**hi <= a <= 1 - 10**lo for lo, hi in strokes)
            else []
        )
    center = math.atan2(d, b)
    rs = []
    for lo, hi in strokes:
        lower, upper = 1 - 10**hi, 1 - 10**lo
        if lower > a + r or upper < a - r:
            continue
        # Test extrema directly before subtracting the offset. In binary64
        # (1-.9)/.1 falls just below 1 even though .9+.1 rounds to 1.
        y = 1.0 if upper >= a + r else (upper - a) / r
        x = -1.0 if lower <= a - r else (lower - a) / r
        u, v = [math.acos(min(1.0, max(-1.0, z))) for z in (y, x)]
        for left, right in ((u, v), (-v, -u)):
            for winding in range(-2, 3):
                l, h = left + center + winding * TAU, right + center + winding * TAU
                if max(0.0, l) <= min(TAU, h):
                    rs.append((max(0.0, l), min(TAU, h)))
    return merge(rs)


def contains(x, rs):
    return any(a <= x <= b for a, b in rs)


def phase_summary(sets):
    common = [[0.0, TAU]]
    for rs in sets:
        common = intersect(common, rs)
    endpoints = sorted({0.0, TAU, *(x for rs in sets for pair in rs for x in pair)})
    candidates = endpoints + [(a + b) / 2 for a, b in zip(endpoints, endpoints[1:])]
    best, witness = -1, 0.0
    for x in sorted(candidates):
        count = sum(contains(x, rs) for rs in sets)
        if count > best:
            best, witness = count, x
    return dict(readable=len(sets), intersection=common, max_hits=best, beta=witness)


def evaluate(source=SOURCE, steps=8192, probes=0):
    curves = load_controls(source)
    with (source / "reference.csv").open() as f:
        refs = {
            (int(r["k"]), float(r["delta"])): bands(r)
            for r in csv.DictReader(f)
            if r["metric"] == "log10_error" and abs(float(r["delta"])) <= 0.4
        }
    expected = {(k, j / 20) for k in range(11) for j in range(-8, 9)}
    if set(refs) != expected or sum(bool(v) for v in refs.values()) != 179:
        raise ValueError("Expected 187 points, 179 readable")
    rows, all_sets, details = [], [], []
    max_log_change = max_norm = 0.0
    changes = hits = negative_hits = 0
    mismatches = 0
    infs = []
    per_k = []
    for k in range(11):
        ds = [j / 20 for j in range(-8, 9)]
        coarse = propagate(curves, k, ds, steps // 2)
        fine = propagate(curves, k, ds, steps)
        local, bounds_k, worst = [], [], None
        for delta, (q, ne), (old, _) in zip(ds, fine, coarse):
            e, eo = error(q, k), error(old, k)
            infs.append(e)
            max_norm = max(max_norm, ne)
            log = math.log10(max(e, 1e-300))
            max_log_change = max(max_log_change, abs(log - math.log10(max(eo, 1e-300))))
            strokes = refs[k, delta]
            if not strokes:
                continue
            hit = contains(log, strokes)
            hits += hit
            changes += hit != contains(math.log10(max(eo, 1e-300)), strokes)
            # -U has error 2-e; scalar phase does not rotate only x/y.
            negative_hits += contains(math.log10(2 - e), strokes)
            geo, op = lower_bounds(e, strokes)
            a = q[0] * math.sqrt(1 - k / 10)
            b = q[1] * math.sqrt(k / 10)
            d = -q[2] * math.sqrt(k / 10)
            rs = allowed(a, b, d, strokes)
            for j in range(probes):
                beta = TAU * (j + 0.5) / probes
                direct = 1 - (a + b * math.cos(beta) + d * math.sin(beta))
                mismatches += contains(beta, rs) != contains(
                    math.log10(max(direct, 1e-300)), strokes
                )
            all_sets.append(rs)
            local.append(rs)
            bounds_k.append((geo, op, delta))
            center = (strokes[0][0] + strokes[-1][1]) / 2
            item = dict(
                k=k,
                delta=delta,
                paper_center=center,
                computed=log,
                difference=log - center,
                strokes=strokes,
                phase_intervals=rs,
            )
            details.append(item)
            if worst is None or abs(item["difference"]) > abs(worst["difference"]):
                worst = item
        ph = phase_summary(local)
        per_k.append(dict(k=k, **ph))
        strongest = max(bounds_k)
        rows.append(
            dict(
                k=k,
                readable=len(local),
                unchanged_hits=sum(
                    contains(x["computed"], x["strokes"])
                    for x in details
                    if x["k"] == k
                ),
                l1_geodesic=strongest[0],
                l1_operator=max(x[1] for x in bounds_k),
                limiting_delta=strongest[2],
                independent_phase_max_hits=ph["max_hits"],
                independent_beta=ph["beta"],
                intersection=json.dumps(ph["intersection"], separators=(",", ":")),
                worst_delta=worst["delta"],
                paper_log10=worst["paper_center"],
                computed_log10=worst["computed"],
                difference=worst["difference"],
            )
        )
    common = phase_summary(all_sets)
    return dict(
        status_scope="execution",
        paper_reproduced=False,
        points=187,
        readable=179,
        unchanged_hits=hits,
        negative_global_phase_hits=negative_hits,
        mean_infidelity=sum(infs) / 187,
        paper_nominal_mean=1e-5,
        difference_from_nominal_mean=sum(infs) / 187 - 1e-5,
        common_phase=common,
        independent_phase=per_k,
        independent_phase_total=sum(x["max_hits"] for x in per_k),
        convergence=dict(
            steps=[steps // 2, steps],
            inverse_probes=probes * len(all_sets),
            inverse_mismatches=mismatches,
            max_log10_change=max_log_change,
            decisions_changed=changes,
            max_raw_norm_error=max_norm,
            passed=max_log_change < 1e-3 and changes == 0,
        ),
        bounds_units="integral |Omega_new-Omega_old| dt; numerical estimates of analytic bounds",
        worst=max(details, key=lambda x: abs(x["difference"])),
        inputs_sha256={
            n: hashlib.sha256((source / n).read_bytes()).hexdigest()
            for n in ("pulse.csv", "reference.csv")
        },
    ), rows


def write(output):
    metrics, rows = evaluate(probes=997)
    check, _ = evaluate(steps=16384)
    metrics["extra_resolution"] = {
        "convergence": check["convergence"],
        "common_max_hits": check["common_phase"]["max_hits"],
        "individual_max_hits": [a["max_hits"] for a in check["independent_phase"]],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    with output.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return metrics


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True, type=Path)
    print(json.dumps(write(p.parse_args().output), ensure_ascii=False))
