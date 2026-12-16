"""Offline S4 sensitivity review. Run from directions/qec with --output DIR."""
import argparse
import csv
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path

import colmenarez_plus as plus

ROOT = plus.ROOT
RESULT = ROOT / "results/astra-colmenarez-review-20261217"
HIGH = ROOT / "results/colmenarez-highcount-20261216/metrics.json"
AUDIT = ROOT / "results/colmenarez-me-d11-20261217/metrics.json"
SAMPLE = plus.DEFAULT_SOURCE / "sampled.json"
REF = plus.DEFAULT_SOURCE / "reference.csv"
TARGET = ("rotated", "ME", 11, 5)


def geometry(d):
    if d < 3 or d % 2 == 0:
        raise ValueError(d)
    # One checkerboard colour, clipped to two opposite boundaries.
    faces = Counter()
    degree = Counter()
    for x in range(-1, d):
        for y in range(d - 1):
            if (x + y) % 2:
                continue
            face = [(i, j) for i in (x, x + 1) for j in (y, y + 1)
                    if 0 <= i < d]
            faces[len(face)] += 1
            degree.update(face)
    cx = sum(degree.values())
    return dict(data=len(degree), degree1=list(degree.values()).count(1),
                bulk=faces[4], boundary=faces[2], checks=sum(faces.values()),
                cx=cx, idle_slots=4 * sum(faces.values()) - cx)


def phase_classes(weight):
    """Count reduced data Z weights over all CX locations and Pauli faults."""
    counts = Counter()
    for i in range(weight):
        for data in "IXYZ":
            for target in "IXYZ":
                if data == target == "I":
                    continue
                n = int(data in "ZY") + (weight - i - 1) * (target in "ZY")
                counts[min(n, weight - n)] += 1
    return counts


def exposure(d, rx=1., internal_idle=0):
    g = geometry(d)
    if not 0 <= internal_idle <= g["idle_slots"] or rx < 0:
        raise ValueError("invalid noise weight")
    active = sum(g[name] * (15*w - phase_classes(w)[0])
                 for name, w in (("bulk", 4), ("boundary", 2)))
    return g["data"] * rx + active / 15 + internal_idle


def conditional_tail(local_errors, local_n, fig_errors, fig_n):
    # Given total failures, count their allocations to the two samples.
    total = local_errors + fig_errors
    return sum(math.comb(fig_n, j) * math.comb(local_n, total - j)
               for j in range(fig_errors + 1)) / math.comb(local_n + fig_n, total)


def compare():
    sample, points = plus.load_sampled(SAMPLE)
    refs = plus.load_reference(REF)
    high = json.loads(HIGH.read_text())
    audit = json.loads(AUDIT.read_text())
    if not sample["archive_sha256"] == high["archive_sha256"] == plus.SHA:
        raise ValueError("archive mismatch")
    merged = {plus.keyof(r): r for r in high["points"] if r["side"] == "X"}
    if set(merged) != {TARGET, ("rotated", "UE", 3, 5)}:
        raise ValueError("unexpected merge keys")
    rows = {}
    for row in points:
        key = plus.keyof(row)
        if key not in refs:
            continue
        n, e = row["shots"], row["errors"]
        if key in merged:
            m = merged[key]
            if (n, e) != (m["old_shots"], m["old_errors"]):
                raise ValueError("original counts disagree")
            n += m["new_shots"]
            e += m["new_errors"]
            if (n, e) != (m["combined_shots"], m["combined_errors"]):
                raise ValueError("merged counts disagree")
        q, h = refs[key]
        rows[key] = dict(d=row["d"], index=row["index"], p=row["p"], errors=e,
                         shots=n, local=e/n, figure=q, delta=e/n-q,
                         limit=plus.tolerance(q, h, n))
    t = rows[TARGET]
    for field, old in (("errors", "combined_errors"), ("shots", "combined_shots"),
                       ("figure", "figure"), ("limit", "limit")):
        if not math.isclose(t[field], audit["counts"][old]):
            raise ValueError(field)
    return rows


def interval(row):
    k = (row["d"] + 1) // 2
    q, tol, rate = row["figure"], row["limit"], row["local"]
    if not rate:
        if q > tol:
            raise ValueError("zero baseline cannot reach band")
        return 0., math.inf
    return (max(0., q-tol)/rate)**(1/k), ((q+tol)/rate)**(1/k)


def intersection(rows):
    return [max(r["r_min"] for r in rows), min(r["r_max"] for r in rows)]


def review():
    rows = compare()
    outside = [key for key, r in rows.items() if abs(r["delta"]) > r["limit"]]
    if len(rows) != 362 or outside != [TARGET]:
        raise ValueError("unexpected S4 baseline")
    t = rows[TARGET]
    required = (t["figure"]/t["local"])**(1/6)
    low = []
    for key, r in rows.items():
        if key[:2] != TARGET[:2] or r["p"] > .01:
            continue
        d = r["d"]
        k = (d+1)//2
        r["r_min"], r["r_max"] = interval(r)
        for bound in ("min", "max"):
            r["rx_" + bound] = max(0., 1 + (r["r_" + bound]-1)*exposure(d)/(d*d))
        r["center_transfer"] = r["local"] * required**k
        for name, rx in (("rx_zero", 0), ("rx_depol", 2/3), ("rx_half", .5)):
            r[name] = r["local"] * (exposure(d, rx)/exposure(d))**k
        low.append(r)
    controls = [r for r in low if r is not t]
    g = geometry(11)
    base = exposure(11)
    f_n = 10_000_000
    f_e = round(t["figure"] * f_n)
    tail = conditional_tail(t["errors"], t["shots"], f_e, f_n)
    metrics = dict(status="passed", paper_reproduced=False, new_shots=0,
                   readable=len(rows), outside=outside, geometry=g,
                   reduced_phase_weights={w: dict(phase_classes(w)) for w in (2, 4)},
                   exposure=base, required_r=required,
                   required_rx=1+(required-1)*base/g["data"],
                   max_idle_add_ratio=((base+g["idle_slots"])/base)**6,
                   target=t, low_points=len(low), control_interval=intersection(controls),
                   rx_control_interval=[max(r["rx_min"] for r in controls),
                                        min(r["rx_max"] for r in controls)],
                   d11_control_interval=intersection([r for r in controls if r["d"] == 11]),
                   other_outside={field: sum(abs(r[field]-r["figure"]) > r["limit"]
                                             for r in controls)
                                  for field in ("center_transfer", "rx_zero", "rx_depol", "rx_half")},
                   assumed_figure_shots=f_n, inferred_errors=f_e,
                   conditional_lower_tail=tail, bonferroni_362=min(1., tail*len(rows)))
    return metrics, low


def main(out):
    metrics, low = review()
    out.mkdir(parents=True, exist_ok=True)
    table = out / "comparison.csv"
    with table.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(low[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(low)
    plus.write_json(out / "metrics.json", metrics)
    sources = [SAMPLE, REF, HIGH, AUDIT, Path(plus.__file__), Path(__file__).resolve(),
               RESULT / "protocol.md", ROOT / "tests/test_astra_colmenarez_review.py"]
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sources}
    for file in (table, out / "metrics.json"):
        hashes[file.name] = hashlib.sha256(file.read_bytes()).hexdigest()
    plus.write_json(out / "run.json", dict(status="passed", exit_code=0,
                    scope="offline sensitivity review", python=sys.version.split()[0],
                    command="python3 -B scripts/astra_colmenarez_review.py --output DIR",
                    sha256=hashes))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    main(parser.parse_args().output)
