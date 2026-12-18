"""Decompose Table 1 BB-code logical-bit error ratios (stdlib only)."""

import argparse
import csv
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
RESULTS = HERE / "results"


def read_json(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def summarize(n, failures, bits, k, r, hist=None):
    block_rate = failures / n
    conditional = bits / failures
    q = bits / (n * k)
    rate = -math.expm1(math.log1p(-2 * q) / r) / 2
    out = {
        "shots": n,
        "rounds": r,
        "failed_shots": failures,
        "wrong_bits": bits,
        "block_error_probability": block_rate,
        "mean_wrong_bits_given_failure": conditional,
        "raw_wrong_bit_rate": q,
        "s11_per_logical_bit_cycle": rate,
    }
    if hist is not None:
        if sum(hist) != n or sum(i * x for i, x in enumerate(hist)) != bits:
            raise ValueError("local histogram does not match shot and bit totals")
        mean = bits / n
        var = sum((i - mean) ** 2 * x for i, x in enumerate(hist)) / n
        derivative = (1 - 2 * q) ** (1 / r - 1) / r
        out["whole_shot_se_s11"] = derivative * math.sqrt(
            var / (n * k * k) * n / (n - 1)
        )
    return out


def add_hist(a, b):
    if len(a) != len(b):
        raise ValueError("histogram widths differ")
    return [x + y for x, y in zip(a, b)]


def histograms():
    bb = read_json("graphqec-bb72-20261216/metrics.json")
    h = {
        "BB72 GraphQEC": bb["histograms"]["72-GraphQEC"],
        "BB72 BP-OSD": bb["histograms"]["72-BPOSD"],
        "BB144 BP-OSD": bb["histograms"]["144-BPOSD"],
    }
    extra = read_json("graphqec-bb72-bposd-400k-20261216/metrics.json")
    if len(extra["ranks"]) != 32 or len({r["seed"] for r in extra["ranks"]}) != 32:
        raise ValueError("expected 32 distinct archived 10k BB72 BP-OSD ranks")
    for rank in extra["ranks"]:
        if sum(rank["wrong_bits_histogram"]) != rank["shots"] or rank["shots"] != 10000:
            raise ValueError("wrong rank size")
        h["BB72 BP-OSD"] = add_hist(h["BB72 BP-OSD"], rank["wrong_bits_histogram"])
    full = read_json("graphqec-bb144-full-20261218/metrics.json")
    h["BB144 GraphQEC"] = full["network_histogram"]
    return h


def calculate():
    with (HERE / "references/graphqec-table1.csv").open(
        encoding="utf-8", newline=""
    ) as f:
        raw_rows = list(csv.DictReader(f))
    selected = [x for x in raw_rows if x["profile"] in ("[[72,12,6]]", "[[144,12,12]]")]
    local_h = histograms()
    joint = {
        r["table_line"]: r
        for r in read_json("graphqec-table-joint-20261218/metrics.json")["records"]
    }
    initial, local, rows = {}, {}, []
    for raw in selected:
        code = "BB72" if "72," in raw["profile"] else "BB144"
        method = "GraphQEC" if raw["decoder"] == "GraphQEC" else "BP-OSD"
        key = f"{code} {method}"
        n, bits, k, r = (int(raw[x]) for x in ("shots", "errors", "k", "rmax"))
        r += 1
        prior = joint[int(raw["line"])]
        failures = prior["failed_shots_paper"]
        init = summarize(n, failures, bits, k, r)
        init.update(
            {
                "table_line": int(raw["line"]),
                "printed_s11": float(raw["mean"]),
                "printed_half_last_place": float(raw["tolerance"]),
                "printed_uncertainty": float(raw["std"]),
                "csv_independent_bit_se": float(raw["csv_std"]),
            }
        )
        loc_hist = local_h[key]
        loc = summarize(
            sum(loc_hist),
            sum(loc_hist[1:]),
            sum(i * x for i, x in enumerate(loc_hist)),
            k,
            r,
            loc_hist,
        )
        if (
            prior["shots_local"] != loc["shots"]
            or prior["local_wrong_bits"] != loc["wrong_bits"]
            or prior["paper_wrong_bits"] != bits
            or not math.isclose(prior["local_se_whole_shot"], loc["whole_shot_se_s11"])
        ):
            raise ValueError("input differs from the whole-shot comparison")
        delta = loc["s11_per_logical_bit_cycle"] - init["s11_per_logical_bit_cycle"]
        low, high = [
            3
            * math.hypot(loc["whole_shot_se_s11"], prior["paper_se_whole_shot_" + side])
            for side in ["low", "high"]
        ]
        loc.update(
            delta_vs_print=loc["s11_per_logical_bit_cycle"] - init["printed_s11"],
            delta_vs_release=delta,
            three_se_low=low,
            three_se_high=high,
            agreement="within"
            if abs(delta) < low
            else "outside"
            if abs(delta) > high
            else "undetermined",
        )
        initial[key], local[key] = init, loc
        rows.append(
            {
                "code": code,
                "decoder": method,
                "table_line": int(raw["line"]),
                "initial_submission": init,
                "fixed_local": loc,
            }
        )
    decompositions = []
    for code in ("BB72", "BB144"):
        net_key, base_key = f"{code} GraphQEC", f"{code} BP-OSD"
        for version, data in (("initial_submission", initial), ("fixed_local", local)):
            net, base = data[net_key], data[base_key]
            block = base["block_error_probability"] / net["block_error_probability"]
            conditional = (
                base["mean_wrong_bits_given_failure"]
                / net["mean_wrong_bits_given_failure"]
            )
            raw_factor = base["raw_wrong_bit_rate"] / net["raw_wrong_bit_rate"]
            s11_factor = (
                base["s11_per_logical_bit_cycle"] / net["s11_per_logical_bit_cycle"]
            )

            def correction(d):
                q = d["raw_wrong_bit_rate"]
                root = (1 - 2 * q) ** (1 / d["rounds"])
                return 1 / sum(root**i for i in range(d["rounds"]))

            nonlinear = correction(base) / correction(net)
            decompositions.append(
                {
                    "code": code,
                    "version": version,
                    "block_probability_multiplier": block,
                    "conditional_mean_multiplier": conditional,
                    "raw_bit_rate_multiplier": raw_factor,
                    "s11_multiplier": s11_factor,
                    "s11_nonlinear_correction": nonlinear,
                    "product_check": block * conditional * nonlinear,
                    "product_residual": block * conditional * nonlinear - s11_factor,
                }
            )
    diffs = []
    for code in ("BB72", "BB144"):
        for method in ("GraphQEC", "BP-OSD"):
            key = f"{code} {method}"
            a, b = initial[key], local[key]
            diffs.append(
                {
                    "code": code,
                    "decoder": method,
                    "local_minus_initial_s11": b["s11_per_logical_bit_cycle"]
                    - a["s11_per_logical_bit_cycle"],
                    "local_minus_initial_block_probability": b[
                        "block_error_probability"
                    ]
                    - a["block_error_probability"],
                    "local_minus_initial_conditional_mean": b[
                        "mean_wrong_bits_given_failure"
                    ]
                    - a["mean_wrong_bits_given_failure"],
                    "local_to_initial_block_multiplier": b["block_error_probability"]
                    / a["block_error_probability"],
                    "local_to_initial_conditional_multiplier": b[
                        "mean_wrong_bits_given_failure"
                    ]
                    / a["mean_wrong_bits_given_failure"],
                }
            )
    return {
        "scope": "Hu et al. Table 1, p=0.005, BB72/BB144, GraphQEC and BP-OSD; k=12",
        "rows": rows,
        "decompositions": decompositions,
        "version_differences": diffs,
        "sampling_note": "Fixed local uses existing archives only; BB72 BP-OSD combines locked 80k plus 32 distinct 10k ranks, BB144 GraphQEC uses existing 400k run.",
    }


def write_csv(path, data):
    fields = [
        "code",
        "version",
        "baseline_block_multiplier",
        "baseline_conditional_mean_multiplier",
        "raw_bit_rate_multiplier",
        "s11_multiplier",
        "s11_nonlinear_correction",
        "product_check",
        "product_residual",
    ]
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for x in data["decompositions"]:
            w.writerow(
                {
                    "code": x["code"],
                    "version": x["version"],
                    "baseline_block_multiplier": x["block_probability_multiplier"],
                    "baseline_conditional_mean_multiplier": x[
                        "conditional_mean_multiplier"
                    ],
                    "raw_bit_rate_multiplier": x["raw_bit_rate_multiplier"],
                    "s11_multiplier": x["s11_multiplier"],
                    "s11_nonlinear_correction": x["s11_nonlinear_correction"],
                    "product_check": x["product_check"],
                    "product_residual": x["product_residual"],
                }
            )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    data = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    write_csv(args.output.with_name("comparison.csv"), data)


if __name__ == "__main__":
    main()
