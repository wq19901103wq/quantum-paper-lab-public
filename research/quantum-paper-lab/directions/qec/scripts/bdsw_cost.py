"""Exact five-pair search with split XRx cost; stdlib, single process."""
import argparse
import csv
import json
import sys
from heapq import heappop, heappush
from itertools import permutations
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bdsw_search as base


def exact_split(n=5, bxor_first=False):
    sites = range(1, n + 1)
    gates = [("BXOR", *p) for p in permutations(sites, 2)]
    gates += [(kind, i) for kind in ("Ry", "XRx") for i in sites]
    transforms = {}
    for gate in gates:
        rows = [1 << i for i in range(2*n)]
        base.apply(rows, gate, flip=0)
        transforms[gate] = base.linear_map(rows)
    perms = [base.linear_map([1 << (2*i+j) for i in p for j in (0, 1)])
             for p in permutations(range(n))]
    start = tuple(base.linear_map([1 << j for j in range(3, 2*n, 2)])[1:])
    frontier = [(0, 0, (), start)]
    closed, expanded = set(), 0
    initial = base.differences(n)
    while frontier:
        a, b, path, space = heappop(frontier)
        cost, bxors = (b, a) if bxor_first else (a, b)
        if space in closed:
            continue
        expanded += 1
        closed.update(tuple(sorted(p[w] for w in space)) for p in perms)
        cols = initial.copy()
        for gate in path:
            base.apply(cols, gate, flip=0)
        passed = base.correctable(cols)
        if passed != base.space_test(space, n):
            raise ArithmeticError("row-space and Eq. (74) disagree")
        if passed:
            result = base.replay(n, path)
            if not result["eq74"]:
                raise ArithmeticError("candidate failed input replay")
            return {"cost": cost, "bxors": bxors, "expanded_orbits": expanded,
                    "covered_spaces": len(closed), "total_spaces": base.all_spaces(n),
                    "winner": result}
        for gate, transform in transforms.items():
            child = tuple(sorted(transform[w] for w in space))
            if child not in closed:
                split = cost + (2 if gate[0] == "XRx" else 1)
                count = bxors + int(gate[0] == "BXOR")
                key = (count, split) if bxor_first else (split, count)
                heappush(frontier, (*key, (gate,) + path, child))
    return {"cost": None, "bxors": None, "expanded_orbits": expanded,
            "covered_spaces": len(closed), "total_spaces": base.all_spaces(n),
            "winner": None}


def evaluate():
    data = dict(paper="quant-ph/9604024v2 p.61", tolerance=0,
                gate_costs={"Ry":1, "directed_BXOR":1, "XRx":2, "constant_Z":0},
                paper_candidate=dict(operations=11, bxor=6, sequence_published=False),
                old_composite_exact=dict(operations=9, split_cost=11, bxor=6))
    for name in ("cost_first", "bxor_first"):
        result = exact_split(bxor_first=name=="bxor_first")
        winner = result["winner"]
        check = base.state_check(winner["gates"])
        if not (winner["eq74"] and winner["eq75"] and check["table1"]==16):
            raise ArithmeticError("independent recovery check failed")
        result["complex_checks"] = {k: check[k] for k in ("table1", "eq73", "tolerance")}
        data[name] = result
    return data


def comparison(data):
    yield ["paper_candidate", 11, "", 6, "", "", "", 0, 0]
    yield ["old_composite_exact", 11, 9, 6, 16, 16, "", 0, 0]
    for name in ("cost_first", "bxor_first"):
        result = data[name]
        w = result["winner"]
        yield [name, result["cost"], w["operations"], w["bxor"],
               len(w["rows"]) if w["eq74"] else 0, len({r["measurement"] for r in w["rows"]}),
               result["complex_checks"]["table1"], result["cost"]-11, w["bxor"]-6]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    data = evaluate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2) + "\n")
    with (args.output.parent / "comparison.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["group", "split_cost", "composite_ops", "bxor", "eq74_inputs",
                         "eq75_distinct", "complex_recovered", "delta_cost", "delta_bxor"])
        writer.writerows(comparison(data))


if __name__ == "__main__":
    main()
