"""Joint Fig.14 reordering/background diagnosis; Python 3.11 standard library."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import fujii_background as bg
import fujii_order as order

PAD = 1e-8


def possible(intervals, lo, hi):
    """Conservative closed envelope, including numerical boundary padding."""
    return any(a <= hi + PAD and b >= lo - PAD for a, b in intervals)


def solve(graphs):
    return [order.certificate(g) for g in graphs]


def total(certs):
    return sum(c["maximum"] for c in certs)


def graph(edges, lo, hi, polys=None):
    result = []
    for si, series in enumerate(edges):
        adj = []
        for u, row in enumerate(series):
            accepted = []
            for v, ints in enumerate(row):
                if not possible(ints, lo, hi):
                    continue
                if polys is not None and not all(bg.observe(p, lo)[-1]
                                                for p in polys[si][u][v]):
                    continue
                accepted.append(v)
            adj.append(accepted)
        result.append(adj)
    return result


def bound(edges, lo, hi):
    certs = solve(graph(edges, lo, hi))
    return dict(lo=lo, hi=hi, upper=total(certs),
                series_upper=[c["maximum"] for c in certs])


def search(edges, polys, bins=32, budget=128):
    best = dict(lower=-1, c=0., certificates=[])
    evaluated = set()

    def probe(c):
        if c in evaluated:
            return
        evaluated.add(c)
        certs = solve(graph(edges, c, c, polys))
        score = total(certs)
        if score > best["lower"] or (score == best["lower"] and c < best["c"]):
            best.update(lower=score, c=c, certificates=certs)

    leaves = []
    for i in range(bins):
        lo, hi = 501*i/bins, 501*(i+1)/bins
        leaves.append(bound(edges, lo, hi))
        for c in (lo, (lo+hi)/2, hi):
            probe(c)
    splits = 0
    while splits < budget:
        candidate = min(leaves, key=lambda n: (-n["upper"], n["lo"]))
        if candidate["upper"] <= best["lower"]:
            break
        lo, hi = candidate["lo"], candidate["hi"]
        mid = (lo+hi)/2
        if mid in (lo, hi):
            break
        leaves.remove(candidate)
        for a, b in ((lo, mid), (mid, hi)):
            leaves.append(bound(edges, a, b))
            probe((a+b)/2)
        splits += 1
    leaves.sort(key=lambda n: n["lo"])
    upper = max(n["upper"] for n in leaves)
    best.update(upper=upper, gap=upper-best["lower"], splits=splits,
                fixed_coefficients=len(evaluated), intervals=leaves,
                tight=upper == best["lower"],
                series_upper=[max(n["series_upper"][i] for n in leaves)
                              for i in range(len(edges))])
    return best


def prepare(values, groups, rule):
    all_edges, all_polys = [], []
    for (case, size), rows in sorted(groups.items()):
        i, cc = bg.SIZES.index(size), ("I", "II").index(case)
        simulation = []
        for row in rows:
            k = row["point"]-1
            pair = []
            for axis, field, background, original in (
                    ("stm", 0, 4, 501),
                    ("pc", 1 if rule == "A" else 2, 5,
                     501 if rule == "A" else 500)):
                samples = []
                for t in range(100):
                    pos = ((((i*100+t)*2+cc)*40+k)*7)
                    samples.append((values[pos+field], values[pos+background]))
                p = bg.polynomial(samples, original, 0., 0.,
                                  .02 if axis == "stm" else .005)
                name = "pc_without_zero" if field == 2 else axis
                observed = bg.observe(p, original)
                if (abs(observed[0]-row[name]) > 1e-9 or
                        abs(observed[1]-row[name+"_sd"]) > 1e-8):
                    raise ValueError("archived moments disagree")
                pair.append(p)
            simulation.append(pair)
        edges, polys = [], []
        for paper in rows:
            edge_row, poly_row = [], []
            for sim in simulation:
                pair = [(*p[:5], paper["paper_"+axis],
                         paper["paper_"+axis+"_sd"], p[7])
                        for axis, p in zip(("stm", "pc"), sim)]
                poly_row.append(pair)
                # Outward slack is used ONLY for upper envelopes; witnesses
                # still pass the unchanged original observe() rule.
                edge_row.append(bg.intersect(*(bg.intervals((*p[:7], p[7]+1e-9))
                                               for p in pair)))
            edges.append(edge_row)
            polys.append(poly_row)
        all_edges.append(edges)
        all_polys.append(polys)
    return all_edges, all_polys


def run(output, source=bg.ROOT):
    groups = order.load(source/"comparison.csv")
    values = bg.load(source/"trials.npz")
    metrics = dict(figure=14, points=640, range=[0, 501],
                   paper_reproduced=False, diagnosis_only=True,
                   budget=dict(initial_bins=32, maximum_splits=128),
                   source_sha256={n: hashlib.sha256((source/n).read_bytes()).hexdigest()
                                  for n in ("comparison.csv", "trials.npz")},
                   rules={})
    table = []
    for rule in ("A", "B"):
        edges, polys = prepare(values, groups, rule)
        relaxed = solve(graph(edges, 0., 501.))
        result = search(edges, polys)
        result["relaxed_upper"] = total(relaxed)
        result["series"] = []
        for si, ((case, size), rows) in enumerate(sorted(groups.items())):
            cert = result["certificates"][si]
            result["series"].append(dict(
                case=case, size=size, relaxed_certificate=relaxed[si],
                upper=result["series_upper"][si], lower_at_best=cert["maximum"],
                unavoidable_deficit=40-result["series_upper"][si]))
            for u, v in cert["matching"]:
                record = dict(rule=rule, case=case, size=size, c=result["c"],
                              paper_point=u, simulation_point=v)
                for axis, p in zip(("stm", "pc"), polys[si][u-1][v-1]):
                    mean, sd, delta, tol, passed = bg.observe(p, result["c"])
                    if not passed:
                        raise ValueError("unreplayable witness")
                    record.update({axis+"_paper": p[5], axis+"_paper_sd": p[6],
                                   axis+"_simulation": mean, axis+"_sd": sd,
                                   axis+"_delta": delta, axis+"_tolerance": tol})
                table.append(record)
        result["full_matching"] = result["lower"] == 640
        metrics["rules"][rule] = result
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2,
                                 allow_nan=False)+"\n",
                      encoding="utf-8", newline="\n")
    fields = ["rule", "case", "size", "c", "paper_point", "simulation_point"]
    fields += [a+"_"+f for a in ("stm", "pc") for f in
               ("paper", "paper_sd", "simulation", "sd", "delta", "tolerance")]
    with output.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(table)
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    result = run(parser.parse_args().output)
    print(json.dumps({r: {k: v[k] for k in
                          ("lower", "upper", "relaxed_upper", "c", "gap", "splits")}
                      for r, v in result["rules"].items()}, sort_keys=True))
