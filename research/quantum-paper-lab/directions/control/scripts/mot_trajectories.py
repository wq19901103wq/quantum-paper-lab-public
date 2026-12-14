#!/usr/bin/env python3
"""Fig. 4b trajectory statistics for the paired MOT evaluation.

Recomputes the 25-step commanded-red-detuning trajectories and terminal
rewards from the archived episodes produced by run_mot_fig4b.py, builds
seed-grouped bootstrap error bands (one whole 25-step trajectory is one
block, both conditions always share the same drawn seed set), and compares
the result with the digitized paper curve step by step.

Inputs (all already archived under results/mot-fig4b-20261211/):
  trajectories.npz : 2 x 200 x 25 x 8 float64, [condition, seed, step, col]
      0 step, 1 raw_action, 2 set_MHz, 3 offset_MHz, 4 actual_MHz,
      5 N, 6 T, 7 reward
  paper-curves.csv : 25 digitized readings for no_shift / with_shift and the
      two loading-optimum reference lines
  comparison.csv   : previous per-step table (optional consistency check)

Output:
  --output <dir>/metrics.json and a regenerated comparison.csv in <dir>.

Stdlib only (zipfile + struct parse the NPZ). No numpy, scipy or torch is
required. No machine paths or timestamps are written, and the bootstrap RNG
is fixed so two runs on the same inputs produce identical files.
"""
import argparse
import ast
import csv
import json
import math
import random
import statistics
import struct
import sys
import zipfile
from pathlib import Path

GAMMA_MHZ = 6.063
CONDITIONS = ("no_shift", "with_shift")
EXPECTED_COLUMNS = ["step", "raw_action", "set_MHz", "offset_MHz",
                    "actual_MHz", "N", "T", "reward"]
TRANSITION_THRESHOLD_GAMMA = 6.0
BOOTSTRAP_RESAMPLES = 2000
BOOTSTRAP_SEED = 20261215
ALPHA = 0.95
PAPER_FIGURE = "https://www.nature.com/articles/s41467-024-52775-8/figures/4"
PAPER_PANEL = "4b, simulation (left)"
CONSISTENCY_TOLERANCE = 1e-4


# ---------------------------------------------------------------------------
# NPZ / NPY parsing (zipfile + struct, stdlib only)
# ---------------------------------------------------------------------------

def parse_npy(raw):
    """Return (dtype, shape, payload) of one .npy buffer."""
    if raw[:6] != b"\x93NUMPY":
        raise ValueError("Not an NPY buffer")
    major, minor = raw[6], raw[7]
    if (major, minor) == (1, 0):
        header_len = struct.unpack("<H", raw[8:10])[0]
        offset = 10
    elif (major, minor) in ((2, 0), (3, 0)):
        header_len = struct.unpack("<I", raw[8:12])[0]
        offset = 12
    else:
        raise ValueError("Unsupported NPY version %d.%d" % (major, minor))
    header = raw[offset:offset + header_len].decode("ascii").strip()
    meta = ast.literal_eval(header)
    shape = tuple(meta["shape"])
    payload = raw[offset + header_len:]
    return meta["descr"], shape, payload


def reshape(vals, shape):
    if len(shape) == 1:
        return list(vals)
    block = 1
    for size in shape[1:]:
        block *= size
    return [reshape(vals[i * block:(i + 1) * block], shape[1:])
            for i in range(shape[0])]


