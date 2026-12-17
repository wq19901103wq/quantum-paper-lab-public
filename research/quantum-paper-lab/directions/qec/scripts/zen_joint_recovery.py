"""Jointly search Zen Fig. 8e order classes and fixed recovery tables."""

import argparse
import csv
import itertools
import json
import math
from pathlib import Path

import zen_orders as zo
import zen_surface17_lookup as audit
import zen_fault_orders as zf

ROOT = Path(__file__).resolve().parents[1]
FIG = json.loads((ROOT / "references/zen-fig9.json").read_text())
GRID = ROOT / "results/zen-grid-20261215"
TABLE = json.loads((ROOT / "references/zen-table1.json").read_text())
ZS = [w for w in TABLE["code_generators"]["Surface-17"] if "Z" in w]
with (GRID / "comparison.csv").open() as stream:
    grid = list(csv.DictReader(stream))
BASE = [r for r in grid if r["circuit"] == "msmt"]
FLAG_PAPER = [r for r in grid if r["circuit"] == "flag"]
if len(BASE) != 20 or len(FLAG_PAPER) != 20:
    raise ValueError("incomplete original figure data")
LUT = audit.recovery_analysis(ZS)["luts"]["primary_lexicographic"]
ORIGINAL = sum(int(b) << i for i, b in enumerate(LUT))
PROBES = (1e-6, 1e-5)


def table_fail(per, table):
    return sum(per[s][1 - ((table >> s) & 1)] for s in range(16))


def curve_bundle(gates, mode, papers):
    mass, labels = audit.signature_mass(gates, mode, ZS)
    data = []
    for row in papers:
        p = float(row["p"])
        a, per = audit.weighted_syndrome(mass, mode, p, labels)
        data.append((p, float(row["paper"]), a, per))
    probes = [audit.weighted_syndrome(mass, mode, p, labels) for p in PROBES]
    return data, probes


def table_result(bundle, probes, table):
    points = []
    for p, paper, acceptance, per in bundle:
        q = table_fail(per, table) / acceptance
        lo, hi, _ = audit.tolerance_band(q, acceptance)
        points.append(
            {
                "p": p,
                "paper": paper,
                "q": q,
                "delta": q - paper,
                "acceptance": acceptance,
                "within_tolerance": lo <= paper <= hi,
            }
        )
    qs = [table_fail(per, table) / a for a, per in probes]
    return points, math.log10(qs[1] / qs[0]), qs


