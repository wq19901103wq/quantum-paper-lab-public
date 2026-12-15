#!/usr/bin/env python3
"""Archived Fig.5c transport relaxation; Python 3.11 standard library."""
import argparse
import csv
import hashlib
import json
import math
from collections import deque
from pathlib import Path

import atommovr_pairs as pairs
import atommovr_regions as regions


def transport(sources, targets):
    """Nearest-source bound and exact injective bottleneck, in lattice steps.

    Incremental integer thresholds retain the matching. Breadth-first
    augmenting paths avoid recursion limits and revisit all unmatched targets
    whenever an augmentation can change the alternating graph.
    """
    if not targets:
        return dict(nearest=0, bottleneck=0, feasible=True)
    if not sources:
        return dict(nearest=None, bottleneck=None, feasible=False)
    distances = [[abs(x-u)+abs(y-v) for u, v in sources] for x, y in targets]
    nearest = max(min(row) for row in distances)
    if len(sources) < len(targets):
        return dict(nearest=nearest, bottleneck=None, feasible=False)
    buckets = {}
    for t, row in enumerate(distances):
        for s, d in enumerate(row):
            buckets.setdefault(d, []).append((t, s))
    adjacency = [[] for _ in targets]
    owner = [-1]*len(sources)
    matched = [-1]*len(targets)

    def augment(root):
        queue = deque([root])
        seen_t = {root}
        previous = {}
        while queue:
            t = queue.popleft()
            for s in adjacency[t]:
                if s in previous:
                    continue
                previous[s] = t
                other = owner[s]
                if other == -1:
                    while s != -1:
                        t = previous[s]
                        old = matched[t]
                        matched[t], owner[s] = s, t
                        s = old
                    return True
                if other not in seen_t:
                    seen_t.add(other)
                    queue.append(other)
        return False

    count = 0
    for threshold in sorted(buckets):
        for t, s in buckets[threshold]:
            adjacency[t].append(s)
        if threshold < nearest:
            continue
        changed = True
        while changed:
            changed = False
            for t in range(len(targets)):
                if matched[t] == -1 and augment(t):
                    count += 1
                    changed = True
        if count == len(targets):
            return dict(nearest=nearest, bottleneck=threshold, feasible=True)
    return dict(nearest=nearest, bottleneck=None, feasible=False)


def targets(side, species):
    lo, hi = 10-side//2, 10+side//2
    return [(r, c) for r in range(lo, hi) for c in range(lo, hi)
            if int(c < 10) == species]


def summarize(records, key):
    values = [r[key] for r in records if r[key] is not None]
    return dict(count=len(records), feasible_count=len(values),
                minimum=min(values) if values else None,
                maximum=max(values) if values else None,
                mean=sum(values)/len(values) if values else None)


def threshold_check(records, key):
    """Success must be exactly equivalent to distance <= T."""
    groups = {}
    valid = [r for r in records if r[key] is not None]
    for r in valid:
        groups.setdefault(r[key], {}).setdefault(r["success"], r)
    witness = None
    for d, group in sorted(groups.items()):
        if True in group and False in group:
            witness = dict(distance=d, success={k: group[True][k]
                           for k in ("n_targets", "shot")},
                           failure={k: group[False][k] for k in ("n_targets", "shot")})
            break
    successes = [r[key] for r in valid if r["success"]]
    failures = [r[key] for r in valid if not r["success"]]
    upper = max(successes) if successes else None
    lower = min(failures) if failures else None
    possible = (not successes or not failures or upper < lower)
    return dict(complete=len(valid) == len(records), threshold_possible=possible,
                max_success_distance=upper, min_failure_distance=lower,
                equal_distance_counterexample=witness)


