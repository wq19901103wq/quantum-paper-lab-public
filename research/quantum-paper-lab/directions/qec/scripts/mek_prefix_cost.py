"""Invert MEK Table I rounding bands to a shared input-p interval."""

import argparse
import csv
import itertools
import json
from decimal import Decimal, localcontext
from pathlib import Path

import mek_rounds as model
import mek_switches as fig

DATA = Path(__file__).resolve().parents[1] / "results/mek-20261214"
ORDER = ["A", "B", "AA", "BA", "AAA", "BB", "BAA", "AAAA", "BBA", "BAAA"]


def inverse(seq, axis, band):
    """Invert a monotone output on p in [0,.5] by double-precision bisection."""

    def value(p):
        e, c = Decimal(p), Decimal(1)
        for letter in seq:
            z = 1 - 2 * e
            if letter == "A":
                accept = sum(
                    coef * (e**i if i else 1) for i, coef in enumerate(model.A_ACCEPT)
                )
                wrong = sum(
                    coef * (e**i if i else 1) for i, coef in enumerate(model.A_WRONG)
                )
            else:
                accept = (1 + 15 * z**8) / 16
                wrong = (1 - 15 * z**7 + 15 * z**8 - z**15) / 32
            c *= (5 if letter == "A" else 15) / accept
            e = wrong / accept
        return e if axis == "error" else c

    with localcontext() as ctx:
        ctx.prec = 72
        return invert_band(value, band)


def invert_band(value, band):
    lo, hi = 0.0, 0.5
    vlo, vhi = value(lo), value(hi)
    if band[1] < vlo or band[0] > vhi:
        return None
    lower = lo if band[0] <= vlo else root(value, band[0], lo, hi)
    upper = hi if band[1] >= vhi else root(value, band[1], lo, hi)
    return [float(lower), float(upper)]


def root(fn, target, lo, hi):
    for _ in range(70):
        mid = (lo + hi) / 2
        if fn(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def intersect(intervals):
    return [max(x[0] for x in intervals), min(x[1] for x in intervals)]


def minimal_empty(rows):
    for n in range(2, len(rows) + 1):
        found = []
        for subset in itertools.combinations(rows, n):
            band = intersect([r["p_interval"] for r in subset])
            if band[0] > band[1]:
                found.append(
                    {
                        "constraints": [
                            r["sequence"] + (":" + r["axis"] if "axis" in r else "")
                            for r in subset
                        ],
                        "gap": band[0] - band[1],
                    }
                )
        if found:
            return found
    return []


def table_rows():
    out = []
    for seq, bounds in model.load().items():
        for axis in ("error", "cost"):
            band = bounds[axis]
            out.append(
                {
                    "sequence": seq,
                    "axis": axis,
                    "printed": float(bounds["printed"][axis]),
                    "output_lo": float(band[0]),
                    "output_hi": float(band[1]),
                    "at_p_0_01": float(
                        model.schedule(seq)[0 if axis == "error" else 1]
                    ),
                    "delta_at_p_0_01": float(
                        model.schedule(seq)[0 if axis == "error" else 1]
                        - bounds["printed"][axis]
                    ),
                    "p_interval": inverse(seq, axis, band),
                }
            )
    return out


def figure_switches():
    raw = json.loads((DATA / "reference.json").read_text())["DistPlot"]
    output = []
    labels = {"mixed": ["", *ORDER], "pure_B": ["", "B", "BB", "BBB"]}
    for mode, segments in raw.items():
        for i in range(len(segments) - 1):
            left, right = segments[i][1], segments[i + 1][0]
            x, radius = (left + right) / 2, 0.0005 + abs(right - left) / 2
            fixed = fig.interval(x, "error", radius)
            calibrated = fig.interval(x, "error", radius, True)
            # A horizontal switch denotes the previous sequence's output target.
            seq = labels[mode][i]
            p_fixed = inverse(seq, "error", fixed)
            p_sens = inverse(seq, "error", calibrated)
            output.append(
                {
                    "menu": mode,
                    "left_sequence": labels[mode][i],
                    "right_sequence": labels[mode][i + 1],
                    "coordinate_pt": x,
                    "gap_pt": right - left,
                    "target_error": fig.invert(x, "error"),
                    "target_fixed": fixed,
                    "target_sensitivity": calibrated,
                    "p_fixed_calibration": p_fixed,
                    "p_calibration_sensitivity": p_sens,
                    "p_0_01_in_fixed": p_fixed[0] <= 0.01 <= p_fixed[1],
                    "p_0_01_in_sensitivity": p_sens[0] <= 0.01 <= p_sens[1],
                }
            )
    return output


def build():
    rows = table_rows()
    grouped = []
    for seq in ORDER:
        pair = [r for r in rows if r["sequence"] == seq]
        grouped.append(
            {
                "sequence": seq,
                "p_interval": intersect([r["p_interval"] for r in pair]),
                "error_interval": next(
                    r["p_interval"] for r in pair if r["axis"] == "error"
                ),
                "cost_interval": next(
                    r["p_interval"] for r in pair if r["axis"] == "cost"
                ),
            }
        )
    p_error = intersect([r["p_interval"] for r in rows if r["axis"] == "error"])
    p_cost = intersect([r["p_interval"] for r in rows if r["axis"] == "cost"])
    p_all = intersect([r["p_interval"] for r in rows])
    return {
        "source": "Meier, Eastin & Knill, arXiv:1204.4221v1 Table I and Fig. 7",
        "inputs": [
            "results/mek-20261214/table1.csv",
            "results/mek-20261214/reference.json",
        ],
        "scope": "Table I printed rounding intervals inverted independently to common initial p; exact recursive A/B maps.",
        "table": rows,
        "shared_p": {
            "error_only": p_error,
            "cost_only": p_cost,
            "all_20_constraints": p_all,
            "ten_row_intersection": intersect([r["p_interval"] for r in grouped]),
            "per_row": grouped,
            "p_0_01_in_error": p_error[0] <= 0.01 <= p_error[1],
            "p_0_01_in_cost": p_cost[0] <= 0.01 <= p_cost[1],
            "p_0_01_in_all": p_all[0] <= 0.01 <= p_all[1],
        },
        "minimum_incompatible_sets": minimal_empty(rows),
        "fig7_switches": figure_switches(),
        "uncertainty": {
            "paper": "rounding windows from printed precision; BAA 9.0 and BBA 3.0 retained",
            "figure": "pixel quantization and inter-segment gap; calibration corners separate; half linewidth 2.6705 pt is visual only",
        },
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()
    data = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    with (args.output.parent / "comparison.csv").open("w", newline="") as f:
        fields = [
            "sequence",
            "axis",
            "printed",
            "output_lo",
            "output_hi",
            "at_p_0_01",
            "delta_at_p_0_01",
            "p_lo",
            "p_hi",
        ]
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for r in data["table"]:
            w.writerow(
                {
                    **{k: r[k] for k in fields[:7]},
                    "p_lo": r["p_interval"][0],
                    "p_hi": r["p_interval"][1],
                }
            )


if __name__ == "__main__":
    main()
