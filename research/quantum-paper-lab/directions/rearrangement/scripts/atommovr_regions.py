#!/usr/bin/env python3
"""Fig.5c central-square supply, offline and standard-library only."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import zipfile

import atommovr_pairs as pairs

ROOT = pairs.ROOT


def region(pool, shot, side):
    """SEPARATE: channel order [Rb, Cs], Cs left of column 10."""
    pairs.require(side in (2, 4, 6, 8, 10, 12), "unsupported central side")
    lo, hi = 10-side//2, 10+side//2
    supply = [sum(pool[shot*800+(r*20+c)*2+k]
                  for r in range(lo, hi) for c in range(lo, hi)) for k in range(2)]
    total = [sum(pool[shot*800+k:(shot+1)*800:2]) for k in range(2)]
    n = side*side
    correct = sum(pool[shot*800+(r*20+c)*2+int(c < 10)]
                  for r in range(lo, hi) for c in range(lo, hi))
    gap = [n//2-x for x in supply]
    lower = [max(0, x) for x in gap]
    outside = [total[k]-supply[k] for k in range(2)]
    return dict(supply=supply, demand=[n//2]*2, signed_gap=gap,
                external_lower_bound=lower, external_lower_total=sum(lower),
                vacant=n-sum(supply), outside_supply=outside,
                global_shortage=[max(0, n//2-x) for x in total],
                initial_correct=correct, initial_wrong_species=sum(supply)-correct)


def summarize(records):
    n = len(records)
    keys = ("initial_correct", "initial_wrong_species", "vacant", "external_lower_total", "final_vacant", "final_wrong_species")
    return dict(count=n, **{key: dict(total=sum(r[key] for r in records),
                mean=sum(r[key] for r in records)/n if n else None) for key in keys},
                external_by_species=[sum(r["external_lower_bound"][k] for r in records)
                                     for k in range(2)],
                shortage_shots=sum(any(r["external_lower_bound"]) for r in records),
                global_shortage_shots=sum(any(r["global_shortage"]) for r in records))


def mixed_strata(records, match_wrong=False):
    groups = defaultdict(list)
    for r in records:
        key = tuple(r["supply"])+(r["vacant"],)
        groups[key + ((r["initial_wrong_species"],) if match_wrong else ())].append(r)
    mixed = [g for g in groups.values() if len({r["success"] for r in g}) == 2]
    return dict(groups=len(groups), mixed_groups=len(mixed),
                mixed_shots=sum(len(g) for g in mixed),
                mixed_successes=sum(r["success"] for g in mixed for r in g),
                mixed_failures=sum(not r["success"] for g in mixed for r in g))


def adjacent(left, right):
    pairs.require(len(left) == len(right), "paired lengths")
    groups = {k: [] for k in ("success_success", "new_failure", "recovery", "failure_failure")}
    for a, b in zip(left, right):
        pairs.require(a["shot"] == b["shot"], "paired shot order")
        label = {(True, True): "success_success", (True, False): "new_failure",
                 (False, True): "recovery", (False, False): "failure_failure"}[
                    a["success"], b["success"]]
        groups[label].append(dict(shot=a["shot"],
            vacant_delta=b["vacant"]-a["vacant"],
            lower_delta=b["external_lower_total"]-a["external_lower_total"],
            species_lower_delta=[b["external_lower_bound"][k]-a["external_lower_bound"][k]
                                 for k in range(2)],
            final_deficit_delta=(b["final_vacant"]+b["final_wrong_species"]
                                 -a["final_vacant"]-a["final_wrong_species"])))
    result = {}
    for name, records in groups.items():
        result[name] = dict(count=len(records), shots=[r["shot"] for r in records],
            vacant_nondecreasing=sum(r["vacant_delta"] >= 0 for r in records),
            lower_nondecreasing=sum(r["lower_delta"] >= 0 for r in records),
            both_nondecreasing=sum(r["vacant_delta"] >= 0 and r["lower_delta"] >= 0 for r in records),
            vacant_nonincreasing=sum(r["vacant_delta"] <= 0 for r in records),
            lower_nonincreasing=sum(r["lower_delta"] <= 0 for r in records),
            both_nonincreasing=sum(r["vacant_delta"] <= 0 and r["lower_delta"] <= 0 for r in records),
            delta_totals={k: sum(r[k] for r in records)
                          for k in ("vacant_delta", "lower_delta", "final_deficit_delta")},
            records=records)
    return result


def analyze():
    # Reuse completed batch/order, success, global-supply and endpoint checks.
    checked, original_rows = pairs.analyze()
    shape, pool = pairs.read_npy((pairs.LOCAL/"initial-pool.npy").read_bytes())
    pairs.require(shape == (1000, 20, 20, 2), "pool shape")
    with zipfile.ZipFile(pairs.LOCAL/"arrays.npz") as archive:
        shape, fills = pairs.read_npy(archive.read("filling_fraction.npy"))
    pairs.require(shape == (2, 6, 1000), "fill shape")
    with pairs.ENDPOINTS.open(newline="") as stream:
        endpoints = list(csv.DictReader(stream))
    rows, algorithms = [], []
    for ai, algorithm in enumerate(pairs.ALG):
        points, all_records = [], []
        for pi, n in enumerate(pairs.N):
            records = []
            for shot in range(1000):
                r = dict(shot=shot, **region(pool, shot, math.isqrt(n)))
                f = fills[(ai*6+pi)*1000+shot]
                endpoint = endpoints[pi*1000+shot]
                v, w = ((int(endpoint["vacant"]), int(endpoint["wrong_species"]))
                        if ai else (0, 0))
                pairs.require(abs((1-f)*n-v-w) <= 1e-8, "final counts mismatch")
                r.update(success=f == 1, final_vacant=v, final_wrong_species=w,
                         final_correct=n-v-w)
                pairs.require(all(r["external_lower_bound"][k] <= r["outside_supply"][k]
                                  for k in range(2)), "outside supply insufficient")
                records.append(r)
            all_records.append(records)
            summary = summarize(records)
            point = dict(n_targets=n, bounds=[10-math.isqrt(n)//2, 10+math.isqrt(n)//2],
                         all=summary, success=summarize([r for r in records if r["success"]]),
                         failure=summarize([r for r in records if not r["success"]]),
                         supply_strata=mixed_strata(records),
                         supply_wrong_strata=mixed_strata(records, True), records=records)
            points.append(point)
            base = original_rows[ai*6+pi]
            rows.append({k: base[k] for k in ("algorithm", "n_targets", "shots",
                         "local_successes", "author_successes", "local_rate",
                         "author_rate", "difference_pp")})
            rows[-1].update(initial_vacant_total=summary["vacant"]["total"],
                initial_correct_total=summary["initial_correct"]["total"],
                initial_wrong_total=summary["initial_wrong_species"]["total"],
                mixed_supply_wrong_shots=point["supply_wrong_strata"]["mixed_shots"],
                external_species0_total=summary["external_by_species"][0],
                external_species1_total=summary["external_by_species"][1],
                initial_shortage_shots=summary["shortage_shots"],
                final_correct_total=sum(r["final_correct"] for r in records),
                final_vacant_total=summary["final_vacant"]["total"],
                final_wrong_species_total=summary["final_wrong_species"]["total"],
                mixed_supply_shots=point["supply_strata"]["mixed_shots"])
        algorithms.append(dict(algorithm=algorithm, points=points, adjacent=[
            dict(from_n=pairs.N[p], to_n=pairs.N[p+1],
                 groups=adjacent(all_records[p], all_records[p+1])) for p in range(5)]))
    files = [Path(__file__), ROOT/"scripts/atommovr_pairs.py",
             ROOT/"results/atommovr-regions-20261215/protocol.md"]
    hashes = dict(checked["sha256"])
    hashes.update({str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    return dict(scope="SEPARATE central square, archived inputs and outcomes",
                species="0=Rb on right, 1=Cs on left; demand N/2 each",
                shots_per_algorithm_point=1000, new_simulations=0,
                initial_correct_wrong_available=True,
                final_counts_source="existing local endpoint replay; InsideOut archived full success",
                algorithms=algorithms, sha256=hashes), rows


def check_author(metrics):
    """Optional independent reconstruction with upstream SEPARATE arrays."""
    import numpy as np
    from atommovr.utils import core
    from atommovr.utils.AtomArray import AtomArray

    pool = np.load(pairs.LOCAL/"initial-pool.npy", allow_pickle=False)
    array = AtomArray(n_species=2, shape=[20, 20])
    for point in metrics["algorithms"][1]["points"]:
        n = point["n_targets"]
        side = math.isqrt(n)
        array.generate_target(core.Configurations.SEPARATE, middle_size=[side, side])
        t = array.target
        lo, hi = point["bounds"]
        wanted = np.zeros_like(t)
        wanted[lo:hi, lo:10, 1] = 1
        wanted[lo:hi, 10:hi, 0] = 1
        np.testing.assert_array_equal(t, wanted)
        correct = (pool*t).sum((1, 2, 3))
        wrong = (pool*t[:, :, ::-1]).sum((1, 2, 3))
        for k, counts in (("initial_correct", correct), ("initial_wrong_species", wrong),
                          ("vacant", n-correct-wrong)):
            np.testing.assert_array_equal(counts, [r[k] for r in point["records"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--check-author", action="store_true")
    args = parser.parse_args()
    pairs.require(args.output.name == "metrics.json", "output must be DIR/metrics.json")
    metrics, rows = analyze()
    if args.check_author:
        check_author(metrics)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, separators=(",", ":"), allow_nan=False)+"\n",
                           encoding="utf8")
    with args.output.with_name("comparison.csv").open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(dict(points=rows, adjacent=[
        dict(from_n=a["from_n"], to_n=a["to_n"], groups={
            k: {key: value for key, value in v.items() if key not in ("shots", "records")}
            for k, v in a["groups"].items()})
        for a in metrics["algorithms"][1]["adjacent"]]), ensure_ascii=False))


if __name__ == "__main__":
    main()