def analyze():
    # Reuse full archived ordering, endpoint and success checks without rerunning planners.
    checked, rows = pairs.analyze()
    shape, pool = pairs.read_npy((pairs.LOCAL/"initial-pool.npy").read_bytes())
    pairs.require(shape == (1000, 20, 20, 2), "pool shape")
    archived = json.loads((pairs.LOCAL/"metrics.json").read_text())
    import zipfile
    with zipfile.ZipFile(pairs.LOCAL/"arrays.npz") as archive:
        _, fills = pairs.read_npy(archive.read("filling_fraction.npy"))
    records = [[] for _ in pairs.N]
    for shot in range(1000):
        sources = [[(r, c) for r in range(20) for c in range(20)
                    if pool[shot*800+(r*20+c)*2+k]] for k in range(2)]
        for p, n in enumerate(pairs.N):
            side = math.isqrt(n)
            detail = [transport(sources[k], targets(side, k)) for k in range(2)]
            feasible = all(d["feasible"] for d in detail)
            nearest = [d["nearest"] for d in detail]
            supply = regions.region(pool, shot, side)
            pairs.require([len(s) for s in sources] ==
                          [supply["supply"][k]+supply["outside_supply"][k] for k in range(2)],
                          "species supply")
            records[p].append(dict(n_targets=n, shot=shot, species=detail,
                nearest=max(nearest) if all(x is not None for x in nearest) else None,
                bottleneck=max(d["bottleneck"] for d in detail) if feasible else None,
                feasible=feasible,
                success=fills[(6+p)*1000+shot] == 1))
    for p, n in enumerate(pairs.N):
        pairs.require(sum(r["success"] for r in records[p]) == archived["successes"][1][p],
                      "baseline successes")
    adjacent = []
    for p in range(5):
        recoveries = []
        for a, b in zip(records[p], records[p+1]):
            if not a["success"] and b["success"]:
                delta = (b["bottleneck"]-a["bottleneck"]
                         if a["feasible"] and b["feasible"] else None)
                recoveries.append(dict(shot=a["shot"], before=a["bottleneck"],
                                       after=b["bottleneck"], delta=delta))
        adjacent.append(dict(from_n=pairs.N[p], to_n=pairs.N[p+1],
            count=len(recoveries),
            increased=sum(r["delta"] is not None and r["delta"] > 0 for r in recoveries),
            unchanged=sum(r["delta"] == 0 for r in recoveries),
            decreased=sum(r["delta"] is not None and r["delta"] < 0 for r in recoveries),
            infeasible=sum(r["delta"] is None for r in recoveries), records=recoveries))
    pairs.require(sum(a["count"] for a in adjacent) == 251, "recovery count")
    points = []
    for p, n in enumerate(pairs.N):
        group = records[p]
        point = dict(n_targets=n, infeasible=sum(not r["feasible"] for r in group),
            nearest=summarize(group, "nearest"), bottleneck=summarize(group, "bottleneck"),
            success_bottleneck=summarize([r for r in group if r["success"]], "bottleneck"),
            failure_bottleneck=summarize([r for r in group if not r["success"]], "bottleneck"),
            thresholds={k: threshold_check(group, k) for k in ("nearest", "bottleneck")},
            records=group)
        points.append(point)
        for ai in range(2):
            rows[ai*6+p].update(nearest_mean=point["nearest"]["mean"],
                bottleneck_mean=point["bottleneck"]["mean"],
                bottleneck_max=point["bottleneck"]["maximum"],
                infeasible=point["infeasible"])
    all_records = [r for group in records for r in group]
    hashes = dict(checked["sha256"])
    for relative in ("scripts/atommovr_transport.py", "scripts/atommovr_regions.py",
                     "scripts/atommovr_pairs.py",
                     "results/atommovr-transport-20261216/protocol.md"):
        hashes[relative] = hashlib.sha256((pairs.ROOT/relative).read_bytes()).hexdigest()
    return dict(scope="Fig.5c archived outcomes; free direct assignment relaxation",
                unit="Manhattan lattice step = 5 micrometres of rectilinear path",
                new_planner_runs=0, initial_states=1000, state_size_pairs=6000,
                archived_outcomes=12000, points=points, adjacent_recoveries=adjacent,
                global_thresholds={k: threshold_check(all_records, k)
                                   for k in ("nearest", "bottleneck")}, sha256=hashes), rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    pairs.require(args.output.name == "metrics.json", "output must be DIR/metrics.json")
    metrics, rows = analyze()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False,
        separators=(",", ":"), allow_nan=False)+"\n", encoding="utf8")
    with args.output.with_name("comparison.csv").open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(dict(points=[{k: v for k, v in p.items() if k != "records"}
                                  for p in metrics["points"]],
        adjacent=[{k: v for k, v in a.items() if k != "records"}
                  for a in metrics["adjacent_recoveries"]],
        global_thresholds=metrics["global_thresholds"]), ensure_ascii=False))


if __name__ == "__main__":
    main()
