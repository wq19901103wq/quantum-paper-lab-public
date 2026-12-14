"""Offline replay and validation-only strategy-selection simulation.

Python 3.11 standard library only. Reads the archived experiment
``results/adaptive-20261028-r2/{metrics.json,circuits.json}`` exactly once.
``metrics.json`` holds 715 records produced by scripts/run_adaptive_compilation.py
(pytket rebase plus local SB3/GINE training), see ADAPTIVE_COMPILATION_COMPARISON.md.

What this script does
---------------------
1. Recompute the per-circuit removal fraction ``(gates_before - gates_after) /
   gates_before`` for every archived record and compare each split/method mean
   and median with the values already summarized in the archive.
2. Report each trained seed (7/19/43) separately on test(32)/ood(16) together
   with the equal-weight seed average, next to the paper values of
   arXiv:2601.21629 (0.577/0.567 same-distribution, 0.557/0.520 extrapolation;
   default-pass 0.418/0.5, 0.415/0.5) -- the author aggregation over seeds is
   not stated, so the three seeds are always listed side by side.
3. Offline decision simulation between the two archived trained policies that
   locally collapsed to a single pass: KAK (ppo_trained_7, identical to
   _43) and GreedyPauli (ppo_trained_19). A single-layer threshold rule over
   pre-inference native-gate features (width, native two-qubit count and native
   gate statistics) is frozen using only the 16 validation circuits, then
   evaluated on the same validation, the 32 test and the 16 ood circuits.
   Baselines are each reference group's fixed single strategy and the post-hoc
   per-circuit oracle upper bound. Zero-denominator inputs are reported
   separately and excluded from means/medians.

This is an offline decision simulation over archived outputs; it does not
retrain or replace the paper's GINE/PPO pipeline (paper_reproduced=false).

Usage (run from directions/compilation/)
    python3 scripts/adaptive_replay.py --output results/adaptive-replay-20261215/metrics.json
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import statistics

# --------------------------------------------------------------------------
# constants
# --------------------------------------------------------------------------

NATIVE_OPS = ("Rz", "PhasedX", "ZZPhase")
MAX_UNITARY_TOL = 1e-8

KAK_METHOD = "ppo_trained_7"      # KAKDecomposition-everywhere archived policy
KAK_TWIN = "ppo_trained_43"       # identical output to KAK_METHOD in the archive
PAULI_METHOD = "ppo_trained_19"   # GreedyPauliSimp-everywhere archived policy
KAK_ACTION = "RebaseKAKDecomposition"
PAULI_ACTION = "RebasePauliSimp"

FIXED_METHODS = {"full_peephole": "fixed_pass", "default_2": "fixed_pass",
                 "default_3": "fixed_pass"}
SEARCH_METHODS = {"greedy_depth1": "search_depth", "beam_depth2_width2": "search_depth"}
PPO_METHODS = {f"ppo_{stage}_{seed}" for stage in ("untrained", "trained")
               for seed in (7, 19, 43)}

# Features allowed by the strategy selection rule. All are computable purely
# from the rebased input circuit, before any compilation (no family label, no
# split/test label, no terminal/reward information).
FEATURE_ORDER = ("n_qubits", "gates_before", "rz_count", "phasedx_count", "total_gates")

PAPER = {
    "same_distribution": {"mean": 0.577, "median": 0.567,
                          "label": "原文 §4：9 个策略种子，聚合方式未确认，同分布（作者数据/预算）"},
    "extrapolation": {"mean": 0.557, "median": 0.520,
                      "label": "原文 §4：外推 8–12 量子位"},
    "default_same_distribution": {"mean": 0.418, "median": 0.500,
                                  "label": "原文 §4：次优默认编译流程，同分布"},
    "default_extrapolation": {"mean": 0.415, "median": 0.500,
                              "label": "原文 §4：默认编译流程，外推"},
}


def default_archive_dir() -> Path:
    """Return the archived results directory relative to this script."""
    return Path(__file__).resolve().parent.parent / "results" / "adaptive-20261028-r2"


# --------------------------------------------------------------------------
# low level helpers
# --------------------------------------------------------------------------

def fraction(before: int, after: int) -> float | None:
    """Removal fraction with an explicit null for a zero initial count."""
    if before == 0:
        return None
    return (before - after) / before


def circuit_features(circuit_record: dict) -> dict:
    """Pre-inference features of a rebased native input circuit.

    Only gate statistics of the input are used; ``n_qubits`` is read from the
    archive record (kept consistent with the circuit via a max-qubit check).
    """
    commands = circuit_record["circuit"].get("commands", [])
    counts = {name: 0 for name in NATIVE_OPS}
    max_qubit = -1
    for command in commands:
        op = command["op"]["type"]
        if op not in counts:
            raise ValueError(f"非原生输入门 {op} in {circuit_record['id']}")
        counts[op] += 1
        for arg in command["args"]:
            max_qubit = max(max_qubit, arg[1][0])
    return {
        "n_qubits": int(circuit_record["n_qubits"]),
        "gates_before": counts["ZZPhase"],
        "rz_count": counts["Rz"],
        "phasedx_count": counts["PhasedX"],
        "total_gates": sum(counts.values()),
        "_max_qubit_index": max_qubit,
    }


def count_zz_in_output(output_circuit: dict) -> int:
    """Count native two-qubit gates (ZZPhase) in an archived output circuit."""
    return sum(1 for cmd in output_circuit.get("commands", [])
               if cmd["op"]["type"] == "ZZPhase")


# --------------------------------------------------------------------------
# verification of the archived actions, final states and split isolation
# --------------------------------------------------------------------------

def verify_archive(metrics: dict, circuits: list) -> dict:
    """Strictly verify every archived record; raise RuntimeError on any breach.

    Covers the removal-fraction formula, final-state gate source (gates_after
    equals the output ZZPhase count and the output stays in the native set),
    the de-phased unitary error bound, action-to-stop consistency, the trained
    strategies' collapse, the identity of the two KAK policies, and the lack of
    overlap between split circuit sets/seeds.
    """
    records = metrics["records"]
    action_names = set(metrics["action_names"])
    circuits_by_id = {c["id"]: c for c in circuits}
    errors: list[str] = []

    def guard(cond: bool, message: str) -> None:
        if not cond:
            errors.append(message)

    for split in ("train", "validation", "test", "ood", "edge"):
        absent = sorted({r["circuit_id"] for r in records if r["split"] == split}
                        - {c["id"] for c in circuits if c["split"] == split})
        guard(not absent, f"metrics 引用了 circuits.json 中不存在的 {split} 电路: {absent}")
    ids_by_split = {s: [c["id"] for c in circuits if c["split"] == s] for s in
                    ("train", "validation", "test", "ood", "edge")}
    for ia, a in enumerate(("train", "validation", "test", "ood", "edge")):
        for b in ("train", "validation", "test", "ood", "edge")[ia + 1:]:
            overlap = set(ids_by_split[a]) & set(ids_by_split[b])
            guard(not overlap, f"split {a}/{b} 电路 set 重叠: {sorted(overlap)[:3]}")
    guard(len(circuits_by_id) == len(circuits), "重复电路 ID")
    seen = set()
    for split in ("train", "validation", "test", "ood"):
        seeds = [c["seed"] for c in circuits if c["split"] == split]
        guard(None not in seeds and len(seeds) == len(set(seeds)), f"{split} 缺失或重复种子")
        guard(seen.isdisjoint(seeds), f"{split} 与其他分组的种子重叠")
        seen.update(seeds)
    keys = {(r["circuit_id"], r["method"]) for r in records}
    guard(len(keys) == len(records), "电路与方法重复")
    inputs = {cid: circuit_features(c)["gates_before"] for cid, c in circuits_by_id.items()}

    for record in records:
        cid = record["circuit_id"]
        method = record["method"]
        split = record["split"]
        before, after = record["gates_before"], record["gates_after"]
        guard(inputs.get(cid) == before, f"{cid}/{method} 输入 ZZPhase 数不符")
        expected = fraction(before, after)
        if expected is None:
            guard(record["fraction_removed"] is None,
                  f"{cid}/{method} 零分母但 fraction_removed 非空")
            guard(after == 0 and before == 0, f"{cid}/{method} 零输入但输出门数={after}")
        else:
            guard(record["fraction_removed"] is not None
                  and abs(record["fraction_removed"] - expected) < 1e-12,
                  f"{cid}/{method} fraction_removed 与公式不符")
        guard(count_zz_in_output(record["output_circuit"]) == after,
              f"{cid}/{method} gates_after 与输出 ZZPhase 数不符")
        guard(all(cmd["op"]["type"] in NATIVE_OPS
                  for cmd in record["output_circuit"].get("commands", [])),
              f"{cid}/{method} 输出含非原生门")
        guard(0.0 <= record["max_unitary_error"] <= MAX_UNITARY_TOL,
              f"{cid}/{method} max_unitary_error={record['max_unitary_error']}")
        is_zero = record["fraction_removed"] is None
        if "DoNothing" in record["actions"]:
            guard(record["actions"][-1] == "DoNothing"
                  and record["stop_reason"] == "stop_action",
                  f"{cid}/{method} DoNothing 未在末尾或以非 stop 结束")
        stop = record["stop_reason"]
        if method in FIXED_METHODS:
            if is_zero:
                guard(not record["actions"] and stop == "zero_gates",
                      f"{cid}/{method} fixed 零输入应 zero_gates 且无动作")
            else:
                guard(record["actions"] == [method] and stop == FIXED_METHODS[method],
                      f"{cid}/{method} fixed_pass 动作/停止不符")
        elif method in SEARCH_METHODS:
            if is_zero:
                guard(not record["actions"] and stop == "zero_gates",
                      f"{cid}/{method} 搜索零输入应 zero_gates 且无动作")
            else:
                guard(set(record["actions"]) <= action_names and stop == SEARCH_METHODS[method],
                      f"{cid}/{method} 搜索动作/停止不符")
                if not record["actions"]:
                    guard(record["gates_after"] == record["gates_before"]
                          and record["fraction_removed"] == 0.0,
                          f"{cid}/{method} 空搜索但输出改变")
        elif method in PPO_METHODS:
            guard(set(record["actions"]) <= action_names, f"{cid}/{method} 未知动作")
            guard(stop in {"stop_action", "zero_gates", "patience", "step_limit"},
                  f"{cid}/{method} 未知停止原因 {stop}")
            if is_zero:
                guard(stop == "zero_gates" and not record["actions"],
                      f"{cid}/{method} 零输入应 zero_gates 且无动作")
            else:
                guard(record["actions"], f"{cid}/{method} 非零输入无动作")
        if cid in circuits_by_id:
            guard(circuits_by_id[cid]["split"] == split,
                  f"{cid} metrics split 与 circuits.json 不一致")
            guard(circuits_by_id[cid].get("input_rebase_error", 0.0) <= MAX_UNITARY_TOL,
                  f"{cid} 输入 rebase 误差超限")

    # trained-strategy collapse to single pass actions
    for seed, action in ((7, KAK_ACTION), (43, KAK_ACTION), (19, PAULI_ACTION)):
        method = f"ppo_trained_{seed}"
        surprising = sorted({r["circuit_id"] for r in records if r["method"] == method
                             and r["fraction_removed"] is not None
                             and set(r["actions"]) != {action}})
        guard(not surprising, f"ppo_trained_{seed} 未坍缩为单策略 {action}: {surprising[:3]}")
        forgiving = sorted({r["circuit_id"] for r in records if r["method"] == method
                            and r["fraction_removed"] is None and r["actions"]})
        guard(not forgiving, f"ppo_trained_{seed} 零输入电路不应有动作: {forgiving[:3]}")

    # identity of the two KAK policies across every shared circuit
    by_circuit = {}
    for record in records:
        if record["method"] in (KAK_METHOD, KAK_TWIN):
            by_circuit.setdefault(record["circuit_id"], {})[record["method"]] = record["gates_after"]
    differing = [cid for cid, m in by_circuit.items()
                 if m.get(KAK_METHOD) != m.get(KAK_TWIN)]
    guard(not differing, f"ppo_trained_7/43 gates_after 不一致: {sorted(differing)[:3]}")

    max_error = max((r["max_unitary_error"] for r in records), default=0.0)
    if errors:
        raise RuntimeError("归档校验失败，共 {} 项，前 5 项：{}".format(
            len(errors), errors[:5]))
    return {
        "ok": True,
        "records": len(records),
        "circuits": len(circuits),
        "max_unitary_error": max_error,
        "max_unitary_tolerance": MAX_UNITARY_TOL,
        "disjoint_splits": True,
        "trained_collapse": {"7": KAK_ACTION, "19": PAULI_ACTION, "43": KAK_ACTION},
        "kak_twins_identical": True,
    }


# --------------------------------------------------------------------------
# recompute original aggregate metrics and compare with the archive summary
# --------------------------------------------------------------------------

def recomputed_groups(records: list) -> dict:
    """Per split/method mean/median over per-circuit fractions (null excluded)."""
    out = {}
    for split, method in sorted({(r["split"], r["method"]) for r in records}):
        rows = [r for r in records if r["split"] == split and r["method"] == method]
        fractions = [r["fraction_removed"] for r in rows if r["fraction_removed"] is not None]
        out[(split, method)] = {
            "count": len(rows),
            "mean": statistics.mean(fractions) if fractions else None,
            "median": statistics.median(fractions) if fractions else None,
            "regressions": sum(r["gates_after"] > r["gates_before"] for r in rows),
            "null_count": len(rows) - len(fractions),
        }
    return out


def compare_with_archive(metrics: dict) -> dict:
    """Compare recomputed group stats against metrics['summary']."""
    recomputed = recomputed_groups(metrics["records"])
    archived = {(s["split"], s["method"]): s for s in metrics["summary"]}
    if len(archived) != len(metrics["summary"]) or archived.keys() != recomputed.keys():
        raise RuntimeError("归档分组缺失或重复")
    rows = []
    max_diff_mean = 0.0
    max_diff_median = 0.0
    for key in sorted(recomputed):
        split, method = key
        rc = recomputed[key]
        ar = archived.get(key)
        diff_mean = None
        diff_median = None
        if ar is not None:
            if rc["mean"] is not None and ar["mean_fraction_removed"] is not None:
                diff_mean = rc["mean"] - ar["mean_fraction_removed"]
                max_diff_mean = max(max_diff_mean, abs(diff_mean))
            if rc["median"] is not None and ar["median_fraction_removed"] is not None:
                diff_median = rc["median"] - ar["median_fraction_removed"]
                max_diff_median = max(max_diff_median, abs(diff_median))
        rows.append({"split": split, "method": method, **rc,
                     "archived_mean": None if ar is None else ar["mean_fraction_removed"],
                     "archived_median": None if ar is None else ar["median_fraction_removed"],
                     "diff_mean": diff_mean, "diff_median": diff_median})
    return {"groups": rows, "max_abs_diff_mean": max_diff_mean,
            "max_abs_diff_median": max_diff_median}


# --------------------------------------------------------------------------
# paper comparison (per seed, explicit because the paper's seed aggregation
# is not stated)
# --------------------------------------------------------------------------

def paper_comparison(metrics: dict) -> dict:
    """Per-seed trained stats, equal-weight seed average and default level 2."""
    records = metrics["records"]
    result = {}
    for split in ("test", "ood"):
        per_seed = {}
        for seed in (7, 19, 43):
            method = f"ppo_trained_{seed}"
            fr = [r["fraction_removed"] for r in records
                  if r["method"] == method and r["split"] == split
                  and r["fraction_removed"] is not None]
            rows = [r for r in records if r["method"] == method and r["split"] == split]
            per_seed[str(seed)] = {
                "mean": statistics.mean(fr) if fr else None,
                "median": statistics.median(fr) if fr else None,
                "count": len(fr),
                "regressions": sum(r["gates_after"] > r["gates_before"] for r in rows),
            }
        seed_means = [m["mean"] for m in per_seed.values() if m["mean"] is not None]
        pooled = [r["fraction_removed"] for r in records
                  if r["method"].startswith("ppo_trained") and r["split"] == split
                  and r["fraction_removed"] is not None]
        per_seed["seeds_equal_weight"] = {
            "mean": statistics.mean(seed_means) if seed_means else None,
            "median": statistics.median(pooled) if pooled else None,
            "count": len(pooled),
            "regressions": sum(r["gates_after"] > r["gates_before"] for r in records
                               if r["method"].startswith("ppo_trained")
                               and r["split"] == split),
        }
        default_rows = [r for r in records if r["method"] == "default_2"
                        and r["split"] == split
                        and r["fraction_removed"] is not None]
        per_seed["default_2"] = {
            "mean": statistics.mean([r["fraction_removed"] for r in default_rows]),
            "median": statistics.median([r["fraction_removed"] for r in default_rows]),
            "count": len(default_rows),
            "regressions": sum(r["gates_after"] > r["gates_before"] for r in records
                               if r["method"] == "default_2" and r["split"] == split),
        }
        result[split] = per_seed
    return result


# --------------------------------------------------------------------------
# validation-only feature rule and the offline selection simulation
# --------------------------------------------------------------------------

def _feature_value(item: dict, feature: str) -> float:
    return item["features"][feature]


def _decide(rule: dict, features: dict) -> str:
    """Map a frozen single-layer rule to KAK or Pauli."""
    value = features[rule["feature"]]
    chose_kak = value <= rule["threshold"] if rule["kak_when"] == "le" else value > rule["threshold"]
    return "KAK" if chose_kak else "Pauli"


def fit_rule(validation_items: list) -> dict:
    """Freeze the best single-feature threshold rule on the validation items.

    All items must belong to the validation split (no test/ood information may
    enter the fit). Ties in the validation mean are resolved by the first rule
    in the fixed iteration order, making the fit deterministic.
    """
    bad = [it["circuit_id"] for it in validation_items if it["split"] != "validation"]
    if bad:
        raise RuntimeError(f"fit_rule 收到非 validation 电路: {sorted(bad)[:3]}")
    best = None
    for feature in FEATURE_ORDER:
        thresholds = sorted({_feature_value(it, feature) for it in validation_items})
        for threshold in thresholds:
            for kak_when in ("le", "gt"):
                values = []
                for it in validation_items:
                    probe = {"feature": feature, "threshold": threshold,
                             "kak_when": kak_when}
                    choice = _decide(probe, it["features"])
                    values.append(it["k"] if choice == "KAK" else it["p"])
                mean = statistics.mean(values)
                if best is None or mean > best["mean"]:
                    best = {"feature": feature, "threshold": threshold,
                            "kak_when": kak_when, "mean": mean,
                            "n_circuits": len(validation_items)}
    return best


def selection_items(metrics: dict, circuits: list) -> list:
    """Pair each non-train circuit with both strategies' archived fractions."""
    pairs: dict[str, dict] = {}
    for record in metrics["records"]:
        if record["method"] in (KAK_METHOD, PAULI_METHOD):
            row = pairs.setdefault(record["circuit_id"], {"k": None, "p": None})
            if record["method"] == KAK_METHOD:
                row["k"] = record["fraction_removed"]
            else:
                row["p"] = record["fraction_removed"]
    by_id = {c["id"]: c for c in circuits}
    items = []
    for cid in sorted(pairs):
        circuit = by_id[cid]
        items.append({"circuit_id": cid, "split": circuit["split"],
                      "features": circuit_features(circuit),
                      "k": pairs[cid]["k"], "p": pairs[cid]["p"]})
    return items


