"""ED Fig. 8a: paper-specified Pauli noise on a reusable rotated CSS circuit.

This generates new simulated shots. It does not reuse experimental predictions
and does not claim to retrain the paper's neural decoder. Boundary conventions,
fixed sampling budget and unavailable author settings are in the protocol.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import platform
import resource
import sys
import time

import numpy as np
import pymatching
import stim

from decoder_metrics import logical_error_counts, wilson


def memory_circuit(distance, rounds, probability=0.006):
    """Keep Stim's hooks/detectors; add only the noise channels in ED8a.

    Initial resets are simultaneous; final measurement replaces ancilla reset.
    Thus data idles during the n-1 intermediate resets, not after readout.
    DEPOLARIZE1 before Z measurement has flip probability 2p/3, not p.
    """
    ideal = stim.Circuit.generated(
        "surface_code:rotated_memory_z", distance=distance, rounds=rounds
    ).flattened()
    data = [q for q, xy in ideal.get_final_qubit_coordinates().items()
            if int(xy[0]) % 2 == 1 and int(xy[1]) % 2 == 1]
    circuit = stim.Circuit()
    measured_round = 0
    for instruction in ideal:
        name = instruction.name
        targets = instruction.targets_copy()
        if name == "R":
            circuit.append(instruction)
            circuit.append("DEPOLARIZE1", targets, probability)
        elif name == "CX":
            circuit.append(instruction)
            circuit.append("DEPOLARIZE2", targets, probability)
        elif name == "MR":
            measured_round += 1
            circuit.append("DEPOLARIZE1", targets, probability)
            circuit.append("M", targets)
            if measured_round < rounds:
                circuit.append("R", targets)
                circuit.append("DEPOLARIZE1", targets + [stim.GateTarget(q) for q in data], probability)
        elif name == "M":
            circuit.append("DEPOLARIZE1", targets, probability)
            circuit.append(instruction)
        else:
            circuit.append(instruction)
    return circuit


def lepr(probability, rounds):
    """One logical qubit: invert parity accumulation across n rounds."""
    if not 0 <= probability < 0.5:
        raise ValueError("LEPR requires logical error probability below 1/2")
    return -0.5 * math.expm1(math.log1p(-2 * probability) / rounds)


def summarize(errors, shots, rounds):
    p = errors / shots
    derivative = (1 - 2 * p) ** (1 / rounds - 1) / rounds
    return dict(logical_error_probability=p, lepr=lepr(p, rounds),
                lepr_standard_error=derivative * math.sqrt(p * (1 - p) / shots),
                lepr_wilson95=[lepr(bound, rounds) for bound in wilson(errors, shots)])


def ratios(records):
    """Independent distances; relative changes share the four-round reference."""
    lookup = {(r["distance"], r["rounds"]): r for r in records}
    result = []
    for (distance, rounds), low in sorted(lookup.items()):
        high = lookup.get((distance + 2, rounds))
        if high is None or min(low["lepr"], high["lepr"]) == 0:
            continue
        ratio = low["lepr"] / high["lepr"]
        se = ratio * math.hypot(low["lepr_standard_error"] / low["lepr"],
                                high["lepr_standard_error"] / high["lepr"])
        result.append(dict(distance=distance, next_distance=distance + 2,
                           rounds=rounds, ratio=ratio, standard_error=se))
    refs = {r["distance"]: r for r in result if r["rounds"] == 4}
    for row in result:
        ref = refs.get(row["distance"])
        if ref is None:
            continue
        change = row["ratio"] / ref["ratio"] - 1
        se = 0.0 if row["rounds"] == 4 else (change + 1) * math.hypot(
            row["standard_error"] / row["ratio"], ref["standard_error"] / ref["ratio"])
        row.update(change_from_four=change, change_standard_error=se,
                   change_approx95=[change - 1.96 * se, change + 1.96 * se])
    return result


def plot(output, records, ratio_rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), constrained_layout=True)
    for d in (3, 5, 7, 9):
        rows = sorted((r for r in records if r["distance"] == d), key=lambda r: r["rounds"])
        axes[0].errorbar([r["rounds"] for r in rows], [100 * r["lepr"] for r in rows],
                        yerr=[100 * r["lepr_standard_error"] for r in rows],
                        fmt="o-", markersize=3, label=f"d={d}")
    for d in (3, 5, 7):
        rows = [r for r in ratio_rows if r["distance"] == d]
        axes[1].errorbar([r["rounds"] for r in rows], [r["ratio"] for r in rows],
                        yerr=[r["standard_error"] for r in rows], fmt="o-",
                        markersize=3, label=f"d={d}/{d+2}")
    axes[0].set_ylabel("Logical error per round (%)")
    axes[1].set_ylabel("LEPR(d) / LEPR(d+2)")
    for ax in axes:
        ax.set_xlabel("QEC rounds")
        ax.set_xticks([1, 4, 8, 12, 16, 20])
        ax.axvline(4, color="0.7", linestyle="--", linewidth=1)
        ax.grid(alpha=0.2)
        ax.legend()
    fig.suptitle("ED8a model reconstruction: p=0.006, MWPM (error bars: 1 SE)")
    for suffix in ("png", "svg"):
        fig.savefig(output / f"figure-ed8a.{suffix}", dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", choices=("pilot", "full"), default="full")
    args = parser.parse_args()
    output = args.output
    output.mkdir(parents=True, exist_ok=False)
    (output / "circuits").mkdir()
    pilot = args.mode == "pilot"
    distances = (3, 9) if pilot else (3, 5, 7, 9)
    round_counts = (1, 4, 20) if pilot else range(1, 21)
    base_seed = 20261100 if pilot else 20261101
    batch = 10000
    started = time.perf_counter()
    run = dict(status="running", run_format="standalone", command=sys.argv,
               scope="ED8a_paper_model_reconstruction", training_steps=0,
               mode=args.mode, physical_error_probability=0.006, batch_shots=batch,
               versions={"python": platform.python_version(), "numpy": np.__version__,
                         "stim": stim.__version__, "pymatching": pymatching.__version__},
               platform=platform.platform(), script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               paper_reproduced=False, author_original_circuit_available=False,
               boundary="simultaneous initial resets; n-1 data idle channels; final measurements without reset",
               decoder="PyMatching ordinary MWPM; decomposed DEM; correlations disabled")
    (output / "run.json").write_text(json.dumps(run, indent=2) + "\n")
    records = []
    for rounds in round_counts:
        for distance in distances:
            shots = 2000 if pilot else (1000000 if rounds in (1, 4, 20) else 200000)
            seed = base_seed + 1000 * distance + rounds
            point_start = time.perf_counter()
            circuit = memory_circuit(distance, rounds)
            circuit_text = str(circuit)
            (output / "circuits" / f"d{distance}-r{rounds}.stim").write_text(circuit_text + "\n")
            dem = circuit.detector_error_model(decompose_errors=True)
            matching = pymatching.Matching.from_detector_error_model(dem)
            sampler = circuit.compile_detector_sampler(seed=seed)
            errors = uncorrected = 0
            sample_seconds = decode_seconds = 0.0
            sample_hash = hashlib.sha256()
            for offset in range(0, shots, batch):
                t = time.perf_counter()
                dets, obs = sampler.sample(min(batch, shots - offset), separate_observables=True)
                sample_seconds += time.perf_counter() - t
                t = time.perf_counter()
                predictions = matching.decode_batch(dets)
                decode_seconds += time.perf_counter() - t
                counts = logical_error_counts(predictions, obs)
                errors += counts["errors"]
                uncorrected += counts["uncorrected"]
                sample_hash.update(dets.tobytes())
                sample_hash.update(obs.tobytes())
            row = dict(distance=distance, rounds=rounds, shots=shots, seed=seed,
                       logical_errors=errors, no_decoder_errors=uncorrected,
                       sample_seconds=sample_seconds, decode_seconds=decode_seconds,
                       total_seconds=time.perf_counter() - point_start,
                       circuit_sha256=hashlib.sha256(circuit_text.encode()).hexdigest(),
                       sample_sha256=sample_hash.hexdigest(),
                       **summarize(errors, shots, rounds))
            records.append(row)
            with (output / "records.jsonl").open("a") as stream:
                stream.write(json.dumps(row) + "\n")
            print(f"d={distance} rounds={rounds:2d} errors={errors}/{shots} "
                  f"LEPR={100*row['lepr']:.5f}%/round "
                  f"SE={100*row['lepr_standard_error']:.5f} time={row['total_seconds']:.2f}s", flush=True)
    ratio_rows = ratios(records)
    metrics = dict(task="ED8a_paper_model_reconstruction", records=records, ratios=ratio_rows,
                   total_shots=sum(r["shots"] for r in records),
                   comparison="paper reports at most about 17% variation beyond four rounds; no raw author points",
                   matched_to_original_raw_points=False)
    (output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    if not pilot:
        plot(output, records, ratio_rows)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    run.update(status="passed", total_seconds=time.perf_counter() - started,
               total_shots=metrics["total_shots"],
               peak_rss_bytes=peak if sys.platform == "darwin" else peak * 1024)
    (output / "run.json").write_text(json.dumps(run, indent=2) + "\n")
    print(json.dumps({k: run[k] for k in ("status", "total_seconds", "total_shots", "peak_rss_bytes")}))


if __name__ == "__main__":
    main()
