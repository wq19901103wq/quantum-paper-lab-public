"""Fresh fixed-budget estimates for Fern Tables III and IV, five-qubit code."""

import argparse
import csv
import hashlib
import json
import math
import statistics
import tempfile
from pathlib import Path

import fern_five_threshold as first

HERE = first.HERE.parent / "fern-five-precision-20261217"
GROUPS = 128
FACTORS = {
    ("III", 4): 96,
    ("III", 5): 24,
    ("III", 6): 9,
    ("III", 7): 3,
    ("IV", 3): 960,
    ("IV", 4): 320,
    ("IV", 5): 96,
    ("IV", 6): 28,
    ("IV", 7): 8,
}


def plan(table, level):
    paper = first.PRINTED[table][level - 8]
    center = float(paper.split("(")[0])
    start = 20261217000000 + ({"III": 3, "IV": 4}[table]) * 10000 + level * 1000
    return dict(
        table=table,
        level=level,
        printed=paper,
        ref_pct=center,
        trees_per_group=2048 * FACTORS[table, level],
        seeds=list(range(start, start + GROUPS)),
        kernel=first.KERNEL,
    )


def dump(path, obj):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(obj, allow_nan=False, separators=(",", ":")) + "\n")
    temp.replace(path)


def sample(folder, exe, cfg, grid):
    """One checkpoint per group. A new grid replays the same physical draws."""
    sums = []
    for seed in cfg["seeds"]:
        meta = dict(cfg, grid=grid, seed=seed)
        del meta["seeds"]
        tag = hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
        path = folder / f"{seed}-{tag}.json"
        if not path.exists():
            values = first.mc.sample(
                cfg["table"],
                cfg["level"],
                cfg["ref_pct"] / 100,
                [p / 100 for p in grid],
                1,
                cfg["trees_per_group"],
                seed,
                exe,
            )
            if [r["p"] for r in values] != [p / 100 for p in grid] or any(
                v["trees"] != cfg["trees_per_group"] or v["group"] != 0 for v in values
            ):
                raise ValueError("wrong grid or batch size")
            dump(
                path,
                dict(
                    meta,
                    sums=[
                        [v["sum_w_h_minus_1"], v["sum_w"], v["sum_w2"]] for v in values
                    ],
                ),
            )
        data = json.loads(path.read_text())
        sums.append(data.pop("sums"))
        if data != meta or len(sums[-1]) != len(grid):
            raise ValueError("wrong checkpoint")
    return dict(grid=grid, sums=sums)


def pool(cfg, data):
    n = cfg["trees_per_group"]
    if len(data["sums"]) != GROUPS or any(
        len(g) != len(data["grid"]) for g in data["sums"]
    ):
        raise ValueError("incomplete batches")
    scores = []
    ess = []
    for p, groups in zip(data["grid"], zip(*data["sums"], strict=True), strict=True):
        if abs(p - cfg["ref_pct"]) > 0.0200000001:
            raise ValueError("outside window")
        for s, w, w2 in groups:
            if not (
                0 < w * w <= n * w2 * (1 + 1e-12) and abs(s) <= w and math.isfinite(w2)
            ):
                raise ValueError("invalid weights")
            if p == cfg["ref_pct"] and (w != n or w2 != n):
                raise ValueError("central weights must be one")
        s, w, w2 = map(math.fsum, zip(*groups, strict=True))
        scores.append(s / (GROUPS * n))
        ess.append(w * w / w2)
    return scores, min(ess)


def jackknife(cfg, data, scores, stride):
    roots = []
    for rows in data["sums"]:
        values = [
            (v * GROUPS - r[0] / cfg["trees_per_group"]) / (GROUPS - 1)
            for v, r in zip(scores, rows, strict=True)
        ]
        roots.append(first.root(data["grid"][::stride], values[::stride]))
    return None if None in roots else statistics.pstdev(roots) * math.sqrt(GROUPS - 1)


