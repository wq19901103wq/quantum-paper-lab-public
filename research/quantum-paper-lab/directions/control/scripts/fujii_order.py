"""Offline order diagnostics for Fujii Fig.14; Python 3.11 standard library."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/fujii-esn-20261215/comparison.csv"
MODES = {"A": ("stm", "pc"), "B": ("stm", "pc_without_zero"),
         "C": ("stm_short", "pc_short")}


def certificate(adj, n=None):
    """Maximum matching and Konig cover via augmenting/alternating paths."""
    n = len(adj) if n is None else n
    adj = [sorted(set(a)) for a in adj]
    if any(v < 0 or v >= n for a in adj for v in a):
        raise ValueError("right vertex out of range")
    right = {}
    def augment(u, seen):
        for v in adj[u]:
            if v in seen:
                continue
            seen.add(v)
            if v not in right or augment(right[v], seen):
                right[v] = u
                return True
        return False
    for u in range(len(adj)):
        augment(u, set())
    left = {u: v for v, u in right.items()}
    assert len(left) == len(right)
    assert all(v in adj[u] for u, v in left.items())
    reached_l = set(range(len(adj))) - left.keys()
    reached_r = set()
    stack = list(reached_l)
    while stack:
        u = stack.pop()
        for v in adj[u]:
            if left.get(u) == v or v in reached_r:
                continue
            reached_r.add(v)
            if v in right and right[v] not in reached_l:
                reached_l.add(right[v])
                stack.append(right[v])
    cover_l = set(range(len(adj))) - reached_l
    cover_r = reached_r
    neighbors = {v for u in reached_l for v in adj[u]}
    assert len(cover_l) + len(cover_r) == len(left)
    assert all(u in cover_l or v in cover_r
               for u, a in enumerate(adj) for v in a)
    assert neighbors == reached_r
    assert len(reached_l) - len(neighbors) == len(adj) - len(left)
    one = lambda values: sorted(v + 1 for v in values)
    return {"maximum": len(left), "edges": sum(map(len, adj)),
            "matching": [[u + 1, v + 1] for u, v in sorted(left.items())],
            "cover_paper": one(cover_l), "cover_simulation": one(cover_r),
            "hall_paper": one(reached_l), "hall_neighbors": one(neighbors),
            "hall_deficit": len(reached_l) - len(neighbors)}


def compare(paper, sim, mode):
    result = {}
    for axis, field in zip(("stm", "pc"), MODES[mode]):
        delta = sim[field] - paper["paper_" + axis]
        tol = 3 * math.hypot(paper["paper_" + axis + "_sd"],
                             sim[field + "_sd"]) / 10
        tol += 0.02 if axis == "stm" else 0.005
        result[axis + "_delta"] = delta
        result[axis + "_tol"] = tol
        result[axis + "_pass"] = abs(delta) <= tol
    result["both"] = result["stm_pass"] and result["pc_pass"]
    return result


def load(path):
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    groups = {}
    for raw in rows:
        row = {"case": raw["case"], "size": int(raw["size"]),
               "point": int(raw["point"])}
        for name in ("assumed_radius", "paper_stm", "paper_pc",
                     "paper_stm_sd", "paper_pc_sd",
                     "stm", "stm_sd", "pc", "pc_sd",
                     "pc_without_zero", "pc_without_zero_sd",
                     "stm_short", "stm_short_sd", "pc_short", "pc_short_sd"):
            row[name] = float(raw[name])
            if not math.isfinite(row[name]):
                raise ValueError("nonfinite data")
            if name.endswith("_sd") and row[name] < 0:
                raise ValueError("negative standard deviation")
        groups.setdefault((row["case"], row["size"]), []).append(row)
    expected = {(c, s) for c in ("I", "II")
                for s in (10, 20, 30, 50, 100, 200, 300, 500)}
    if set(groups) != expected:
        raise ValueError("expected 16 series")
    for group in groups.values():
        group.sort(key=lambda r: r["point"])
        if [r["point"] for r in group] != list(range(1, 41)):
            raise ValueError("expected 40 unique points")
    return groups


def analyze(path=SOURCE):
    groups = load(path)
    output = {"source": str(path.name), "source_sha256":
              hashlib.sha256(path.read_bytes()).hexdigest(),
              "paper_reproduced": False, "reordering_changes_acceptance": False,
              "modes": {}}
    table = []
    for mode in MODES:
        graphs = []
        series = []
        ordered = []
        for (case, size), group in sorted(groups.items()):
            adj = [[j for j, sim in enumerate(group)
                    if compare(paper, sim, mode)["both"]] for paper in group]
            graphs.append(adj)
            cert = certificate(adj)
            local = []
            for paper in group:
                cmp = compare(paper, paper, mode)
                record = {"mode": mode, "case": case, "size": size,
                          "point": paper["point"],
                          "assumed_radius": paper["assumed_radius"]}
                for axis, field in zip(("stm", "pc"), MODES[mode]):
                    record["paper_" + axis] = paper["paper_" + axis]
                    record["simulation_" + axis] = paper[field]
                record.update(cmp)
                table.append(record)
                local.append(record)
            ordered.extend(local)
            worst = max(local, key=lambda r: max(
                abs(r[a + "_delta"]) - r[a + "_tol"] for a in ("stm", "pc")))
            series.append({"case": case, "size": size,
                           "original_both": sum(r["both"] for r in local),
                           "certificate": cert, "counterexample_original": worst})
        intersection = [sorted(set.intersection(
            *(set(g[u]) for g in graphs))) for u in range(40)]
        summary = {"both": sum(r["both"] for r in ordered)}
        for axis in ("stm", "pc"):
            summary[axis + "_pass"] = sum(r[axis + "_pass"] for r in ordered)
            summary[axis + "_mean_delta"] = sum(r[axis + "_delta"] for r in ordered)/640
            summary[axis + "_rmse"] = math.sqrt(sum(
                r[axis + "_delta"] ** 2 for r in ordered)/640)
        output["modes"][mode] = {
            "original": summary, "series": series,
            "independent_maximum": sum(s["certificate"]["maximum"] for s in series),
            "common_order": certificate(intersection),
            "all_series_perfect": all(s["certificate"]["maximum"] == 40 for s in series)}
    return output, table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    metrics, table = analyze(args.source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8", newline="\n")
    with args.output.with_name("comparison.csv").open(
            "w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(table[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(table)
    print(json.dumps({k: {"original": v["original"],
                         "independent_maximum": v["independent_maximum"],
                         "common_maximum": v["common_order"]["maximum"]}
                      for k, v in metrics["modes"].items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
