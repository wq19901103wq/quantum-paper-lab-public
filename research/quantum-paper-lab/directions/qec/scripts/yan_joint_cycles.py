"""Joint integer feasibility for Yan et al. Table 2 MAC and cycle counts."""

import argparse
import csv
from functools import lru_cache
import json

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "results/yan-resources-20261215/layers.json"
PE = (84022, 211507)
PAPER = {
    3: (80, 983000, 500, 20, 10),
    5: (70, 5500000, 50000, 75, 35),
    7: (80, 36700000, 50000, 486, 195),
    9: (80, 59000000, 50000, 779, 314),
}


def ceildiv(a, b):
    return (a + b - 1) // b


def cycle_sum_range(cycles):
    """Integer sum of layer ceilings compatible with ±0.5 published cycle."""
    return ceildiv(10 * cycles - 5, 11), (10 * cycles + 5) // 11


@lru_cache(None)
def allocation_search(caps, total, uses, targets, final):
    """Search exact retained-weight allocations and return a joint witness if found."""
    output = tuple(ceildiv(final, pe) for pe in PE)
    ranges = [
        tuple(x - extra for x in cycle_sum_range(t))
        for t, extra in zip(targets, output)
    ]
    # Bound work on both platforms before creating the DP states.
    if any(
        lo > hi
        or hi < ceildiv(total * uses, pe)
        or lo > ceildiv(total * uses, pe) + len(caps) - 1
        for pe, (lo, hi) in zip(PE, ranges)
    ):
        return None, None
    # For each layer, equal ceiling pairs form contiguous integer x intervals.
    # DP unions attainable total-weight intervals for each pair of accumulated cycles.
    states = {(0, 0): [(0, 0)]}
    stages = [states]
    all_options = []
    for i, cap in enumerate(caps):
        options = []
        for q0 in range(ranges[0][1] + 1):
            lo0 = 0 if q0 == 0 else ((q0 - 1) * PE[0]) // uses + 1
            hi0 = q0 * PE[0] // uses
            for q1 in range(
                ceildiv(lo0 * uses, PE[1]),
                min(ranges[1][1], ceildiv(hi0 * uses, PE[1])) + 1,
            ):
                lo1 = 0 if q1 == 0 else ((q1 - 1) * PE[1]) // uses + 1
                hi1 = q1 * PE[1] // uses
                low, high = max(0, lo0, lo1), min(cap, hi0, hi1)
                if low <= high:
                    options.append(((q0, q1), low, high))
        all_options.append(options)
        nxt = {}
        for (c0, c1), intervals in states.items():
            for (q0, q1), xmin, xmax in options:
                a, b = c0 + q0, c1 + q1
                if a > ranges[0][1] or b > ranges[1][1]:
                    continue
                lowbound = max(0, total - sum(caps[i + 1 :]))
                if intervals[-1][1] + xmax < lowbound:
                    continue
                for low, high in intervals:
                    start = max(lowbound, low + xmin)
                    end = min(high + xmax, total)
                    if start <= end:
                        nxt.setdefault((a, b), []).append((start, end))
        for key, intervals in nxt.items():
            intervals.sort()
            merged = []
            for low, high in intervals:
                if merged and low <= merged[-1][1] + 1:
                    merged[-1] = (merged[-1][0], max(high, merged[-1][1]))
                else:
                    merged.append((low, high))
            nxt[key] = merged
        states = nxt
        stages.append(states)
    for (a, b), intervals in states.items():
        if ranges[0][0] <= a <= ranges[0][1] and ranges[1][0] <= b <= ranges[1][1]:
            for low, high in intervals:
                if low <= total <= high:
                    alloc = [0] * len(caps)
                    rem_w, rem_a, rem_b = total, a, b
                    for i in range(len(caps) - 1, -1, -1):
                        for (q0, q1), xmin, xmax in all_options[i]:
                            previous = stages[i].get((rem_a - q0, rem_b - q1), ())
                            for low_w, high_w in previous:
                                x = max(xmin, rem_w - high_w)
                                if x <= min(xmax, rem_w - low_w):
                                    alloc[i] = x
                                    rem_w -= x
                                    rem_a -= q0
                                    rem_b -= q1
                                    break
                            else:
                                continue
                            break
                        else:
                            raise AssertionError(
                                "could not backtrack feasible DP state"
                            )
                    if all(0 <= x <= cap for x, cap in zip(alloc, caps)):
                        if sum(alloc) != total or tuple(
                            sum(ceildiv(x * uses, pe) for x in alloc) for pe in PE
                        ) != (a, b):
                            raise AssertionError("invalid reconstructed allocation")
                        return tuple(alloc), (a + output[0], b + output[1])
    return None, None


