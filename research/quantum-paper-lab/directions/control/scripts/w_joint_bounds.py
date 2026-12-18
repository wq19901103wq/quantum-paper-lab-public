"""Unify compatible minimum intervals for Lougovski Figs. 11 and 12."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

CONTROL = Path(__file__).resolve().parents[1]
INPUTS = {
    "paper_points": "results/w-state-20261214/loss.csv",
    "output": "results/w-output-20261215/comparison.csv",
    "singleton": "results/w-singleton-20261215/comparison.csv",
    "asymmetric": "results/w-asymmetric-20261215/comparison.csv",
    "cohorts": "results/w-cohorts-20261216/comparison.csv",
    "tangent": "results/w-tangent-20261215/comparison.csv",
    "certificate": "results/w-certificate-20261217/metrics.json",
    "product_points": "results/w-product-points-20261218/comparison.csv",
    "mixtures": "results/w-mixtures-20261217/comparison.csv",
}
Q, TOL, GUARD = 0.1, 0.02, 1e-10


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def index(rows, figure_key="figure", cut_key="cut"):
    return {
        (int(row[figure_key]), cut_key and row[cut_key], float(row["R"])): row
        for row in rows
    }


def run(output):
    paths = {name: CONTROL / path for name, path in INPUTS.items()}
    paper = [
        r
        for r in read_csv(paths["paper_points"])
        if (r["stage"], r["arm"], r["mode"]) == ("output", "1", "eq30")
    ]
    # The digitized source repeats identical points for four equivalent arms; retain one.
    paper_by_key = {}
    for row in paper:
        key = (int(row["figure"]), row["cut"], float(row["R"]))
        if (
            key in paper_by_key
            and abs(float(row["paper"]) - float(paper_by_key[key]["paper"])) > 1e-12
        ):
            raise ValueError(
                f"inconsistent digitized values across equivalent arms: {key}"
            )
        paper_by_key[key] = row
    base = index(read_csv(paths["output"]))
    singleton = index(read_csv(paths["singleton"]))
    asymmetric = {(12, "1+3", float(r["R"])): r for r in read_csv(paths["asymmetric"])}
    cohorts = {(12, "separable", float(r["R"])): r for r in read_csv(paths["cohorts"])}
    tangent = {(12, "separable", float(r["R"])): r for r in read_csv(paths["tangent"])}
    products = {
        (int(r["figure"]), "separable", float(r["R"])): r
        for r in read_csv(paths["product_points"])
    }
    mixtures = {
        (12, "separable", float(r["R"])): r for r in read_csv(paths["mixtures"])
    }
    cert = json.loads(paths["certificate"].read_text(encoding="utf-8"))

    rows = []
    for (fig, cut, R), source in sorted(paper_by_key.items()):
        pkey = (fig, cut, R)
        if pkey not in base:
            raise ValueError(f"missing baseline output bound {pkey}")
        original = float(source["paper"])
        bounds = []
        outrow = base[pkey]
        # W_OUTPUT is the common class bound; its 2+2 rows are exact minima.
        if cut == "2+2":
            bounds += [
                (
                    float(outrow["mixture_lower_bound"]),
                    "W_OUTPUT exact 2+2 minimum",
                    "lower",
                ),
                (
                    float(outrow["feasible_upper"]),
                    "W_OUTPUT explicit attaining state",
                    "upper",
                ),
            ]
        elif cut == "1+3":
            bounds.append(
                (
                    float(outrow["mixture_lower_bound"]),
                    "W_OUTPUT mixed 1+3 lower",
                    "lower",
                )
            )
            bounds.append(
                (
                    float(outrow["feasible_upper"]),
                    "W_OUTPUT feasible 1+3 state",
                    "upper",
                )
            )
            if fig == 11 and pkey in singleton:
                s = singleton[pkey]
                bounds += [
                    (
                        float(s["guarded_lower"]),
                        "W_SINGLETON global mixed minimum lower",
                        "lower",
                    ),
                    (
                        float(s["global_minimum"]),
                        "W_SINGLETON attaining state",
                        "upper",
                    ),
                ]
            if fig == 12 and pkey in asymmetric:
                a = asymmetric[pkey]
                bounds += [
                    (float(a["mixed_lower"]), "W_ASYMMETRIC mixed 1+3 lower", "lower"),
                    (
                        float(a["feasible_upper"]),
                        "W_ASYMMETRIC feasible product state",
                        "upper",
                    ),
                ]
        else:
            bounds.append(
                (
                    float(outrow["mixture_lower_bound"]),
                    "W_OUTPUT fully separable lower",
                    "lower",
                )
            )
            bounds.append(
                (
                    float(outrow["feasible_upper"]),
                    "W_OUTPUT feasible fully separable state",
                    "upper",
                )
            )
            if pkey in cohorts:
                c = cohorts[pkey]
                bounds += [
                    (float(c["lower"]), "W_COHORTS mixed-state lower", "lower"),
                    (float(c["upper"]), "W_COHORTS feasible mixture", "upper"),
                ]
            if pkey in tangent:
                t = tangent[pkey]
                bounds.append(
                    (
                        float(t["lower"]),
                        "W_TANGENT global fully separable lower",
                        "lower",
                    )
                )
            if pkey in mixtures:
                m = mixtures[pkey]
                bounds += [
                    (float(m["lower"]), "W_MIXTURES global lower", "lower"),
                    (float(m["upper"]), "W_MIXTURES feasible mixture", "upper"),
                ]
            if pkey in products:
                w = products[pkey]
                bounds += [
                    (
                        float(w["global_lower"]),
                        "W_PRODUCT_POINTS inherited global lower",
                        "lower",
                    ),
                    (
                        float(w["feasible_upper"]),
                        "W_PRODUCT_POINTS explicit feasible mixture",
                        "upper",
                    ),
                ]
            if fig == 12 and R == 0.5:
                bounds.append(
                    (
                        float(cert["new_global_lower"]),
                        "W_CERTIFICATE complete global certificate",
                        "lower",
                    )
                )
        lower_candidates = [(v, label) for v, label, side in bounds if side == "lower"]
        upper_candidates = [(v, label) for v, label, side in bounds if side == "upper"]
        if not lower_candidates or not upper_candidates:
            raise ValueError(f"missing a lower or upper bound for {pkey}")
        lower, lower_source = max(lower_candidates)
        upper, upper_source = min(upper_candidates)
        if lower > upper + 1e-8:
            raise ValueError(f"incompatible interval for {pkey}: {lower} > {upper}")
        if abs(float(outrow["paper"]) - original) > 1e-8:
            raise ValueError(f"paper readout mismatch for {pkey}")
        if cut == "2+2" and abs(lower - upper) > 1e-8:
            raise ValueError(f"2+2 exact interval failed for {pkey}")
        lo, hi = original - TOL, original + TOL
        verdict = (
            "排除"
            if upper < lo - GUARD or lower > hi + GUARD
            else (
                "最小值区间完全在容差内"
                if lower >= lo - GUARD and upper <= hi + GUARD
                else "未决"
            )
        )
        rows.append(
            {
                "figure": fig,
                "cut": cut,
                "R": R,
                "paper_delta": original,
                "minimum_lower": lower,
                "minimum_upper": upper,
                "lower_minus_paper": lower - original,
                "upper_minus_paper": upper - original,
                "tolerance_low": lo,
                "tolerance_high": hi,
                "verdict": verdict,
                "lower_source": lower_source,
                "upper_source": upper_source,
                "lower_candidates": "; ".join(
                    f"{v:.12g} [{label}]"
                    for v, label, side in bounds
                    if side == "lower"
                ),
                "upper_candidates": "; ".join(
                    f"{v:.12g} [{label}]"
                    for v, label, side in bounds
                    if side == "upper"
                ),
            }
        )
    expected = {"2+2": 12, "1+3": 7, "separable": 18}
    counts = {cut: sum(row["cut"] == cut for row in rows) for cut in expected}
    if counts != expected or len(rows) != 37:
        raise ValueError(f"unexpected complete point set: {counts}")
    report = {
        "paper": "Lougovski et al., arXiv:0903.0851v1, Figs. 11–12, Eq. (30)",
        "paper_reproduced": False,
        "model": {
            "q": Q,
            "R": "8pr/(3q^2), large-vacuum root",
            "eta": {"11": 0.5, "12": 0.55},
            "loss": "one output arm, power transmission 0.60",
            "normalization": "Eq. (30), each output row separately",
            "metric": "Delta=1-sum(F_i^2)",
        },
        "tolerance": TOL,
        "guard": GUARD,
        "counts": counts,
        "summary": {
            v: sum(r["verdict"] == v for r in rows)
            for v in ("排除", "最小值区间完全在容差内", "未决")
        },
        "inputs": INPUTS,
        "input_sha256": {
            key: hashlib.sha256(path.read_bytes()).hexdigest()
            for key, path in paths.items()
        },
        "records": rows,
        "limitations": [
            "损耗位置原文未唯一指定；结论只适用于固定输出端损耗模型。",
            "原图数值为同版数字化中心；±0.02是预先固定的绝对容差。",
            "除 W_OUTPUT 的 2+2 和 W_SINGLETON 图11 1+3 外，其余区间通常不能确定精确最小值。",
            "浮点保护来自各原计算；本汇总不把有限搜索见证提升为全局界，也不作形式化定向舍入声明。",
        ],
    }
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
