#!/usr/bin/env python3
"""CNN 分配标签歧义诊断（仅标准库）。

对 Applied Sciences 14, 7877 (2024)（DOI 10.3390/app14177877）CNN 分配论文的
Table 1 三组规模 (n, m) = (10,7)、(13,9)、(21,13)，各固定生成 ≥20 个随机初态：

- 代价与 scripts/cnn_assignment.py 一致：整数平方欧氏距离（α=2），原子行 ×
  目标列子矩阵，目标是居中的 m×m 方块。
- 用纯 Python 整数 Hungarian 求一组最优解 L1（首解）。
- 再用 (m²+1)*cost + [目标格 == 该位置原标签] 做二级最小化：因为罚项至多 m²
  而系数是 m²+1，找出的解 L2 仍是最优代价，且在所有最优解中与原标签一致数
  最少，即与首解差异最大的最优标签。验证 L2 原代价不变、标签一一对应。
- 报告与首解的最小一致率、位置差异数与非唯一比例。
- 输出 --output 指定 metrics.json，并在同目录写 comparison.csv（LF）。

本脚本只作标签歧义诊断，不代替训练，也不宣称作者选了哪一个解。
仅使用 Python 3.11 标准库。
"""

import argparse
import csv
import json
import random
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER_DOI = "https://doi.org/10.3390/app14177877"
PAPER_SIZES = [
    {
        "grid": 10,
        "target_side": 7,
        "dataset": 200000,
        "position_accuracy_percent": 99.63,
        "defect_free_percent": 87.85,
    },
    {
        "grid": 13,
        "target_side": 9,
        "dataset": 600000,
        "position_accuracy_percent": 98.93,
        "defect_free_percent": 68.54,
    },
    {
        "grid": 21,
        "target_side": 13,
        "dataset": 1000000,
        "position_accuracy_percent": 97.24,
        "defect_free_percent": 4.45,
    },
]
DEFAULT_EXISTING = ROOT / "results" / "local-cnn-assignment" / "metrics.json"

CSV_FIELDS = [
    "grid",
    "target_side",
    "atoms",
    "sample_index",
    "cost_first",
    "cost_second",
    "cost_unchanged",
    "bijective_first",
    "bijective_second",
    "agreements",
    "agreement_rate",
    "differing_positions",
    "unique",
]


def target_block_coords(n, m):
    """居中 m×m 目标方块的格序号（行优先），与 target_block().ravel() 一致。"""
    start = (n - m) // 2
    return [r * n + c for r in range(start, start + m) for c in range(start, start + m)]


def make_atoms(n, m, rng):
    """无放回均匀抽取 m² 个格子并升序排序（确定性顺序），不按效果挑选。"""
    atoms = rng.sample(range(n * n), m * m)
    atoms.sort()
    return atoms


