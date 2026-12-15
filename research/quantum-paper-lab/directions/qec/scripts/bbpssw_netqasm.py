"""Bennett 单轮递推与第三方 NetQASM BBPSSW 归档对照（仅 Python 标准库）。

用法：
    python3 -B scripts/bbpssw_netqasm.py --outdir DIR
    python3 -B scripts/bbpssw_netqasm.py --source total_combined.json --outdir DIR

默认按已提取的充分统计（六档、每档 100 次）计算；--source 从归档顶层数组重算
并与充分统计校对。只做离线对照，不跑新仿真，也不把单轮当作图 1 已经解决。
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

SOURCE_URL = ("https://github.com/zizzkata/bbpssw-vs-dejmps/blob/"
              "72cab77f372ae628f0554dee33f6fdc7a0fd8747/bbpssw/total_combined.json")
SHA256 = "2c0ed06792b73080cb53a47c3db9da1e315351c8dda039af165822d7942bd871"
LAMBDAS = (1.0, .9, .8, .7, .6, .5)
EXPECTED_SUCCESSES = (100, 87, 84, 78, 71, 64)
# 充分统计：λ, 成功数, or_fidelity1 总和, or_fidelity2 总和, 仅成功 fidelity 总和。
# 三个总和均为逐个 ×1e7 四舍五入成整数后的和。
SUFFICIENT = (
    (1.0, 100, 999999387, 999998794, 999992618),
    (.9, 87, 924999453, 924998821, 823129317),
    (.8, 84, 849999506, 849998962, 742678147),
    (.7, 78, 774999592, 774999126, 634727683),
    (.6, 71, 699999633, 699999292, 522056170),
    (.5, 64, 624999707, 624999345, 415998075),
)
TOLERANCE = 1e-3
SCALE = 1e7


def probability(value):
    """缺失、非数值、非有限或越界的值一律视为未知。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) and 0 <= value <= 1 else None


def werner_fidelity(lam):
    return (1 + 3 * lam) / 4


def bbpssw_theory(fidelity):
    """Bennett et al., quant-ph/9511027v2 单轮；两个相同 Werner 对。

    接受结果 00、11 两个平行分支。返回接受概率 p 与成功后单态占比。
    p = F² + 2F(1−F)/3 + 5(1−F)²/9，F′ = (F² + (1−F)²/9)/p。
    """
    r = (1 - fidelity) / 3
    p = fidelity * fidelity + 2 * fidelity * r + 5 * r * r
    return p, (fidelity * fidelity + r * r) / p


def dejmps_theory(fidelity):
    """Deutsch et al., quant-ph/9604039v1 单轮；对 Werner 输入与 BBPSSW 相同。"""
    r = (1 - fidelity) / 3
    n = (fidelity + r) ** 2 + (2 * r) ** 2
    return n, (fidelity * fidelity + r * r) / n


def two_round_werner(fidelity):
    """把 BBPSSW 输出继续当作 Werner 再递推一轮，用于区分轮次。"""
    _, output = bbpssw_theory(fidelity)
    return bbpssw_theory(output)


def wilson(successes, trials):
    """双侧 95% 的 Wilson 分数区间，不做连续性修正。"""
    if trials == 0:
        return None, None
    z = 1.959963984540054
    p = successes / trials
    denominator = 1 + z * z / trials
    center = (p + z * z / (2 * trials)) / denominator
    radius = z * math.sqrt(p * (1 - p) / trials + z * z / (4 * trials * trials)) / denominator
    return max(0., center - radius), min(1., center + radius)


