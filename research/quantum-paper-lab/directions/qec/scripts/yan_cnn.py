"""Offline dimension/resource audit; no weights, training or author masks."""

import argparse
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = {
    3: (90, 721000, 500, 7000, 500, 20, 13),
    5: (80, 4900000, 50000, 47000, 500, 73, 33),
    7: (90, 23700000, 50000, 432000, 500, 317, 129),
    9: (80, 95700000, 50000, 3200000, 50000, 1261, 505),
}
PE = (84022, 211507)


def ceildiv(a, b):
    return (a + b - 1) // b


def model(d, divisor=4):
    c, b = (16, 4) if d < 7 else (32, 8)
    s = (d + 1) ** 3
    f = s * b
    h = f // divisor
    dims = [
        (2, c, 27),
        (c, c, 27),
        (c, c, 27),
        (c, 2 * c, 27),
        (2 * c, 2 * c, 27),
        (c, 2 * c, 1),
        (2 * c, 2 * c, 27),
        (2 * c, 2 * c, 27),
        (2 * c, b, 1),
    ]
    layers = [
        dict(name="conv" + str(i), weights=a * z * k, uses=s, bn=2 * z)
        for i, (a, z, k) in enumerate(dims)
    ]
    layers += [
        dict(name="fc1", weights=f * h, uses=1, bn=2 * h),
        dict(name="fc2", weights=h, uses=1, bn=0),
    ]
    extra = sum(x["bn"] for x in layers) + h + 1
    return dict(
        d=d,
        divisor=divisor,
        positions=s,
        F=f,
        H=h,
        layers=layers,
        extra_parameters=extra,
        parameters=sum(x["weights"] for x in layers) + extra,
    )


def clocks(counts, layers):
    return [
        sum(ceildiv(n * layer["uses"], p) for n, layer in zip(counts, layers)) * 1.1
        for p in PE
    ]