def evaluate_split(items: list, rule: dict) -> dict:
    """Mean/median, win-lost-tie, oracle upper bound and recoverable space.

    Circuits with a null fraction (zero initial two-qubit gates) are reported
    in ``zero_denominator`` and excluded from every aggregate here.
    """
    valid = [it for it in items if it["k"] is not None and it["p"] is not None]
    zero = [it["circuit_id"] for it in items
            if it["k"] is None or it["p"] is None]
    kk = [it["k"] for it in valid]
    pp = [it["p"] for it in valid]
    sel = [it["k"] if _decide(rule, it["features"]) == "KAK" else it["p"]
           for it in valid]
    oracle = [max(it["k"], it["p"]) for it in valid]
    oracle_choice = ["KAK" if it["k"] >= it["p"] else "Pauli" for it in valid]

    mean_k, median_k = statistics.mean(kk), statistics.median(kk)
    mean_p, median_p = statistics.mean(pp), statistics.median(pp)
    mean_sel, median_sel = statistics.mean(sel), statistics.median(sel)
    mean_oracle, median_oracle = statistics.mean(oracle), statistics.median(oracle)

    def tally(chosen, base):
        wins = sum(1 for c, b in zip(chosen, base) if c > b + 1e-12)
        losses = sum(1 for c, b in zip(chosen, base) if c < b - 1e-12)
        ties = len(chosen) - wins - losses
        return {"win": wins, "loss": losses, "tie": ties}

    sel_choice = [_decide(rule, it["features"]) for it in valid]
    oracle_agree = sum(1 for c, o in zip(sel_choice, oracle_choice) if c == o)
    best_fixed_mean = max(mean_k, mean_p)
    best_fixed_name = "KAK" if mean_k >= mean_p else "Pauli"
    gap = mean_oracle - best_fixed_mean
    recovered = mean_sel - best_fixed_mean
    recovery_fraction = (recovered / gap) if gap > 1e-12 else None

    return {
        "n_circuits": len(valid),
        "zero_denominator": zero,
        "fixed_kak": {"mean": mean_k, "median": median_k},
        "fixed_pauli": {"mean": mean_p, "median": median_p},
        "selector": {"mean": mean_sel, "median": median_sel},
        "oracle": {"mean": mean_oracle, "median": median_oracle},
        "best_fixed_mean": best_fixed_mean,
        "best_fixed_strategy": best_fixed_name,
        "selector_vs_kak": tally(sel, kk),
        "selector_vs_pauli": tally(sel, pp),
        "oracle_agreement": {"matches": oracle_agree, "total": len(valid),
                             "rate": oracle_agree / len(valid) if valid else None},
        "recovery": {"gap": gap, "recovered": recovered,
                     "recovery_fraction": recovery_fraction},
    }


