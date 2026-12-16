#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Structural operation counts for the six Peters revised Fig. 4d controllers.

Pure standard library. Counts one forward control update and compares it with
the supplied author operations.json; the energy/retention Pareto view is only
a local diagnostic using archived AuthorFig4.json. Not a latency measurement.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path

CONTROLLERS = ("differentiator", "affine", "kalman", "mlp", "mlp_large", "particle")

AUTHOR_OPS = {
    "differentiator": (9, "low-pass update, difference, scale, offset, depth map"),
    "affine": (71, "28 MACs + bias, tanh, depth map"),
    "kalman": (
        406,
        "3-state predict/update with scalar innovation (about 200 multiplications), control dot product, amplitude normalization, depth map",
    ),
    "mlp": (1519, "720 MACs, 33 biases, 32 LeakyReLU, tanh, depth map"),
    "mlp_large": (12175, "5952 MACs, 129 biases, 128 LeakyReLU, tanh, depth map"),
    "particle": (
        39893504,
        "512 particles x (328 + 208) rate evaluations x ~107-128 ops, integrator and noise overhead, 164,352 Gaussian variates, likelihood",
    ),
}

PARTICLE_BASIS = {
    "particles": 512,
    "prediction_substeps": 64,
    "forecast_substeps": 50,
    "prediction_rate_calls_per_particle": 328,
    "forecast_rate_calls_per_particle": 208,
    "gaussian_variates": 164352,
    "drift_ops_per_rate": 107,
    "diffusion_ops_per_rate": 21,
    "stochastic_overhead_per_substep": 146,
    "forecast_overhead_per_substep": 80,
    "likelihood_ops_per_particle": 12,
}

COUNTING_RULE = (
    "Every scalar +, -, x, / and every elementary function (exp, sqrt, tanh, sin, cos, "
    "min/max) counts as one operation; this undercounts transcendental functions. Shared "
    "learned-policy preprocessing (normalized count, two moving averages and their "
    "difference, about 10 operations) is included for learned policies; other controllers "
    "read the same count."
)

OPS_SOURCE = {
    "path": "data/source_data_fig4/operations.json",
    "commit": "ad938ca8c7643891f7e21e0e93caba17471b89c9",
    "reader": "scripts/reproduce_fig4.py line 91",
    "sha256": "4cf2053b682bdae27aa92971a8903e58168a0bb7f4e45d5ca2dc5969348882c1",
    "embedded": True,
    "interpretation": "Approximate arithmetic-work estimates, not measured execution time or FPGA latency.",
}


class Counter:
    def __init__(self):
        self.parts = {}

    def add(self, label, ops):
        if ops < 0:
            raise ValueError("negative operation count")
        self.parts[label] = self.parts.get(label, 0) + int(ops)

    def total(self):
        return sum(self.parts.values())


def mm(rows, inner, cols):
    """Dense m x k times k x n: m*n*k multiplications and m*n*(k-1) additions."""
    if min(rows, inner, cols) <= 0:
        raise ValueError("bad matrix dimensions")
    return rows * cols * inner + (rows * cols * (inner - 1) if inner > 1 else 0)


def add_depth(c):
    # depth_action(x) = 2*sqrt(clip(x, 0.001, 1)) - 1:
    # min, max, multiply by 2, sqrt, subtract 1 = 5 elementary operations.
    c.add("depth_action", 1 + 1 + 1 + 1 + 1)


def add_preprocessing(c):
    # (count-offset)*inv_scale: 2; two moving averages: 3 each; difference: 1.
    c.add("preprocessing", 2 + 3 + 3 + 1)


def count_differentiator():
    c = Counter()
    c.add("lowpass_update", 3)  # previous + beta*(count - previous)
    c.add("change", 1)  # filtered - previous
    c.add("depth_input", 2)  # gain*change, depth - ...
    add_depth(c)
    return c


def count_affine():
    c = Counter()
    c.add("linear_mul", 28)
    c.add("linear_add", 28)
    c.add("linear_bias", 1)
    c.add("tanh", 1)
    add_preprocessing(c)
    add_depth(c)
    return c


def count_mlp(hidden):
    c = Counter()
    dims = [28] + list(hidden) + [1]
    for index, (fan_in, fan_out) in enumerate(zip(dims, dims[1:]), start=1):
        c.add("layer%d_mul" % index, fan_in * fan_out)
        c.add("layer%d_add" % index, fan_in * fan_out)
        c.add("layer%d_bias" % index, fan_out)
        if index < len(dims) - 1:
            c.add("layer%d_leaky_relu" % index, fan_out)
    c.add("output_tanh", 1)
    add_preprocessing(c)
    add_depth(c)
    return c