def cases(trace):
    out = []
    for row in trace["rows"]:
        d = row["d"]
        prune, paper_mac, mac_tol, *paper_cycles = PAPER[d]
        layers = row["layers"]
        caps = [x["weights"] for x in layers[:-1]]
        retained_total = sum(caps) * (100 - prune) // 100
        final = layers[-1]["weights"]
        if sum(caps) * (100 - prune) % 100:
            raise ValueError("global pruning count is nonintegral")
        area = row["grid"]["H"] * row["grid"]["W"]
        mac_pos_lo = ceildiv(paper_mac - mac_tol - final, retained_total)
        mac_pos_hi = (paper_mac + mac_tol - final) // retained_total
        if mac_pos_lo > mac_pos_hi:
            out.append(
                dict(
                    d=d,
                    variant="print_inferred_integer_positions",
                    positions="none",
                    mac="",
                    mac_delta="",
                    mac_ok=False,
                    allocation_found=False,
                    retained_target=retained_total,
                    cycle_vp1802="",
                    cycle_vp1902="",
                    target_sum_vp1802="",
                    target_sum_vp1902="",
                    reason=f"no integer position count in [{mac_pos_lo}, {mac_pos_hi}] satisfies printed MAC",
                    witness="",
                )
            )
        for name, positions in (
            ("author_r_plus_1", row["grid"]["T"] * area),
            ("table6_r", d * area),
            ("print_inferred_integer_positions", None),
        ):
            pos_values = (
                range(mac_pos_lo, mac_pos_hi + 1) if positions is None else (positions,)
            )
            for pos in pos_values:
                mac = retained_total * pos + final
                if abs(mac - paper_mac) > mac_tol:
                    out.append(
                        dict(
                            d=d,
                            variant=name,
                            positions=pos,
                            mac=mac,
                            mac_delta=mac - paper_mac,
                            mac_ok=False,
                            allocation_found=False,
                            retained_target=retained_total,
                            cycle_vp1802=None,
                            cycle_vp1902=None,
                            witness="",
                        )
                    )
                    continue
                uses = pos
                witness, sums = allocation_search(
                    tuple(caps), retained_total, uses, tuple(paper_cycles), final
                )
                out.append(
                    dict(
                        d=d,
                        variant=name,
                        positions=pos,
                        mac=mac,
                        mac_delta=mac - paper_mac,
                        mac_ok=True,
                        allocation_found=witness is not None,
                        retained_target=retained_total,
                        cycle_vp1802="" if sums is None else sums[0] * 1.1,
                        cycle_vp1902="" if sums is None else sums[1] * 1.1,
                        target_sum_vp1802=cycle_sum_range(paper_cycles[0]),
                        target_sum_vp1902=cycle_sum_range(paper_cycles[1]),
                        reason="no joint integer allocation reaches both cycle-sum intervals"
                        if witness is None
                        else "witness re-evaluated layer by layer",
                        witness="" if witness is None else ";".join(map(str, witness)),
                    )
                )
        # Keep simple fixed-distribution real archive separately, for direct back-substitution.
        real = [x["retained"] for x in layers[:-1]]
        uses = layers[0]["uses"]
        cs = [
            sum(ceildiv(x * uses, pe) for x in real) + ceildiv(final, pe) for pe in PE
        ]
        out.append(
            dict(
                d=d,
                variant="archived_real_layer_counts",
                positions=uses,
                mac=sum(x * y for x, y in zip(real, [l["uses"] for l in layers[:-1]]))
                + final,
                mac_delta=uses * sum(real) + final - paper_mac,
                mac_ok=abs(uses * sum(real) + final - paper_mac) <= mac_tol,
                allocation_found=None,
                retained_target=sum(real),
                cycle_vp1802=cs[0] * 1.1,
                cycle_vp1902=cs[1] * 1.1,
                witness=";".join(map(str, real)),
            )
        )
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    trace = json.loads(ARCHIVE.read_text())
    rows = cases(trace)
    result = {
        "paper_reproduced": False,
        "scope": "Table 2 TCN integer mask allocation feasibility only; no retraining or accuracy claim",
        "cycle_model": "sum_i ceil(MAC_i/PE) * 1.1; compare to printed cycles within ±0.5",
        "comparison": rows,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    with (args.output.parent / "comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=list(dict.fromkeys(k for row in rows for k in row)),
            lineterminator="\n",
        )
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