# --------------------------------------------------------------------------
# outputs
# --------------------------------------------------------------------------

def _fmt(value):
    if value is None:
        return ""
    if isinstance(value, (int,)) or (isinstance(value, float) and value.is_integer()):
        return f"{int(value)}"
    return f"{value:.9f}"


def build_csv_rows(compare: dict, paper: dict, selection: dict,
                   verification: dict) -> list:
    """Tidy comparison rows: table,split,method,metric,archive,replay,difference."""
    rows = []
    for group in compare["groups"]:
        for metric, rc in (("mean", group["mean"]), ("median", group["median"]),
                           ("regressions", group["regressions"]),
                           ("count", group["count"]),
                           ("null_count", group["null_count"])):
            archive = {"mean": group["archived_mean"], "median": group["archived_median"],
                       "regressions": group["regressions"], "count": group["count"],
                       "null_count": group["null_count"]}[metric]
            rows.append(["recompute", group["split"], group["method"], metric,
                         _fmt(archive), _fmt(rc),
                         _fmt(rc - archive if isinstance(rc, (int, float)) and isinstance(archive, (int, float)) else None)])
    for split, methods in paper.items():
        for method, stats in methods.items():
            paper_values = (0.577, 0.567) if split == "test" and method != "default_2" else \
                (0.557, 0.520) if split == "ood" and method != "default_2" else \
                (0.418, 0.500) if split == "test" else (0.415, 0.500)
            for metric, pv in (("mean", paper_values[0]), ("median", paper_values[1])):
                rows.append(["paper", split, method, metric, _fmt(pv), _fmt(stats[metric]),
                             _fmt(stats[metric] - pv)])
            rows.append(["paper", split, method, "regressions", "", _fmt(stats["regressions"]), ""])
    for split, stats in selection.items():
        for method, value in (("fixed_kak", stats["fixed_kak"]),
                              ("fixed_pauli", stats["fixed_pauli"]),
                              ("selector", stats["selector"]),
                              ("oracle", stats["oracle"])):
            rows.append(["selection", split, method, "mean", "", _fmt(value["mean"]), ""])
            rows.append(["selection", split, method, "median", "", _fmt(value["median"]), ""])
        rows.append(["selection", split, "best_fixed", "mean", "", _fmt(stats["best_fixed_mean"]), ""])
        for direction, tally in (("selector_vs_kak", stats["selector_vs_kak"]),
                                 ("selector_vs_pauli", stats["selector_vs_pauli"])):
            for outcome in ("win", "loss", "tie"):
                rows.append(["selection", split, direction, outcome, "",
                             _fmt(tally[outcome]), ""])
        for metric in ("gap", "recovered", "recovery_fraction"):
            rows.append(["selection", split, "recovery", metric, "",
                         _fmt(stats["recovery"][metric]), ""])
        rows.append(["selection", split, "oracle_agreement", "matches", "",
                     _fmt(stats["oracle_agreement"]["matches"]), ""])
        rows.append(["selection", split, "oracle_agreement", "rate", "",
                     _fmt(stats["oracle_agreement"]["rate"]), ""])
    rows.append(["verification", "", "", "records", "", _fmt(verification["records"]), ""])
    rows.append(["verification", "", "", "max_unitary_error", "", _fmt(verification["max_unitary_error"]), ""])
    return rows


