#!/usr/bin/env python3
"""Offline RLIonS trajectory replay; Python standard library only.

Sources: Schier et al., arXiv:2605.22463v1, Table I, Fig. 3 and
supplementary Table I; m-schier/rlions commit
61cc190395ff237ec31de9d72a8d596ee711270a (Env, TestSets,
QVLSXChip, eval_table_mqt). Independently implemented from the supplied
protocol, without copying upstream code. Four LIFO zones have capacities
1/50/50/2; allow_bad_compute=True; at most one gate executes after a move.
This replays archived policies and uses archived timing: no PPO training,
SAT solving, heuristic rerun or local timing is claimed.
"""
import argparse
from collections import deque
import csv
import gzip
import json
from math import log10
from pathlib import Path
from statistics import mean


def preprocess(circuit):
    """Suppress a pair only while both endpoints still name each other."""
    last, gates = {}, []
    for a, b in circuit:
        if a == b:
            raise ValueError("two-ion gate has identical endpoints")
        if last.get(a) == b and last.get(b) == a:
            continue
        gates.append((a, b))
        last[a], last[b] = b, a
    return gates


def replay(case, trace=True):
    errors, traces = [], []
    moves = 0
    stacks = [list(s) for s in case["stacks"]]
    labels = [ion for stack in stacks for ion in stack]
    capacities = (1, 50, 50, 2)
    result = {"name": case["name"], "ions": case["ions"],
              "action_count": len(case["actions"]), "archive_duration": case["duration"],
              "archive_ops": case["ops"]}
    try:
        if len(stacks) != 4:
            raise ValueError("expected four stacks")
        if any(len(s) > cap for s, cap in zip(stacks, capacities)):
            raise ValueError("initial stack capacity exceeded")
        if stacks[3]:
            raise ValueError("initial compute is not empty")
        if len(labels) != case["ions"] or len(set(labels)) != len(labels):
            raise ValueError("ion count or duplicate labels")
        if any(type(x) is not int for x in labels):
            raise ValueError("ion labels must be integers")
        gates = preprocess(case["circuit"])
        queues = {ion: deque() for ion in labels}
        for index, (a, b) in enumerate(gates):
            if a not in queues or b not in queues:
                raise ValueError("gate label absent from initial stacks")
            queues[a].append(index)
            queues[b].append(index)
        completed = 0
        first = 0 if not gates else None
        for step, action in enumerate(case["actions"], 1):
            if type(action) is not int or not 0 <= action < 12:
                errors.append(f"step {step}: action outside 0..11")
                break
            src, j = divmod(action, 3)
            dst = j + (j >= src)
            if not stacks[src] or len(stacks[dst]) >= capacities[dst]:
                errors.append(f"step {step}: empty source or full destination")
                break
            ion = stacks[src].pop()
            stacks[dst].append(ion)
            gate = None
            if len(stacks[3]) == 2:
                a, b = stacks[3]
                if queues[a] and queues[b] and queues[a][0] == queues[b][0]:
                    gate = queues[a].popleft()
                    queues[b].popleft()
                    completed += 1
            moves += 1
            if trace:
                traces.append({"step": step, "action": action, "src": src, "dst": dst,
                               "ion": ion, "gate": gate,
                               "stacks": [list(s) for s in stacks]})
            if completed == len(gates) and first is None:
                first = step
        if completed != len(gates):
            errors.append("unfinished circuit")
        if first is not None and first < len(case["actions"]):
            errors.append("actions continue after first completion")
        result.update(first_completion_step=first, retained_ops=len(gates),
                      executed_ops=completed, valid_action_count=moves)
    except (ValueError, TypeError, KeyError) as exc:
        errors.append(str(exc))
        result.update(first_completion_step=None, retained_ops=None,
                      executed_ops=0, valid_action_count=moves)
    first = result["first_completion_step"]
    result["duration_difference"] = None if first is None else first - case["duration"]
    result["action_count_difference"] = len(case["actions"]) - case["duration"]
    result["ops_difference"] = (None if result["retained_ops"] is None
                                else result["retained_ops"] - case["ops"])
    for key in ("duration_difference", "action_count_difference", "ops_difference"):
        if result[key] not in (None, 0):
            errors.append(key + " is nonzero")
    result["errors"] = errors
    return result, traces