def squared_euclidean_cost(n, atoms, targets):
    """返回 len(atoms) × len(targets) 的整数平方欧氏距离代价矩阵。"""
    rows = []
    for a in atoms:
        ar, ac = divmod(a, n)
        rows.append([(ar - (t // n)) ** 2 + (ac - (t % n)) ** 2 for t in targets])
    return rows


def hungarian(cost):
    """纯 Python 整数 Hungarian，求最小和指派。

    返回 (rows_to_cols, min_cost)。cost 为 n×m 整数矩阵，n ≤ m。
    O(n²m)，算术全为整数，无浮点容差。
    """
    n = len(cost)
    if n == 0:
        return [], 0
    m = len(cost[0])
    inf = 10**18
    u = [0] * (n + 1)
    v = [0] * (m + 1)
    p = [0] * (m + 1)
    way = [0] * (m + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [inf] * (m + 1)
        used = [False] * (m + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            row = cost[i0 - 1]
            ui = u[i0]
            delta = inf
            j1 = 0
            for j in range(1, m + 1):
                if not used[j]:
                    cur = row[j - 1] - ui - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]
                        j1 = j
            for j in range(0, m + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    rows_to_cols = [0] * n
    for j in range(1, m + 1):
        if p[j] > 0:
            rows_to_cols[p[j] - 1] = j - 1
    total = sum(cost[i][rows_to_cols[i]] for i in range(n))
    return rows_to_cols, total


def second_level_matrix(cost, targets, original_labels):
    """(m²+1)*cost + [目标格 == 该位置原标签]，整数。

    original_labels[i] 是原子 i 在原（首个）最优解中获得的目标格序号。
    该矩阵的最小化先保证最优代价不变，再在最优解中最小化与首解的一致数。
    """
    k = len(cost)
    big = k + 1  # m² + 1
    return [
        [
            big * cost[i][j] + (1 if targets[j] == original_labels[i] else 0)
            for j in range(k)
        ]
        for i in range(k)
    ]


def analyze_sample(n, m, atoms, sample_index):
    """对一个初态做两次整数 Hungarian，返回该样本的标签歧义记录。"""
    targets = target_block_coords(n, m)
    cost = squared_euclidean_cost(n, atoms, targets)
    cols1, cost_first = hungarian(cost)
    labels1 = [targets[cols1[i]] for i in range(len(atoms))]
    bijective_first = len(set(labels1)) == len(labels1)

    sec = second_level_matrix(cost, targets, labels1)
    cols2, _ = hungarian(sec)
    labels2 = [targets[cols2[i]] for i in range(len(atoms))]
    cost_second = sum(cost[i][cols2[i]] for i in range(len(atoms)))
    bijective_second = len(set(labels2)) == len(labels2)

    agreements = sum(1 for i in range(len(labels2)) if labels2[i] == labels1[i])
    k = len(atoms)
    return {
        "grid": n,
        "target_side": m,
        "atoms": k,
        "sample_index": sample_index,
        "cost_first": cost_first,
        "cost_second": cost_second,
        "cost_unchanged": cost_first == cost_second,
        "bijective_first": bijective_first,
        "bijective_second": bijective_second,
        "agreements": agreements,
        "agreement_rate": agreements / k,
        "differing_positions": k - agreements,
        "unique": agreements == k,
    }


def summarize(n, m, records):
    """把一组的样本记录汇总成按规模的聚合指标。"""
    k = m * m
    rates = [r["agreement_rate"] for r in records]
    return {
        "grid": n,
        "target_side": m,
        "atoms": k,
        "samples": len(records),
        "non_unique_count": sum(1 for r in records if not r["unique"]),
        "non_unique_fraction": sum(1 for r in records if not r["unique"])
        / len(records),
        "unique_fraction": sum(1 for r in records if r["unique"]) / len(records),
        "min_agreement_rate": min(rates),
        "mean_agreement_rate": statistics.mean(rates),
        "median_agreement_rate": statistics.median(rates),
        "max_differing_positions": max(r["differing_positions"] for r in records),
        "all_cost_unchanged": all(r["cost_unchanged"] for r in records),
        "all_bijective": all(
            r["bijective_first"] and r["bijective_second"] for r in records
        ),
    }


def read_existing_metrics(path=None):
    """读旧训练的 metrics.json；找不到则返回 found=False，不中断。"""
    path = Path(path) if path else DEFAULT_EXISTING
    label = (
        path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.name
    )
    if not path.exists():
        return {"path": label, "found": False, "rows": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    for r in data.get("results", []):
        rows.append(
            {
                "grid": r["grid"],
                "target_side": r["target_side"],
                "atoms": r["atoms"],
                "dataset": r["dataset"],
                "epochs": r["epochs"],
                "position_accuracy_percent": r.get("position_accuracy_percent"),
                "ge98": r.get("ge98"),
                "ge99": r.get("ge99"),
                "defect_free": r.get("defect_free"),
                "final_loss": r.get("final_loss"),
            }
        )
    return {"path": label, "found": True, "rows": rows}


def build_differences(paper_rows, existing):
    """论文 Table 1 与旧训练对应规模相减（百分点），旧数据缺失时为 None。"""
    by_grid = {r["grid"]: r for r in existing["rows"]}
    out = []
    for p in paper_rows:
        loc = by_grid.get(p["grid"])
        out.append(
            {
                "grid": p["grid"],
                "position_accuracy_delta_pp": (
                    None
                    if loc is None
                    else round(
                        p["position_accuracy_percent"]
                        - loc["position_accuracy_percent"],
                        2,
                    )
                ),
                "defect_free_delta_pp": (
                    None
                    if loc is None
                    else round(p["defect_free_percent"] - loc["defect_free"], 2)
                ),
            }
        )
    return out


def run_diagnosis(seed=19100, samples_per_size=20, existing_path=None):
    """生成初态并逐样本分析，返回 (aggregates, per_sample, existing, diffs)。"""
    per_sample = []
    aggregates = []
    for size in PAPER_SIZES:
        n, m = size["grid"], size["target_side"]
        rng = random.Random(seed)  # 每组规模各自从同一固定种子重开，互不影响
        records = []
        for s in range(samples_per_size):
            atoms = make_atoms(n, m, rng)
            records.append(analyze_sample(n, m, atoms, s))
        per_sample.extend(records)
        aggregates.append(summarize(n, m, records))
    existing = read_existing_metrics(existing_path)
    diffs = build_differences(PAPER_SIZES, existing)
    return aggregates, per_sample, existing, diffs


def write_outputs(output_path, payload):
    """写 metrics.json 与同目录 comparison.csv（LF 行尾）。"""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as out:
        json.dump(payload, out, ensure_ascii=False, indent=2, allow_nan=False)
        out.write("\n")
    csv_path = output_path.with_name("comparison.csv")
    with csv_path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=CSV_FIELDS, lineterminator="\n")
        writer.writeheader()
        for rec in payload["per_sample"]:
            writer.writerow({f: rec.get(f) for f in CSV_FIELDS})


def build_payload(args, aggregates, per_sample, existing, diffs):
    return {
        "paper": PAPER_DOI,
        "paper_version": "Applied Sciences 14, 7877 (2024), §2–§4; Table 1 metrics",
        "paper_reproduced": False,
        "scope": "Label-tie diagnosis of the squared-Euclidean optimal assignment "
        "label used as CNN supervision; diagnostic only, not a training run.",
        "cost_model": {
            "kind": "squared Euclidean (alpha=2), exact integer",
            "identical_to": "scripts/cnn_assignment.py optimal_labels",
        },
        "sampling": {
            "seed": args.seed,
            "per_size": args.samples_per_size,
            "method": (
                "per size, fresh random.Random(19100); sample "
                "without replacement, then sorted"
            ),
            "selection": "first N in deterministic order, no quality selection",
        },
        "primary_solve": "pure-Python integer Hungarian (min sum of squared Euclidean)",
        "secondary_solve": (
            "integer Hungarian with cost' = (m^2+1)*cost + "
            "[target == first-solution label]; keeps optimal cost and "
            "minimizes agreement with the first solution"
        ),
        "verification": (
            "cost unchanged and label bijection checked per sample; "
            "independent small-scale brute-force enumeration in tests"
        ),
        "existing_metrics_path": str(existing["path"]),
        "paper_table1": PAPER_SIZES,
        "existing_training": existing,
        "differences": diffs,
        "results": aggregates,
        "per_sample": per_sample,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="输出的 metrics.json 路径；同目录写 comparison.csv",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=19100,
        help="初态抽样种子（默认 19100，论文三组共用）",
    )
    parser.add_argument(
        "--samples-per-size",
        type=int,
        default=20,
        help="每组规模生成的初态数（默认 20，至少为 1）",
    )
    parser.add_argument(
        "--existing-metrics",
        type=Path,
        default=None,
        help="旧训练 metrics.json 路径（默认 results/local-cnn-assignment）",
    )
    args = parser.parse_args(argv)

    if args.output.exists():
        parser.error("输出文件已存在，请选择新的路径（旧结果保留）")
    if args.samples_per_size < 1:
        parser.error("--samples-per-size 至少为 1")

    aggregates, per_sample, existing, diffs = run_diagnosis(
        seed=args.seed,
        samples_per_size=args.samples_per_size,
        existing_path=args.existing_metrics,
    )
    payload = build_payload(args, aggregates, per_sample, existing, diffs)
    write_outputs(args.output, payload)

    for row in aggregates:
        print(
            "grid=%s atoms=%s samples=%s non_unique=%s%% min_agreement=%s "
            "max_differing=%s cost_unchanged=%s bijective=%s"
            % (
                row["grid"],
                row["atoms"],
                row["samples"],
                round(100 * row["non_unique_fraction"], 2),
                round(row["min_agreement_rate"], 4),
                row["max_differing_positions"],
                row["all_cost_unchanged"],
                row["all_bijective"],
            )
        )
    print("wrote", args.output, "and", args.output.with_name("comparison.csv"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