def read_array(payload, dtype, shape):
    """Decode a typed .npy payload into (possibly nested) Python lists."""
    count = 1
    for size in shape:
        count *= size
    if dtype[0] == "<" and dtype[1] in ("f", "i"):
        code = {"f8": "d", "f4": "f", "i8": "q", "i4": "i", "i2": "h",
                "u8": "Q", "u4": "I", "u2": "H"}.get(dtype[1:])
        if code is None:
            raise ValueError("Unsupported numeric dtype %r" % (dtype,))
        size = struct.calcsize(code)
        values = struct.unpack("<" + code * count, payload[:count * size])
        return reshape(values, shape)
    if dtype[0] == "<" and dtype[1] == "U":
        width = int(dtype[2:])
        codes = struct.unpack("<" + "I" * (count * width),
                              payload[:count * width * 4])
        values = []
        for i in range(count):
            chunk = codes[i * width:(i + 1) * width]
            values.append("".join(chr(c) for c in chunk if c != 0))
        return reshape(values, shape)
    if dtype[0] == "|" and dtype[1] == "S":
        width = int(dtype[2:])
        values = [payload[i * width:(i + 1) * width].rstrip(b"\x00").decode("ascii")
                  for i in range(count)]
        return reshape(values, shape)
    raise ValueError("Unsupported dtype %r" % (dtype,))


def load_npz(path):
    result = {}
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            if not name.endswith(".npy"):
                continue
            key = name[:-4]
            dtype, shape, payload = parse_npy(archive.read(name))
            result[key] = read_array(payload, dtype, shape)
    return result


def load_paper_curves(path):
    with open(path, newline="") as stream:
        rows = list(csv.DictReader(stream))
        if not rows:
            raise ValueError("Empty paper-curves CSV: %s" % (path,))
        steps = [int(row["step"]) for row in rows]
        if steps != list(range(1, 26)):
            raise ValueError("paper-curves.csv must contain steps 1..25")
        return {
            "steps": steps,
            "no_shift": [float(row["no_shift"]) for row in rows],
            "with_shift": [float(row["with_shift"]) for row in rows],
            "initial_optimum": float(rows[0]["initial_optimum"]),
            "shifted_optimum": float(rows[0]["shifted_optimum"]),
        }


def quantile(values, q):
    """Linear-interpolated quantile (the same rule as numpy's default)."""
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    pos = (len(ordered) - 1) * q
    low = int(pos)
    high = min(low + 1, len(ordered) - 1)
    frac = pos - low
    return ordered[low] + (ordered[high] - ordered[low]) * frac


def first_step_at_or_above(values, threshold):
    for index, value in enumerate(values):
        if value >= threshold:
            return index + 1
    return None


def mean(values):
    return statistics.fmean(values)


def sample_sd(values):
    if len(values) < 2:
        return 0.0
    return statistics.stdev(values)


def pearson(xs, ys):
    n = len(xs)
    mx, my = mean(xs), mean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))
    return None if den == 0 else num / den


# ---------------------------------------------------------------------------
# Core statistics
# ---------------------------------------------------------------------------

def commanded_red_detuning(traces, gamma=GAMMA_MHZ):
    """Per condition: 200 episodes x 25 steps of -set_MHz/Gamma."""
    return [[[-episode[step][2] / gamma for step in range(25)]
             for episode in traces[condition]]
            for condition in range(len(CONDITIONS))]


def actual_red_detuning(traces, gamma=GAMMA_MHZ):
    """Local diagnostic: 200 x 25 of -(set_MHz + offset_MHz)/Gamma."""
    return [[[-episode[step][4] / gamma for step in range(25)]
             for episode in traces[condition]]
            for condition in range(len(CONDITIONS))]


