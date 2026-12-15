"""Continuous first-hit DEJMPS/Bennett ratio in [0.501,0.55] for targets 0.90/0.94."""

import argparse, csv, json
from decimal import Decimal as D, localcontext
from pathlib import Path
from dejmps_stopping import trajectory

ROOT = Path(__file__).resolve().parents[1]
LO, HI = D("0.501"), D("0.55")
TARGETS = (D("0.90"), D("0.94"))
LOW, HIGH = D(900), D(1100)
PRECS, MAXR = (50, 90), 1024
TOL, CONV = D("1e-30"), D("1e-25")


def at(a, dt, r):
    e, _, y = list(trajectory(a, dt, r))[-1]
    return e, y


def first(a, dt, t):
    for e, r, y in trajectory(a, dt, MAXR):
        if 1 - e >= t:
            return r, y
    raise ArithmeticError("round budget")


def rf(a, d, b):
    return at(a, True, d)[1] / at(a, False, b)[1]


def bisect(f, lo, hi):
    fl, fh = f(lo), f(hi)
    if not fl:
        return lo
    if not fh:
        return hi
    if (fl < 0) == (fh < 0):
        raise ArithmeticError("bracket")
    for _ in range(160):
        mid = (lo + hi) / 2
        fm = f(mid)
        if not fm:
            return mid
        if (fl < 0) == (fm < 0):
            lo, fl = mid, fm
        else:
            hi, fh = mid, fm
        if hi - lo <= TOL:
            break
    return (lo + hi) / 2


def dual(a, dt, r):
    A = a
    B = C = E = (1 - a) / 3
    dA = D(1)
    dB = dC = dE = -D(1) / 3
    y, dy = D(1), D(0)
    for s in range(1, r + 1):
        g = A * A + B * B
        dg = 2 * (A * dA + B * dB)
        x = 2 * C * E
        dx = 2 * (dC * E + C * dE)
        z = C * C + E * E
        dz = 2 * (C * dC + E * dE)
        w = 2 * A * B
        dw = 2 * (dA * B + A * dB)
        p = g + x + z + w
        q = dg + dx + dz + dw
        dy = (dy * p + y * q) / 2
        y = y * p / 2
        bad, db = x + z + w, dx + dz + dw
        er = bad / p
        de = (db * p - bad * q) / (p * p)
        if s == r:
            return er, de, y, dy
        A, dA = g / p, (dg * p - g * q) / (p * p)
        if dt:
            B, dB = x / p, (dx * p - x * q) / (p * p)
            C, dC = z / p, (dz * p - z * q) / (p * p)
            E, dE = w / p, (dw * p - w * q) / (p * p)
        else:
            B = C = E = er / 3
            dB = dC = dE = de / 3
    raise AssertionError


def slope(a, d, b):
    _, _, yd, dyd = dual(a, True, d)
    _, _, yb, dyb = dual(a, False, b)
    return dyd / yd - dyb / yb


def sgn(x):
    return (x > 0) - (x < 0)


def parts(lo, hi, d, b, k=0):
    xs = (lo, (3 * lo + hi) / 4, (lo + hi) / 2, (lo + 3 * hi) / 4, hi)
    ss = [sgn(slope(x, d, b)) for x in xs]
    if all(s == -1 for s in ss) or all(s == 1 for s in ss):
        return [(lo, hi)]
    if k >= 12:
        raise ArithmeticError("monotonicity")
    mid = (lo + hi) / 2
    return parts(lo, mid, d, b, k + 1) + parts(mid, hi, d, b, k + 1)


