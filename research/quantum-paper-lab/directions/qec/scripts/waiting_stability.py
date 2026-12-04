"""Paired finite-sample analysis; fixed design in WAITING_STABILITY_PROTOCOL.md."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import resource
import sys
import time

import numpy as np
from scipy.stats import binom, binomtest

from delayed_loss import ND, decision, make_tables, paired, rate
from waiting_cost import FLIPS, LOSSES, channel, paired_reduction, risk

OLD_SEEDS = list(range(101, 104))
NEW_SEEDS = list(range(104, 114))


def load_batches(folder, seeds):
    batches = []
    for seed in seeds:
        with np.load(folder / f"shots-{seed}.npz", allow_pickle=False) as data:
            a = (data["no_herald"] != data["truth"]).astype(float)
            b = (data["offline"] != data["truth"]).astype(float)
            assert len(a) == 20000
            batches.append((a, b))
    return batches


def summary(a, b):
    truth = np.zeros(len(a))
    result = paired(a, b, truth)
    changed = result["changed"]
    result["mcnemar_exact_two_sided_p"] = (
        float(binomtest(result["repaired"], changed, 0.5).pvalue) if changed else 1.0
    )
    return dict(no_herald=rate(a, truth), herald=rate(b, truth), paired=result)


def exact_error_pairs(joints, priors):
    """P(error_without, error_with), index = 2*error_without + error_with."""
    tables = make_tables(joints)
    without = decision(tables[None, ND])
    probability = np.zeros(4)
    for history in range(len(priors)):
        with_flag = decision(tables[int(history != 0), ND])
        for truth in (0, 1):
            index = 2*(without != truth).astype(int) + (with_flag != truth)
            probability += np.bincount(index, weights=priors[history]*joints[history, :, truth], minlength=4)
    return probability


def repeat_probabilities(n, repair, harm, tail=1e-12):
    """Model probability of a positive/zero/negative paired sample difference.

    Conditional on D disagreements, repairs are binomial. This sums the
    trinomial experiment without claiming it is another set of sampled shots.
    """
    changed = repair + harm
    if changed == 0:
        return dict(shots=n, positive=0.0, zero=1.0, negative=0.0, omitted_mass=0.0)
    lower = max(0, int(binom.ppf(tail/2, n, changed)))
    upper = min(n, int(binom.isf(tail/2, n, changed)))
    d = np.arange(lower, upper+1)
    weights = binom.pmf(d, n, changed)
    theta = repair/changed
    even = d % 2 == 0
    return dict(shots=n,
                positive=float(weights @ binom.sf(d//2, d, theta)),
                zero=float(weights[even] @ binom.pmf(d[even]//2, d[even], theta)),
                negative=float(weights @ binom.cdf((d-1)//2, d, theta)),
                omitted_mass=float(binom.cdf(lower-1, n, changed)+binom.sf(upper, n, changed)),
                expected_net_errors_saved=n*(repair-harm),
                sd_net_errors_saved=float(np.sqrt(n*(changed-(repair-harm)**2))))


def waiting_grid(a, b, exact_a, exact_b, batches):
    rows = []
    for delay in range(3):
        early, early_exact = (b, exact_b) if delay == 0 else (a, exact_a)
        for hold in range(3):
            initial, initial_exact = (b, exact_b) if hold >= delay else (a, exact_a)
            for p in FLIPS:
                for loss in LOSSES:
                    q, total_loss = channel(p, loss, hold)
                    cond, fail = risk(initial, q, total_loss)
                    cond_exact, fail_exact = risk(initial_exact, q, total_loss)
                    _, common = risk(early, q, total_loss)
                    _, common_exact = risk(early_exact, q, total_loss)
                    seed_reductions = []
                    for seed, (x, y) in zip(NEW_SEEDS, batches):
                        early_seed = y if delay == 0 else x
                        waiting_seed = y if hold >= delay else x
                        _, f = risk(waiting_seed, q, total_loss)
                        _, c = risk(early_seed, q, total_loss)
                        seed_reductions.append(dict(seed=seed, vs_early_release=float((early_seed-f).mean()),
                                                    vs_common_deadline=float((c-f).mean())))
                    rows.append(dict(delay=delay, hold=hold, p_per_interval=p,
                                     loss_per_interval=loss, cumulative_flip=q, cumulative_loss=total_loss,
                                     sample=dict(conditional_error=float(cond.mean()), failure=float(fail.mean()),
                                                 vs_early_release=paired_reduction(early, fail),
                                                 vs_common_deadline=paired_reduction(common, fail)),
                                     exact=dict(conditional_error=cond_exact, failure=fail_exact,
                                                reduction_vs_early_release=early_exact-fail_exact,
                                                reduction_vs_common_deadline=common_exact-fail_exact),
                                     per_seed_reductions=seed_reductions))
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--old", type=Path, default=Path("results/delayed-loss-20261101"))
    parser.add_argument("--new", type=Path, default=Path("results/delayed-loss-stability-20261101"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    wall, cpu = time.perf_counter(), time.process_time()
    args.output.mkdir(parents=True, exist_ok=False)
    script = Path(__file__)
    protocol = script.parent.parent / "WAITING_STABILITY_PROTOCOL.md"
    sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    files = [protocol, script, script.with_name("delayed_loss.py"), script.with_name("waiting_cost.py")]
    for folder, seeds in ((args.old, OLD_SEEDS), (args.new, NEW_SEEDS)):
        files += [folder / name for name in ("model.npz", "metrics.json", "run.json")]
        files += [folder / f"shots-{s}.npz" for s in seeds]
    files.append(args.new / "execution-notes.json")
    run = dict(status="running", paper_reproduced=False,
               scope="fixed_model_paired_sampling_stability", command=sys.argv,
               started_utc=datetime.now(timezone.utc).isoformat(), old_seeds=OLD_SEEDS, new_seeds=NEW_SEEDS,
               old_shots=60000, new_shots=200000, old_and_new_pooled=False,
               input_sha256={str(p): sha(p) for p in files},
               platform=platform.platform(), python=sys.version,
               versions={p: importlib.metadata.version(p) for p in ("numpy", "scipy", "stim", "clifft")})
    (args.output / "run.json").write_text(json.dumps(run, indent=2)+"\n")
    with np.load(args.old / "model.npz", allow_pickle=False) as old_model, np.load(args.new / "model.npz", allow_pickle=False) as new_model:
        for key in ("joints", "priors"):
            np.testing.assert_array_equal(old_model[key], new_model[key])
        pairs = exact_error_pairs(old_model["joints"], old_model["priors"])
    exact_a, exact_b = float(pairs[2:].sum()), float(pairs[[1, 3]].sum())
    groups = {}
    for name, folder, seeds in (("old", args.old, OLD_SEEDS), ("new", args.new, NEW_SEEDS)):
        batches = load_batches(folder, seeds)
        a, b = [np.concatenate([batch[i] for batch in batches]) for i in (0, 1)]
        groups[name] = dict(**summary(a, b), per_seed=[dict(seed=s, **summary(x, y))
                                                    for s, (x, y) in zip(seeds, batches)])
        original = json.loads((folder / "metrics.json").read_text())
        for key in ("no_herald", "herald"):
            assert groups[name][key]["errors"] == original[key]["errors"]
        np.testing.assert_allclose([exact_a, exact_b], [original["exact_expected_ler"][k]
                                                      for k in ("no_herald", "herald")], rtol=0, atol=1e-14)
        print(json.dumps(dict(stage="paired_summary", group=name, **groups[name]["paired"])), flush=True)
    repeated = [repeat_probabilities(n, pairs[2], pairs[1]) for n in (20000, 60000, 200000)]
    print(json.dumps(dict(stage="model_repeated_experiments", records=repeated)), flush=True)
    conditions = waiting_grid(a, b, exact_a, exact_b, batches)  # new group only
    result = dict(primary_metric="logical_error_probability_per_4_round_shot",
                  probability_units="[0,1]", old=groups["old"], new=groups["new"],
                  exact=dict(error_pairs_order=["both_correct", "harmed", "repaired", "both_wrong"],
                             error_pairs_probability=pairs.tolist(), no_herald=exact_a, herald=exact_b,
                             ler_reduction=exact_a-exact_b),
                  repeated_model_probabilities=repeated, waiting_conditions=conditions,
                  uncertainty="paired normal95 over independent shots; exact two-sided McNemar for discrete errors; fixed known model and channel parameters",
                  costs=dict(analysis_main_wall_seconds=time.perf_counter()-wall,
                             analysis_main_cpu_seconds=time.process_time()-cpu,
                             analysis_process_peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
                             * (1 if sys.platform == "darwin" else 1024)))
    (args.output / "metrics.json").write_text(json.dumps(result, indent=2)+"\n")
    run.update(status="passed", costs=result["costs"], condition_count=len(conditions))
    (args.output / "run.json").write_text(json.dumps(run, indent=2)+"\n")
    print(json.dumps(dict(stage="complete", **result["costs"])), flush=True)


if __name__ == "__main__":
    main()