def run():
    # Fig. 9a provides table-only necessary conditions before any order evaluation.
    base_bundle, base_probes = curve_bundle(zf.build_circuit(FIG["msmt"]), "msmt", BASE)
    candidates = []
    for table in range(1 << 16):
        pts, slope, _ = table_result(base_bundle, base_probes, table)
        if all(p["within_tolerance"] for p in pts) and 1.95 <= slope <= 2.05:
            candidates.append(table)

    orders = []
    for a, b, shared in itertools.product(
        itertools.permutations((1, 3, 4)),
        itertools.permutations((4, 7, 8)),
        itertools.product((0, 1), repeat=2),
    ):
        gates, n = zo.schedules(a, b, shared)
        if n:
            orders.append(
                {
                    "gates": gates,
                    "fan10": "".join(map(str, a)),
                    "fan11": "".join(map(str, b)),
                    "shared": list(shared),
                    "schedules": n,
                }
            )
    if len(orders) != 144:
        raise AssertionError(f"expected 144 order classes, got {len(orders)}")

    base_points, base_slope, base_at_probe = table_result(
        base_bundle, base_probes, ORIGINAL
    )
    pair_hits = []
    per_order = []
    for oi, order in enumerate(orders):
        gates = order["gates"]
        flag_bundle, flag_probes = curve_bundle(
            zf.build_circuit(dict(FIG["flag"], cx=gates)), "flag", FLAG_PAPER
        )
        order_hits = 0
        for table in candidates:
            mpts, mslope, mq = table_result(base_bundle, base_probes, table)
            fpts, fslope, fq = table_result(flag_bundle, flag_probes, table)
            ratio = mq[0] / fq[0]
            hit = (
                all(x["within_tolerance"] for x in mpts + fpts)
                and abs(mslope - 2) <= 0.05
                and abs(fslope - 2) <= 0.05
                and 4.5 <= ratio <= 5.5
            )
            if hit:
                order_hits += 1
                pair_hits.append(
                    {
                        "class": oi,
                        "table": f"0x{table:04x}",
                        "ratio": ratio,
                        "flag_slope": fslope,
                        "msmt_slope": mslope,
                        "flag_points": sum(x["within_tolerance"] for x in fpts),
                        "msmt_points": sum(x["within_tolerance"] for x in mpts),
                    }
                )
        per_order.append(
            {
                "class": oi,
                "fan10": order["fan10"],
                "fan11": order["fan11"],
                "shared": order["shared"],
                "schedules": order["schedules"],
                "candidate_pairs": order_hits,
            }
        )
    unique_tables = sorted({x["table"] for x in pair_hits})
    printed = tuple(map(tuple, FIG["flag"]["cx"]))
    original_order = next(
        i for i, o in enumerate(orders) if zo.wires(o["gates"]) == zo.wires(printed)
    )
    original_flag = curve_bundle(zf.build_circuit(FIG["flag"]), "flag", FLAG_PAPER)
    opoints, oslope, oq = table_result(*original_flag, ORIGINAL)
    for rows, replay in ((BASE, base_points), (FLAG_PAPER, opoints)):
        if (
            max(
                abs(float(r["exact"]) - p["q"])
                for r, p in zip(rows, replay, strict=True)
            )
            > 2e-12
        ):
            raise ValueError("printed circuit differs from archived exact results")
    orig_ratio = base_at_probe[0] / oq[0]
    result = {
        "paper_reproduced": False,
        "scope": "joint fixed 16-bit recovery table and 144 ideal-equivalent Fig. 8e order classes; exact per-syndrome evaluation, no resampling",
        "screen": {
            "all_tables": 65536,
            "fig9a_20_points_and_slope_candidates": len(candidates),
            "criterion": "all 20 Fig. 9a points within original tolerance and slope 1.95..2.05",
        },
        "joint": {
            "order_classes": len(orders),
            "candidate_pairs": len(pair_hits),
            "unique_tables": len(unique_tables),
            "unique_classes": len({x["class"] for x in pair_hits}),
            "unique_table_hex": unique_tables,
            "hits": pair_hits,
            "per_class": per_order,
        },
        "printed_order_original_table": {
            "class": original_order,
            "table": f"0x{ORIGINAL:04x}",
            "flag_points": sum(x["within_tolerance"] for x in opoints),
            "msmt_points": sum(x["within_tolerance"] for x in base_points),
            "flag_slope": oslope,
            "msmt_slope": base_slope,
            "low_noise_ratio_msmt_over_flag": orig_ratio,
            "all_original_criteria": (
                sum(x["within_tolerance"] for x in opoints + base_points) == 40
                and abs(oslope - 2) <= 0.05
                and abs(base_slope - 2) <= 0.05
                and 4.5 <= orig_ratio <= 5.5
            ),
            "flag_points_detail": opoints,
            "paper_fig9b_quadratic_coefficients": {
                "flag": 2.98,
                "msmt": 15.1,
                "ratio": 15.1 / 2.98,
            },
        },
    }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    output = parser.parse_args().output
    data = run()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "class",
                "table",
                "flag_points_20",
                "msmt_points_20",
                "flag_slope",
                "msmt_slope",
                "low_noise_ratio",
            ]
        )
        for row in data["joint"]["hits"]:
            w.writerow(
                [
                    row["class"],
                    row["table"],
                    row["flag_points"],
                    row["msmt_points"],
                    row["flag_slope"],
                    row["msmt_slope"],
                    row["ratio"],
                ]
            )


if __name__ == "__main__":
    main()