def analyze(prec):
    with localcontext() as ctx:
        ctx.prec = prec
        targets, segs = [], []
        for t in TARGETS:
            tk = str(t)
            sw = []
            bounds = {}
            for name, dt in (("deutsch", True), ("bennett", False)):
                r0, _ = first(LO, dt, t)
                r1, _ = first(HI, dt, t)
                found = []
                for r in range(r1, r0 + 1):

                    def f(a, r=r, dt=dt):
                        return 1 - at(a, dt, r)[0] - t

                    fl, fh = f(LO), f(HI)
                    if not fl:
                        x = LO
                    elif not fh:
                        x = HI
                    elif (fl < 0) == (fh < 0):
                        continue
                    else:
                        x = bisect(f, LO, HI)
                    if not dual(x, dt, r)[1] < 0:
                        raise ArithmeticError("switch sign")
                    found.append((x, r))
                if len(found) != r0 - r1:
                    raise ArithmeticError("switch count")
                bounds[name] = [r0, r1]
                sw += [
                    {"initial": x, "protocol": name, "from": r + 1, "to": r}
                    for x, r in found
                ]
            bps = sorted(set([LO, HI] + [s["initial"] for s in sw]))
            cells = []
            for lo, hi in zip(bps, bps[1:]):
                mid = (lo + hi) / 2
                cells.append((lo, hi, first(mid, True, t)[0], first(mid, False, t)[0]))
            for s in sw:
                i = bps.index(s["initial"])
                if i in (0, len(bps) - 1):
                    raise ArithmeticError("boundary switch")
                left, right = cells[i - 1], cells[i]
                pair = (
                    (left[2], right[2])
                    if s["protocol"] == "deutsch"
                    else (left[3], right[3])
                )
                if pair != (s["from"], s["to"]):
                    raise ArithmeticError("transition")
                rl = rf(s["initial"], left[2], left[3])
                rr = rf(s["initial"], right[2], right[3])
                s["left_rounds"], s["right_rounds"] = (
                    [left[2], left[3]],
                    [right[2], right[3]],
                )
                s["ratio_left"], s["ratio_right"], s["jump_factor"] = rl, rr, rr / rl
            sw.sort(key=lambda s: s["initial"])
            windows = []
            for lo, hi, d, b in cells:
                for plo0, phi0 in parts(lo, hi, d, b):
                    pts = [plo0, phi0]
                    for th in (LOW, HIGH):
                        g = lambda a, d=d, b=b, th=th: rf(a, d, b) - th
                        gl, gh = g(plo0), g(phi0)
                        if not gl:
                            pts.append(plo0)
                        elif not gh:
                            pts.append(phi0)
                        elif (gl < 0) != (gh < 0):
                            pts.append(bisect(g, plo0, phi0))
                    pts = sorted(set(pts))
                    for plo, phi in zip(pts, pts[1:]):
                        if phi <= plo:
                            continue
                        rl, rh = rf(plo, d, b), rf(phi, d, b)
                        inside = LOW <= rf((plo + phi) / 2, d, b) <= HIGH
                        segs.append(
                            {
                                "target": tk,
                                "lo": plo,
                                "hi": phi,
                                "deutsch_rounds": d,
                                "bennett_rounds": b,
                                "ratio_lo": rl,
                                "ratio_hi": rh,
                                "in_window": inside,
                            }
                        )
                        if inside:
                            if (
                                windows
                                and windows[-1]["hi"] == plo
                                and (
                                    windows[-1]["deutsch_rounds"],
                                    windows[-1]["bennett_rounds"],
                                )
                                == (d, b)
                            ):
                                windows[-1]["hi"], windows[-1]["ratio_hi"] = phi, rh
                            else:
                                windows.append(
                                    {
                                        "lo": plo,
                                        "hi": phi,
                                        "deutsch_rounds": d,
                                        "bennett_rounds": b,
                                        "ratio_lo": rl,
                                        "ratio_hi": rh,
                                    }
                                )
            gap = abs(
                sum((s["hi"] - s["lo"] for s in segs if s["target"] == tk), D(0))
                - (HI - LO)
            )
            if gap > D("1e-40"):
                raise ArithmeticError("partition gap")
            eps = D("1e-20")
            for w in windows:
                if not (
                    LOW - eps <= w["ratio_lo"] <= HIGH + eps
                    and LOW <= w["ratio_hi"] <= HIGH
                    and LOW
                    <= rf(
                        (w["lo"] + w["hi"]) / 2,
                        w["deutsch_rounds"],
                        w["bennett_rounds"],
                    )
                    <= HIGH
                ):
                    raise ArithmeticError("window boundary")
            wl = sum((w["hi"] - w["lo"] for w in windows), D(0))
            exp = sum(v[0] - v[1] for v in bounds.values())
            if len(sw) != exp:
                raise ArithmeticError("switch coverage")
            ends = {}
            for key, a in (("left", LO), ("right", HI)):
                d, yd = first(a, True, t)
                b, yb = first(a, False, t)
                ends[key] = {
                    "initial": a,
                    "deutsch_rounds": d,
                    "bennett_rounds": b,
                    "deutsch_yield": yd,
                    "bennett_yield": yb,
                    "ratio": yd / yb,
                }
            targets.append(
                {
                    "target": tk,
                    "bounds_rounds": bounds,
                    "switch_count": {"expected": exp, "found": len(sw)},
                    "switches": sw,
                    "cells": len(cells),
                    "window_intervals": windows,
                    "window_length": wl,
                    "coverage_fraction": wl / (HI - LO),
                    "partition_gap": gap,
                    "endpoints": ends,
                }
            )
        return {"targets": targets, "segments": segs}


