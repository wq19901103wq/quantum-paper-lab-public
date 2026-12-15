"""History-only GHZ4 feedback; exact finite-time Born trajectories, stdlib."""
import argparse
import csv
import json
import math
import random
from pathlib import Path

DT, GAMMA = .2, .3
ALPHA = (5/7, 10/7, 20/7, -5)  # failed pilot, retained for provenance
SCHEDULE = [tuple(5. if q == t % 4 else -5/3 for q in range(4)) for t in range(8)]
ZERO = (0.,)*4
PAPER = .9979


def eigenvalues(alpha):
    validate(alpha)
    return [sum(a*(1 if not j & (1 << q) else -1)
                for q, a in enumerate(alpha)) for j in range(16)]


def validate(v):
    if len(v) != 4 or any(not math.isfinite(x) or abs(x) > 5 for x in v):
        raise ValueError("four finite actions in [-5,5] required")


def rotate(psi, beta):
    validate(beta)
    out = list(psi)
    for q, b in enumerate(beta):
        c, s, bit = math.cos(DT*b), math.sin(DT*b), 1 << q
        for j in range(16):
            if not j & bit:
                x, y = out[j], out[j | bit]
                out[j], out[j | bit] = c*x-s*y, s*x+c*y
    return out


def posterior(psi, c, record):
    exponents = [-2*GAMMA*DT*(v-record)**2 for v in c]
    shift = max(exponents[j] for j in range(16) if abs(psi[j]) > 0)
    out = [x*math.exp(e-shift) for x, e in zip(psi, exponents)]
    norm = math.sqrt(sum(abs(x)**2 for x in out))
    return [x/norm for x in out]


def measure(psi, alpha, rng):
    """The auxiliary mixture index is never returned or used to collapse psi."""
    c = eigenvalues(alpha)
    u, cumulative, center = rng.random(), 0., c[-1]
    for x, v in zip(psi, c):
        cumulative += abs(x)**2
        if u < cumulative:
            center = v
            break
    record = rng.gauss(center, 1/math.sqrt(8*GAMMA*DT))
    return posterior(psi, c, record), record


def fidelity(psi):
    return abs(psi[0]+psi[15])**2/2


def history_mask(records):
    """Bayesian filter from known ++++ preparation and observed records only."""
    if len(records) != 8 or any(not math.isfinite(r) for r in records):
        raise ValueError("eight finite observed records required")
    spectra = [eigenvalues(a) for a in SCHEDULE]
    e = [-2*GAMMA*DT*sum((c[j]-r)**2 for c, r in zip(spectra, records))
         for j in range(16)]
    shift = max(e)
    amplitudes = [math.exp(x-shift) for x in e]
    # Common normalization cancels in argmax. Y flips give (-1)^popcount.
    scores = [(amplitudes[m] + (-1)**m.bit_count()*amplitudes[15-m])**2
              for m in range(8)]
    return max(range(8), key=lambda m: scores[m])


def trajectory(rng, forced_mask=None):
    psi = [1.]+[0.]*15
    # Reset alpha=0 consumes a readout but changes no state.
    psi, reset_readout = measure(psi, ZERO, rng)
    records = []
    psi = rotate(psi, (math.pi/(4*DT),)*4)
    for alpha in SCHEDULE:
        psi, r = measure(psi, alpha, rng)
        records.append(r)
    mask = history_mask(records) if forced_mask is None else forced_mask
    if mask not in range(8):
        raise ValueError("invalid recovery mask")
    beta = tuple(-math.pi/(4*DT) if mask & (1 << q) else 0.
                 for q in range(4))
    psi = rotate(psi, beta)
    psi, final_readout = measure(psi, ZERO, rng)
    psi = rotate(psi, beta)
    return dict(records=records, reset_readout=reset_readout,
                final_readout=final_readout, mask=mask, fidelity=fidelity(psi),
                norm_error=abs(sum(abs(x)**2 for x in psi)-1))


def summary(traces):
    values = [t["fidelity"] for t in traces]
    n = len(values)
    mean = sum(values)/n
    sd = math.sqrt(sum((x-mean)**2 for x in values)/(n-1))
    se = sd/math.sqrt(n)
    return dict(n=n, fidelity=mean, sd=sd, se=se,
                ci95=[mean-1.96*se, mean+1.96*se],
                delta_pp=100*(mean-PAPER),
                mask_counts=[sum(t["mask"] == m for t in traces) for m in range(8)],
                max_norm_error=max(t["norm_error"] for t in traces))


def run(n=20000):
    if n < 2:
        raise ValueError("at least two trajectories")
    feedback_rng = random.Random(2026121511)
    receiver_rng = random.Random(2026121512)
    donor_rng = random.Random(2026121513)
    feedback, replay, donors = [], [], []
    for _ in range(n):
        feedback.append(trajectory(feedback_rng))
        donor = trajectory(donor_rng)
        row = trajectory(receiver_rng, forced_mask=donor["mask"])
        donors.append(donor)
        replay.append(row)
    cases = {name: dict(summary(traces), trajectories=traces)
             for name, traces in (("feedback", feedback), ("donor_feedback", donors),
                                  ("independent_action_replay", replay))}
    references = {
        "no_recovery_exact": .125, "zero_rotation_bound": .5,
        "archived_born_ppo": .496288, "archived_exploration_ppo": .468228,
        "archived_s4s5_time_corrected_ppo": .498245, "paper": PAPER}
    return dict(paper_reproduced=False, model="S3 exact Born",
                dt=DT, gamma=GAMMA, gamma_T=.6, steps=10,
                post_action_measurements=9, informative_measurements=8,
                training_updates=0, numerical_parameter_search=0,
                manually_designed_schemes=2, pilot_trajectories=2000,
                seeds=dict(feedback=2026121511, receiver=2026121512, donor=2026121513),
                alpha_schedule=SCHEDULE, pilot=dict(n=2000, seed=2026121501,
                    fidelity=.48593408699857, alpha=ALPHA, selected=False),
                recovery_rule="history_mask; fixed eight-mask menu",
                cases=cases,
                references={k: dict(fidelity=v, delta_pp=100*(v-PAPER),
                                    newly_evaluated=False) for k, v in references.items()},
                exceeds_open_loop=cases["feedback"]["ci95"][0] > .5)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--trajectories", type=int, default=20000)
    parser.add_argument("--full", action="store_true", help="Include every trajectory in JSON")
    args = parser.parse_args()
    data = run(args.trajectories)
    if not args.full:
        for case in data["cases"].values():
            traces = case.pop("trajectories")
            case["examples_first_10"] = traces[:10]
            case["fidelity_bins_width_0p1"] = [0]*10
            for trace in traces:
                case["fidelity_bins_width_0p1"][min(9, int(trace["fidelity"]*10))] += 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2, sort_keys=True,
                                     allow_nan=False)+"\n", encoding="utf-8")
    with args.output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["case", "fidelity", "delta_pp", "n", "sd", "se", "ci95_low", "ci95_high"])
        for name, row in {**data["cases"], **data["references"]}.items():
            ci = row.get("ci95", ["", ""])
            w.writerow([name, row["fidelity"], row["delta_pp"], row.get("n", ""),
                        row.get("sd", ""), row.get("se", ""), *ci])


if __name__ == "__main__":
    main()
