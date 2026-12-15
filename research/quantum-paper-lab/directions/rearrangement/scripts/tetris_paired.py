#!/usr/bin/env python3
"""Offline shared-stream diagnosis for Wang Fig.3; Python 3 standard library."""
import argparse
import ast
import csv
from decimal import Decimal, localcontext
import hashlib
import json
import math
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
ARCHIVE = "results/tetris-fig3-20261211/metrics.json"
OLD = "results/tetris-supply-20261215/metrics.json"
SIZES = {"compact": list(range(10, 32, 3)),
         "staggered": list(range(10, 47, 3)),
         "sequential": [3, 5, 7, 10, 12, 14, 17]}


def audit_source(source):
    """Fail closed if the audited generator or stopping rule changes."""
    tree = ast.parse(source)
    assignments = {n.targets[0].id: n.value for n in tree.body
                   if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
    assert ast.literal_eval(assignments["SEED"]) == 20261211
    assert ast.literal_eval(assignments["TRIALS"]) == 10000
    groups = assignments["GROUPS"]
    found = {}
    for key, value in zip(groups.keys, groups.values):
        sizes = value.elts[1]
        if isinstance(sizes, ast.Call):
            assert ast.unparse(sizes.func) == "range"
            sizes = list(range(*(ast.literal_eval(a) for a in sizes.args)))
        else:
            sizes = list(ast.literal_eval(sizes))
        found[ast.literal_eval(key)] = sizes
    assert found == SIZES
    point = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "point")
    statements = [ast.unparse(n) for n in point.body]
    required = [
        "staggered = group == 'staggered'",
        "side = size + 1 if staggered else math.ceil(math.sqrt(2) * size + 1)",
        "offset = (side - size) // 2",
        "target = np.zeros((side, side), dtype=bool)",
        "target[offset:offset + size, offset:offset + size] = True",
        "if staggered:\n    target &= np.indices(target.shape).sum(axis=0) % 2 == 0",
        "targets = np.argwhere(target)",
        "rng = np.random.default_rng([SEED, int(staggered), size])",
        "draws = 0",
    ]
    assert all(s in statements for s in required), "generator changed"
    loop = next(n for n in point.body if isinstance(n, ast.While))
    assert ast.unparse(loop.test) == "(len(measured) if success_budget else draws) < TRIALS"
    assert [ast.unparse(n) for n in loop.body[:4]] == [
        "trial = draws", "draws += 1", "loaded = rng.random((side, side)) < 0.5",
        "if loaded.sum() < len(targets):\n    insufficient += 1\n    continue"]
    calls = [ast.unparse(n) for n in ast.walk(point) if isinstance(n, ast.Call)
             and (ast.unparse(n.func).startswith("rng.") or
                  ast.unparse(n.func).startswith("np.random."))]
    assert sorted(calls) == sorted(["np.random.default_rng([SEED, int(staggered), size])",
                                   "rng.random((side, side))"])
    return {"seed": 20261211, "trials_per_point": 10000, "sizes": found,
            "random_calls": calls, "same_stream_proof": "same seed tuple, shape, threshold and fixed draw count; no conditional RNG consumption"}


def batches(rows):
    merged = {}
    for r in rows:
        g, size = r["group"], r["L"]
        n = (size * size + 1) // 2 if g == "staggered" else size * size
        side = size + 1 if g == "staggered" else math.ceil(math.sqrt(2) * size + 1)
        assert (r["N"], r["reservoir_side"], r["trials"]) == (n, side, 10000)
        key = (20261211, int(g == "staggered"), size)
        if key not in merged:
            m = side * side
            numerator = sum(math.comb(m, k) for k in range(n))
            merged[key] = {"stream": list(key), "L": size, "N": n, "side": side,
                           "trials": r["trials"], "observed": r["insufficient"],
                           "numerator": numerator, "denominator": 1 << m, "groups": []}
        b = merged[key]
        assert (b["N"], b["side"], b["trials"], b["observed"]) == (
            n, side, r["trials"], r["insufficient"]), "shared stream counts or geometry disagree"
        b["groups"].append(g)
    return list(merged.values())


