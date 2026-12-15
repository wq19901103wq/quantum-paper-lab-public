"""History-only adaptive GHZ retry; Python 3.11 standard library."""
import argparse
import csv
import json
import math
import random
from pathlib import Path

import ghz_feedback as model

SEED = 2026121601
THRESHOLD = .98
PULSE = math.pi/(4*model.DT)


class Controller:
    """Known-model filter driven only by recorded observations and own actions."""

    def __init__(self):
        self.estimate = [1.] + [0.]*15
        self.retries = 0
        self.mask = None

    def action(self, step):
        if step == 0:
            beta = (PULSE,)*4
        elif step < 8:
            j = max(range(16), key=lambda k: abs(self.estimate[k])**2)
            if abs(self.estimate[j])**2 >= THRESHOLD:
                beta = tuple(PULSE*(-1 if j & (1 << q) else 1)
                             for q in range(4))
                self.retries += 1
            else:
                beta = model.ZERO
        else:
            if self.mask is None:
                a = self.estimate
                self.mask = max(range(8), key=lambda m:
                                abs(a[m]+(-1)**m.bit_count()*a[15-m])**2)
            beta = tuple(-PULSE if self.mask & (1 << q) else 0.
                         for q in range(4))
        self.estimate = model.rotate(self.estimate, beta)
        return beta, model.SCHEDULE[step] if step < 8 else model.ZERO

    def observe(self, alpha, record):
        if not math.isfinite(record):
            raise ValueError("finite observed record required")
        self.estimate = model.posterior(
            self.estimate, model.eigenvalues(alpha), record)


def trajectory(rng):
    psi = [1.] + [0.]*15
    psi, reset = model.measure(psi, model.ZERO, rng)
    controller = Controller()
    controller.observe(model.ZERO, reset)
    records, actions = [], []
    for step in range(10):
        beta, alpha = controller.action(step)
        psi = model.rotate(psi, beta)
        actions.append(list(beta))
        if step < 9:
            psi, record = model.measure(psi, alpha, rng)
            controller.observe(alpha, record)
            records.append(record)
    return dict(fidelity=model.fidelity(psi), retries=controller.retries,
                mask=controller.mask, records=records, actions=actions,
                reset_readout=reset,
                norm_error=abs(sum(abs(x)**2 for x in psi)-1))


def run(n=20000):
    if n < 2:
        raise ValueError("at least two trajectories required")
    rng = random.Random(SEED)
    values, examples = [], []
    retry_counts, masks, bins = [0]*8, [0]*8, [0]*10
    max_error = 0.
    for i in range(n):
        row = trajectory(rng)
        f = row["fidelity"]
        values.append(f)
        retry_counts[row["retries"]] += 1
        masks[row["mask"]] += 1
        bins[min(9, max(0, int(f*10)))] += 1
        max_error = max(max_error, row["norm_error"])
        if i < 10:
            examples.append(row)
    mean = math.fsum(values)/n
    sd = math.sqrt(math.fsum((x-mean)**2 for x in values)/(n-1))
    se = sd/math.sqrt(n)
    ci = [mean-1.96*se, mean+1.96*se]
    return dict(
        paper_reproduced=False, seed=SEED, n=n,
        strategy="history_filter_retry_p098_cycle4_endpoint_recovery_v1",
        model=dict(dt=model.DT, gamma=model.GAMMA, gamma_T=.6, steps=10,
                   post_action_measurements=9, reset_alpha=0,
                   action_bounds=[-5, 5], initial_state="0000",
                   drift=0, threshold=THRESHOLD),
        budget=dict(training_updates=0, parameter_search=0,
                    pilot_trajectories=0, manually_designed_new_strategies=1,
                    postselected_trajectories=0),
        adaptive_retry=dict(fidelity=mean, sd=sd, se=se, ci95=ci,
                            delta_paper_pp=100*(mean-model.PAPER),
                            delta_fixed_pp=100*(mean-.561100),
                            delta_zero_pp=100*(mean-.5),
                            retry_counts=retry_counts, mask_counts=masks,
                            fidelity_bins_width_0p1=bins,
                            max_norm_error=max_error),
        references=dict(
            paper=dict(fidelity=model.PAPER, newly_evaluated=False),
            archived_fixed_feedback=dict(fidelity=.561100,
                ci95=[.558830, .563370], n=20000, newly_evaluated=False),
            zero_feedback=dict(fidelity=.5, exact=True, newly_evaluated=False)),
        exceeds_zero_feedback=ci[0] > .5,
        exceeds_archived_fixed_point=ci[0] > .561100,
        examples_first_10=examples)


def write_outputs(data, output):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, ensure_ascii=False, allow_nan=False,
                           sort_keys=True, indent=2)+"\n")
    with output.with_name("comparison.csv").open(
            "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["case", "fidelity", "delta_paper_pp", "n",
                         "sd", "se", "ci95_low", "ci95_high", "newly_evaluated"])
        rows = dict(adaptive_retry=dict(data["adaptive_retry"], n=data["n"],
                                        newly_evaluated=True),
                    **data["references"])
        for name, row in rows.items():
            writer.writerow([name, row["fidelity"],
                             100*(row["fidelity"]-model.PAPER), row.get("n", ""),
                             row.get("sd", ""), row.get("se", ""),
                             *row.get("ci95", ["", ""]),
                             row["newly_evaluated"]])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--trajectories", type=int, default=20000)
    args = parser.parse_args()
    write_outputs(run(args.trajectories), args.output)


if __name__ == "__main__":
    main()