def count_kalman():
    c = Counter()
    # x = F x; P = F P F^T + Q for 3 states.
    predict = mm(3, 3, 1) + mm(3, 3, 3) + mm(3, 3, 3) + 9
    # Innovation, S = H P H^T + R, K = P H^T / S, state update,
    # A = I - outer(K,H), P = A P A^T + R*outer(K,K), dense Joseph form.
    update = (
        mm(1, 3, 1)
        + 1
        + mm(1, 3, 3)
        + mm(1, 3, 1)
        + 1
        + mm(3, 3, 1)
        + 3
        + 3
        + 3
        + 9
        + 9
        + mm(3, 3, 3)
        + mm(3, 3, 3)
        + 9
        + 9
        + 9
    )
    # Control dot product (3 terms), sqrt(q1^2+q2^2), amplitude floor,
    # normalization division, gain and offset.
    readout = mm(1, 3, 1) + (2 + 1 + 1) + 1 + 1 + 1 + 1
    c.add("predict", predict)
    c.add("update", update)
    c.add("control_readout", readout)
    add_depth(c)
    return c


def source_update():
    """Cross-check the estimation assumptions against the pinned controller loops."""
    # All durations in ns, using the exact two actuator boundaries.
    dt, delay, ramp = 27300, 7300, 500
    n, steps = PARTICLE_BASIS["particles"], PARTICLE_BASIS["prediction_substeps"]
    lead = delay + dt // 2
    forecast = max(4, (steps * lead + dt - 1) // dt)

    def calls(duration, size):
        splits = sum(
            0 < boundary < duration and (boundary * size) % duration != 0
            for boundary in (delay, delay + ramp)
        )
        # First RK4 stage is reused. Each split adds four fresh calls.
        return 4 * (size + splits)

    # Per-tick computation of scale, decode_count, max, square and division;
    # then multiply process_noise by R and scale a dense 3x3 diagonal matrix.
    r_ops = 1 + 4 + 1 + 1 + 1
    q_ops = 1 + 3 * 3
    kalman = count_kalman().total() + r_ops + q_ops
    # Long-run actor input path, omitting unused variance estimates.
    pre = 2 * 4 + 3 * 3 + 3
    return dict(
        kalman_with_noise_ops=kalman,
        R_ops=r_ops,
        Q_ops=q_ops,
        actor_preprocessing=pre,
        prediction_drift_calls=calls(dt, steps),
        prediction_noise_calls=2 * steps,
        forecast_steps=forecast,
        forecast_drift_calls=calls(lead, forecast),
        gaussian_variates=n * (1 + steps * 5),
    )


def count_particle(basis=None):
    p = PARTICLE_BASIS if basis is None else basis
    n = p["particles"]
    c = Counter()
    c.add(
        "prediction_rate_drift",
        n * p["prediction_rate_calls_per_particle"] * p["drift_ops_per_rate"],
    )
    c.add(
        "prediction_rate_diffusion",
        n * p["prediction_rate_calls_per_particle"] * p["diffusion_ops_per_rate"],
    )
    c.add(
        "forecast_rate_drift",
        n * p["forecast_rate_calls_per_particle"] * p["drift_ops_per_rate"],
    )
    c.add(
        "prediction_substep_overhead",
        n * p["prediction_substeps"] * p["stochastic_overhead_per_substep"],
    )
    c.add(
        "forecast_substep_overhead",
        n * p["forecast_substeps"] * p["forecast_overhead_per_substep"],
    )
    c.add(
        "gaussian_variates", p["gaussian_variates"]
    )  # one operation per variate in this estimate
    c.add("likelihood", n * p["likelihood_ops_per_particle"])
    add_depth(c)
    return c


def compute_counts():
    return {
        "differentiator": count_differentiator(),
        "affine": count_affine(),
        "kalman": count_kalman(),
        "mlp": count_mlp((16, 16)),
        "mlp_large": count_mlp((64, 64)),
        "particle": count_particle(),
    }


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def max_numeric_diff(a, b, prefix=""):
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            raise ValueError("different keys at %s" % prefix)
        return max([0.0] + [max_numeric_diff(a[k], b[k], prefix + "/" + k) for k in a])
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            raise ValueError("different lengths at %s" % prefix)
        return max([0.0] + [max_numeric_diff(x, y, prefix) for x, y in zip(a, b)])
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b))
    if a != b:
        raise ValueError("different values at %s" % prefix)
    return 0.0


