"""Replay all public 2D Surface-17 flag circuits against PRX Fig. 9b."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import stim

import zen_surface17 as z
import zen_fault_orders as faults

ARCHIVE = z.REF.parent / "results/zen-surface17-20261211/metrics.json"


def compact(text):
    """Relabel only active ancillas. Never reorder simultaneous CX pairs."""
    instructions = list(stim.Circuit(text))
    if [op.name for op in instructions] != ["H", "CX"]:
        raise ValueError("expected a layer of H gates followed by CX pairs")
    h, sites = [[t.value for t in op.targets_copy()] for op in instructions]
    aux = sorted(set(h + sites) - set(range(9)))
    if len(aux) != 4 or len(sites) != 32 or len(h) != 4:
        raise ValueError("unexpected flag resource counts")
    m = dict(zip(aux, z.AUX))
    sites = [m.get(q, q) for q in sites]
    return dict(h_start=[m.get(q, q) for q in h], cx=list(map(list, zip(sites[::2], sites[1::2]))),
                h_end=[]), aux


def inputs():
    record = json.loads((z.REF / "zen-grid.json").read_text())
    for name, entry in record["files"].items():
        data = entry["text"].encode()
        blob = b"blob %d\0" % len(data) + data
        if hashlib.sha1(blob).hexdigest() != entry["blob"]:
            raise ValueError(f"changed archive: {name}")
        if name.endswith(".stim"):
            yield name, compact(entry["text"])


def kernels(ops, checks):
    """For each gate, count its faults by final syndrome, Z and flag signature."""
    suffix = stim.Circuit()
    counts = Counter()
    for op in reversed(ops):
        sites = [t.value for t in op[0].targets_copy()]
        offsets = [sum(int(bit) << j for j, bit in enumerate(z.signature(f.after(suffix), checks)))
                   for f in z.possible_faults(len(checks[0]), sites)]
        counts[tuple(sorted(offsets))] += 1
        suffix = op + suffix
    return counts


def align(row, target):
    """Match four flags by data neighbours, never by the measured error rate."""
    def neighbors(circuit, q):
        return frozenset(j for edge in circuit["cx"] if q in edge for j in edge if j != q)

    labels = {neighbors(target, q): q for q in z.AUX}
    rename = {q: labels[neighbors(row, q)] for q in z.AUX}
    if set(rename.values()) != set(z.AUX):
        raise ValueError("ambiguous flag map")
    return dict(row, cx=[[rename.get(q, q) for q in edge] for edge in row["cx"]]), rename


def exchange(row):
    gates = row["cx"].copy()
    i = gates.index([11, 7])
    if gates[i+1] != [11, 8]:
        raise ValueError("expected consecutive 11 to 7 and 11 to 8")
    gates[i], gates[i+1] = gates[i+1], gates[i]
    return dict(row, cx=gates)


def crosscheck(row, mode, zs, grid, acc, rates):
    result = faults.decompose(faults.build_circuit(row), mode, zs)
    accepted, failed = result["accepted_k"], result["accepted_failed_k"]
    total = result["total_labels"]
    for p, a, q in zip(grid, acc, rates, strict=True):
        w = faults.weights(float(p), len(accepted)-1)
        norm = sum(x*n for x, n in zip(w, accepted))
        rate = sum(x*n for x, n in zip(w, failed)) / norm
        np.testing.assert_allclose([norm/total, rate], [a, q], rtol=1e-12, atol=1e-20)
    return dict(accepted=accepted, failed=failed, denominator=total)


def replay(sample=False):
    ref = json.loads((z.REF / "zen-fig9.json").read_text())
    words = json.loads((z.REF / "zen-table1.json").read_text())["code_generators"]["Surface-17"]
    historic = json.loads(ARCHIVE.read_text())
    zs = [s for s in words if "Z" in s]
    lut, decision = z.decision_table(z.data_masks(zs))
    grid = np.r_[np.logspace(-3, -.5, 20), 1e-6, 1e-5]
    (y0, l0), *_, (y1, l1) = ref["plot"]["y_ticks_px_log10"]
    summary, rows = {}, []
    targets = [("msmt", (ref["msmt"], [])), ("flag", (ref["flag"], [])), *inputs(),
               ("exchange", (exchange(ref["flag"]), []))]
    for serial, (name, (row, aux)) in enumerate(targets):
        mode = "msmt" if name == "msmt" else "flag"
        ops, _ = z.circuits(row, 0)
        z.check_ideal(ops, mode, words)
        checks = [z.observable(s) for s in zs + ["Z"*9]]
        if mode == "flag":
            checks.extend(z.observable("I"*9, q) for q in z.AUX)
        acc, rates = z.exact(ops, checks, grid, lut)
        rename = {}
        if aux:
            row, rename = align(row, ref["flag"])
            ops, _ = z.circuits(row, 0)
            z.check_ideal(ops, mode, words)
            np.testing.assert_allclose(z.exact(ops, checks, grid, lut), (acc, rates),
                                       rtol=1e-12, atol=1e-20)
        counts = crosscheck(row, mode, zs, grid, acc, rates)
        if name == mode:
            saved = historic[mode]
            np.testing.assert_allclose(rates, [v["exact"] for v in saved["points"] + saved["low_p"]],
                                       rtol=1e-12, atol=1e-20)
            np.testing.assert_allclose(acc[:20], [v["acceptance"] for v in saved["points"]],
                                       rtol=1e-12, atol=1e-20)
        passed = 0
        for p, y, q, a in zip(grid[:20], ref[mode]["y_px"], rates[:20], acc[:20], strict=True):
            paper = 10 ** (l0 + (y-y0)*(l1-l0)/(y1-y0))
            err = 4*np.sqrt(q*(1-q)/(z.SHOTS*a))
            lo, hi = q/10**.06-err, q*10**.06+err
            ok = bool(lo <= paper <= hi)
            passed += ok
            rows.append(dict(circuit=name, p=p, paper=paper, exact=q, delta=q-paper,
                             acceptance=a, lower=lo, upper=hi, within=ok))
        if sample and aux:
            for i, point in enumerate(rows[-20:]):
                _, noisy = z.circuits(row, point["p"])
                mc = z.sample(noisy, decision, mode, 2026121500 + (serial-2)*20 + i)
                q = point["exact"]
                point.update(mc)
                point["z_score"] = (mc["rate"]-q)/np.sqrt(q*(1-q)/mc["accepted"])
        order = float(np.log10(rates[-1]/rates[-2]))
        rec = dict(counts=counts, points_passed=passed, order=order, low_rates=rates[-2:].tolist(),
                   coefficient=float(rates[-2]/1e-12))
        if sample and aux:
            scores = [float(abs(r["z_score"])) for r in rows[-20:]]
            rec.update(max_abs_z=max(scores), over_four_sigma=sum(d > 4 for d in scores))
        if mode == "msmt":
            baseline = rates[-2]
            baseline_ok = passed == 20 and abs(order-2) <= .05
        else:
            unitary = stim.Tableau.from_circuit(sum(ops, stim.Circuit()))
            factors = kernels(ops, checks)
            if name == "flag":
                original, reference, q_ref, a_ref = unitary, factors, rates, acc
            ratio = float(baseline / rates[-2])
            rec.update(flag_map={str(q): rename[i] for i, q in zip(z.AUX, aux)},
                       same_tableau=unitary == original,
                       acceptance_at_index_11=float(acc[11]),
                       same_cx_order=row["cx"] == ref["flag"]["cx"],
                       same_cx_multiset=sorted(row["cx"]) == sorted(ref["flag"]["cx"]),
                       changed_fault_kernels=sum((factors-reference).values()),
                       max_delta_acceptance=float(np.max(abs(acc-a_ref))),
                       max_delta_rate=float(np.max(abs(rates-q_ref))),
                       ratio=ratio, all_criteria=baseline_ok and passed == 20
                       and abs(order-2) <= .05 and 4.5 <= ratio <= 5.5)
        summary[name] = rec
    for rec in summary.values():
        rec["identical_counts"] = [n for n, x in summary.items()
                                   if rec is not x and rec["counts"] == x["counts"]]
    return summary, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--exact-only", action="store_true", help="omit independent Stim samples")
    args = parser.parse_args()
    out = args.output
    summary, rows = replay(sample=not args.exact_only)
    out.parent.mkdir(exist_ok=True, parents=True)
    out.write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n")
    with (out.parent / "comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for row in rows for k in row)), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