def standard_name(case):
    family = case["name"].rsplit("_", 1)[0].replace("_indep_opt3", "")
    return f'{family}_{case["ions"]}'


def select_families(cases, solved_only=False):
    """Filter SAT before taking the first maximal-ion member of each family."""
    chosen = {}
    for case in cases:
        if case["ions"] <= 2 or (solved_only and case.get("sat") is None):
            continue
        family = case["name"].rsplit("_", 1)[0]
        if family not in chosen or case["ions"] > chosen[family]["ions"]:
            chosen[family] = case
    return list(chosen.values())


def select_supplement(cases):
    chosen = {}
    for case in cases:
        if case["ions"] <= 2:
            continue
        name = standard_name(case)
        old = chosen.get(name)
        rank = lambda c: float("inf") if c.get("sat") is None else c["sat"]
        if old is None or rank(case) < rank(old):
            chosen[name] = case
    return list(chosen.values())


def compare(table, actual, paper, methods):
    rows = []
    missing = {"missing_local": sorted(set(paper) - set(actual)),
               "missing_paper": sorted(set(actual) - set(paper))}
    for name in sorted(set(actual) | set(paper)):
        for index, method in enumerate(methods):
            local = actual.get(name, [None] * len(methods))[index]
            target = paper.get(name, [None] * len(methods))[index]
            present = name in actual and name in paper
            equal = present and local == target
            rows.append({"table": table, "name": name, "method": method,
                         "paper": target, "replayed": local,
                         "difference": None if local is None or target is None else local - target,
                         "equal": equal})
    return rows, dict(missing, equal=not any(missing.values()) and all(r["equal"] for r in rows),
                      compared_values=len(rows), unequal_values=sum(not r["equal"] for r in rows))


def figure_comparison(selected, paper):
    if {r["name"] for r in selected} != paper.keys():
        raise ValueError("Figure 3 sample mismatch")
    errors = {"steps": [], "log10_seconds": []}
    for row in selected:
        for key, target in paper[row["name"]].items():
            row["paper_" + key] = target
            observed = row[key]
            if observed is None:
                return {"passed": False}
            if key.endswith("_s"):
                errors["log10_seconds"].append(abs(log10(observed / target)))
            else:
                errors["steps"].append(abs(observed - target))
    return {"points": sum(map(len, errors.values())),
            "max_abs": {k: max(e) for k, e in errors.items()},
            "passed": max(errors["steps"]) <= .1 and max(errors["log10_seconds"]) <= .01}