def max_diff(a, b):
    if isinstance(a, dict):
        if set(a) != set(b):
            raise ArithmeticError("structure")
        return max((max_diff(a[k], b[k]) for k in a), default=D(0))
    if isinstance(a, list):
        if len(a) != len(b):
            raise ArithmeticError("length")
        return max((max_diff(x, y) for x, y in zip(a, b)), default=D(0))
    if isinstance(a, D):
        return abs(a - b)
    if a != b:
        raise ArithmeticError("value")
    return D(0)


def cross_check(high):
    stop = json.loads(
        (ROOT / "results/dejmps-stopping-20261215/metrics.json").read_text(
            encoding="utf-8"
        )
    )
    bins = stop["first_hits"]["matching_bins"]
    diffs = []
    rows = {}
    for item in high["targets"]:
        t, ep = D(item["target"]), item["endpoints"]["right"]
        row = next(
            r
            for r in bins
            if D(r["initial"]) == HI and D(r["error_lo"]) <= 1 - t < D(r["error_hi"])
        )
        if (int(row["deutsch_rounds"]), int(row["bennett_rounds"])) != (
            ep["deutsch_rounds"],
            ep["bennett_rounds"],
        ):
            raise ArithmeticError("archived rounds")
        diffs += [
            abs(ep[k] - D(row[k])) for k in ("ratio", "deutsch_yield", "bennett_yield")
        ]
        rows[item["target"]] = ep
    sd = max(diffs)
    if sd >= D("1e-12"):
        raise ArithmeticError("stopping mismatch")
    with (ROOT / "results/dejmps-20261214/sensitivity.csv").open(
        encoding="utf-8", newline=""
    ) as f:
        row = next(
            r
            for r in csv.DictReader(f)
            if D(r["initial"]) == HI
            and r["rule"] == "first_hit"
            and D(r["target"]) == D("0.90")
        )
    ep = rows["0.90"]
    if (ep["deutsch_rounds"], ep["bennett_rounds"]) != (
        int(row["round"]),
        int(row["bennett_round"]),
    ):
        raise ArithmeticError("sensitivity rounds")
    sr = abs(ep["ratio"] / D(row["ratio"]) - 1)
    if sr >= D("1e-12"):
        raise ArithmeticError("sensitivity ratio")
    return {
        "stopping_max_abs_diff": sd,
        "sensitivity_0.90_ratio_rel_diff": sr,
        "point_0.55": rows,
    }


def fmt(x):
    return format(x, ".19e")


def clean(o):
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, list):
        return [clean(v) for v in o]
    return fmt(o) if isinstance(o, D) else o


def solve():
    low, high = analyze(PRECS[0]), analyze(PRECS[1])
    diff = max_diff(low, high)
    if diff >= CONV:
        raise ArithmeticError("precision")
    metrics = {
        "domain": [fmt(LO), fmt(HI)],
        "targets": high["targets"],
        "window": [int(LOW), int(HIGH)],
        "coverage_basis": "window length / 0.049; partition gap checked",
        "cross_check": cross_check(high),
        "convergence": {"precisions": list(PRECS), "max_abs_diff": diff},
        "model": "ideal Werner; Deutsch Eq(7,10); Bennett A1-A3+erratum; first F>=target; yield product p/2",
        "limitation": "Local first-hit diagnostic, not the paper's unspecified stopping rule; numerical root isolation and derivative signs, not a global proof.",
        "paper_reproduced": False,
    }
    return metrics, high["segments"]


def write_outputs(metrics, segments, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(clean(metrics), indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    fields = [
        "target",
        "lo",
        "hi",
        "deutsch_rounds",
        "bennett_rounds",
        "ratio_lo",
        "ratio_hi",
        "in_window",
    ]
    with output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for row in segments:
            out = {k: row[k] for k in fields}
            for k in ("lo", "hi", "ratio_lo", "ratio_hi"):
                out[k] = fmt(out[k])
            w.writerow(out)


def run(output):
    write_outputs(*solve(), output)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    run(p.parse_args().output)
