"""Recompute Smith--Smolin Fig. 1 for both readings of its noise ratio."""

import argparse
import csv
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
RESULTS = HERE / "results/smith-rates-20261217"
TICKS_X = (1248, 1821, 2395, 2969, 3542, 4116, 4690)
TICKS_P = (0.24, 0.25, 0.26, 0.27, 0.28, 0.29, 0.30)
Y_ZERO, Y_POINT_ONE = 3315, 307
STROKE_HALF_WIDTH = 3
MAX_M = 33
ROOT_ITERATIONS = 60
PLOT_LEFT, PLOT_RIGHT = 699, 4865


def h2(p):
    if p <= 0.0 or p >= 1.0:
        return 0.0
    return -p * math.log2(p) - (1 - p) * math.log2(1 - p)


def probabilities(total_p, ratio_name):
    """Return independent X/Z flip rates for the named ratio convention."""
    if not 0 <= total_p < 1:
        raise ValueError("total error probability must be in [0, 1)")
    if ratio_name not in ("qz_over_qx_9", "qx_over_qz_9"):
        raise ValueError("unknown independent error ratio")
    ratio = 9.0 if ratio_name == "qz_over_qx_9" else 1.0 / 9.0
    lo, hi = 0.0, min(1.0, 1.0 / ratio)
    for _ in range(64):
        qx = (lo + hi) / 2
        qz = ratio * qx
        if qx + qz - qx * qz < total_p:
            lo = qx
        else:
            hi = qx
    qx = (lo + hi) / 2
    return qx, ratio * qx