def audit(d, divisor):
    m = model(d, divisor)
    prune, target, tol, size, stol, *cyc = PAPER[d]
    ls = m["layers"]
    caps = [x["weights"] for x in ls[:-1]]
    # torch global pruning rounds number removed, not each layer.
    keep = sum(caps) - round(sum(caps) * prune / 100)
    final = ls[-1]["weights"]
    s = m["positions"]
    low = max(0, keep - caps[-1])
    high = min(sum(caps[:-1]), keep)
    clow = max(low, ceildiv(target - tol - keep - final, s - 1))
    chigh = min(high, (target + tol - keep - final) // (s - 1))
    reference = [round(x * (100 - prune) / 100) for x in caps]
    # Apportion integer remainder so global budget is exact.
    reference[-1] += keep - sum(reference)
    reference += [final]

    def mac(counts):
        return sum(n * layer["uses"] for n, layer in zip(counts, ls))

    # Conservative bounds apply to every possible mask matching MAC interval.
    bounds = [
        [
            ceildiv(max(target - tol, (s - 1) * low + keep + final), p) * 1.1,
            (ceildiv(min(target + tol, (s - 1) * high + keep + final), p) + len(ls) - 1)
            * 1.1,
        ]
        for p in PE
    ]
    witness = None
    rng = random.Random(20261216 + d + divisor)
    for conv in range(clow, chigh + 1):
        for attempt in range(3000):
            remaining = conv
            counts = []
            order = list(range(9))
            rng.shuffle(order)
            alloc = [0] * 9
            for j, i in enumerate(order):
                rest = sum(caps[k] for k in order[j + 1 :])
                lo = max(0, remaining - rest)
                hi = min(caps[i], remaining)
                alloc[i] = rng.randint(lo, hi)
                remaining -= alloc[i]
            counts = alloc + [keep - conv, final]
            if all(abs(a - b) <= 0.5 for a, b in zip(clocks(counts, ls), cyc)):
                witness = dict(
                    retained=counts, macs=mac(counts), cycles=clocks(counts, ls)
                )
                break
        if witness:
            break
    storage = {}
    for unit, factor in [
        ("decimal", 1),
        ("binary", 1024 / 1000 if d < 9 else 1048576 / 1000000),
    ]:
        # Dense INT4 values for retained weights; no sparse indexing overhead.
        for policy, extra in [
            ("weights_only", 0),
            ("all_INT4", m["extra_parameters"] / 2),
            ("BN_bias_FP32", m["extra_parameters"] * 4),
        ]:
            actual = (keep + final) / 2 + extra
            storage[unit + "_" + policy] = dict(
                bytes=actual,
                paper_bytes=size * factor,
                delta=actual - size * factor,
                within=abs(actual - size * factor) <= stol * factor,
            )
    # Sensitivity check only: nominal compression applied even to the head.
    # Keep the actual protected-layer accounting above for the primary verdict.
    nominal = sum(layer["weights"] for layer in ls) * (100 - prune) / 200
    div = 1024 if d < 9 else 1_000_000
    display = size / (1000 if d < 9 else 1_000_000)
    approx = dict(
        bytes=nominal,
        unit="KiB" if d < 9 else "MB",
        reported=display,
        estimate=nominal / div,
        delta=nominal / div - display,
        within=abs(nominal / div - display) <= (0.5 if d < 9 else 0.05),
    )
    storage_ok = any(x["within"] for x in storage.values())
    excluded = any(t + 0.5 < a or t - 0.5 > b for t, (a, b) in zip(cyc, bounds))
    status = (
        "excluded_storage"
        if not storage_ok
        else "excluded_MAC"
        if clow > chigh
        else "excluded_cycles"
        if excluded
        else "feasible_witness"
        if witness
        else "unresolved"
    )
    return dict(
        d=d,
        divisor=divisor,
        parameters=m["parameters"],
        layers=ls,
        extra_parameters=m["extra_parameters"],
        retained_prunable=keep,
        protected=final,
        paper_macs=target,
        reference_macs=mac(reference),
        reference_delta=mac(reference) - target,
        reference_retained=reference,
        reference_cycles=clocks(reference, ls),
        possible_macs=[(s - 1) * low + keep + final, (s - 1) * high + keep + final],
        matching_conv_retained=[clow, chigh],
        cycle_bounds=bounds,
        paper_cycles=cyc,
        storage=storage,
        nominal_diagnostic=approx,
        witness=witness,
        status=status,
    )


def generate():
    archived = json.loads(
        (ROOT / "results/yan-tables-20261211/table9.json").read_text()
    )
    rows = []
    for divisor in (4, 2):
        for d in PAPER:
            r = audit(d, divisor)
            old = next(x for x in archived if x["model"] == "cnn" and x["d"] == d)
            r.update(
                paper_parameters=old["paper"],
                parameter_delta=r["parameters"] - old["paper"],
                archived_parameter_delta=r["parameters"] - old["observed"],
            )
            rows.append(r)
    return dict(
        scope="dimension audit only; no original mask or accuracy claim",
        source_commit="aeca633b4c30022193dfe1b18a41e860d3496b87",
        rows=rows,
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    result = generate()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, indent=2) + "\n")
    for r in result["rows"]:
        r.update({"nominal_" + key: v for key, v in r["nominal_diagnostic"].items()})
        for j, name in enumerate(("VP1802", "VP1902")):
            r["paper_" + name] = r["paper_cycles"][j]
            r["reference_" + name] = r["reference_cycles"][j]
    fields = [
        "d",
        "divisor",
        "parameters",
        "paper_parameters",
        "parameter_delta",
        "paper_macs",
        "reference_macs",
        "reference_delta",
        "status",
        "paper_VP1802",
        "reference_VP1802",
        "paper_VP1902",
        "reference_VP1902",
        "nominal_unit",
        "nominal_reported",
        "nominal_estimate",
        "nominal_delta",
        "nominal_within",
    ]
    with a.output.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows({k: r[k] for k in fields} for r in result["rows"])


if __name__ == "__main__":
    main()