def read_fig4(data):
    return {
        scenario: {
            name: {
                "energy_uK": float(data[scenario][name]["energy"]["mean"]),
                "retention_pct": float(data[scenario][name]["retention"]["mean"]),
            }
            for name in CONTROLLERS
        }
        for scenario in ("nominal", "hot_delta12p5")
    }


def dominates(a, b, objectives):
    strict = False
    for key, direction in objectives:
        if direction == "min":
            if a[key] > b[key]:
                return False
            strict = strict or a[key] < b[key]
        else:
            if a[key] < b[key]:
                return False
            strict = strict or a[key] > b[key]
    return strict


def nondominated(records, objectives):
    names = sorted(records)
    return sorted(
        name
        for name in names
        if not any(
            other != name and dominates(records[other], records[name], objectives)
            for other in names
        )
    )


def pareto_diagnostics(records):
    three = (("ops", "min"), ("energy", "min"), ("retention", "max"))
    return {
        "three_objective_nondominated": nondominated(records, three),
        "three_objective_dominated_by": {
            name: sorted(
                other
                for other in CONTROLLERS
                if other != name and dominates(records[other], records[name], three)
            )
            for name in CONTROLLERS
        },
        "ops_energy_frontier": nondominated(
            records, (("ops", "min"), ("energy", "min"))
        ),
        "ops_retention_frontier": nondominated(
            records, (("ops", "min"), ("retention", "max"))
        ),
    }


COMMENTS = {
    "differentiator": "Low-pass 3 + change 1 + pre-depth 2 + strict depth_action 5 = 11; author is 2 lower, consistent with omitting the two clip min/max operations.",
    "affine": "28 MACs (56) + bias + tanh + preprocessing 9 + depth_action 5 = 72; depth clip +2, preprocessing -1 versus author's about 10, net +1.",
    "mlp": "720 MACs (1440), 33 biases, 32 LeakyReLU, tanh, preprocessing 9, depth_action 5 = 1520; net +1.",
    "mlp_large": "5952 MACs (11904), 129 biases, 128 LeakyReLU, tanh, preprocessing 9, depth_action 5 = 12176; net +1.",
    "kalman": "Dense 3-state Joseph predict/update (114 + 186 = 300) plus control readout/depth (18) = 318. Author 406 is 88 higher; the separate source check includes recomputing R and Q.",
    "particle": "Documented particle_basis layers sum to 39893504 before the shared output depth_action; adding strict depth_action 5 gives 39893509 (+5). Internal 107/21 rate and 146/80 overhead constants are author-supplied approximations, not independently re-derived.",
}