def analyze(data, trace=False):
    cases = data["cases"]
    replays, traces = [], []
    for index, case in enumerate(cases):
        result, steps = replay(case, trace)
        replays.append(result)
        traces.extend(dict(case_index=index, name=case["name"], **step) for step in steps)
    # Index by row, not name: archive duplicate names must retain separate trajectories.
    steps_by_id = {id(c): r["first_completion_step"] for c, r in zip(cases, replays)}
    def row(c, sat=False):
        values = [steps_by_id[id(c)], c["heuristic"]]
        return [c.get("sat")] + values if sat else values
    main = select_families(cases)
    figure = select_families(cases, True)
    supplement = select_supplement(cases)
    comparisons, table_summaries = [], {}
    for key, selected, methods in (("main", main, ["RL", "H"]),
                                   ("supplement", supplement, ["SAT", "RL", "H"])):
        rows, summary = compare(key, {standard_name(c): row(c, key == "supplement")
                                     for c in selected}, data[key], methods)
        comparisons.extend(rows)
        table_summaries[key] = summary
    def percent(selected, denominator, excess=False):
        if not selected or any(steps_by_id[id(c)] is None or not c.get(denominator)
                               for c in selected):
            return None
        ratios = [steps_by_id[id(c)] / c[denominator] for c in selected]
        return 100 * mean(x - 1 if excess else 1 - x for x in ratios)
    def timing(field):
        values = [c.get(field) for c in figure]
        return mean(values) if values and all(v is not None for v in values) else None
    aggregates = {
        "main_reduction_percent": percent(main, "heuristic"),
        "figure_sat_excess_percent": percent(figure, "sat", True),
        "figure_heuristic_reduction_percent": percent(figure, "heuristic"),
        "figure_rl_seconds": timing("rl_s"),
        "figure_sat_hours": None if timing("sat_s") is None else timing("sat_s") / 3600,
        "figure_heuristic_seconds": timing("heuristic_s")}
    targets = {"main_reduction_percent": (19.8, .05),
               "figure_sat_excess_percent": (2.6, .05),
               "figure_heuristic_reduction_percent": (14., .05),
               "figure_rl_seconds": (1.1, .05), "figure_sat_hours": (12., .5)}
    checks = {key: aggregates[key] is not None and abs(aggregates[key] - target) <= tol + 1e-12
              for key, (target, tol) in targets.items()}
    checks["figure_heuristic_seconds"] = (aggregates["figure_heuristic_seconds"] is not None
                                            and aggregates["figure_heuristic_seconds"] < .1)
    figure_rows = [{"name": standard_name(c), "archive_name": c["name"],
                    "sat": c.get("sat"), "rl": steps_by_id[id(c)], "heuristic": c["heuristic"],
                    "rl_s": c.get("rl_s"), "sat_s": c.get("sat_s"),
                    "heuristic_s": c.get("heuristic_s")} for c in figure]
    metrics = {"scope": "archived action replay and archived timings; no retraining or timing",
               "case_count": len(cases), "action_count": sum(len(c["actions"]) for c in cases),
               "all_replays_valid": all(not r["errors"] for r in replays),
               "tables": table_summaries, "aggregates": aggregates,
               "aggregate_checks": checks, "figure_selected": figure_rows,
               "main_selected": [standard_name(c) for c in main],
               "replays": replays}
    metrics["passes"] = (metrics["all_replays_valid"] and all(checks.values())
                         and all(s["equal"] for s in table_summaries.values()))
    if "figure3" in data:
        comp = figure_comparison(figure_rows, data["figure3"])
        matched = [c for c in figure if c["stacks"] == c["sat_stacks"]]
        metrics["figure3"] = comp
        metrics["passes"] &= comp["passed"]
        metrics["input_checks"] = {
            "ions_over_two": sum(c["ions"] > 2 for c in cases),
            "retained_ops": sum(c["executed_ops"] for c in replays),
            "sat_sequences": sum(c["sat"] is not None for c in cases),
            "sat_integer_only": [c["name"] for c in cases if c["sat_integer"] is not None],
            "different_start": [c["name"] for c in cases if c["sat_stacks"] is not None
                                and c["stacks"] != c["sat_stacks"]],
            "figure3_different_start": [standard_name(c) for c in figure if c not in matched],
            "figure3_matched_n": len(matched),
            "figure3_matched_sat_excess_percent": percent(matched, "sat", True)}
    return metrics, comparisons, traces


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path(__file__).resolve().parent.parent /
                        "references" / "rlions-mqt.json.gz")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--traces", action="store_true")
    args = parser.parse_args()
    with gzip.open(args.input, "rt", encoding="utf-8") as stream:
        metrics, comparisons, traces = analyze(json.load(stream), args.traces)
    if args.output.name == "metrics.json":
        args.output = args.output.parent
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    for filename, rows, fields in [
            ("comparison.csv", comparisons,
             ["table", "name", "method", "paper", "replayed", "difference", "equal"]),
            ("traces.csv", traces if args.traces else None,
             ["case_index", "name", "step", "action", "src", "dst", "ion", "gate", "stacks"])]:
        if rows is not None:
            with (args.output / filename).open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
                writer.writeheader()
                for entry in rows:
                    entry = dict(entry)
                    if "stacks" in entry:
                        entry["stacks"] = json.dumps(entry["stacks"], separators=(",", ":"))
                    writer.writerow(entry)
    # A measured discrepancy is a result. Invalid trajectories fail execution.
    return 0 if metrics["all_replays_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
