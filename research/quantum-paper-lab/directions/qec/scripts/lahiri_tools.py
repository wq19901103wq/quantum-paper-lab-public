"""复算 Lahiri v2 图 3a 的同代配对与图 4 的破纪录率，沿用表 III 的故障仿真。"""
import argparse
from collections import Counter
import csv
from itertools import product
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / "references/lahiri-search-v2"
SWITCH = ROOT / "results/lahiri-code-switch-20261211-r2/metrics.json"
FIELDS = ("silent1", "undecodable", "forfeited", "depth")
PAIRS = tuple(product(range(1, 4), range(1, 5)))
GENERATIONS = range(1, 43)


def read_curves(path):
    """以工具开关、搜索编号和代数定位整条记录，缺值保留为 None。"""
    curves = {}
    with path.open() as f:
        for row in csv.DictReader(f):
            key = tuple(int(row[k]) for k in ("tools", "search", "generation"))
            if key in curves:
                raise ValueError(f"duplicate row {key}")
            score = tuple(convert(row[k]) if row[k] else None
                          for k, convert in zip(FIELDS, (int, float, float, int)))
            if any((x is not None) != (score[0] == 0) for x in score[1:]):
                raise ValueError(f"unexpected masking {key}")
            curves[key] = score
    expected = {(t, i, g) for t in (0, 1) for i in range(1, 5-t) for g in GENERATIONS}
    if curves.keys() != expected:
        raise ValueError("incomplete or unexpected searches")
    return curves


def compare(a, b):
    """只按图上可见的四项依次判定。高优先级一旦分胜负就停止。"""
    for field, x, y in zip(FIELDS, a, b):
        if x is None or y is None:
            return "unknown"
        if x != y:
            return field + ("_win" if x < y else "_loss")
    return "same_visible"


def analyze(output):
    """保存所有配对，另列双方三项全零时的深度差。"""
    curves = read_curves(FIGURES / "fig3a.csv")
    searches = []
    for t in (1, 0):
        for i in range(1, 5-t):
            scores = [curves[t, i, g] for g in GENERATIONS]
            searches.append(dict(tools=t, search=i, final=scores[-1],
                first_visible_zero=next((g for g, s in enumerate(scores, 1) if s[0] == 0), None),
                first_all_zero=next((g for g, s in enumerate(scores, 1) if s[:3] == (0, 0, 0)), None)))
    output.parent.mkdir(parents=True, exist_ok=True)
    overall, final, matched, matched_final = Counter(), Counter(), Counter(), Counter()
    exceptions = []
    with output.with_name("pairs.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["generation", "tool_search", "no_tool_search", "first_difference",
                         "tool_depth", "no_tool_depth", "depth_delta_if_all_zero"])
        for g in GENERATIONS:
            for i, j in PAIRS:
                a, b = curves[1, i, g], curves[0, j, g]
                result = compare(a, b)
                overall[result] += 1
                if g == GENERATIONS[-1]:
                    final[result] += 1
                delta = None
                if a[:3] == b[:3] == (0, 0, 0):
                    delta = a[3] - b[3]
                    matched[result] += 1
                    if g == GENERATIONS[-1]:
                        matched_final[result] += 1
                    if delta >= 0:
                        exceptions.append(dict(generation=g, tool=i, no_tool=j, depths=[a[3], b[3]]))
                writer.writerow([g, i, j, result, a[3], b[3], delta])

    with (FIGURES / "fig4.csv").open() as f:
        rates = []
        for r in csv.DictReader(f):
            value = 100 * int(r["records"]) / int(r["programs"])
            rates.append(dict(target=r["target"], tier=r["tier"], rate_pct=value,
                              delta_pp=value - float(r["rate_pct"])))
    # 论文只把有工具的搜索 1 和表 III 的正向转换明确关联起来。
    circuit = json.loads(SWITCH.read_text())["steane_to_rm"]
    m = circuit["metrics"]
    # 归档按事件计数，只有零事件时才能直接换为零代价。
    if circuit["forfeited_events"] != 0:
        raise ValueError("nonzero forfeited events need individual weights")
    observed = [m["silent1"], m["undecodable_cost"], 0, m["depth"]]
    delta = [x-y for x, y in zip(observed, curves[1, 1, GENERATIONS[-1]])]
    data = dict(source="published figures and archived circuit simulation", new_searches=0,
                searches=searches, all_generations=overall, final=final, both_zero=matched,
                final_both_zero=matched_final, non_wins_when_both_zero=exceptions,
                table_III_forward=observed, delta_to_tool_1_final=delta, figure4=rates)
    output.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    analyze(parser.parse_args().output)
