"""Independent logical plus-state replication, first at index 5, then all 450 settings."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import colmenarez_plus as plus

DEFAULT_SOURCE = plus.ROOT / "results/colmenarez-slice-20261215"
SEED_BASE = 20261217000
GRID = {k for k in plus.GRID if k[-1] == 5}
ORDINAL = {k: n for n, k in enumerate(sorted(plus.GRID))}
FIELDS = ("layout", "scheme", "d", "index", "p", "sample", "shots", "errors",
          "pL", "lower95", "upper95", "figure", "half_bar", "delta", "limit", "outside")


def wilson(errors, shots):
    z = 1.959963984540054
    p = errors / shots
    den = 1 + z*z/shots
    center = (p + z*z/(2*shots))/den
    half = z*math.sqrt(p*(1-p)/shots + z*z/(4*shots*shots))/den
    return [max(0., center-half), min(1., center+half)]


def validate(data, points, seed_base, grid):
    if data.get("archive_sha256") != plus.SHA or data.get("batch") != plus.BATCH:
        raise ValueError("archive fingerprint or batch mismatch")
    if type(data.get("workers")) is not int or data["workers"] < 1:
        raise ValueError("workers must be positive integer")
    if data.get("seed_base") != seed_base:
        raise ValueError("seed_base mismatch")
    seen = set()
    for r in points:
        if any(type(r.get(f)) is not int for f in ("d", "index", "shots", "errors", "seed")):
            raise ValueError("integer fields required")
        k = plus.keyof(r)
        if k not in grid or k in seen:
            raise ValueError("duplicate or out-of-grid point")
        seen.add(k)
        plus.validate_point(r)
        if r["seed"] != seed_base + ORDINAL[k]:
            raise ValueError("seed must use global 450-point ordinal")
        if "p" not in r or r["p"] is None or not math.isfinite(r["p"]):
            raise ValueError("physical noise p required")
        if not math.isclose(r["p"], plus.expected_p(k[-1]), rel_tol=5e-6):
            raise ValueError("noise mismatch")
    if seen != grid:
        raise ValueError("incomplete grid")
    if type(data.get("shots")) is not int or data["shots"] != sum(r["shots"] for r in points):
        raise ValueError("total shots mismatch")
    plus.verify_designs(points)


def load_inputs(sampled, old_directory, grid=GRID):
    data = json.loads(sampled.read_text(encoding="utf-8"))
    points = data.get("points")
    if not isinstance(points, list):
        raise ValueError("points list required")
    validate(data, points, SEED_BASE, grid)
    old, old_points = plus.load_sampled(old_directory / "sampled.json")
    validate(old, old_points, plus.SEED_BASE, plus.GRID)
    refs = plus.load_reference(old_directory / "reference.csv")
    return data, sorted(points, key=plus.keyof), old, old_points, refs


def analyze(sampled, old_directory, grid=GRID):
    data, points, old, old_points, refs = load_inputs(sampled, old_directory, grid)
    old_by_key = {plus.keyof(r): r for r in old_points}
    selected_refs = {k: v for k, v in refs.items() if k in grid}
    rows = []
    for new in points:
        k = plus.keyof(new)
        previous = old_by_key[k]
        # Structure must describe the same original circuit.
        for field in ("cx", "depth", "checks", "checks_mx", "checks_mz", "late_reset"):
            if new[field] != previous[field]:
                raise ValueError(f"old/new circuit structure differs: {k} {field}")
        combined = dict(new, shots=new["shots"]+previous["shots"],
                        errors=new["errors"]+previous["errors"])
        combined["pL"] = combined["errors"]/combined["shots"]
        combined["wilson95"] = wilson(combined["errors"], combined["shots"])
        combined.pop("seed")
        for label, r in (("old", previous), ("new", new), ("combined", combined)):
            out = plus.pair([r], {k: selected_refs[k]} if k in selected_refs else {})[0]
            out["sample"] = label
            rows.append(out)
    summary = {}
    for label in ("old", "new", "combined"):
        group = [r for r in rows if r["sample"] == label]
        summary[label] = dict(points=len(group), shots=sum(r["shots"] for r in group),
                              panels=plus.panel_trends(group),
                              readable=sum("figure" in r for r in group),
                              outside=sum(r.get("outside") == 1 for r in group),
                              in_tolerance=sum(r.get("outside") == 0 for r in group))
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    metrics = dict(paper_reproduced=False, indices=sorted({k[-1] for k in grid}),
                   archive_sha256=plus.SHA, batch=data["batch"],
                   seed_base=data["seed_base"], workers=data["workers"],
                   fixture_only=bool(data.get("fixture_only", False)),
                   input_sha256=dict(sampled=digest(sampled),
                                     old=digest(old_directory/"sampled.json"),
                                     reference=digest(old_directory/"reference.csv")),
                   tolerance_formula="3*sqrt(h*h+q*(1-q)/N)+0.002*q",
                   summary=summary,
                   old_outside_points=[r for r in rows if r["sample"] == "old"
                                       and r.get("outside") == 1], points=rows)
    return metrics, rows


def run_sampling(archive, workers, reuse=None):
    from concurrent.futures import ProcessPoolExecutor
    import stim
    from colmenarez_fig5 import inspect
    if type(workers) is not int or workers < 1:
        raise ValueError("workers must be positive")
    items = plus.load_circuits(archive)
    rows = []
    grid = GRID
    if reuse is not None:
        data = json.loads(reuse.read_text())
        rows = data["points"]
        validate(data, rows, SEED_BASE, GRID)
        if data.get("fixture_only") or data["workers"] != workers:
            raise ValueError("need an actual matching index=5 sample")
        grid = plus.GRID
    missing = grid - {plus.keyof(r) for r in rows}
    jobs = [(key, items[key], SEED_BASE+n)
            for n, key in enumerate(sorted(items)) if key in missing]
    for key, text, _ in jobs:
        inspect(stim.Circuit(text), key[-1])
    jobs.sort(key=lambda j: (j[0][2], j[0][3]), reverse=True)
    with ProcessPoolExecutor(workers) as pool:
        rows.extend(pool.map(plus.sample_plus, jobs))
    result = dict(archive_sha256=plus.SHA, batch=plus.BATCH, seed_base=SEED_BASE,
                  workers=workers, shots=sum(r["shots"] for r in rows), points=rows)
    validate(result, rows, SEED_BASE, grid)
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--sampled", type=Path)
    p.add_argument("--full", action="store_true", help="use all 450 points")
    p.add_argument("--reuse", type=Path, default=DEFAULT_SOURCE/"sampled.json",
                   help="30 new index=5 rows to reuse during --sample --full")
    p.add_argument("--old-directory", type=Path, default=plus.DEFAULT_SOURCE)
    p.add_argument("--sample", action="store_true")
    p.add_argument("--archive", type=Path, default=plus.ARCHIVE)
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args(argv)
    if args.workers < 1:
        p.error("--workers must be positive")
    source = DEFAULT_SOURCE/"full" if args.full else DEFAULT_SOURCE
    sampled = args.sampled or source/"sampled.json"
    if args.sample:
        sampled = args.output.parent/"sampled.json"
        if sampled.exists():
            raise FileExistsError(sampled)
        # Exclusive creation reserves the destination before expensive sampling.
        sampled.parent.mkdir(parents=True, exist_ok=True)
        with sampled.open("x", encoding="utf-8") as f:
            data = run_sampling(args.archive, args.workers, args.reuse if args.full else None)
            json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write("\n")
    metrics, rows = analyze(sampled, args.old_directory, plus.GRID if args.full else GRID)
    plus.write_json(args.output, metrics)
    with args.output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows({k: r.get(k) for k in FIELDS} for r in rows)
    print(json.dumps(dict(fixture_only=metrics["fixture_only"], summary=metrics["summary"]),
                     ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
