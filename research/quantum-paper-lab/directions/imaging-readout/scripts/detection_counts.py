#!/usr/bin/env python3
"""Integer-count feasibility of Winklmann et al. Fig. 11 paper markers.

Offline, standard-library only. Reads the Fig. 11 reference CSV and the two
archived author-simulator metrics files. No simulation is run.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "results/detection-fig11-20261215/reference.csv"
DETECTION = ROOT / "results/author-detection-full-20261102/metrics.json"
PHASE = ROOT / "results/author-phase-detection-full-20261102/metrics.json"
METHODS = ("GNS", "ROI", "RL", "SR", "Wiener")
EXPOSURES = (5, 10, 15, 20, 25, 30, 35, 40)
HALF_WIDTH_PT = 0.19925
SITES = 160000
HALF_D = SITES // 2
EPS = 1e-9


def load_reference(path=REFERENCE):
    """Return {(exposure_ms, method, kind): (p, low, high, pt_per_decade)}."""
    out = {}
    with open(path, newline="", encoding="utf8") as stream:
        for raw in csv.DictReader(stream):
            ms = int(round(float(raw["exposure_ms"])))
            y = float(raw["y_pt"])
            ppd = float(raw["pt_per_decade"])
            p = 10.0 ** (-y / ppd)
            w = HALF_WIDTH_PT / ppd
            key = (ms, raw["method"], raw["kind"].upper())
            if key in out:
                raise ValueError(f"duplicate reference point {key}")
            out[key] = (p, p * 10.0 ** (-w), p * 10.0**w, ppd)
    expected = {(ms, m, k) for ms in EXPOSURES for m in METHODS for k in ("FP", "FN")}
    if set(out) != expected:
        raise ValueError("reference CSV must contain the 80 Fig. 11 points")
    return out


def _denominators(records):
    by = {}
    for r in records:
        ms = int(round(float(r["exposure_ms"])))
        pair = (int(r["empty_sites"]), int(r["occupied_sites"]))
        by.setdefault(ms, set()).add(pair)
    for ms, pairs in by.items():
        if len(pairs) != 1:
            raise ValueError(f"denominators differ across methods at {ms} ms")
        e, o = next(iter(pairs))
        if e + o != SITES:
            raise ValueError(f"site total is not {SITES} at {ms} ms")
    return {ms: next(iter(pairs)) for ms, pairs in by.items()}


def load_denominators(detection=DETECTION, phase=PHASE):
    """Per-exposure local (empty, occupied); check both archives and duplicates."""
    det = json.loads(Path(detection).read_text(encoding="utf8"))
    pha = json.loads(Path(phase).read_text(encoding="utf8"))
    det_d = _denominators(det["records"])
    pha_d = _denominators(pha["records"])
    if det_d != pha_d:
        raise ValueError("detection and phase archives have different denominators")
    det_rates = {
        (int(round(float(r["exposure_ms"]))), r["algorithm"]): (
            r["fp"],
            r["fn"],
            r["empty_sites"],
            r["occupied_sites"],
        )
        for r in det["records"]
        if r["algorithm"] == "sr_npr"
    }
    pha_rates = {
        (int(round(float(r["exposure_ms"]))), r["algorithm"]): (
            r["fp"],
            r["fn"],
            r["empty_sites"],
            r["occupied_sites"],
        )
        for r in pha["records"]
        if r["algorithm"] == "sr_npr"
    }
    if not set(EXPOSURES) <= {k[0] for k in det_rates} or det_rates != pha_rates:
        raise ValueError("duplicate sr_npr counts differ between archives")
    return {ms: det_d[ms] for ms in EXPOSURES}


def has_integer(low, high, denominator):
    """Return the inclusive integer range [lo, hi] with low <= lo/D <= hi/D."""
    lo = max(0, math.ceil(low * denominator - EPS))
    hi = math.floor(high * denominator + EPS)
    return lo, hi


def point_stats(record, denominator):
    """(number of feasible counts, nearest count, signed offset in PDF pt)."""
    p, low, high, ppd = record
    lo, hi = has_integer(low, high, denominator)
    n = max(0, hi - lo + 1)
    nearest = int(math.floor(p * denominator + 0.5))
    count = min(max(nearest, lo), hi) if n else nearest
    offset = ppd * math.log10((count / denominator) / p) if count > 0 else float("inf")
    return n, count, offset


def _add_interval(intervals, value):
    if intervals and intervals[-1][1] + 1 == value:
        intervals[-1][1] = value
    else:
        intervals.append([value, value])


def feasible_envelopes(reference):
    """Enumerate E=1..SITES-1 shared by five methods and FP/FN per exposure."""
    constraints = []
    for ms in EXPOSURES:
        for kind in ("FP", "FN"):
            for method in METHODS:
                _, low, high, _ = reference[(ms, method, kind)]
                constraints.append((ms, kind, method, kind == "FP", low, high))
    per_exp = {ms: [] for ms in EXPOSURES}
    common = []
    totals = {ms: 0 for ms in EXPOSURES}
    singles = {c[:3]: 0 for c in constraints}
    omit_exp = {ms: 0 for ms in EXPOSURES}
    omit_point = {c[:3]: 0 for c in constraints}
    for e in range(1, SITES):
        o = SITES - e
        failed_exp = set()
        fails = []
        for ms, kind, method, is_fp, low, high in constraints:
            lo, hi = has_integer(low, high, e if is_fp else o)
            if lo <= hi:
                singles[(ms, kind, method)] += 1
            else:
                failed_exp.add(ms)
                fails.append((ms, kind, method))
        for ms in EXPOSURES:
            if ms not in failed_exp:
                _add_interval(per_exp[ms], e)
                totals[ms] += 1
        if not failed_exp:
            _add_interval(common, e)
        if len(failed_exp) == 1:
            omit_exp[next(iter(failed_exp))] += 1
        if len(fails) == 1:
            omit_point[fails[0]] += 1
    return per_exp, totals, common, singles, omit_exp, omit_point


def summarize(intervals, total=None):
    if not intervals:
        return {"groups": 0, "lo": None, "hi": None, "total": 0, "rep": []}
    if total is None:
        total = sum(hi - lo + 1 for lo, hi in intervals)
    widest = max(intervals, key=lambda x: (x[1] - x[0], -x[0]))
    return {
        "groups": len(intervals),
        "lo": intervals[0][0],
        "hi": intervals[-1][1],
        "total": total,
        "rep": widest,
    }


def failures_at(reference, e):
    failed = []
    for ms in EXPOSURES:
        for kind in ("FP", "FN"):
            for method in METHODS:
                _, low, high, _ = reference[(ms, method, kind)]
                d = e if kind == "FP" else SITES - e
                lo, hi = has_integer(low, high, d)
                if lo > hi:
                    failed.append(f"{ms}/{kind}/{method}")
    return failed


def analyse(reference, local_denominators):
    per_exp, totals, common_ints, singles, omit_exp, omit_point = feasible_envelopes(
        reference
    )
    per_exp_json = []
    for ms in EXPOSURES:
        item = {"ms": ms}
        item.update(summarize(per_exp[ms], totals[ms]))
        per_exp_json.append(item)
    common = summarize(common_ints)
    half_rows, local_rows, half_bad, local_bad = [], [], [], []
    for ms in EXPOSURES:
        e_local, o_local = local_denominators[ms]
        for method in METHODS:
            for kind in ("FP", "FN"):
                rec = reference[(ms, method, kind)]
                hr = point_stats(rec, HALF_D)
                ld = e_local if kind == "FP" else o_local
                lr = point_stats(rec, ld)
                half_rows.append((ms, method, kind, rec[0], *hr))
                local_rows.append((ms, method, kind, rec[0], ld, *lr))
                if hr[0] == 0:
                    half_bad.append(f"{ms}/{kind}/{method}")
                if lr[0] == 0:
                    local_bad.append(f"{ms}/{kind}/{method}")
    min_exp = min(EXPOSURES, key=lambda x: totals[x])
    min_point = min(singles, key=lambda k: (singles[k], k))
    drop_exp = max(EXPOSURES, key=lambda x: (omit_exp[x], -x))
    drop_point = max(omit_point, key=lambda k: (omit_point[k], k))
    out = {
        "paper_reproduced": False,
        "scope": "Fig. 11 integer-count feasibility only; not a reproduction",
        "half_width_pt": HALF_WIDTH_PT,
        "sites_per_exposure": SITES,
        "per_exposure_feasible_E": per_exp_json,
        "same_denominator_8_exposures": common,
        "half_80000": {
            "points": 80,
            "reachable": 80 - len(half_bad),
            "unreachable": len(half_bad),
            "bad": half_bad,
        },
        "local_denominators": {
            "points": 80,
            "reachable": 80 - len(local_bad),
            "unreachable": len(local_bad),
            "bad": local_bad,
        },
        "strongest": {
            "min_exposure": [min_exp, totals[min_exp]],
            "min_point": ["/".join(map(str, min_point)), singles[min_point]],
            "omit_exposure_gain": [drop_exp, omit_exp[drop_exp]],
            "omit_point_gain": ["/".join(map(str, drop_point)), omit_point[drop_point]],
            "common_lo_guard": failures_at(reference, common["lo"] - 1)
            if common["lo"] and common["lo"] > 1
            else [],
            "common_hi_guard": failures_at(reference, common["hi"] + 1)
            if common["hi"] and common["hi"] < SITES - 1
            else [],
        },
    }
    return out, half_rows, local_rows


def write_csv(path, half_rows, local_rows):
    header = [
        "exposure_ms",
        "method",
        "kind",
        "paper_rate",
        "reachable_counts_80000",
        "nearest_80000",
        "residual_pt_80000",
        "D_local",
        "reachable_counts_local",
        "nearest_local",
        "residual_pt_local",
    ]
    local_map = {(r[0], r[1], r[2]): r for r in local_rows}
    with open(path, "w", newline="", encoding="utf8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        for ms, method, kind, p, n_h, k_h, r_h in half_rows:
            _, _, _, _, d_l, n_l, k_l, r_l = local_map[(ms, method, kind)]
            writer.writerow(
                [
                    ms,
                    method,
                    kind,
                    f"{p:.9g}",
                    n_h,
                    k_h,
                    f"{r_h:.4f}",
                    d_l,
                    n_l,
                    k_l,
                    f"{r_l:.4f}",
                ]
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, help="new directory/metrics.json")
    args = parser.parse_args()
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    metrics, half_rows, local_rows = analyse(load_reference(), load_denominators())
    out_path.write_text(
        json.dumps(metrics, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf8",
    )
    write_csv(out_path.parent / "comparison.csv", half_rows, local_rows)


if __name__ == "__main__":
    main()