def build_row(lam, successes, trials, or1_sum, or2_sum, ok_sum, ok_valid,
              input_checked, input_missing, output_missing):
    fidelity = werner_fidelity(lam)
    p, output = bbpssw_theory(fidelity)
    p2, output2 = two_round_werner(fidelity)
    wrong_p, wrong_output = bbpssw_theory(lam)  # 把 λ 误当 Werner F 的“错误输入模型”
    if not trials:
        raise ValueError("empty trial group")
    mean1 = mean2 = input_max = None
    if not input_missing:
        mean1 = or1_sum / (trials * SCALE)
        mean2 = or2_sum / (trials * SCALE)
        input_max = max(abs(mean1 - fidelity), abs(mean2 - fidelity))
    inputs_ok = input_max is not None and input_max <= TOLERANCE
    observed_p = successes / trials if trials else None
    low, high = wilson(successes, trials)
    # 输出均值只在全部成功记录都有效时给出，避免静默缩小分母。
    observed_f = ok_sum / (ok_valid * SCALE) if ok_valid and not output_missing else None
    difference = observed_f - output if observed_f is not None else None
    return dict(
        lambda_depolarizing=lam, input_fidelity_theory=fidelity, trials=trials,
        successes=successes, failures=trials - successes,
        success_probability=observed_p, success_wilson95_low=low,
        success_wilson95_high=high, success_probability_theory=p,
        success_probability_difference=observed_p - p if observed_p is not None else None,
        theory_probability_in_wilson95=(low <= p <= high) if trials else None,
        second_round_conditional_success_probability=p2, two_round_output_fidelity_theory=output2,
        successful_output_fidelity=observed_f, output_fidelity_theory=output,
        output_fidelity_difference=difference,
        wrong_model_input_fidelity=lam, wrong_model_success_probability=wrong_p,
        wrong_model_output_fidelity=wrong_output,
        successful_fidelity_valid_count=ok_valid,
        successful_fidelity_missing_or_invalid=output_missing,
        input_values_checked=input_checked, input_values_missing_or_invalid=input_missing,
        input_mean_or_fidelity1=mean1, input_mean_or_fidelity2=mean2,
        input_max_abs_difference=input_max,
        input_fidelity_within_tolerance=inputs_ok,
        output_fidelity_within_tolerance=(abs(difference) <= TOLERANCE)
        if difference is not None else None,
        third_party_fidelity_check_passed=(inputs_ok and difference is not None
                                           and abs(difference) <= TOLERANCE),
    )


def rows_from_sufficient():
    rows = []
    for lam, successes, or1, or2, ok in SUFFICIENT:
        rows.append(build_row(lam, successes, 100, or1, or2, ok, successes, 200, 0, 0))
    return rows


def compare_source(data):
    if not isinstance(data, list):
        raise ValueError("archive must be a list")
    selected = {}
    for index, entry in enumerate(data):
        if not isinstance(entry, dict):
            raise ValueError(f"entry {index}: expected object")
        conf = entry.get("conf", {})
        nodes = conf.get("nodes", [])
        if not (isinstance(nodes, list) and len(nodes) == 2
                and all(isinstance(n, dict) and n.get("gate_fidelity") == 1 for n in nodes)):
            continue
        links = conf.get("links", [])
        if not isinstance(links, list) or not links or not isinstance(links[0], dict):
            raise ValueError(f"entry {index}: missing link configuration")
        lam = probability(links[0].get("fidelity"))
        if lam is None or lam not in LAMBDAS:
            continue
        if lam in selected:
            raise ValueError(f"duplicate ideal-gate configuration for lambda={lam}")
        selected[lam] = (index, entry)
    if set(selected) != set(LAMBDAS):
        raise ValueError(f"missing selected lambda values: {sorted(set(LAMBDAS) - set(selected))}")

    rows = []
    configurations = []
    crosscheck = []
    for lam in LAMBDAS:
        index, entry = selected[lam]
        groups = []
        for name in ("success_f", "failed_f"):
            group = entry.get(name)
            if not isinstance(group, list):
                raise ValueError(f"entry {index}: {name} must be a list (including when empty)")
            groups.append(group)
        success, failure = groups
        trials = len(success) + len(failure)
        or1 = or2 = ok = 0
        input_checked = input_missing = 0
        ok_valid = output_missing = 0
        per_value = []
        fidelity = werner_fidelity(lam)
        for group in groups:
            for record in group:
                if not isinstance(record, dict):
                    record = {}
                for field in ("or_fidelity1", "or_fidelity2"):
                    value = probability(record.get(field))
                    if value is None:
                        input_missing += 1
                    else:
                        input_checked += 1
                        per_value.append(abs(value - fidelity))
                        if field == "or_fidelity1":
                            or1 += round(value * SCALE)
                        else:
                            or2 += round(value * SCALE)
                if group is success:
                    value = probability(record.get("fidelity"))
                    if value is None:
                        output_missing += 1
                    else:
                        ok_valid += 1
                        ok += round(value * SCALE)
        rows.append(build_row(lam, len(success), trials, or1, or2, ok, ok_valid,
                              input_checked, input_missing, output_missing))
        configurations.append(dict(archive_index=index, conf=entry["conf"]))
        _, successes, or1_expected, or2_expected, ok_expected = next(
            row for row in SUFFICIENT if row[0] == lam)
        crosscheck.append(dict(
            lambda_depolarizing=lam, successes_matches=len(success) == successes,
            or1_difference=or1 - or1_expected, or2_difference=or2 - or2_expected,
            ok_difference=ok - ok_expected,
            input_per_value_max_abs_difference=max(per_value, default=None)))
    return rows, configurations, crosscheck