def verify_pairing(traces, seeds, conditions, columns):
    """Structural checks that both conditions share the same seeds."""
    n_episodes = len(traces[0])
    if len(traces[1]) != n_episodes:
        raise ValueError("Conditions have different episode counts")
    checks = {}
    checks["episodes_per_condition"] = n_episodes
    checks["steps"] = len(traces[0][0])
    checks["columns"] = len(traces[0][0][0])
    if len(traces[0][0]) != 25 or len(traces[0][0][0]) != 8:
        raise ValueError("traces must have 25 steps x 8 columns")
    checks["columns_match"] = columns == EXPECTED_COLUMNS
    checks["conditions_match"] = tuple(conditions) == CONDITIONS
    checks["seeds_consecutive_from_zero"] = seeds == list(range(n_episodes))

    first14 = 0
    for seed in range(n_episodes):
        for step in range(14):
            for col in range(8):
                if traces[0][seed][step][col] != traces[1][seed][step][col]:
                    first14 += 1
    checks["first_14_steps_identical_all_columns"] = (first14 == 0)

    first15 = 0
    for seed in range(n_episodes):
        for step in range(15):
            for col in (0, 1, 2):
                if traces[0][seed][step][col] != traces[1][seed][step][col]:
                    first15 += 1
    checks["first_15_steps_identical_command_columns"] = (first15 == 0)

    offsets = {name: sorted({traces[ci][seed][step][3]
                             for seed in range(n_episodes) for step in range(25)})
               for ci, name in enumerate(CONDITIONS)}
    for ci, group in enumerate(traces):
        for episode in group:
            for i, row in enumerate(episode, 1):
                if (row[0] != i or row[3] != (9 if ci and i >= 15 else 4)
                        or not math.isclose(row[2] + row[3], row[4], abs_tol=1e-10)):
                    raise ValueError("offset, step or actual detuning does not match")
    checks["offset_mhz"] = offsets
    if not all(checks[k] for k in
               ("columns_match", "conditions_match", "seeds_consecutive_from_zero",
                "first_14_steps_identical_all_columns",
                "first_15_steps_identical_command_columns")):
        raise ValueError("Same-seed pairing checks failed: %r" % (checks,))
    return checks


def paired_bootstrap(red, resamples=BOOTSTRAP_RESAMPLES, seed=BOOTSTRAP_SEED,
                     alpha=ALPHA):
    """Block bootstrap grouped by common seed.

    One block is one whole 25-step trajectory; with_shift and no_shift are
    always drawn from the same seed set to keep episodes paired. Confidence
    bands are constant-width simultaneous bands derived from the alpha
    quantile of the per-resample maximum absolute deviation, plus pointwise
    equal-tailed intervals.
    """
    n_episodes = len(red[0])
    n_steps = min(len(red[0][0]), len(red[1][0]))
    rng = random.Random(seed)
    observed = [[mean(red[c][s][r] for s in range(n_episodes))
                 for r in range(n_steps)] for c in range(2)]

    resampled = []          # list of [c][steps] mean trajectories
    dev = [[], []]
    dev_diff = []
    diff_step16 = []
    diff_mean_16_24 = []
    for _ in range(resamples):
        indices = [rng.randrange(n_episodes) for _ in range(n_episodes)]
        means = []
        for c in range(2):
            line = [mean(red[c][s][r] for s in indices) for r in range(n_steps)]
            means.append(line)
        resampled.append(means)
        for c in range(2):
            dev[c].append(max(abs(means[c][r] - observed[c][r])
                              for r in range(n_steps)))
        difference = [means[1][r] - means[0][r] for r in range(n_steps)]
        dev_diff.append(max(abs(difference[r] - (observed[1][r] - observed[0][r]))
                            for r in range(n_steps)))
        diff_step16.append(difference[15])
        diff_mean_16_24.append(statistics.fmean(difference[15:24]))

    halfwidth = [quantile(dev[c], alpha) for c in range(2)]
    difference_halfwidth = quantile(dev_diff, alpha)

    pointwise = {}
    for c in range(2):
        lows = [quantile([resampled[b][c][r] for b in range(resamples)],
                         (1 - alpha) / 2) for r in range(n_steps)]
        highs = [quantile([resampled[b][c][r] for b in range(resamples)],
                          (1 + alpha) / 2) for r in range(n_steps)]
        pointwise[CONDITIONS[c]] = {"low": lows, "high": highs}

    return {
        "observed": observed,
        "resampled": resampled,
        "halfwidth": halfwidth,
        "difference_halfwidth": difference_halfwidth,
        "pointwise": pointwise,
        "diff_step16": {
            "value": observed[1][15] - observed[0][15],
            "low": quantile(diff_step16, (1 - alpha) / 2),
            "high": quantile(diff_step16, (1 + alpha) / 2),
        },
        "diff_mean_steps_16_to_24": {
            "value": statistics.fmean(
                observed[1][r] - observed[0][r] for r in range(15, 24)),
            "low": quantile(diff_mean_16_24, (1 - alpha) / 2),
            "high": quantile(diff_mean_16_24, (1 + alpha) / 2),
        },
        "resamples": resamples,
        "alpha": alpha,
        "rng_seed": seed,
        "block": "whole 25-step episode, both conditions on the same seed set",
    }