def repetition_rate(m, total_p, ratio_name):
    """Coherent information per physical bit, retaining every X syndrome."""
    if not isinstance(m, int) or m < 1:
        raise ValueError("m must be a positive integer")
    qx, qz = probabilities(total_p, ratio_name)
    logical_x_entropy_terms = []
    for weight in range(m // 2 + 1):
        p0 = qx**weight * (1 - qx) ** (m - weight)
        p1 = qx ** (m - weight) * (1 - qx) ** weight
        multiplicity = math.comb(m, weight)
        if 2 * weight == m:
            multiplicity //= 2
        mass = p0 + p1
        if mass:
            logical_x_entropy_terms.append(multiplicity * mass * h2(p1 / mass))
    hx = math.fsum(logical_x_entropy_terms)
    qz_logical = (1 - (1 - 2 * qz) ** m) / 2
    return (1 - hx - h2(qz_logical)) / m


def hashing_rate(total_p, ratio_name):
    qx, qz = probabilities(total_p, ratio_name)
    return 1 - h2(qx) - h2(qz)


def bisect_zero(function, lo=0.0, hi=0.30):
    if not function(lo) > 0 > function(hi):
        raise ValueError(f"zero not bracketed on [{lo}, {hi}]")
    for _ in range(ROOT_ITERATIONS):
        mid = (lo + hi) / 2
        if function(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def fit_x_ticks():
    # Least-squares p = a + b*x over the seven stated tick coordinates.
    mean_x = math.fsum(TICKS_X) / len(TICKS_X)
    mean_p = math.fsum(TICKS_P) / len(TICKS_P)
    slope = math.fsum(
        (x - mean_x) * (p - mean_p) for x, p in zip(TICKS_X, TICKS_P)
    ) / math.fsum((x - mean_x) ** 2 for x in TICKS_X)
    intercept = mean_p - slope * mean_x
    return intercept, slope


def paper_coordinates():
    with (RESULTS / "reference.csv").open(newline="") as stream:
        return list(csv.DictReader(stream))


def calculate():
    x_intercept, x_slope = fit_x_ticks()
    curves = {}
    for ratio in ("qz_over_qx_9", "qx_over_qz_9"):
        rates = {
            m: (lambda p, m=m, ratio=ratio: repetition_rate(m, p, ratio))
            for m in range(1, MAX_M + 1)
        }
        roots = {str(m): bisect_zero(rate) for m, rate in rates.items()}
        best_root = max((value, int(m)) for m, value in roots.items())
        hashing_root = bisect_zero(lambda p: hashing_rate(p, ratio))
        rows = []
        for point in paper_coordinates():
            x = int(point["x"])
            p = x_intercept + x_slope * x
            calculated_best = max((rate(p), m) for m, rate in rates.items())
            calculated_hash = max(0.0, hashing_rate(p, ratio))
            calculated_plot_best = max(0.0, calculated_best[0])
            paper_hash = max(
                0.0, (Y_ZERO - int(point["hash_y"])) / (Y_ZERO - Y_POINT_ONE) * 0.1
            )
            paper_best = max(
                0.0, (Y_ZERO - int(point["best_y"])) / (Y_ZERO - Y_POINT_ONE) * 0.1
            )
            rows.append(
                {
                    "x": x,
                    "p_fit": p,
                    "hash_y": int(point["hash_y"]),
                    "best_y": int(point["best_y"]),
                    "paper_hash_rate": paper_hash,
                    "calculated_hash_rate": calculated_hash,
                    "hash_delta": calculated_hash - paper_hash,
                    "paper_best_rate": paper_best,
                    "calculated_best_rate": calculated_plot_best,
                    "best_m": calculated_best[1],
                    "best_delta": calculated_plot_best - paper_best,
                    "right_clip_boundary": x == PLOT_RIGHT,
                    "outside_right_plot": x > PLOT_RIGHT,
                    "outside_plot_x": x < PLOT_LEFT or x > PLOT_RIGHT,
                    "stroke_half_width_rate": STROKE_HALF_WIDTH
                    * 0.1
                    / (Y_ZERO - Y_POINT_ONE),
                }
            )
        boundary_p = x_intercept + x_slope * PLOT_RIGHT
        boundary_rate = max((rate(boundary_p), m) for m, rate in rates.items())
        boundary_y_hash = Y_ZERO - max(0.0, hashing_rate(boundary_p, ratio)) / 0.1 * (
            Y_ZERO - Y_POINT_ONE
        )
        boundary_y_best = Y_ZERO - max(0.0, boundary_rate[0]) / 0.1 * (
            Y_ZERO - Y_POINT_ONE
        )
        curves[ratio] = {
            "ratio_interpretation": ratio,
            "length_roots": roots,
            "best_threshold": best_root[0],
            "best_m_at_threshold": best_root[1],
            "hashing_threshold": hashing_root,
            "coordinates": rows,
            "by_range": {
                name: dict(
                    vertices=len(subset),
                    **{
                        kind
                        + "_within": sum(
                            abs(r[kind + "_delta"]) <= r["stroke_half_width_rate"]
                            for r in subset
                        )
                        for kind in ("hash", "best")
                    },
                )
                for name, subset in [
                    ("all", rows),
                    ("frame", [r for r in rows if not r["outside_plot_x"]]),
                    ("ticks", [r for r in rows if TICKS_X[0] <= r["x"] <= TICKS_X[-1]]),
                ]
            },
            "threshold_delta": best_root[0] - 0.295,
            "visible_hash_delta_range": [
                min(r["hash_delta"] for r in rows if not r["outside_plot_x"]),
                max(r["hash_delta"] for r in rows if not r["outside_plot_x"]),
            ],
            "visible_best_delta_range": [
                min(r["best_delta"] for r in rows if not r["outside_plot_x"]),
                max(r["best_delta"] for r in rows if not r["outside_plot_x"]),
            ],
            "all_coordinate_hash_delta_range": [
                min(r["hash_delta"] for r in rows),
                max(r["hash_delta"] for r in rows),
            ],
            "all_coordinate_best_delta_range": [
                min(r["best_delta"] for r in rows),
                max(r["best_delta"] for r in rows),
            ],
            "right_plot_clip_marker": {
                "x": PLOT_RIGHT,
                "p_fit": boundary_p,
                "hash_rate": hashing_rate(boundary_p, ratio),
                "best_rate": boundary_rate[0],
                "best_m": boundary_rate[1],
                "hash_y_estimate": boundary_y_hash,
                "best_y_estimate": boundary_y_best,
            },
        }
    return {
        "paper": "Smith & Smolin, arXiv:quant-ph/0604107v2, Fig. 1, p. 3",
        "source": "https://arxiv.org/pdf/quant-ph/0604107v2#page=3",
        "figure_caption": "Best Z-cat code rates for independent phase and amplitude errors with q_z/q_x=(p_z+p_y)/(p_x+p_y)=9 (and where p=p_x+p_y+p_z). The optimal m increases with p. m=33 gives the best threshold of ≈.295, compared to a hashing threshold less than .274. The rule of thumb m≈1/p_z gives an estimated m=36, not far from the optimum.",
        "model": "Independent X and Z flips qx,qz; px=qx(1-qz), py=qx*qz, pz=qz(1-qx); total p=qx+qz-qx*qz. Z repetition code corrects X, logical Z is the parity of physical Z flips, and all X syndromes are retained.",
        "metric": "[1-H(X_logical|all X syndromes)-H(Z_logical)]/m, in qubits per physical channel use; nonnegative achievable rate is max(0, value).",
        "baselines": {
            "hashing": "1-H2(qx)-H2(qz), evaluated at same total p and ratio"
        },
        "budget": {
            "m_values": list(range(1, MAX_M + 1)),
            "samples": 0,
            "training_steps": 0,
            "root_bisection_iterations": ROOT_ITERATIONS,
        },
        "selection": "At each p choose the largest signed rate over every integer m=1..33; envelope threshold is the largest of the 33 bisected roots. Hashing zero is solved separately.",
        "figure_calibration": {
            "x_fit": {
                "intercept": x_intercept,
                "slope_per_coordinate": x_slope,
                "tick_coordinates": list(TICKS_X),
                "tick_p": list(TICKS_P),
            },
            "y_endpoints": {"y_at_rate_0": Y_ZERO, "y_at_rate_0_1": Y_POINT_ONE},
            "stroke_half_width_coordinate_units": STROKE_HALF_WIDTH,
            "stroke_half_width_rate": STROKE_HALF_WIDTH * 0.1 / (Y_ZERO - Y_POINT_ONE),
            "right_plot_boundary_x": PLOT_RIGHT,
        },
        "reference_coordinate_count": len(paper_coordinates()),
        "caption_judgment": {
            "claimed_best_threshold": 0.295,
            "best_threshold_tolerance": 0.0005,
            "claimed_hashing_upper_bound": 0.274,
            "hashing_is_strictly_below_claimed_bound": {
                name: data["hashing_threshold"] < 0.274 for name, data in curves.items()
            },
            "best_threshold_within_tolerance": {
                name: abs(data["best_threshold"] - 0.295) <= 0.0005
                for name, data in curves.items()
            },
        },
        "rule_of_thumb": {
            name: {
                "physical_pz_at_best_threshold": probabilities(
                    data["best_threshold"], name
                )[1]
                * (1 - probabilities(data["best_threshold"], name)[0]),
                "one_over_physical_pz": 1
                / (
                    probabilities(data["best_threshold"], name)[1]
                    * (1 - probabilities(data["best_threshold"], name)[0])
                ),
                "independent_qz_at_best_threshold": probabilities(
                    data["best_threshold"], name
                )[1],
                "one_over_independent_qz": 1
                / probabilities(data["best_threshold"], name)[1],
            }
            for name, data in curves.items()
        },
        "interpretations": curves,
        "paper_reproduced": False,
    }


def write_results(output, result):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    # All coordinates are in comparison.csv; keep the JSON focused on summaries.
    compact = dict(
        result,
        interpretations={
            key: {k: v for k, v in data.items() if k != "coordinates"}
            for key, data in result["interpretations"].items()
        },
    )
    output.write_text(
        json.dumps(compact, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    fields = [
        "ratio_interpretation",
        "x",
        "p_fit",
        "hash_y",
        "best_y",
        "paper_hash_rate",
        "calculated_hash_rate",
        "hash_delta",
        "paper_best_rate",
        "calculated_best_rate",
        "best_m",
        "best_delta",
        "right_clip_boundary",
        "outside_right_plot",
        "outside_plot_x",
        "stroke_half_width_rate",
    ]
    with output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for name, data in result["interpretations"].items():
            for row in data["coordinates"]:
                writer.writerow({"ratio_interpretation": name, **row})


def small_code_crosscheck():
    """Independent enumeration of all X strings and syndrome classes."""
    cases = []
    for m in range(1, 7):
        qx, qz = 0.27, 0.03
        grouped = {}
        for mask in range(1 << m):
            bits = tuple((mask >> i) & 1 for i in range(m))
            syndrome = tuple(bits[i] ^ bits[0] for i in range(1, m))
            weight = sum(bits)
            logical = bits[0] if 2 * weight == m else weight > m / 2
            prob = qx ** sum(bits) * (1 - qx) ** (m - sum(bits))
            grouped.setdefault(syndrome, [0.0, 0.0])[int(logical)] += prob
        direct = math.fsum(sum(v) * h2(v[1] / sum(v)) for v in grouped.values())
        phase = (1 - (1 - 2 * qz) ** m) / 2
        rate = repetition_rate(m, qx + qz - qx * qz, "qx_over_qz_9")
        summary = 1 - m * rate - h2(phase)
        cases.append(
            {
                "m": m,
                "max_entropy_difference": abs(direct - summary),
                "qz_parity": (1 - (1 - 2 * qz) ** m) / 2,
            }
        )
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    write_results(args.output, calculate())


if __name__ == "__main__":
    main()
