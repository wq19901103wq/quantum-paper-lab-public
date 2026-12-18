"""Joint same-code Table 1 comparison from archived shot counts (stdlib only)."""

import argparse
import csv
import json
import math
from pathlib import Path

QEC = Path(__file__).resolve().parents[1]
RESULTS = QEC / "results"


def rate(bits, shots, k, r):
    q = bits / (shots * k)
    return -math.expm1(math.log1p(-2 * q) / r) / 2


def shot_se(hist, r):
    n = sum(hist)
    k = len(hist) - 1
    mean = sum(i * v for i, v in enumerate(hist)) / n
    var = sum(i * i * v for i, v in enumerate(hist)) / n - mean * mean
    q = mean / k
    derivative = (1 - 2 * q) ** (1 / r - 1) / r
    return derivative * math.sqrt(max(0, var) / (n * k * k) * n / (n - 1))


def table(include_extension=True):
    with (QEC / "references/graphqec-table1.csv").open(
        encoding="utf-8", newline=""
    ) as f:
        rows = list(csv.DictReader(f))
    network = json.loads(
        (RESULTS / "graphqec-networks-20261216/metrics.json").read_text()
    )
    bb = json.loads((RESULTS / "graphqec-bb72-20261216/metrics.json").read_text())
    full = json.loads(
        (RESULTS / "graphqec-bb144-full-20261218/metrics.json").read_text()
    )
    nets = {(x["d"], x["method"]): x for x in network["comparison"] if x["p"] == 0.005}
    bbrows = {(x["code"], x["method"]): x for x in bb["comparisons"]}
    out = []
    for raw in rows:
        profile, method = raw["profile"], raw["decoder"]
        k, r, n, paper_bits = (
            int(raw[key]) for key in ("k", "rmax", "shots", "errors")
        )
        r += 1
        paper = float(raw["mean"])
        paper_rate = rate(paper_bits, n, k, r)
        if k == 12:
            length = {"[[72,12,6]]": 72, "[[144,12,12]]": 144}[profile]
            code = f"BB{length}"
            if length == 144 and method == "GraphQEC":
                src = next(x for x in full["comparisons"] if x["method"] == method)
                hist = full["network_histogram"]
            else:
                src = bbrows[(length, method)]
                hist = bb["histograms"][f"{length}-{method}"]
            shots, bits, paper_fail = (
                src["shots"],
                src["local_bits"],
                src["author_failed"],
            )
            if (
                len(hist) != k + 1
                or sum(hist) != shots
                or sum(i * v for i, v in enumerate(hist)) != bits
                or src["author_bits"] != paper_bits
                or not paper_fail <= paper_bits <= paper_fail * k
            ):
                raise ValueError("inconsistent shot counts")
            if length == 72 and method == "BPOSD" and include_extension:
                extension = json.loads(
                    (
                        RESULTS / "graphqec-bb72-bposd-400k-20261216/metrics.json"
                    ).read_text()
                )
                ranks = extension["ranks"]
                if (
                    shots != 80000
                    or len({r["seed"] for r in ranks}) != 32
                    or len(ranks) != 32
                ):
                    raise ValueError(
                        "BB72 baseline extension must have 32 distinct extra ranks"
                    )
                for rank in ranks:
                    h = rank["wrong_bits_histogram"]
                    if sum(h) != rank["shots"] or len(h) != k + 1:
                        raise ValueError("invalid histogram")
                    hist = [x + y for x, y in zip(hist, h)]
                shots = sum(hist)
                bits = sum(i * v for i, v in enumerate(hist))
                if shots != 400000 or bits != extension["comparison"]["wrong_bits"]:
                    raise ValueError("BB72 baseline extension mismatch")
            local_se = shot_se(hist, r)
            # Convexity: balance the failed shots, or saturate one at a time.
            q, rem = divmod(paper_bits, paper_fail)
            balanced = [n - paper_fail] + [0] * k
            balanced[q] += paper_fail - rem
            if rem:
                balanced[q + 1] += rem
            saturated = [n - paper_fail] + [0] * k
            top, rem = divmod(paper_bits - paper_fail, k - 1)
            saturated[k] = top
            saturated[1] = paper_fail - top - int(rem > 0)
            if rem:
                saturated[rem + 1] += 1
            paper_se_lo, paper_se_hi = shot_se(balanced, r), shot_se(saturated, r)
        elif k == 1:
            src = nets[(r, method)]
            code = f"TCd{r}"
            shots, bits = src["shots"], src["errors"]
            if src["line"] != int(raw["line"]) or src["author_errors"] != paper_bits:
                raise ValueError("wrong color code row")
            paper_fail = paper_bits
            local_se = shot_se([shots - bits, bits], r)
            paper_se_lo = paper_se_hi = shot_se([n - paper_bits, paper_bits], r)
        else:
            raise ValueError("unknown code")
        local = rate(bits, shots, k, r)
        delta = local - paper_rate
        joint_lo = math.sqrt(local_se**2 + paper_se_lo**2)
        joint_hi = math.sqrt(local_se**2 + paper_se_hi**2)
        out.append(
            {
                "table_line": int(raw["line"]),
                "code": code,
                "decoder": method,
                "shots_local": shots,
                "local_wrong_bits": bits,
                "paper_wrong_bits": paper_bits,
                "local_rate": local,
                "paper_printed": paper,
                "delta_vs_print": local - paper,
                "agreement": "within"
                if abs(delta) < 3 * joint_lo
                else "outside"
                if abs(delta) > 3 * joint_hi
                else "undetermined",
                "paper_count_rate": paper_rate,
                "delta_local_minus_paper_count": delta,
                "paper_over_local": paper_rate / local,
                "local_se_whole_shot": local_se,
                "paper_se_whole_shot_low": paper_se_lo,
                "paper_se_whole_shot_high": paper_se_hi,
                "joint_se_low": joint_lo,
                "joint_se_high": joint_hi,
                "delta_3se_low": delta - 3 * joint_hi,
                "delta_3se_high": delta + 3 * joint_hi,
                "k": k,
                "r": r,
                "failed_shots_paper": paper_fail,
                "kind": "simulation",
            }
        )
    if len(out) != 19:
        raise ValueError("expected exactly 19 simulation rows")
    # Compare every same-code baseline with GraphQEC. With no paired shot data,
    # use the sum of marginal standard errors as a conservative bound.
    for code in sorted({x["code"] for x in out}):
        group = [x for x in out if x["code"] == code]
        graph = next(x for x in group if x["decoder"] == "GraphQEC")
        graph["paper_advantage_vs_baseline"] = None
        graph["local_advantage_vs_baseline"] = None
        graph["ratio_delta"] = None
        graph["local_ratio_3se_low"] = graph["local_ratio_3se_high"] = None
        graph["advantage_delta"] = None
        graph["advantage_delta_se_upper"] = None
        graph["advantage_3se_low"] = None
        graph["advantage_3se_high"] = None
        for baseline in (x for x in group if x["decoder"] != "GraphQEC"):
            baseline["paper_advantage_vs_baseline"] = (
                baseline["paper_count_rate"] / graph["paper_count_rate"]
            )
            baseline["local_advantage_vs_baseline"] = (
                baseline["local_rate"] / graph["local_rate"]
            )
            baseline["ratio_delta"] = (
                baseline["local_advantage_vs_baseline"]
                - baseline["paper_advantage_vs_baseline"]
            )
            for direction, sign in (("low", -1), ("high", 1)):
                denom = graph["local_rate"] - sign * 3 * graph["local_se_whole_shot"]
                if denom <= 0:
                    raise ValueError("ratio denominator not bounded away from zero")
                baseline["local_ratio_3se_" + direction] = (
                    baseline["local_rate"] + sign * 3 * baseline["local_se_whole_shot"]
                ) / denom
            paper_delta = baseline["paper_count_rate"] - graph["paper_count_rate"]
            local_delta = baseline["local_rate"] - graph["local_rate"]
            advantage_delta = local_delta - paper_delta
            se_upper = (
                baseline["local_se_whole_shot"]
                + graph["local_se_whole_shot"]
                + baseline["paper_se_whole_shot_high"]
                + graph["paper_se_whole_shot_high"]
            )
            baseline["advantage_delta"] = advantage_delta
            baseline["advantage_delta_se_upper"] = se_upper
            baseline["advantage_3se_low"] = advantage_delta - 3 * se_upper
            baseline["advantage_3se_high"] = advantage_delta + 3 * se_upper
    initial = (
        next(
            (
                r
                for r in table(False)["records"]
                if r["code"] == "BB72" and r["decoder"] == "BPOSD"
            ),
            None,
        )
        if include_extension
        else None
    )
    return {
        "bb72_initial_only": initial,
        "source": "arXiv:2502.19971v2 Table 1; references/graphqec-table1.csv",
        "metric": "S11 logical error per logical bit per cycle",
        "uncertainty": "whole-shot standard errors; independent-sample joint interval, no pairing assumed",
        "records": out,
    }


def write(data, output):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.DictWriter(f, fieldnames=list(data["records"][0]), lineterminator="\n")
        w.writeheader()
        w.writerows(data["records"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    write(table(), a.output)