def terminal_quantities(traces):
    n_episodes = len(traces[0])
    rewards = {}
    n_at_terminal = {}
    t_at_terminal = {}
    for ci, name in enumerate(CONDITIONS):
        rewards[name] = [traces[ci][s][24][7] for s in range(n_episodes)]
        n_at_terminal[name] = [traces[ci][s][24][5] for s in range(n_episodes)]
        t_at_terminal[name] = [traces[ci][s][24][6] for s in range(n_episodes)]
    return rewards, n_at_terminal, t_at_terminal


def summarize(values):
    ordered = sorted(values)
    return {
        "mean": mean(values),
        "sd": sample_sd(values),
        "min": ordered[0],
        "q025": quantile(ordered, 0.025),
        "q25": quantile(ordered, 0.25),
        "median": quantile(ordered, 0.5),
        "q75": quantile(ordered, 0.75),
        "q975": quantile(ordered, 0.975),
        "max": ordered[-1],
        "zero_count": sum(1 for v in values if v == 0.0),
    }


def transition_counts(red):
    counts_by_condition = {}
    for ci, name in enumerate(CONDITIONS):
        counts = {}
        for seed in range(len(red[ci])):
            step = first_step_at_or_above(red[ci][seed], TRANSITION_THRESHOLD_GAMMA)
            counts[str(step)] = counts.get(str(step), 0) + 1
        counts_by_condition[name] = counts
    return counts_by_condition


