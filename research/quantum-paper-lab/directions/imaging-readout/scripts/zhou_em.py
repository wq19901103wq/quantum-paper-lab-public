#!/usr/bin/env python3
"""Zhou Fig.3 public-data audit; standard library only, no fitted target inputs."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "references/zhou-readout"


def rows(name, source=SOURCE):
    with (source / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def logpmf(n, alpha, beta):
    """Gamma(shape alpha, rate beta) mixed Poisson."""
    return (
        math.lgamma(n + alpha)
        - math.lgamma(alpha)
        - math.lgamma(n + 1)
        + alpha * math.log(beta / (1 + beta))
        - n * math.log1p(beta)
    )


def posterior(counts, grid, dark, bright):
    lg = [logpmf(n, *dark) for n in counts]
    lf = [logpmf(n, *bright) for n in counts]
    logs = []
    for ell in grid:
        total = 0.0
        for g, f in zip(lg, lf):
            a, b = math.log1p(-ell) + g, math.log(ell) + f
            hi = max(a, b)
            total += hi + math.log(math.exp(a - hi) + math.exp(b - hi))
        logs.append(total)
    high = max(logs)
    weights = [math.exp(v - high) for v in logs]
    norm = sum(weights)
    p = [v / norm for v in weights]
    return p, sum(x * y for x, y in zip(grid, p))


def update(counts, ell, dark, bright):
    weights = [
        1
        / (
            1
            + math.exp(
                math.log1p(-ell) - math.log(ell) + logpmf(n, *dark) - logpmf(n, *bright)
            )
        )
        for n in counts
    ]
    norm = sum(weights)
    mean = sum(w * n for w, n in zip(weights, counts)) / norm
    var = sum(w * (n - mean) ** 2 for w, n in zip(weights, counts)) / norm
    fallback = var <= mean
    beta = bright[1] if fallback else mean / (var - mean)
    return (mean * beta, beta), {
        "mean": mean,
        "variance": var,
        "variance_le_mean": fallback,
    }


def distance(p, q, grid):
    norm = sum(q)
    qmass = [v / norm for v in q]
    step = (grid[-1] - grid[0]) / (len(grid) - 1)
    return {
        "tv": sum(abs(a - b) for a, b in zip(p, qmass)) / 2,
        "max_density_delta": max(abs(a / step - b) for a, b in zip(p, q)),
        "mean": sum(a * b for a, b in zip(grid, p)),
        "author_mean": sum(a * b for a, b in zip(grid, qmass)),
        "author_density_integral": sum(q) * step,
    }


def fidelity(a, b):
    return (math.sqrt(a * b) + math.sqrt((1 - a) * (1 - b))) ** 2


def slope(x, y):
    xm, ym = sum(x) / len(x), sum(y) / len(y)
    return sum((a - xm) * (b - ym) for a, b in zip(x, y)) / sum(
        (a - xm) ** 2 for a in x
    )


def calculate(source=SOURCE):
    e, c, d = rows("fig3e", source), rows("fig3c", source), rows("fig3d", source)
    counts = [int(r["state_count"]) for r in e if r["state_count"]]
    dark_counts = [int(r["dark_state_count"]) for r in e if r["dark_state_count"]]
    darkrow = next(r for r in e if r["distribution"] == "g(n)")
    dark = (float(darkrow["alpha"]), float(darkrow["beta"]))
    params = [(float(r["alpha_f"]), float(r["beta_f"])) for r in d]
    grid = [float(r["ell_grid"]) for r in c]
    if (
        len(d) != 11
        or len(grid) != 200
        or sorted(set(grid)) != grid
        or any(not 0 < x < 1 for x in grid)
    ):
        raise ValueError("Unexpected author grid/trajectory")
    trajectory, comparison = [], []
    bright = params[0]
    for k, target in enumerate(params):
        p, ell = posterior(counts, grid, dark, bright)
        replay, _ = posterior(counts, grid, dark, target)
        q = [float(r["posterior_iteration_" + str(k + 1)]) for r in c]
        free_metrics = distance(p, q, grid)
        replay_metrics = distance(replay, q, grid)
        next_bright, moments = (
            update(counts, ell, dark, bright) if k < 10 else (bright, None)
        )
        item = {
            "iteration": k,
            "alpha": bright[0],
            "beta": bright[1],
            "author_alpha": target[0],
            "author_beta": target[1],
            "alpha_delta": bright[0] - target[0],
            "beta_delta": bright[1] - target[1],
            "free": free_metrics,
            "replay": replay_metrics,
        }
        if k < 10:
            item["M_step"] = moments
        trajectory.append(item)
        for name, value, ref in (
            ("alpha", bright[0], target[0]),
            ("beta", bright[1], target[1]),
        ):
            comparison.append(
                {
                    "panel": "3d",
                    "condition": "free",
                    "index": k,
                    "quantity": name,
                    "author": ref,
                    "computed": value,
                    "delta": value - ref,
                    "tv": "",
                }
            )
        for mode, m in (("free", free_metrics), ("replay", replay_metrics)):
            comparison.append(
                {
                    "panel": "3c/d",
                    "condition": mode,
                    "index": k,
                    "quantity": "posterior_mean",
                    "author": m["author_mean"],
                    "computed": m["mean"],
                    "delta": m["mean"] - m["author_mean"],
                    "tv": m["tv"],
                }
            )
        bright = next_bright
    a = [r for r in rows("fig3a", source) if r["section"] == "data_point"]
    baseline = {
        float(r["t(us)"]): float(r["occupation_l"]) for r in a if r["tau"] == "200ms"
    }
    fidelities = {}
    for tau, target_f in (("25ms", 0.9978), ("12.5ms", 0.9914), ("6ms", 0.9887)):
        points = [
            {
                "t_us": float(r["t(us)"]),
                "fidelity": fidelity(
                    baseline[float(r["t(us)"])], float(r["occupation_l"])
                ),
            }
            for r in a
            if r["tau"] == tau and r["method"] == "Traditional"
        ]
        if sorted(v["t_us"] for v in points) != list(range(0, 50, 7)) or sorted(
            baseline
        ) != list(range(0, 50, 7)):
            raise ValueError("Incomplete or repeated time points")
        summary = {"points": points, "paper_mean": target_f}
        for label, selected in (
            ("caption", [v for v in points if v["t_us"] <= 40]),
            ("all8", points),
            ("first7", [v for v in points if v["t_us"] <= 42]),
        ):
            avg = sum(v["fidelity"] for v in selected) / len(selected)
            summary[label] = {
                "maximum": max(v["fidelity"] for v in selected),
                "n": len(selected),
                "mean": avg,
                "minimum": min(v["fidelity"] for v in selected),
                "mean_minus_paper": avg - target_f,
            }
            comparison.append(
                {
                    "panel": "3b",
                    "condition": tau + "/" + label,
                    "index": "",
                    "quantity": "mean_fidelity",
                    "author": target_f,
                    "computed": avg,
                    "delta": avg - target_f,
                    "tv": "",
                }
            )
        fidelities[tau] = summary
    f = rows("fig3f", source)
    x = [float(r["n_data_samples"]) for r in f]
    slow = [float(r["traditional_timing(s)"]) for r in f]
    fast = [float(r["PI_Network_timing(s)"]) for r in f]
    ratios = [a / b for a, b in zip(slow, fast)]
    slopes = [slope(x, y) for y in (slow, fast)]
    timing = {
        "n": x,
        "ratios": ratios,
        "slopes_seconds_per_sample": slopes,
        "slope_ratio": slopes[0] / slopes[1],
        "paper_speedup": 100.56,
        "slope_ratio_delta": slopes[0] / slopes[1] - 100.56,
    }
    for n, ratio in zip(x, ratios):
        comparison.append(
            {
                "panel": "3f",
                "condition": "point_ratio",
                "index": n,
                "quantity": "speedup",
                "author": 100.56,
                "computed": ratio,
                "delta": ratio - 100.56,
                "tv": "",
            }
        )
    comparison.append(
        {
            "panel": "3f",
            "condition": "OLS_with_intercept",
            "index": "",
            "quantity": "slope_ratio",
            "author": 100.56,
            "computed": timing["slope_ratio"],
            "delta": timing["slope_ratio_delta"],
            "tv": "",
        }
    )
    result = {
        "status_scope": "execution",
        "paper_reproduced": False,
        "scope": "public_experimental_data_recalculation",
        "source_doi": "10.7910/DVN/L9YIYC",
        "source_version": 1,
        "input_sha256": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(source.glob("fig3*.csv"))
        },
        "model": "Gamma-Poisson candidate; weighted population moments; uniform discrete prior",
        "budget": {
            "M_updates": 10,
            "E_evaluations_free": 11,
            "E_replays": 11,
            "training": 0,
        },
        "samples": {
            "state": len(counts),
            "dark": len(dark_counts),
            "paper_state": 200,
            "paper_dark": 1000,
        },
        "grid": {"n": len(grid), "first": grid[0], "last": grid[-1]},
        "dark_parameters": dark,
        "trajectory": trajectory,
        "fidelity": fidelities,
        "timing": timing,
    }
    return result, comparison


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result, comparison = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(comparison[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(comparison)


if __name__ == "__main__":
    main()