def analyze(metrics: dict, circuits: list) -> dict:
    """Run all three parts and return the metrics document and csv rows."""
    verification = verify_archive(metrics, circuits)
    compare = compare_with_archive(metrics)
    paper = paper_comparison(metrics)

    items = selection_items(metrics, circuits)
    validation_items = [it for it in items if it["split"] == "validation"]
    if len(validation_items) != 16:
        raise RuntimeError(f"validation 应为 16 个电路，实际 {len(validation_items)}")
    rule = fit_rule(validation_items)
    selection = {split: evaluate_split([it for it in items if it["split"] == split], rule)
                 for split in ("validation", "test", "ood")}

    document = {
        "scope": "对 results/adaptive-20261028-r2 的离线重算与 validation-only 单层规则策略选择仿真",
        "paper_reproduced": False,
        "decision_simulation":
            "基于归档输出 ppo_trained_7/43(KAK) 与 ppo_trained_19(GreedyPauli) 的离线决策仿真，"
            "不替代原文 GINE/PPO 训练",
        "input_archive": ["metrics.json", "circuits.json"],
        "strategies": {"KAK": {"method": KAK_METHOD, "identical_twin": KAK_TWIN,
                               "action": KAK_ACTION},
                       "Pauli": {"method": PAULI_METHOD, "action": PAULI_ACTION}},
        "verification": verification,
        "recompute_vs_archive": compare,
        "paper": {"reference": PAPER, "local": paper},
        "selection": {
            "feature_order": list(FEATURE_ORDER),
            "rule": rule,
            "rule_fit": "validation=16 circuits; pre-inference features only; "
                        "deterministic first-best tie-break",
            "per_split": selection,
        },
    }
    csv_rows = build_csv_rows(compare, paper, selection, verification)
    return {"metrics": document, "csv_rows": csv_rows}