def build_metrics(root):
    paths = {
        "author_fig4": root / "results/cavity-full-20261102/AuthorFig4.json",
        "fig4": root / "results/cavity-full-20261102/Fig4.json",
        "sac_protocol": root / "results/peters-sac-20261212/protocol.json",
    }
    author_fig4 = json.loads(paths["author_fig4"].read_text(encoding="utf-8"))
    fig4 = json.loads(paths["fig4"].read_text(encoding="utf-8"))
    sac_protocol = json.loads(paths["sac_protocol"].read_text(encoding="utf-8"))

    counters = compute_counts()
    controllers = {}
    for name in CONTROLLERS:
        counter = counters[name]
        author_ops, basis = AUTHOR_OPS[name]
        controllers[name] = {
            "author_ops": author_ops,
            "author_basis": basis,
            "computed_ops": counter.total(),
            "delta_computed_minus_author": counter.total() - author_ops,
            "ratio_computed_to_author": counter.total() / author_ops,
            "components": dict(counter.parts),
            "comment": COMMENTS[name],
        }

    fig_data = read_fig4(author_fig4)
    scenarios = {}
    for scenario in ("nominal", "hot_delta12p5"):
        records = {
            name: {
                "ops": controllers[name]["computed_ops"],
                "energy": fig_data[scenario][name]["energy_uK"],
                "retention": fig_data[scenario][name]["retention_pct"],
                "energy_uK": fig_data[scenario][name]["energy_uK"],
                "retention_pct": fig_data[scenario][name]["retention_pct"],
            }
            for name in CONTROLLERS
        }
        result = pareto_diagnostics(records)
        result["controllers"] = {
            name: {k: records[name][k] for k in ("ops", "energy_uK", "retention_pct")}
            for name in CONTROLLERS
        }
        scenarios[scenario] = result

    return {
        "figure": "Peters et al. revised Fig. 4d operation counts; arXiv:2606.30765, release ad938ca8c7643891f7e21e0e93caba17471b89c9",
        "status_scope": "execution",
        "paper_reproduced": False,
        "sources": {
            "operations_json": OPS_SOURCE,
            "inputs": {
                "results/cavity-full-20261102/AuthorFig4.json": sha256_file(
                    paths["author_fig4"]
                ),
                "results/cavity-full-20261102/Fig4.json": sha256_file(paths["fig4"]),
                "results/peters-sac-20261212/protocol.json": sha256_file(
                    paths["sac_protocol"]
                ),
            },
            "sac_protocol_figure": sac_protocol["figure"],
        },
        "counting": {
            "rule": COUNTING_RULE,
            "mac_ops": 2,
            "depth_action_ops": 5,
            "depth_action_detail": "min + max + multiply by 2 + sqrt + subtract 1",
            "shared_preprocessing_ops": 9,
            "shared_preprocessing_detail": "2 normalize + 3 fast moving average + 3 slow moving average + 1 difference; author says about 10",
            "activation_convention": "tanh 1; each LeakyReLU unit 1 as in the author basis",
            "note": "Arithmetic work only, not execution time, memory traffic, vectorisation or FPGA resources.",
        },
        "controllers": controllers,
        "source_update": source_update(),
        "figure4ab": {
            "source": "results/cavity-full-20261102/AuthorFig4.json",
            "fig4_vs_author_max_numeric_diff": max_numeric_diff(author_fig4, fig4),
            "metrics": "546 us final-survivor axial energy (uK); survival percent over all episodes; frozen author cohort",
            "scenarios": scenarios,
        },
        "pareto_local_diagnostic": {
            "only_local_diagnostic": True,
            "controllers": list(CONTROLLERS),
            "excluded": "none (no feedback, not one of the six operation-count controllers)",
            "objectives": "minimize computed operations and energy (uK), maximize retention (percent)",
            "definition": "A dominates B if no worse on all objectives and strictly better on at least one.",
            "note": "Frozen-cohort descriptive Pareto fronts only; no new simulation, latency or causal claim.",
        },
        "retained_exception_fig4c": {
            "reference": "PETERS_AFFINE_COMPARISON.md",
            "detail": "Hot affine cooling curve still has 3/100 points outside the original simultaneous tolerance: 0, 0.0273, 1.2285 ms; passing 97/100.",
            "paper_reproduced": False,
        },
        "limitations": [
            "Elementary functions including exp/sqrt/tanh count as one, favouring controllers with transcendental work.",
            "With per-step R and Q the gap declines to 70. The author gives an approximate total only.",
            "Particle internal per-rate/substep constants come from author's approximate operation basis, not local source formulas.",
            "Pareto relations use the frozen archived cohort and are local diagnostics, not result selection or timing.",
        ],
    }


def write_csv(path, metrics):
    header = [
        "controller",
        "author_ops",
        "computed_ops",
        "delta_ops",
        "ratio_computed_to_author",
        "energy_nominal_uK",
        "retention_nominal_pct",
        "energy_hot_uK",
        "retention_hot_pct",
        "pareto3_nominal",
        "pareto3_hot",
        "ops_energy_front_nominal",
        "ops_energy_front_hot",
        "ops_retention_front_nominal",
        "ops_retention_front_hot",
    ]
    nominal = metrics["figure4ab"]["scenarios"]["nominal"]
    hot = metrics["figure4ab"]["scenarios"]["hot_delta12p5"]
    with open(path, "w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        for name in CONTROLLERS:
            row = metrics["controllers"][name]
            nrec, hrec = nominal["controllers"][name], hot["controllers"][name]
            writer.writerow(
                [
                    name,
                    row["author_ops"],
                    row["computed_ops"],
                    row["delta_computed_minus_author"],
                    "%.6f" % row["ratio_computed_to_author"],
                    "%.6f" % nrec["energy_uK"],
                    "%.6f" % nrec["retention_pct"],
                    "%.6f" % hrec["energy_uK"],
                    "%.6f" % hrec["retention_pct"],
                    "yes" if name in nominal["three_objective_nondominated"] else "no",
                    "yes" if name in hot["three_objective_nondominated"] else "no",
                    "yes" if name in nominal["ops_energy_frontier"] else "no",
                    "yes" if name in hot["ops_energy_frontier"] else "no",
                    "yes" if name in nominal["ops_retention_frontier"] else "no",
                    "yes" if name in hot["ops_retention_frontier"] else "no",
                ]
            )


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="metrics JSON path; comparison.csv goes in the same directory",
    )
    args = parser.parse_args()
    out_path = args.output
    out_path.parent.mkdir(parents=True, exist_ok=True)
    metrics = build_metrics(root)
    out_path.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    write_csv(out_path.parent / "comparison.csv", metrics)


if __name__ == "__main__":
    main()