def evaluate(cfg, get):
    ref = cfg["ref_pct"]
    grid = [ref + i * 0.005 for i in range(-4, 5)]
    data = get(grid)
    scores, ess = pool(cfg, data)
    center = first.root(grid, scores)
    se = jackknife(cfg, data, scores, 1)
    coarse = jackknife(cfg, data, scores, 2)
    lo = hi = local = delta = None
    if center is not None:
        points = dict(zip(grid, scores, strict=True))
        probe = [
            max(grid[0], center - 0.49 * first.WIDTH),
            min(grid[-1], center + 0.49 * first.WIDTH),
        ]
        for _ in range(80):
            vals, eff = pool(cfg, get(probe))
            ess = min(ess, eff)
            points.update(zip(probe, vals, strict=True))
            lo = max(p for p, v in points.items() if v <= 0)
            hi = min(p for p, v in points.items() if v >= 0)
            if hi < lo:
                raise ValueError("inconsistent signs")
            if hi - lo <= first.WIDTH:
                local = (hi + lo) / 2
                delta = local - ref
                break
            probe = [(hi + lo) / 2]
    total = cfg["trees_per_group"] * GROUPS
    ok = (
        ess >= 0.1 * total
        and delta is not None
        and se is not None
        and coarse is not None
    )
    return dict(
        table=cfg["table"],
        level=cfg["level"],
        paper=cfg["printed"],
        ref_pct=ref,
        local_pct=local,
        delta_pp=delta,
        se_pp=se,
        three_se_pp=None if se is None else 3 * se,
        five_point_se_pp=coarse,
        trees=total,
        min_effective_trees=ess,
        bracket_lo=lo,
        bracket_hi=hi,
        assessed=ok,
        passed=ok and abs(delta) <= first.TOL and 3 * se <= first.TOL,
    )


def calculate(folder=None):
    prior = first.comparison(json.loads((first.HERE / "batches.json").read_text()))
    if not all(c["passed"] for c in prior["controls"]):
        raise ValueError("low levels disagree with enumeration")
    saved = None if folder else iter(json.loads((HERE / "batches.json").read_text()))
    batches = []
    results = []
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td) / "mc"
        if folder:
            folder.mkdir(parents=True, exist_ok=True)
            first.mc.build(exe)
        for table, level in FACTORS:
            cfg = plan(table, level)
            if saved is not None:
                batch = next(saved)
                if batch["config"] != cfg:
                    raise ValueError("unexpected configuration")
                grids = iter(batch["measurements"])

                def get(grid):
                    entry = next(grids)
                    if grid != entry["grid"]:
                        raise ValueError("unexpected grid")
                    return entry
            else:
                batch = dict(config=cfg, measurements=[])

                def get(grid):
                    entry = sample(folder, exe, cfg, grid)
                    batch["measurements"].append(entry)
                    return entry

            row = evaluate(cfg, get)
            if saved is not None and next(grids, None) is not None:
                raise ValueError("extra grids")
            if folder:
                dump(folder / f"{table}-{level}.result.json", row)
                print(row, flush=True)
            batches.append(batch)
            results.append(row)
    if saved is not None and next(saved, None) is not None:
        raise ValueError("extra cells")
    return batches, dict(
        source="quant-ph/0703258v3 Tables III/IV, five-qubit code",
        controls=prior["controls"],
        groups=GROUPS,
        tolerance_pp=first.TOL,
        total_trees=sum(r["trees"] for r in results),
        passed=sum(r["passed"] for r in results),
        comparisons=results,
        paper_reproduced=False,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--simulate", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    batches, report = calculate(args.simulate)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.simulate:
        dump(args.output.with_name("batches.json"), batches)
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(
            f, fieldnames=list(report["comparisons"][0]), lineterminator="\n"
        )
        w.writeheader()
        w.writerows(report["comparisons"])
    dump(args.output, report)


if __name__ == "__main__":
    main()