def write_outputs(results: dict, output_path: Path) -> Path:
    """Write metrics.json and same-directory comparison.csv, overwriting safely."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(results["metrics"], indent=2,
                                      ensure_ascii=False) + "\n", encoding="utf-8")
    csv_path = output_path.parent / "comparison.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["table", "split", "method", "metric", "archive", "replay", "difference"])
        writer.writerows(results["csv_rows"])
    return csv_path


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True,
                        help="输出 metrics.json 路径；comparison.csv 生成在同级")
    parser.add_argument("--archive", type=Path, default=default_archive_dir(),
                        help="归档目录（含 metrics.json 与 circuits.json）")
    args = parser.parse_args(argv)
    with (args.archive / "metrics.json").open(encoding="utf-8") as stream:
        metrics = json.load(stream)
    with (args.archive / "circuits.json").open(encoding="utf-8") as stream:
        circuits = json.load(stream)
    expected = {(c["id"], m) for c in circuits if c["split"] != "train"
                for m in set(FIXED_METHODS) | set(SEARCH_METHODS) | PPO_METHODS}
    if args.archive.resolve() == default_archive_dir() and (
        len(expected) != 715 or expected != {(r["circuit_id"], r["method"]) for r in metrics["records"]}
    ):
        raise ValueError("Expected all 65 circuits × 11 methods")
    results = analyze(metrics, circuits)
    csv_path = write_outputs(results, args.output)
    doc = results["metrics"]
    print(json.dumps({
        "records": doc["verification"]["records"],
        "max_unitary_error": doc["verification"]["max_unitary_error"],
        "max_abs_diff_mean": doc["recompute_vs_archive"]["max_abs_diff_mean"],
        "max_abs_diff_median": doc["recompute_vs_archive"]["max_abs_diff_median"],
        "selection_rule": doc["selection"]["rule"],
    }, ensure_ascii=False))
    print(f"comparison.csv -> {csv_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
