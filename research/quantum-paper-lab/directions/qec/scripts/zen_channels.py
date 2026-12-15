"""Exact independent Pauli-channel sensitivity scan of Zen Fig. 8e/9a.

Only the all-after/joint rule is the saved Eq. (1) baseline. Other rules
are explicit alternatives, never fitted per point. Python standard library.
"""
import argparse
from collections import Counter
import csv
import itertools
import json
import math
from pathlib import Path

import zen_fault_orders as zf

START = ("after", "before", "ideal", "prep")
END = ("after", "before", "ideal", "readout")
CX = ("joint", "legs")


def signature(x, z, checks):
    return sum(zf.anticommutes(x, z, a, b) << i
               for i, (a, b) in enumerate(checks))


def channels(row, mode, zs, start, end, cx):
    """Return one offset counter per independent elementary noise channel.

    Offsets include identity if a nontrivial physical fault is invisible.
    Before-H noise is conjugated through that H, then the remaining suffix.
    """
    gates = zf.build_circuit(row)
    checks = zf.build_checks(mode, zs)
    out = []
    ns = len(row["h_start"])
    for j, (kind, sites) in enumerate(gates):
        before = False
        if kind == "CX":
            labels = [zf.gate_faults(kind, sites)] if cx == "joint" else [
                zf.gate_faults("H", (q,)) for q in sites]
        else:
            rule = start if j < ns else end
            if rule == "ideal":
                continue
            before = rule in ("before", "prep")
            labels = [[(1 << sites[0], 0)]] if rule in ("prep", "readout") else [
                zf.gate_faults("H", sites)]
        suffix = gates[j:] if before else gates[j + 1:]
        for group in labels:
            offsets = Counter()
            for x, z in group:
                x, z = zf.propagate(x, z, suffix)
                offsets[signature(x, z, checks)] += 1
            out.append(offsets)
    return out


def distribution(offsets, p, nbits):
    """XOR convolution; positive masses avoid cancellation at low p."""
    if not 0 <= p <= 1:
        raise ValueError("p outside [0,1]")
    mass = [0.] * (1 << nbits)
    mass[0] = 1.
    for counts in offsets:
        unit = p / sum(counts.values())
        updated = [(1 - p) * v for v in mass]
        for i, v in enumerate(mass):
            if v:
                for off, count in counts.items():
                    updated[i ^ off] += v * unit * count
        mass = updated
    if abs(sum(mass) - 1) > 2e-12 or min(mass) < 0:
        raise ArithmeticError("channel mass not normalized")
    return mass


def evaluate(offsets, p, mode, lut):
    mass = distribution(offsets, p, 9 if mode == "flag" else 5)
    # Accepted signatures are precisely 0..31 for both circuit types.
    a = sum(mass[:32])
    f = sum(mass[s + 16 * (1 - lut[s])] for s in range(16))
    return a, f / a


def run():
    fig = json.loads(zf.FIG.read_text())
    saved = json.loads(zf.SAVED.read_text())
    words = json.loads(zf.TABLE.read_text())["code_generators"]["Surface-17"]
    zs = [w for w in words if "Z" in w]
    lut = zf.decoder_lut(zs)
    rules = []
    for start, end, cx in itertools.product(START, END, CX):
        rule = dict(id="/".join((start, end, cx)), start=start, end=end, cx=cx,
                    eq1_baseline=(start == end == "after" and cx == "joint"))
        modes = {}
        for mode in ("flag", "msmt"):
            offsets = channels(fig[mode], mode, zs, start, end, cx)
            points = []
            for ref in saved[mode]["points"]:
                p, paper = ref["p"], ref["paper"]
                a, q = evaluate(offsets, p, mode, lut)
                lo, hi, se = zf.tolerance_band(q, a)
                points.append(dict(p=p, paper=paper, exact=q, acceptance=a,
                                   delta=q-paper, bounds=[lo, hi], se=se,
                                   within_tolerance=lo <= paper <= hi,
                                   saved_exact=ref["exact"],
                                   delta_saved=q-ref["exact"]))
            low = []
            for p in (1e-6, 1e-5):
                a, q = evaluate(offsets, p, mode, lut)
                low.append(dict(p=p, exact=q, acceptance=a))
            order = math.log10(low[1]["exact"] / low[0]["exact"])
            modes[mode] = dict(points=points, low_p=low, order=order,
                               delta_order=order-2,
                               coefficient=low[0]["exact"] / 1e-12,
                               delta_coefficient=low[0]["exact"] / 1e-12 -
                                   fig[mode]["paper_fit"][0],
                               passed_points=sum(pt["within_tolerance"] for pt in points),
                               order_pass=abs(order-2) <= .05,
                               channel_count=len(offsets))
        ratio = modes["msmt"]["low_p"][0]["exact"] / modes["flag"]["low_p"][0]["exact"]
        rule.update(modes=modes, ratio=ratio, delta_ratio=ratio-5,
                    ratio_pass=4.5 <= ratio <= 5.5)
        rule["all_points_pass"] = all(m["passed_points"] == 20 for m in modes.values())
        rule["simultaneous_pass"] = rule["all_points_pass"] and rule["ratio_pass"] and all(
            m["order_pass"] for m in modes.values())
        rules.append(rule)
    return dict(protocol="results/zen-channels-20261215/protocol.md",
                source=fig["paper_url"],
                model="Independent Pauli channels, exact positive XOR convolution; fixed minimum-weight decoder",
                rules=rules,
                simultaneous_pass=[r["id"] for r in rules if r["simultaneous_pass"]],
                baseline_id="after/after/joint")


def write_output(result, output):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n")
    with output.with_name("comparison.csv").open("w", newline="") as f:
        fields = ["rule", "mode", "p", "paper", "exact", "delta", "acceptance",
                  "within_tolerance", "saved_exact", "delta_saved", "ratio",
                  "simultaneous_pass"]
        writer = csv.DictWriter(f, lineterminator="\n", fieldnames=fields)
        writer.writeheader()
        for rule in result["rules"]:
            for mode, data in rule["modes"].items():
                for pt in data["points"]:
                    writer.writerow(dict(rule=rule["id"], mode=mode,
                        **{k: pt[k] for k in fields if k in pt},
                        ratio=rule["ratio"], simultaneous_pass=rule["simultaneous_pass"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="DIR/metrics.json")
    args = parser.parse_args()
    result = run()
    write_output(result, args.output)
    for r in result["rules"]:
        print(r["id"], *(r["modes"][m]["passed_points"] for m in ("flag", "msmt")),
              "%.9f" % r["ratio"], r["simultaneous_pass"])


if __name__ == "__main__":
    main()
