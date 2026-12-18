"""Yan et al. Table 2: layerwise MAC and clock accounting from archived masks."""

import argparse, csv, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results/yan-resources-20261215"
PAPER = {
    3: (80, 983000, 500, 20, 10),
    5: (70, 5500000, 50000, 75, 35),
    7: (80, 36700000, 50000, 486, 195),
    9: (80, 59000000, 50000, 779, 314),
}
PE = {"VP1802": 84022, "VP1902": 211507}


def ceildiv(a, b):
    return (a + b - 1) // b


def layer_macs(layers, s):
    return [int(x["retained"]) * (1 if x["protected"] else s) for x in layers]


def cycle_count(values, pe):
    return 11 * sum(ceildiv(n, pe) for n in values) / 10


def row_for(trace, variant, s):
    d = trace["d"]
    prune, target, half, *targets = PAPER[d]
    layers = trace["layers"]
    shared = [x for x in layers if not x["protected"]]
    protected = [x for x in layers if x["protected"]]
    if len(shared) != 7 or len(protected) != 1:
        raise ValueError("unexpected layer layout")
    vals = layer_macs(layers, s)
    macs = sum(vals)
    row = {
        "d": d,
        "variant": variant,
        "pruned_pct": prune,
        "positions_S": s,
        "retained_shared": sum(x["retained"] for x in shared),
        "protected_retained": sum(x["retained"] for x in protected),
        "paper_macs": target,
        "macs": macs,
        "mac_difference": macs - target,
        "mac_within_rounding": abs(macs - target) <= half,
    }
    for (platform, pe), goal in zip(PE.items(), targets):
        c = cycle_count(vals, pe)
        row[platform + "_paper"] = goal
        row[platform + "_cycles"] = c
        row[platform + "_difference"] = round(c - goal, 1)
        row[platform + "_merged_cycles"] = cycle_count([sum(vals[:-1]), vals[-1]], pe)
        row[platform + "_per_layer"] = [ceildiv(v, pe) for v in vals]
        row[platform + "_within_half_cycle"] = abs(c - goal) <= 0.5
    shared_n = sum(x["retained"] for x in shared)
    final = sum(x["retained"] for x in protected)
    lo = max(0, ceildiv(target - half - final, shared_n))
    hi = (target + half - final) // shared_n
    candidates = list(range(lo, hi + 1)) if hi >= lo else []
    row["mac_window_integer_S"] = candidates
    row["joint_integer_S"] = [
        q
        for q in candidates
        if all(
            abs(cycle_count(layer_macs(layers, q), pe) - goal) <= 0.5
            for pe, goal in zip(PE.values(), targets)
        )
    ]
    return row


def compare(trace):
    grid = trace["grid"]
    uses = grid["H"] * grid["W"] * grid["T"]
    if [x["protected"] for x in trace["layers"]] != [False] * 7 + [True]:
        raise ValueError("pruning scope")
    if [x["uses"] for x in trace["layers"]] != [uses] * 7 + [1]:
        raise ValueError("archive uses")
    return [
        row_for(trace, "author_grid_T", uses),
        row_for(trace, "table6_r", grid["H"] * grid["W"] * trace["d"]),
    ]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    trace = json.loads((RESULTS / "layers.json").read_text())
    rows = [r for x in trace["rows"] for r in compare(x)]
    result = {
        "scope": "Table 2 TCN; archived seed-17 layer retained counts; no mask fitting",
        "paper_reproduced": False,
        "cycle_rule": "1.1 * sum_i ceil(layer_MAC_i / platform_parallelism)",
        "comparison": rows,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    fields = [
        "d",
        "variant",
        "pruned_pct",
        "positions_S",
        "retained_shared",
        "protected_retained",
        "paper_macs",
        "macs",
        "mac_difference",
        "mac_within_rounding",
    ]
    for k in PE:
        fields += [
            k + "_paper",
            k + "_cycles",
            k + "_difference",
            k + "_merged_cycles",
            k + "_per_layer",
            k + "_within_half_cycle",
        ]
    fields += ["mac_window_integer_S", "joint_integer_S"]
    with args.output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