def check_existing_comparison(recomputed_means, existing_path,
                              tolerance=CONSISTENCY_TOLERANCE):
    """Cross-check our recomputed means against the previous comparison.csv."""
    with open(existing_path, newline="") as stream:
        rows = list(csv.DictReader(stream))
    max_abs_diff = 0.0
    for row in rows:
        expected = float(row["local_mean_Gamma"])
        got = recomputed_means[row["condition"]][int(row["step"]) - 1]
        max_abs_diff = max(max_abs_diff, abs(got - expected))
    return {"checked_steps": len(rows),
            "max_abs_diff": max_abs_diff,
            "matches_below": max_abs_diff <= tolerance}


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Recompute Fig. 4b trajectory statistics and bootstrap bands.")
    base = Path(__file__).resolve().parents[1] / "results/mot-fig4b-20261211"
    parser.add_argument("trajectories", type=Path, nargs="?", default=base / "trajectories.npz")
    parser.add_argument("paper_curves", type=Path, nargs="?", default=base / "paper-curves.csv")
    parser.add_argument("--output", type=Path, required=True,
                        help="path of metrics.json; comparison.csv is written next to it")
    parser.add_argument("--existing-comparison", type=Path, default=None,
                        help="archived comparison.csv for the consistency check "
                             "(default: <trajectories directory>/comparison.csv)")
    parser.add_argument("--resamples", type=int, default=BOOTSTRAP_RESAMPLES)
    parser.add_argument("--seed", type=int, default=BOOTSTRAP_SEED)
    parser.add_argument("--alpha", type=float, default=ALPHA)
    args = parser.parse_args(argv)

    stored = load_npz(args.trajectories)
    if "traces" not in stored:
        raise ValueError("trajectories.npz is missing the traces array")
    conditions = stored.get("conditions", [])
    seeds = stored.get("seeds", [])
    columns = stored.get("columns", [])
    pairing = verify_pairing(stored["traces"], seeds, conditions, columns)

    paper = load_paper_curves(args.paper_curves)
    paper_curves = {"no_shift": paper["no_shift"], "with_shift": paper["with_shift"]}

    red = commanded_red_detuning(stored["traces"])
    actual = actual_red_detuning(stored["traces"])
    n_episodes = pairing["episodes_per_condition"]

    # Per-step local statistics and paper comparison.
    observed = {}
    for ci, name in enumerate(CONDITIONS):
        per_step = []
        for step in range(25):
            values = [red[ci][s][step] for s in range(n_episodes)]
            local_mean = mean(values)
            sd = sample_sd(values)
            paper_value = paper_curves[name][step]
            per_step.append({
                "step": step + 1,
                "paper": paper_value,
                "local_mean": local_mean,
                "delta_local_minus_paper": local_mean - paper_value,
                "sample_sd": sd,
            })
        observed[name] = per_step

    # Seed-grouped bootstrap.
    boot = paired_bootstrap(red, resamples=args.resamples, seed=args.seed,
                            alpha=args.alpha)

    # Transition step counts (cooling onset, pre-fixed threshold).
    transition = transition_counts(red)
    paper_transition = {
        name: first_step_at_or_above(paper_curves[name],
                                     TRANSITION_THRESHOLD_GAMMA)
        for name in CONDITIONS}

    # Terminal reward / N / T.
    rewards, n_terminal, t_terminal = terminal_quantities(stored["traces"])
    terminal = {}
    for name in CONDITIONS:
        terminal[name] = {
            "reward": summarize(rewards[name]),
            "n_at_step_25": summarize(n_terminal[name]),
            "t_at_step_25": summarize(t_terminal[name]),
        }
        # exact identity reward = N/(T*25) at the terminal step
        exact = max(abs(rewards[name][s] - n_terminal[name][s] / t_terminal[name][s] / 25)
                    for s in range(n_episodes))
        terminal[name]["max_abs_diff_reward_minus_N_over_25T"] = exact
    # Ratio of means is exact here only for constant terminal temperature.
    for ci, name in enumerate(CONDITIONS):
        if len(set(t_terminal[name])) != 1 or terminal[name]["max_abs_diff_reward_minus_N_over_25T"] > 1e-10:
            raise ValueError("temperature or reward rule differs from the fixed evaluation")
        terminal[name]["step24_set_mhz"] = summarize([ep[23][2] for ep in stored["traces"][ci]])
        terminal[name]["max_abs_change_n_last_two_steps"] = max(
            abs(ep[i][5] - ep[i-1][5]) for ep in stored["traces"][ci] for i in (23, 24))
    # Reward gap decomposition (means).
    n0, t0, n1, t1 = (mean(n_terminal[CONDITIONS[0]]), mean(t_terminal[CONDITIONS[0]]),
                      mean(n_terminal[CONDITIONS[1]]), mean(t_terminal[CONDITIONS[1]]))
    r0, r1 = n0 / (t0 * 25), n1 / (t1 * 25)
    reward_gap = {
        "with_shift_minus_no_shift_mean": r1 - r0,
        "delta_n_part_at_no_shift_temperature": n1 / (t0 * 25) - r0,
        "delta_t_part_at_with_shift_n": r1 - n1 / (t0 * 25),
    }

    # Relation between cooling onset and terminal reward.
    relation = {}
    for name in CONDITIONS:
        relation[name] = {
            "transition_step_counts": transition[name],
            "reward_mean": mean(rewards[name]),
            "reward_sd": sample_sd(rewards[name]),
            "t_at_step25_sd": sample_sd(t_terminal[name]),
            "pearson_reward_vs_n25": pearson(rewards[name], n_terminal[name]),
            "pearson_reward_vs_t25": pearson(rewards[name], t_terminal[name]),
        }

    # Actual (set + offset) red detuning diagnostic at selected steps.
    actual_diag = {}
    for ci, name in enumerate(CONDITIONS):
        actual_diag[name] = {
            step: mean(actual[ci][s][step - 1] for s in range(n_episodes))
            for step in (16, 23, 24, 25)}

    # Assemble the output comparison CSV.
    output_dir = Path(args.output).parent
    output_dir.mkdir(parents=True, exist_ok=True)
    comparison_path = output_dir / "comparison.csv"
    with open(comparison_path, "w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["condition", "step", "paper_approx_Gamma",
                         "local_mean_Gamma", "local_minus_paper_Gamma",
                         "local_sample_sd_Gamma", "simult_low95_Gamma",
                         "simult_high95_Gamma", "point_low95_Gamma",
                         "point_high95_Gamma"])
        for ci, name in enumerate(CONDITIONS):
            for step in range(25):
                cell = observed[name][step]
                sim_low = cell["local_mean"] - boot["halfwidth"][ci]
                sim_high = cell["local_mean"] + boot["halfwidth"][ci]
                pt_low = boot["pointwise"][name]["low"][step]
                pt_high = boot["pointwise"][name]["high"][step]
                writer.writerow([name, cell["step"], f"{cell['paper']:.3f}",
                                 f"{cell['local_mean']:.6f}",
                                 f"{cell['delta_local_minus_paper']:.6f}",
                                 f"{cell['sample_sd']:.6f}",
                                 f"{sim_low:.6f}", f"{sim_high:.6f}",
                                 f"{pt_low:.6f}", f"{pt_high:.6f}"])

    # Consistency check against the archived comparison.csv.
    existing = args.existing_comparison
    if existing is None:
        candidate = args.trajectories.parent / "comparison.csv"
        existing = candidate if candidate.is_file() else None
    consistency = None
    if existing is not None:
        recomputed_means = {name: [observed[name][r]["local_mean"]
                                   for r in range(25)] for name in CONDITIONS}
        consistency = check_existing_comparison(recomputed_means, existing)

    # Per-step rows for metrics.json.
    per_step = {}
    for name in CONDITIONS:
        rows = []
        for step in range(25):
            cell = observed[name][step]
            rows.append({
                "step": cell["step"], "paper": cell["paper"],
                "local_mean": cell["local_mean"],
                "delta_local_minus_paper": cell["delta_local_minus_paper"],
                "sample_sd": cell["sample_sd"],
                "simult_low": cell["local_mean"] - boot["halfwidth"][CONDITIONS.index(name)],
                "simult_high": cell["local_mean"] + boot["halfwidth"][CONDITIONS.index(name)],
                "point_low": boot["pointwise"][name]["low"][step],
                "point_high": boot["pointwise"][name]["high"][step],
            })
        per_step[name] = rows

    # Paper points inside the simultaneous band.
    in_band = {}
    outside_steps = {}
    for ci, name in enumerate(CONDITIONS):
        steps_in = [r + 1 for r in range(25)
                    if boot["observed"][ci][r] - boot["halfwidth"][ci]
                    <= paper_curves[name][r]
                    <= boot["observed"][ci][r] + boot["halfwidth"][ci]]
        in_band[name] = {
            "inside_steps": steps_in,
            "count_inside": len(steps_in),
            "count_total": 25,
            "max_abs_paper_minus_local": max(abs(paper_curves[name][r] - boot["observed"][ci][r])
                                             for r in range(25)),
        }
        outside_steps[name] = [r + 1 for r in range(25) if r + 1 not in steps_in]

    offset_effect = {
        "step16": {
            "paper": paper_curves["with_shift"][15] - paper_curves["no_shift"][15],
            "local": boot["diff_step16"]["value"],
            "low": boot["diff_step16"]["low"],
            "high": boot["diff_step16"]["high"],
            "paper_in_band": (boot["diff_step16"]["low"]
                              <= paper_curves["with_shift"][15] - paper_curves["no_shift"][15]
                              <= boot["diff_step16"]["high"]),
            "compensation_of_5MHz_jump": {
                "paper": (paper_curves["with_shift"][15] - paper_curves["no_shift"][15])
                         * GAMMA_MHZ / 5.0,
                "local": boot["diff_step16"]["value"] * GAMMA_MHZ / 5.0,
            },
        },
        "mean_steps_16_to_24": {
            "paper": statistics.fmean(paper_curves["with_shift"][r] - paper_curves["no_shift"][r]
                                      for r in range(15, 24)),
            "local": boot["diff_mean_steps_16_to_24"]["value"],
            "low": boot["diff_mean_steps_16_to_24"]["low"],
            "high": boot["diff_mean_steps_16_to_24"]["high"],
        },
    }

    metrics = {
        "unit": "Gamma",
        "paper_figure": PAPER_FIGURE,
        "figure_panel": PAPER_PANEL,
        "episodes_per_condition": n_episodes,
        "conditions": list(CONDITIONS),
        "gamma_mhz": GAMMA_MHZ,
        "comparison_quantity": "commanded red detuning = -set_MHz / 6.063",
        "input_files": {
            "trajectories_npz": args.trajectories.name,
            "paper_curves_csv": args.paper_curves.name,
            "existing_comparison_csv": existing.name if existing is not None else None,
        },
        "pairing_checks": pairing,
        "algorithm": {
            "bootstrap_resamples": args.resamples,
            "bootstrap_rng_seed": args.seed,
            "alpha_simultaneous_band": args.alpha,
            "band_method": "seed-grouped block bootstrap, constant-width band from "
                           "the alpha quantile of max absolute deviation",
            "transition_threshold_Gamma": TRANSITION_THRESHOLD_GAMMA,
            "terminal_reward_definition": "reward at step 25 = N/T/25",
        },
        "bootstrap": {
            "simultaneous_band_halfwidth_Gamma": boot["halfwidth"],
            "difference_trajectory_simultaneous_halfwidth_Gamma": boot["difference_halfwidth"],
            "diff_step16": boot["diff_step16"],
            "diff_mean_steps_16_to_24": boot["diff_mean_steps_16_to_24"],
        },
        "per_step": per_step,
        "paper_in_simultaneous_band": in_band,
        "paper_outside_simultaneous_band_steps": outside_steps,
        "offset_effect": offset_effect,
        "transition": {
            "threshold_Gamma": TRANSITION_THRESHOLD_GAMMA,
            "local_counts": transition,
            "paper_first_step": paper_transition,
        },
        "full_trajectory_mae": {
            name: statistics.fmean(
                abs(observed[name][r]["delta_local_minus_paper"]) for r in range(25))
            for name in CONDITIONS},
        "terminal_reward": terminal,
        "reward_gap_decomposition": reward_gap,
        "cooling_reward_relation": relation,
        "actual_red_detuning_diagnostic_Gamma": actual_diag,
        "consistency_with_existing_comparison": consistency,
        "limitations": [
            "Temperature in the release LUT model is memoryless: T at step k depends "
            "only on the step-k actual detuning, so terminal T depends only on step 25.",
            "A constant transition step within a condition does not identify the "
            "effect of changing that step on terminal reward.",
            "Original-figure values are digitized readings, not the authors' raw data; "
            "about 0.01 Gamma reading tolerance should not be over-interpreted.",
            "The paper's own per-episode reward values are not published, so the local "
            "terminal rewards are diagnostics, not a reproduction of a paper curve.",
        ],
    }
    with open(args.output, "w", encoding="utf-8") as stream:
        json.dump(metrics, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
