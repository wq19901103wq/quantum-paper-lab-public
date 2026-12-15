#!/usr/bin/env python3
"""Finite half-filled reservoir diagnosis; Python 3.11 standard library."""

import argparse
import csv
import hashlib
import io
import json
import math
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/tetris-supply-20261215/comparison.csv"
LOW, HIGH = 0.00175, 0.00185


@lru_cache(maxsize=None)
def shortage(m, n, h=None):
    """P(X<n), iid Bin(m,1/2) or Hypergeom(h,h/2,m).
    Normalize a mode-centered recurrence over the entire support.
    """
    if m < 0 or n < 0 or (h is not None and (h < m or h % 2)):
        raise ValueError("invalid population")
    if h is None:
        lo, hi, mode = 0, m, m // 2

        def ratio(k):
            return (m - k) / (k + 1)
    else:
        a = h // 2
        lo, hi = max(0, m - a), min(m, a)
        mode = min(hi, max(lo, ((m + 1) * (a + 1)) // (h + 2)))

        def ratio(k):
            return ((a - k) * (m - k)) / ((k + 1) * (a - m + k + 1))

    weights = [(mode, 1.0)]
    w = 1.0
    for k in range(mode, hi):
        w *= ratio(k)
        weights.append((k + 1, w))
    w = 1.0
    for k in range(mode - 1, lo - 1, -1):
        w /= ratio(k)
        weights.append((k, w))
    return math.fsum(w for k, w in weights if k < n) / math.fsum(w for _, w in weights)


def even_population(m, r):
    r = Fraction(r)
    return 2 * ((r.numerator * m + 2 * r.denominator - 1) // (2 * r.denominator))


def read_points():
    data = SOURCE.read_bytes()
    rows = []
    for r in csv.DictReader(io.StringIO(data.decode())):
        if r["kind"] != "point":
            continue
        rows.append(
            {
                k: (r[k] if k == "group" else int(r[k]))
                for k in ("group", "L", "N", "side", "sites", "trials", "observed")
            }
        )
    if len(rows) != 28 or sum(r["trials"] for r in rows) != 280000:
        raise ValueError("unexpected input budget")
    for r in rows:
        l = r["L"]
        side = l + 1 if r["group"] == "staggered" else math.ceil(math.sqrt(2) * l + 1)
        n = (l * l + 1) // 2 if r["group"] == "staggered" else l * l
        if (side, side * side, n) != (r["side"], r["sites"], r["N"]):
            raise ValueError("geometry changed")
    return rows, hashlib.sha256(data).hexdigest()


def weighted(rows, qs):
    return math.fsum(r["trials"] * q for r, q in zip(rows, qs)) / sum(
        r["trials"] for r in rows
    )


def reservoir_probs(rows, r):
    return [shortage(p["sites"], p["N"], even_population(p["sites"], r)) for p in rows]


def crossing(rows, target):
    # At r=1 the sample includes essentially the entire half-filled population.
    left, right = Fraction(1), Fraction(2)
    while weighted(rows, reservoir_probs(rows, right)) < target:
        right *= 2
        if right > 1024:
            raise ValueError("no crossing below ratio 1024")
    for _ in range(55):
        mid = (left + right) / 2
        if weighted(rows, reservoir_probs(rows, mid)) < target:
            left = mid
        else:
            right = mid
    # The right-hand plateau starts just after its largest preceding breakpoint.
    hs = [even_population(p["sites"], right) for p in rows]
    edge = max(Fraction(h - 2, p["sites"]) for p, h in zip(rows, hs))
    return edge


def scenario(rows, name, qs, ms=None, hs=None):
    ms = ms or [r["sites"] for r in rows]
    out = {
        "name": name,
        "rate": weighted(rows, qs),
        "difference_pp": 100 * (weighted(rows, qs) - 0.0018),
        "groups": {},
    }
    for g in ("compact", "staggered", "sequential"):
        ix = [i for i, p in enumerate(rows) if p["group"] == g]
        out["groups"][g] = {
            "rate": weighted([rows[i] for i in ix], [qs[i] for i in ix]),
            "expected": math.fsum(rows[i]["trials"] * qs[i] for i in ix),
        }
    # 27 independent streams; compact and sequential L10 share one count.
    streams = {}
    for p, q in zip(rows, qs):
        key = (p["group"] == "staggered", p["L"])
        if key in streams:
            if abs(streams[key][0] - q) > 1e-15:
                raise ValueError("inconsistent shared stream")
            streams[key][2] += 1
        else:
            streams[key] = [q, p["trials"], 1]
    variance = math.fsum(n * w * w * q * (1 - q) for q, n, w in streams.values())
    expected = out["rate"] * 280000
    delta = sum(p["observed"] for p in rows) - expected
    # Bernstein upper bound for old count >= observed, independent across streams.
    logbound = -delta * delta / (2 * (variance + 2 * delta / 3)) if delta > 0 else 0.0
    impossible = any(q == 0 and p["observed"] > 0 for p, q in zip(rows, qs))
    out.update(
        expected=expected,
        variance=variance,
        old_upper_tail_log10_bound=logbound / math.log(10),
        old_observations_impossible=impossible,
    )
    details = []
    for p, q, m, h in zip(rows, qs, ms, hs or [None] * len(rows)):
        details.append(
            dict(
                p,
                model=name,
                sample_sites=m,
                H=h,
                probability=q,
                variance_factor=(h - m) / (h - 1) if h else 1.0,
            )
        )
    return out, details


def build():
    rows, sha = read_points()
    iid = [shortage(p["sites"], p["N"]) for p in rows]
    lower, upper = crossing(rows, LOW), crossing(rows, HIGH)
    mid = (lower + upper) / 2
    selected = reservoir_probs(rows, mid)
    scenarios, details = [], []

    def add(name, qs, ms=None, hs=None):
        a, b = scenario(rows, name, qs, ms, hs)
        scenarios.append(a)
        if len(scenarios) <= 4:
            details.extend(b)

    add("iid_original", iid)
    add(
        "fixed_half_minimum_H",
        reservoir_probs(rows, 1),
        hs=[even_population(p["sites"], 1) for p in rows],
    )
    add(
        "fixed_half_window_midpoint",
        selected,
        hs=[even_population(p["sites"], mid) for p in rows],
    )
    extras = []
    for d in range(513):
        qs = [shortage(p["sites"] + d, p["N"]) for p in rows]
        rate = weighted(rows, qs)
        if LOW <= rate < HIGH:
            extras.append({"extra_sites": d, "rate": rate})
    # Exhaustive integer search; monotone iid shortage means later d cannot return.
    add(
        "iid_extra_first_hit" if extras else "iid_extra_nearest",
        [
            shortage(p["sites"] + (extras[0]["extra_sites"] if extras else 0), p["N"])
            for p in rows
        ],
        [p["sites"] + (extras[0]["extra_sites"] if extras else 0) for p in rows],
    )
    for label, transform in (
        ("iid_one_extra_row", lambda p: p["sites"] + p["side"]),
        ("iid_one_extra_row_and_column", lambda p: (p["side"] + 1) ** 2),
        (
            "iid_compact_floor",
            lambda p: (
                p["sites"]
                if p["group"] == "staggered"
                else math.floor(math.sqrt(2) * p["L"] + 1) ** 2
            ),
        ),
    ):
        ms = [transform(p) for p in rows]
        add(label, [shortage(m, p["N"]) for p, m in zip(rows, ms)], ms)
    # Exact rational boundary: H jumps immediately to the right.
    eps = Fraction(1, 10**14)
    boundaries = []
    for label, edge in (("lower", lower), ("upper", upper)):
        boundaries.append(
            {
                "edge": label,
                "ratio": str(edge),
                "at_rate": weighted(rows, reservoir_probs(rows, edge)),
                "right_rate": weighted(rows, reservoir_probs(rows, edge + eps)),
            }
        )
    metrics = {
        "scope": "required_conditions_diagnosis_not_original_reproduction",
        "source": {
            "path": "results/tetris-supply-20261215/comparison.csv",
            "sha256": sha,
        },
        "paper": {
            "url": "https://arxiv.org/pdf/2210.10364v2#page=6",
            "shortage_rate": 0.0018,
            "trials_per_point": 10000,
        },
        "budget": {
            "points": 28,
            "point_trials": 280000,
            "unique_stream_trials": 270000,
            "new_monte_carlo_trials": 0,
            "training": 0,
        },
        "observed_rate": sum(p["observed"] for p in rows) / 280000,
        "target": {"lower_inclusive": LOW, "upper_exclusive": HIGH},
        "common_ratio": {
            "rule": "H=2*ceil(r*M/2)",
            "lower_exclusive": str(lower),
            "upper_inclusive": str(upper),
            "selected": str(mid),
            "selected_float": float(mid),
            "boundaries": boundaries,
        },
        "extra_sites_search": {
            "range_inclusive": [0, 512],
            "hits": extras,
            "rate_at_512": weighted(
                rows, [shortage(p["sites"] + 512, p["N"]) for p in rows]
            ),
        },
        "scenarios": scenarios,
    }
    return metrics, details


def render():
    metrics, rows = build()
    out = io.StringIO(newline="")
    fields = [
        "model",
        "group",
        "L",
        "N",
        "side",
        "sites",
        "sample_sites",
        "H",
        "trials",
        "observed",
        "probability",
        "variance_factor",
    ]
    writer = csv.DictWriter(
        out, fieldnames=fields, lineterminator="\n", extrasaction="ignore"
    )
    writer.writeheader()
    writer.writerows(rows)
    return json.dumps(
        metrics, ensure_ascii=False, indent=2, allow_nan=False
    ) + "\n", out.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=Path("replay/tetris-reservoir/metrics.json")
    )
    args = parser.parse_args()
    metrics, table = render()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(metrics, encoding="utf-8")
    args.output.with_name("comparison.csv").write_text(table, encoding="utf-8")


if __name__ == "__main__":
    main()