def assemble_metrics(rows, configurations=None, source_extra=None, crosscheck=None):
    configurations = configurations or []
    metrics = dict(
        paper_reproduced=False,
        scope=("第三方归档 BBPSSW 单轮 NetQASM 仿真离线对照；不是新仿真或整篇复现，"
               "也不把单轮当作图 1 已经解决。"),
        source_url=SOURCE_URL, expected_sha256=SHA256,
        theory_source=("Bennett et al., quant-ph/9511027v2（PRL 76, 722）第 3–4 页式 (7) 和 A1–A3；"
                       "单轮接受概率 p=F²+2F(1−F)/3+5(1−F)²/9，成功后保真度 "
                       "F′= (F²+(1−F)²/9)/p，Werner 输入。"),
        selection=("两端节点 gate_fidelity 均为 1；固定六档链路去极化 λ；无按结果的选取。"),
        model=("两个独立相同的 Werner 输入，F=(1+3λ)/4；理想局部门；BBPSSW 单轮"
               "（两端 q1.cnot(q2)、测量 q2、结果一致即保留）。"),
        training="无；所有选中的试验全部保留，无调参或候选搜索。",
        confidence_interval="成功率按档位分开报告双侧 95% Wilson 区间；独立 Bernoulli 假设。",
        fidelity_absolute_tolerance=TOLERANCE,
        single_round_models_identical=True,
        discrimination="单轮理想 Werner 输入不能区分 BBPSSW 和 DEJMPS。第二轮对照假定再次随机化。",
        limitations=["门保真度为 1 时仍有有限相干时间。",
                     "归档标量不能证明输入独立性或多轮净产率。"],
    )
    if source_extra:
        metrics.update(source_extra)
    if crosscheck is not None:
        scaled = [abs(c[key]) for c in crosscheck
                  for key in ("or1_difference", "or2_difference", "ok_difference")]
        metrics.update(
            sufficient_statistics_matches=all(r["trials"] == 100 and
                not r["input_values_missing_or_invalid"] and
                not r["successful_fidelity_missing_or_invalid"] for r in rows)
            and max(scaled, default=0) == 0
            and all(c["successes_matches"] for c in crosscheck),
            sufficient_max_abs_scaled_difference=max(scaled, default=0),
            sufficient_crosscheck=crosscheck,
            source_input_per_value_max_abs_difference=max(
                (c["input_per_value_max_abs_difference"] for c in crosscheck if
                 c["input_per_value_max_abs_difference"] is not None), default=None),
        )
    metrics["expected_layout_matches"] = len(rows) == len(EXPECTED_SUCCESSES) and all(
        r["trials"] == 100 and r["successes"] == count for r, count in zip(rows, EXPECTED_SUCCESSES))
    metrics["selected_configurations"] = configurations
    metrics["comparison"] = rows
    metrics["checks_passed"] = bool(metrics["expected_layout_matches"]
        and metrics.get("sufficient_statistics_matches", True)
        and all(r["third_party_fidelity_check_passed"] and r["theory_probability_in_wilson95"]
                for r in rows))
    return metrics


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="原始 total_combined.json（顶层数组）")
    dest = parser.add_mutually_exclusive_group(required=True)
    dest.add_argument("--outdir", type=Path)
    dest.add_argument("--output", type=Path, help="路径以 metrics.json 结尾")
    args = parser.parse_args(argv)
    if args.output:
        if args.output.name != "metrics.json":
            parser.error("--output must end in metrics.json")
        args.outdir = args.output.parent

    if args.source is None:
        rows = rows_from_sufficient()
        metrics = assemble_metrics(rows, [], source_extra=dict(data_source="sufficient_statistics"))
        summary = {"data_source": "sufficient_statistics",
                   "trials": sum(r["trials"] for r in rows),
                   "successes": sum(r["successes"] for r in rows)}
    else:
        raw = args.source.read_bytes()
        data = json.loads(raw)
        rows, configurations, crosscheck = compare_source(data)
        digest = hashlib.sha256(raw).hexdigest()
        metrics = assemble_metrics(
            rows, configurations,
            source_extra=dict(data_source="json_recomputed",
                              data_sha256=digest,
                              expected_sha256_matches=digest == SHA256,
                              archive_record_count=len(data)),
            crosscheck=crosscheck)
        summary = {"data_sha256": digest, "expected_sha256_matches": digest == SHA256,
                   "sufficient_statistics_matches": metrics["sufficient_statistics_matches"]}

    args.outdir.mkdir(parents=True, exist_ok=True)
    (args.outdir / "metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    with (args.outdir / "comparison.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, lineterminator="\n", fieldnames=list(metrics["comparison"][0]))
        writer.writeheader()
        writer.writerows(metrics["comparison"])
    print(json.dumps(summary))
    if not metrics["checks_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
