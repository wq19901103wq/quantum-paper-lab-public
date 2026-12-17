"""Exhaust all fixed 4-check binary recovery tables for Zen Fig. 9b."""

import argparse
import csv
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import zen_surface17_lookup as audit
import zen_fault_orders as zf

OUTDIR = ROOT / "results/zen-recovery-space-20261217"
SAVED = ROOT / "results/zen-surface17-20261211/metrics.json"


def run():
    fig = json.loads((ROOT / "references/zen-fig9.json").read_text())
    zs = [
        w
        for w in json.loads((ROOT / "references/zen-table1.json").read_text())[
            "code_generators"
        ]["Surface-17"]
        if "Z" in w
    ]
    saved = json.loads(SAVED.read_text())
    luts = audit.recovery_analysis(zs)["luts"]["primary_lexicographic"]
    mode_points, probe_points = {}, {}
    for mode in ("flag", "msmt"):
        mass, labels = audit.signature_mass(zf.build_circuit(fig[mode]), mode, zs)
        pp = saved[mode]["points"]
        points = []
        for row in pp:
            a, joint = audit.weighted_syndrome(mass, mode, row["p"], labels)
            points.append((row["p"], row["paper"], a, joint))
        mode_points[mode] = points
        probe_points[mode] = [
            audit.weighted_syndrome(mass, mode, p, labels) for p in (1e-6, 1e-5)
        ]

    # Each table's failure mass is affine in its 16 bits. Precompute point
    # contributions, then scan all tables without changing a table across p.
    point_specs = []
    for mode in ("flag", "msmt"):
        for i, (p, paper, accept, joint) in enumerate(mode_points[mode]):
            # The sampling SE depends on Q. Evaluate the prescribed band per table.
            point_specs.append((mode, i, p, paper, accept, joint))

    cover = [0] * 41
    covers40 = coverslope = coverratio = coverall = 0
    best_n, best_table, best_details = -1, None, None
    for table in range(1 << 16):
        point_ok = []
        for mode, i, p, paper, accept, joint in point_specs:
            fail = sum(joint[s][1 - ((table >> s) & 1)] for s in range(16))
            q = fail / accept
            lo, hi, _ = audit.tolerance_band(q, accept)
            point_ok.append(lo <= paper <= hi)
        n_ok = sum(point_ok)
        cover[n_ok] += 1
        if n_ok > best_n:
            best_n, best_table, best_details = n_ok, table, point_ok[:]
        all40 = n_ok == 40
        if all40:
            covers40 += 1
        slopes_ok = True
        for mode in ("flag", "msmt"):
            a1, j1 = probe_points[mode][0]
            a2, j2 = probe_points[mode][1]
            q1 = sum(j1[s][1 - ((table >> s) & 1)] for s in range(16)) / a1
            q2 = sum(j2[s][1 - ((table >> s) & 1)] for s in range(16)) / a2
            slope = math.log(q2 / q1) / math.log(10)
            slopes_ok &= 1.95 <= slope <= 2.05
        if slopes_ok:
            coverslope += 1
        a_f, j_f = probe_points["flag"][0]
        a_m, j_m = probe_points["msmt"][0]
        q_f = sum(j_f[s][1 - ((table >> s) & 1)] for s in range(16)) / a_f
        q_m = sum(j_m[s][1 - ((table >> s) & 1)] for s in range(16)) / a_m
        ratio_ok = 4.5 <= q_m / q_f <= 5.5
        if ratio_ok:
            coverratio += 1
        if all40 and slopes_ok and ratio_ok:
            coverall += 1

    # Correct no fault and every single H/CX Pauli: each observed syndrome
    # must map to its actual logical parity, and constraints must be consistent.
    single = {0: {0}}
    for mode in ("flag", "msmt"):
        gates = zf.build_circuit(fig[mode])
        checks = zf.build_checks(mode, zs)
        for gate_index, (kind, sites) in enumerate(gates):
            for x, z in zf.gate_faults(kind, sites):
                fx, fz = zf.propagate(x, z, gates[gate_index + 1 :])
                sig = sum(
                    zf.anticommutes(fx, fz, cx, cz) << bit
                    for bit, (cx, cz) in enumerate(checks)
                )
                if mode == "flag" and ((sig >> 5) & 15):
                    continue
                single.setdefault(sig & 15, set()).add((sig >> 4) & 1)
    allowed = {s: next(iter(v)) for s, v in single.items() if len(v) == 1}
    compatible = (
        []
        if any(len(v) > 1 for v in single.values())
        else [
            t
            for t in range(1 << 16)
            if all(((t >> s) & 1) == b for s, b in allowed.items())
        ]
    )

    data = {
        "paper": "Zen et al., PRX 15, 041012 (2025), Fig. 9b; graph readouts in references/zen-fig9.json",
        "scope": "All 65536 fixed common binary recovery tables; original 40 graph points, two low-p slopes and p=1e-6 ratio.",
        "joint_definition": "P(accepted, syndrome=s, residual logical bit=b); table bit selects the corrected logical class.",
        "table_counts": {
            "at_least_40_of_40": covers40,
            "both_slopes_1.95_to_2.05": coverslope,
            "low_noise_ratio_4.5_to_5.5": coverratio,
            "all_conditions": coverall,
            "best_coverage_points": best_n,
            "best_table_hex": f"0x{best_table:04x}",
            "best_coverage_flags": best_details,
        },
        "coverage_histogram": {str(i): n for i, n in enumerate(cover) if n},
        "single_error_constraint": {
            "syndrome_logical_classes": {
                str(s): sorted(v) for s, v in sorted(single.items())
            },
            "forced_table_bits": {str(s): b for s, b in sorted(allowed.items())},
            "conflicting_syndromes": [s for s, v in single.items() if len(v) > 1],
            "tables_satisfying_all_no_fault_and_single_fault_constraints": len(
                compatible
            ),
            "consistent_fixed_table": bool(compatible),
        },
        "original_recovery_table": {
            "bits_syndrome_order_lsb": luts,
            "table_hex": f"0x{sum(b << i for i, b in enumerate(luts)):04x}",
            "graph_coverage": sum(
                x["within_tolerance"]
                for m in ("flag", "msmt")
                for x in saved[m]["points"]
            ),
        },
        "points": {},
        "probes": {},
    }
    for mode, pts in mode_points.items():
        data["points"][mode] = []
        for ix, (p, paper, accept, joint) in enumerate(pts):
            q = sum(joint[s][1 - luts[s]] for s in range(16)) / accept
            base = saved[mode]["points"][ix]
            if not (
                math.isclose(q, base["exact"], rel_tol=2e-12)
                and math.isclose(accept, base["acceptance"], rel_tol=2e-12)
            ):
                raise ValueError("original recovery probability mismatch")
            data["points"][mode].append(
                {
                    "p": p,
                    "paper": paper,
                    "original_table_q": q,
                    "delta": q - paper,
                    "acceptance": accept,
                    "within_tolerance": audit.tolerance_band(q, accept)[0]
                    <= paper
                    <= audit.tolerance_band(q, accept)[1],
                    "joint_mass_total": [sum(x[b] for x in joint) for b in (0, 1)],
                }
            )
        data["probes"][mode] = []
        for p, (accept, joint) in zip((1e-6, 1e-5), probe_points[mode]):
            q = sum(joint[s][1 - luts[s]] for s in range(16)) / accept
            data["probes"][mode].append({"p": p, "q": q, "acceptance": accept})
        q0, q1 = [x["q"] for x in data["probes"][mode]]
        data["probes"][mode + "_slope"] = math.log(q1 / q0) / math.log(10)
    data["low_noise_ratio_original_table"] = (
        data["probes"]["msmt"][0]["q"] / data["probes"]["flag"][0]["q"]
    )
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    result = run()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n"
    )
    with output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "mode",
                "index",
                "p",
                "paper",
                "original_table_q",
                "delta",
                "acceptance",
                "within_tolerance",
            ]
        )
        for mode in ("flag", "msmt"):
            for i, row in enumerate(result["points"][mode]):
                w.writerow(
                    [
                        mode,
                        i,
                        row["p"],
                        row["paper"],
                        row["original_table_q"],
                        row["delta"],
                        row["acceptance"],
                        row["within_tolerance"],
                    ]
                )


if __name__ == "__main__":
    main()
