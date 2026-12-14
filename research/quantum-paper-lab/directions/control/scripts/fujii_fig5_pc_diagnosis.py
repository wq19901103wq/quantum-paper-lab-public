"""Replay parity targets and inspect Fig. 5b left using the archived 20 trials."""
import argparse
import json
from pathlib import Path

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from fujii_reservoir_capacity import DELAYS, targets, test_r2


def replay_labels(run):
    washout, train, test = run["washout_train_test"]
    delays = [*run["delays"]["PC"], run["bias_reference_delay"]]
    if delays != DELAYS["PC"] or (washout, train, test) != (1000, 3000, 1000):
        raise ValueError("Unexpected delay grid or split")
    mismatches = np.zeros(2, dtype=int)
    max_lr_error = 0.
    for trial in run["trials"]:
        coupling_seed, input_seed = np.random.SeedSequence([run["base_seed"], trial["index"]]).spawn(2)
        couplings = np.random.default_rng(coupling_seed).uniform(-.5, .5, 10)
        np.testing.assert_array_equal(couplings, trial["couplings"])
        bits = np.random.default_rng(input_seed).integers(2, size=washout+train+test, dtype=np.int64)
        # Row k of the reference is the parity of the original bits k-d through k.
        reference = np.column_stack([
            sliding_window_view(bits, d+1)[washout-d:].sum(axis=1) % 2 for d in delays
        ])
        differs = targets(bits)[:, len(DELAYS["STM"]):] != reference
        mismatches += [differs[:train].sum(), differs[train:].sum()]
        r2, _ = test_r2(bits[washout:, None], reference)
        baseline = trial["scores"]["LR"]
        background = baseline["delay500_r2"]["PC"]
        archived = np.r_[np.array(baseline["PC"]) + background, background]
        max_lr_error = max(max_lr_error, float(np.max(abs(r2 - archived))))
    n = len(run["trials"])
    return {"delays": delays, "train_labels": n*train*len(delays), "test_labels": n*test*len(delays),
            "train_mismatches": int(mismatches[0]), "test_mismatches": int(mismatches[1]),
            "max_abs_lr_raw_r2_difference": max_lr_error}


def read_paired(run, path):
    other = json.loads(path.read_text())
    keys = ("base_seed", "seed_rule", "washout_train_test", "delays", "bias_reference_delay", "rcond")
    if any(other[k] != run[k] for k in keys):
        raise ValueError(f"Different trial settings in {path}")
    for a, b in zip(run["trials"], other["trials"], strict=True):
        if any(a[k] != b[k] for k in ("index", "couplings")) or a["scores"]["LR"] != b["scores"]["LR"]:
            raise ValueError(f"Unpaired trial in {path}")
    return other


def diagnose(folder):
    run = json.loads((folder / "trials.json").read_text())
    trials = run["trials"]
    if [t["index"] for t in trials] != list(range(20)):
        raise ValueError("Expected the original 20 ordered trials")
    paper = json.loads((folder / "metrics.json").read_text())["results"]["PC"]
    key_point = paper["V50"]["points"][2]
    ranks = {}
    for v in (1, 2, 5, 10, 25, 50):
        rank = [t["scores"][f"V{v}"]["rank"] for t in trials]
        ranks[f"V{v}"] = {"columns": 5*v+1, "min": min(rank), "max": max(rank)}
    v50 = [t["scores"]["V50"] for t in trials]
    background = np.array([s["delay500_r2"]["PC"] for s in v50])
    current_v50 = np.array([s["PC"] for s in v50])
    raw = current_v50 + background[:, None]
    point = raw[:, 2]
    mean = float(current_v50[:, 2].mean())
    np.testing.assert_allclose(mean, key_point["local"], atol=1e-14, rtol=0)
    focus = {"paper_mean": key_point["paper"], "paper_sd": key_point["paper_sd"],
             "corrected_mean": mean, "delta": mean-key_point["paper"],
             "background_mean": float(background.mean()), "raw_mean": float(point.mean()),
             "raw_min": float(point.min()), "raw_median": float(np.median(point)), "raw_max": float(point.max()),
             "raw_below_paper_mean_minus_sd": int((point < key_point["paper"] - key_point["paper_sd"]).sum()),
             "three_bits_ending_at_current_raw_mean": float(raw[:, 1].mean())}
    variants = {}
    for name in ("default", "sampling-start", "ordered-pairs"):
        other = run if name == "default" else read_paired(run, folder / name / "trials.json")
        points = {}
        for label, delay in (("V1", 1), ("V2", 1), ("V50", 3)):
            i = other["delays"]["PC"].index(delay)
            mean = float(np.mean([t["scores"][label]["PC"][i] for t in other["trials"]]))
            original = paper[label]["points"][i]["paper"]
            points[f"{label}_d{delay}"] = {"paper": original, "local": mean, "delta": mean-original}
        variants[name] = {"sample_times": other["sample_times"], "coupling_sum": other["coupling_sum"],
                          "points": points}
    earlier = read_paired(run, folder.parent / "trials.json")
    if any(earlier[k] != run[k] for k in ("sample_times", "coupling_sum")):
        raise ValueError("Different model conventions across environments")
    earlier_v50 = np.array([t["scores"]["V50"]["PC"] for t in earlier["trials"]])
    replay = {"earlier_V50_d3": float(earlier_v50[:, 2].mean()),
              "current_V50_d3": focus["corrected_mean"],
              "max_abs_V50_delay_mean_difference": float(abs((current_v50-earlier_v50).mean(axis=0)).max())}
    return {"trials": len(trials), "target_replay": replay_labels(run), "V50_d3": focus,
            "design_ranks": ranks, "paired_variants": variants, "environment_replay": replay}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="spin-delay directory containing trials and paired variants")
    args = parser.parse_args()
    print(json.dumps(diagnose(args.folder), allow_nan=False, indent=2))