def logsum(values):
    values = list(values)
    peak = max(values, default=-math.inf)
    if peak == -math.inf:
        return peak
    return peak + math.log(math.fsum(math.exp(x - peak) for x in values))


def weighted_logpmf(specs, cap):
    """specs=(trials, p, weight); truncate only nonnegative counts above cap."""
    prev = [0.0] + [-math.inf] * cap
    for n, p, weight in specs:
        if not (n >= 0 and 0 <= p <= 1 and weight >= 1):
            raise ValueError("invalid binomial specification")
        if p == 0:
            continue
        if p == 1:
            shift = n * weight
            prev = ([-math.inf] * shift + prev)[:cap + 1]
            continue
        pmf = [n * math.log1p(-p)]
        for k in range(1, min(n, cap // weight) + 1):
            pmf.append(pmf[-1] + math.log((n - k + 1) / k) + math.log(p) - math.log1p(-p))
        prev = [logsum(prev[t - weight * k] + v
                       for k, v in enumerate(pmf[:t // weight + 1]))
                for t in range(cap + 1)]
    return prev


def decimal_events(specs, intervals, precision=60):
    """Independent polynomial recurrence: exact rational p, Decimal arithmetic."""
    cap = max(hi for lo, hi in intervals.values())
    with localcontext() as ctx:
        ctx.prec = precision
        prev = [Decimal(1)] + [Decimal(0)] * cap
        log_base = Decimal(0)
        for n, numerator, denominator, weight in specs:
            p = Decimal(numerator) / Decimal(denominator)
            q = 1 - p
            log_base += n * q.ln()
            coeff = [Decimal(1)]
            for k in range(1, min(n, cap // weight) + 1):
                coeff.append(coeff[-1] * (n - k + 1) * p / (k * q))
            prev = [sum((prev[t - weight * k] * v
                         for k, v in enumerate(coeff[:t // weight + 1])), Decimal(0))
                    for t in range(cap + 1)]
        return {name: float((sum(prev[lo:hi + 1]).ln() + log_base) / Decimal(10).ln())
                for name, (lo, hi) in intervals.items()}


def event_bounds(draws):
    # Percent rounding to 0.18%: [0.175%,0.185%), half-up for positive values.
    return {"le_0_18_percent": (0, draws * 18 // 10000),
            "rounds_to_0_18_percent": ((draws * 175 + 99999) // 100000,
                                     (draws * 185 + 99999) // 100000 - 1)}


def summarize(items, mode):
    specs, exact = [], []
    observed = draws = 0
    expected = variance = 0.0
    for b in items:
        multiplicity = len(b["groups"])
        weights = ([1] * multiplicity if mode == "independent_28" else
                   [multiplicity] if mode == "paired_28" else [1])
        p = b["numerator"] / b["denominator"]
        for w in weights:
            specs.append((b["trials"], p, w))
            exact.append((b["trials"], b["numerator"], b["denominator"], w))
            draws += w * b["trials"]
            observed += w * b["observed"]
            expected += w * b["trials"] * p
            variance += w * w * b["trials"] * p * (1 - p)
    bounds = event_bounds(draws)
    pmf = weighted_logpmf(specs, max(hi for lo, hi in bounds.values()))
    check = decimal_events(exact, bounds)
    events = {}
    for name, (lo, hi) in bounds.items():
        value = logsum(pmf[lo:hi + 1]) / math.log(10)
        error = abs(value - check[name])
        assert error <= 1e-7, "Decimal disagreement"
        events[name] = {"count_interval_inclusive": [lo, hi], "log10_probability": value,
                        "decimal60_log10": check[name], "abs_log10_difference": error}
    return {"draws": draws, "observed": observed, "observed_rate": observed / draws,
            "expected": expected, "expected_rate": expected / draws, "variance": variance,
            "sd": math.sqrt(variance), "observed_minus_expected": observed - expected,
            "observed_minus_paper_pp": 100 * (observed / draws - .0018),
            "z": (observed - expected) / math.sqrt(variance), "events": events}


def build(base=BASE):
    source = (base / "scripts/tetris_fig3.py").read_text(encoding="utf-8")
    audit = audit_source(source)
    archive = json.loads((base / ARCHIVE).read_text(encoding="utf-8"))
    old = json.loads((base / OLD).read_text(encoding="utf-8"))
    rows = archive["rows"]
    assert archive["seed"] == audit["seed"]
    assert "stopping_rule" not in archive, "success-budget archive is outside protocol"
    assert sorted((r["group"], r["L"]) for r in rows) == sorted(
        (g, size) for g, sizes in SIZES.items() for size in sizes)
    items = batches(rows)
    modes = {mode: summarize(items, mode) for mode in ("independent_28", "paired_28", "unique_27")}
    before = next(a for a in old["aggregates"] if a["group"] == "all")
    independent = modes["independent_28"]
    assert before["observed"] == independent["observed"]
    assert before["draws"] == independent["draws"]
    assert abs(before["expected"] - independent["expected"]) < 1e-7
    assert abs(before["sd_bernoulli"] ** 2 - independent["variance"]) < 1e-7
    assert abs(before["model_le_paper_log10"] - independent["events"]["le_0_18_percent"]["log10_probability"]) < 1e-7
    paired = modes["paired_28"]
    shared = [b for b in items if len(b["groups"]) > 1]
    public = [{k: v for k, v in b.items() if k not in ("numerator", "denominator")}
              | {"probability": b["numerator"] / b["denominator"]} for b in items]
    inputs = {name: hashlib.sha256((base / name).read_bytes()).hexdigest()
              for name in (ARCHIVE, OLD, "scripts/tetris_fig3.py")}
    return {"paper": "arXiv:2210.10364v2 p.6 Fig.3", "paper_reproduced": False,
            "scope": "shared-stream statistical diagnosis only; paper denominator unknown",
            "paper_rate": .0018, "selection": "all 28 archived points; no redraw, training or new sampling",
            "assumptions": ["independent Bernoulli(0.5) sites",
                            "distinct seed tuples treated as independent batches",
                            "unique means distinct stream/trial, not distinct occupancy bitmap"],
            "precision": "log-domain weighted convolution vs Decimal60 exact-rational polynomial recurrence; abs log10 tolerance 1e-7",
            "source_audit": audit, "input_sha256": inputs, "batches": public, "modes": modes,
            "previous_comparison": {
                "previous_log10_le": before["model_le_paper_log10"],
                "paired_minus_previous_log10_le": paired["events"]["le_0_18_percent"]["log10_probability"] - before["model_le_paper_log10"],
                "paired_minus_previous_variance": paired["variance"] - before["sd_bernoulli"] ** 2,
                "paired_minus_previous_expected": paired["expected"] - before["expected"],
                "shared_batch_count": len(shared),
                "expected_covariance_increment": sum(len(b["groups"]) * (len(b["groups"]) - 1) * b["trials"] * (b["numerator"] / b["denominator"]) * (1 - b["numerator"] / b["denominator"]) for b in shared)}}


def write_output(result, outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "metrics.json").write_text(json.dumps(result, ensure_ascii=False, indent=2,
                                                  allow_nan=False) + "\n", encoding="utf-8")
    fields = ["mode", "draws", "observed", "observed_rate", "expected", "variance",
              "observed_minus_expected", "observed_minus_paper_pp", "log10_le", "log10_rounds"]
    with (outdir / "comparison.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for mode, stats in result["modes"].items():
            row = {k: stats[k] for k in fields if k in stats}
            row.update(mode=mode, log10_le=stats["events"]["le_0_18_percent"]["log10_probability"],
                       log10_rounds=stats["events"]["rounds_to_0_18_percent"]["log10_probability"])
            writer.writerow(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir", required=True, type=Path)
    args = parser.parse_args()
    write_output(build(), args.outdir)


if __name__ == "__main__":
    main()
