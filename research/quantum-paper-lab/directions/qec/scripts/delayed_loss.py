"""Small delayed-herald experiment; see DELAYED_LOSS_PROTOCOL.md for scope.

Stim supplies circuits and exact Pauli error mechanisms; Clifft independently
samples loss. The local decoder sums all three histories, retaining the complete
finite detector record. It is neither Snowflake nor the paper's loss decoder.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import platform
import resource
import sys
import time
from pathlib import Path

import numpy as np
import stim
from clifft import noncomp

from decoder_metrics import wilson

PRIORS = np.array([0.90, 0.05, 0.05])
HISTORIES = (0, 2, 3)  # 0 = no loss; otherwise round of central-site loss.
P = 0.02
ND = 10


def circuits(loss_round: int) -> tuple[str, stim.Circuit]:
    """Produce Clifft loss input and its conditional Stim equivalent.

    Equivalence is limited to this computational-basis repetition memory. After
    loss, remove interactions and replace the final missing readout by a fair
    bit. Do not use this rewrite for a general entangled or X/Z circuit.
    """
    base = stim.Circuit.generated("repetition_code:memory", distance=3, rounds=4).flattened()
    annotated = []
    conditional = stim.Circuit()
    cx_count = 0
    lost = False
    for op in base:
        name, targets, args = op.name, op.targets_copy(), op.gate_args_copy()
        if name == "CX":
            cx_count += 1
            if cx_count % 2:
                annotated.append(f"X_ERROR({P}) 0 2 4")
                conditional.append("X_ERROR", [0, 4] if lost else [0, 2, 4], P)
            annotated.append(str(op))
            kept = []
            for a, b in zip(targets[::2], targets[1::2]):
                if not (lost and 2 in (a.value, b.value)):
                    kept.extend([a, b])
            if kept:
                conditional.append(name, kept)
            if loss_round and cx_count == 2 * loss_round - 1:
                annotated.append("LOSS(1) 2")
                lost = True
        elif name in ("M", "MR"):
            annotated.append(str(stim.CircuitInstruction(name, targets, [P])))
            for q in targets:
                if lost and q.value == 2:
                    conditional.append("R", [2])
                    conditional.append("X_ERROR", [2], 0.5)
                    conditional.append("M", [2])
                else:
                    conditional.append(name, [q], P)
        else:
            annotated.append(str(op))
            conditional.append(op)
    return "\n".join(annotated) + "\n", conditional


def joint_distribution(circuit: stim.Circuit) -> np.ndarray:
    """Exact P(detector bit string, final logical flip), no training samples.

    An independent DEM mechanism toggles a detector/observable XOR mask. Sum
    both branches for every mechanism; correlated targets stay in one mask.
    """
    assert circuit.num_detectors == ND and circuit.num_observables == 1
    index = np.arange(1 << (ND + 1))
    probability = np.zeros(len(index))
    probability[0] = 1.0
    for op in circuit.detector_error_model().flattened():
        if op.type != "error":
            continue
        mask = 0
        for target in op.targets_copy():
            if target.is_relative_detector_id():
                mask ^= 1 << target.val
            elif target.is_logical_observable_id():
                mask ^= 1 << (ND + target.val)
            elif not target.is_separator():
                raise ValueError(target)
        p = op.args_copy()[0]
        probability = (1 - p) * probability + p * probability[index ^ mask]
    assert abs(probability.sum() - 1) < 1e-12
    return probability.reshape(2, 1 << ND).T.copy()


def make_tables(joints: np.ndarray) -> dict:
    """Marginalize hidden history and all not-yet-received detectors."""
    weighted = joints * PRIORS[:, None, None]
    distributions = {None: weighted.sum(0), 0: weighted[0], 1: weighted[1:].sum(0)}
    tables = {}
    for herald, joint in distributions.items():
        for seen in range(0, ND + 1, 2):
            marginal = joint.reshape(-1, 1 << seen, 2).sum(0)
            mass = marginal.sum(1)
            tables[herald, seen] = np.divide(
                marginal[:, 1], mass, out=np.full(len(mass), 0.5), where=mass > 0
            )
    return tables


def decision(probability):
    """A numerical tie selects zero, including independently built tables."""
    return np.asarray(probability) > 0.5 + 1e-14


class Stream:
    """Detector-only finite stream. No label/history arguments or file access."""
    def __init__(self, tables):
        self.tables, self.prefix, self.seen, self.herald = tables, 0, 0, None

    def receive_detectors(self, bits):
        if len(bits) != 2 or self.seen + 2 > ND:
            raise ValueError("expected one two-detector packet")
        for bit in bits:
            self.prefix |= int(bit) << self.seen
            self.seen += 1

    def receive_herald(self, value):
        self.herald = int(value)

    def probability(self):
        return float(self.tables[self.herald, self.seen][self.prefix])


def replay(detectors, herald, delay, tables, trace=False):
    """Receive events before same-time deadlines; never overwrite a commit.

    Times are dimensionless scheduled intervals. All final data are available
    at t=4. Delayed messages convey positive AND negative heralds equally.
    """
    stream = Stream(tables)
    commits, events = [], []
    for tick in range(1, 7):
        if tick <= 4:
            start = (tick - 1) * 2
            stream.receive_detectors(detectors[start:start + 2])
            if tick == 4:
                stream.receive_detectors(detectors[8:10])
        if tick == 4 + delay:
            stream.receive_herald(herald)
        probability = stream.probability()
        predicted = bool(decision(probability))
        if tick >= 4:
            commits.append(predicted)  # independently fixed hold=0/1/2 outputs
        if trace:
            events.append(dict(tick=tick, seen=stream.seen, herald=stream.herald,
                               probability_final_flip=probability, prediction=int(predicted),
                               commit_hold=tick - 4 if tick >= 4 else None))
    return commits, events


def sample(shots, seed, inputs):
    """Hidden histories are used only by the physical simulator/evaluator."""
    rng = np.random.default_rng(seed)
    hidden = rng.choice(3, size=shots, p=PRIORS)
    detectors = np.zeros((shots, ND), dtype=np.uint8)
    observables = np.zeros(shots, dtype=np.uint8)
    heralds = np.zeros(shots, dtype=np.uint8)
    model = noncomp.Model(classifier=noncomp.Classifier(
        [[1, 0, 0, 0, 0], [0, 1, 0, 0, 0], [0, 0, 1, 1, 1]]))
    for h in range(3):
        indices = np.flatnonzero(hidden == h)
        if not len(indices):
            continue
        start = time.perf_counter()
        result = noncomp.sample(inputs[h], model, shots=len(indices), seed=seed * 10 + h)
        detectors[indices] = result.detectors
        observables[indices] = result.observables[:, 0]
        heralds[indices] = result.heralds[:, 9]  # final central-data measurement
        assert np.all(result.heralds.sum(1) == (h != 0))
        assert np.all(heralds[indices] == (h != 0))
        print(json.dumps(dict(stage="sample", seed=seed, history=HISTORIES[h],
                              shots=len(indices), seconds=time.perf_counter()-start)), flush=True)
    return detectors, heralds, observables, hidden


def rate(prediction, truth, mask=None):
    if mask is not None:
        prediction, truth = prediction[mask], truth[mask]
    errors, n = int(np.count_nonzero(prediction != truth)), len(truth)
    return dict(errors=errors, shots=n, ler=errors/n, wilson95=wilson(errors, n)) if n else None


def paired(before, after, truth):
    repair = int(np.count_nonzero((before != truth) & (after == truth)))
    harm = int(np.count_nonzero((before == truth) & (after != truth)))
    n = len(truth)
    difference = (repair - harm) / n
    # Paired Bernoulli differences; normal CI for the mean, not two unpaired CIs.
    se = np.sqrt(max(0, (repair + harm)/n - difference**2) / (n - 1))
    return dict(changed=repair+harm, repaired=repair, harmed=harm,
                ler_reduction=difference, normal95=[difference-1.96*se, difference+1.96*se])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--shots", type=int, default=20000, help="per seed")
    parser.add_argument("--seeds", type=int, nargs="+", default=[101, 102, 103])
    args = parser.parse_args()
    wall, cpu = time.perf_counter(), time.process_time()
    args.output.mkdir(parents=True, exist_ok=False)  # preserve previous runs
    script = Path(__file__)
    protocol = script.parent.parent / "DELAYED_LOSS_PROTOCOL.md"
    run = dict(status="running", scope="local_finite_stream_delayed_herald",
               paper_reproduced=False, command=sys.argv, seeds=args.seeds,
               shots_per_seed=args.shots, history_rounds=HISTORIES, priors=PRIORS.tolist(),
               p=P, delay=[0, 1, 2], hold=[0, 1, 2], platform=platform.platform(),
               python=sys.version, versions={p: importlib.metadata.version(p) for p in ("stim", "clifft", "numpy")},
               script_sha256=hashlib.sha256(script.read_bytes()).hexdigest(),
               protocol_sha256=hashlib.sha256(protocol.read_bytes()).hexdigest())
    (args.output / "run.json").write_text(json.dumps(run, indent=2)+"\n")
    start = time.perf_counter()
    inputs, joints = [], []
    for h in HISTORIES:
        source, circuit = circuits(h)
        inputs.append(source)
        joints.append(joint_distribution(circuit))
        (args.output / f"history-{h}.clifft.txt").write_text(source)
        (args.output / f"history-{h}.stim").write_text(str(circuit)+"\n")
    joints = np.array(joints)
    tables = make_tables(joints)
    build_seconds = time.perf_counter() - start
    np.savez_compressed(args.output / "model.npz", joints=joints, priors=PRIORS)
    mixture = (PRIORS[:, None, None] * joints).sum(0)
    exact = dict(no_herald=float(mixture.min(1).sum()),
                 herald=float((PRIORS[0]*joints[0]).min(1).sum()
                              + (PRIORS[1]*joints[1]+PRIORS[2]*joints[2]).min(1).sum()),
                 oracle=float(sum(p*j.min(1).sum() for p, j in zip(PRIORS, joints))))
    print(json.dumps(dict(stage="exact_model", expected_ler=exact, build_seconds=build_seconds)), flush=True)
    batches, seed_rows = [], []
    sample_seconds, replay_seconds = 0.0, 0.0
    for seed in args.seeds:
        start = time.perf_counter()
        d, h, truth, hidden = sample(args.shots, seed, inputs)
        sample_seconds += time.perf_counter()-start
        encoded = d @ (1 << np.arange(ND))
        noherald = decision(tables[None, ND][encoded])
        offline = np.array([decision(tables[int(v), ND][s]) for s, v in zip(encoded, h)])
        oracle = decision(joints[hidden, encoded, 1] / joints[hidden, encoded].sum(1))
        start = time.perf_counter()
        commits = np.array([[replay(row, flag, delay, tables)[0] for row, flag in zip(d, h)]
                            for delay in range(3)], dtype=np.uint8).transpose(0, 2, 1)
        replay_seconds += time.perf_counter()-start
        for delay in range(3):
            for hold in range(3):
                expected = offline if hold >= delay else noherald
                assert np.array_equal(commits[delay, hold], expected)
        rows = dict(seed=seed, no_herald=rate(noherald, truth), herald=rate(offline, truth),
                    oracle=rate(oracle, truth), paired=paired(noherald, offline, truth))
        seed_rows.append(rows)
        print(json.dumps(dict(stage="seed_summary", **rows)), flush=True)
        np.savez_compressed(args.output / f"shots-{seed}.npz", detectors=d, heralds=h,
                            truth=truth, hidden_history=hidden, no_herald=noherald,
                            offline=offline, oracle=oracle, commits=commits)
        # Two illustrative rows: the first overall and first revised prediction.
        selected = sorted(set([0] + np.flatnonzero(noherald != offline)[:1].tolist()))
        with (args.output / f"trace-{seed}.jsonl").open("w") as f:
            for shot in selected:
                for delay in range(3):
                    _, events = replay(d[shot], h[shot], delay, tables, trace=True)
                    f.write(json.dumps(dict(seed=seed, shot=shot, delay=delay,
                                            detectors=d[shot].tolist(), events=events,
                                            truth=int(truth[shot])))+"\n")
        batches.append((h, truth, noherald, offline, oracle, commits))
    h, truth, noherald, offline, oracle = [np.concatenate([b[i] for b in batches]) for i in range(5)]
    commits = np.concatenate([b[5] for b in batches], axis=2)
    conditions = []
    for delay in range(3):
        for hold in range(3):
            prediction = commits[delay, hold]
            conditions.append(dict(delay=delay, hold=hold, wait_intervals=hold,
                                   late_herald_fraction=float(delay > hold),
                                   **rate(prediction, truth),
                                   after_commit_revision=paired(prediction, offline, truth)))
    summary = dict(primary_metric="logical_error_probability_per_4_round_shot", exact_expected_ler=exact,
                   no_herald=rate(noherald, truth), herald=rate(offline, truth), oracle=rate(oracle, truth),
                   paired=paired(noherald, offline, truth), per_seed=seed_rows, conditions=conditions,
                   subgroups={str(flag): {name: rate(pred, truth, h == flag)
                              for name, pred in (("no_herald", noherald), ("herald", offline), ("oracle", oracle))}
                              for flag in (0, 1)},
                   costs=dict(model_build_seconds=build_seconds, sample_seconds=sample_seconds,
                              replay_seconds=replay_seconds, replay_streams=len(truth)*3,
                              joint_bytes=joints.nbytes, table_bytes=sum(t.nbytes for t in tables.values()),
                              process_peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
                              * (1 if sys.platform == "darwin" else 1024)))
    (args.output / "metrics.json").write_text(json.dumps(summary, indent=2)+"\n")
    run.update(status="passed", elapsed_seconds=time.perf_counter()-wall, cpu_seconds=time.process_time()-cpu)
    (args.output / "run.json").write_text(json.dumps(run, indent=2)+"\n")
    print(json.dumps(dict(stage="complete", no_herald=summary["no_herald"], herald=summary["herald"],
                          paired=summary["paired"], costs=summary["costs"], elapsed_seconds=run["elapsed_seconds"])), flush=True)


if __name__ == "__main__":
    main()
