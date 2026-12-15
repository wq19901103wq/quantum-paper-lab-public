"""Terminal-label pairing diagnostic, based on the public AlphaQubit_Project implementation.

Run:
  python3 alpha_trajectory.py --outdir /path/to/new-output
Defaults: d=3, rounds=25, p=0,.003,.008, seeds=0,1,42, 4096 shots.
Requires numpy and stim; no network, training, decoder or third-party source.
Only final-round labels are tested. This generic CSS/CX Stim noise model is
neither the paper's full SI1000 implementation nor Pauli+ reproduction.
"""
import argparse
import csv
import json
import math
from pathlib import Path

SOURCE = ("https://github.com/archboy03/AlphaQubit_Project/blob/"
          "8f8fa2beeee53fbd08a7e7ee23124b24ea9bfac0/"
          "data_generation_types/generate_SI1000_data.py#L15-L62")


def validate(p, seed, shots):
    if not math.isfinite(p) or not 0 <= p <= .5:
        raise ValueError("p must be finite and in [0,.5] (reset probability is 2p)")
    if not 0 <= seed < 2**64 - 1:
        raise ValueError("seed must permit seed+1 within uint64")
    if shots <= 0:
        raise ValueError("shots must be positive")


def observable_indices(circuit):
    """Resolve logical Z record offsets; reject any nonterminal observable.

    Use circuit annotations instead of assuming a Stim measurement ordering.
    For the fixed d3 memory-Z circuit the sole logical line uses three of the
    final nine data measurements. Repeated includes combine by XOR.
    """
    indices = set()
    count = 0
    flat = circuit.flattened()
    for position, inst in enumerate(flat):
        count = flat[:position].num_measurements
        if inst.name == "OBSERVABLE_INCLUDE":
            if list(inst.gate_args_copy()) != [0.0]:
                raise ValueError("expected only logical observable 0")
            for target in inst.targets_copy():
                if not target.is_measurement_record_target:
                    raise ValueError("expected record targets")
                index = count + target.value
                if not 0 <= index < count:
                    raise ValueError("invalid record offset")
                if index in indices:
                    indices.remove(index)
                else:
                    indices.add(index)
    count = flat.num_measurements
    if count != circuit.num_measurements:
        raise ValueError("measurement count disagrees")
    if len(indices) != 3 or min(indices) < count - 9:
        raise ValueError("expected three terminal data measurements for logical Z")
    return sorted(indices)


def mismatch_rows(left, right):
    """Count shots with any different bit, without broadcasting."""
    if len(left) != len(right):
        raise ValueError("shot counts differ")
    total = 0
    for a, b in zip(left, right):
        if len(a) != len(b):
            raise ValueError("bit counts differ")
        total += any(x != y for x, y in zip(a, b))
    return total


def run_point(p, seed, shots):
    import numpy as np
    import stim

    validate(p, seed, shots)
    circuit = stim.Circuit.generated(
        "surface_code:rotated_memory_z", distance=3, rounds=25,
        after_clifford_depolarization=p, after_reset_flip_probability=2*p,
        before_measure_flip_probability=0.0,
        before_round_data_depolarization=p/10)
    records = circuit.compile_sampler(seed=seed).sample(shots=shots)
    converter = circuit.compile_m2d_converter()
    detectors, labels = converter.convert(
        measurements=records, separate_observables=True)
    indices = observable_indices(circuit)
    # Observable flips are measured relative to the noiseless reference.
    reference = circuit.reference_sample()
    reference_parity = bool(np.logical_xor.reduce(reference[indices]))
    if reference_parity:
        raise ValueError("memory-Z reference should have logical Z parity zero")
    parity = (np.logical_xor.reduce(records[:, indices], axis=1)
              ^ reference_parity).reshape(-1, 1)
    repeated_d, repeated_o = converter.convert(
        measurements=records.copy(), separate_observables=True)
    same_d, same_o = circuit.compile_detector_sampler(seed=seed).sample(
        shots=shots, separate_observables=True)
    other_d, other_o = circuit.compile_detector_sampler(seed=seed+1).sample(
        shots=shots, separate_observables=True)
    row = dict(p=p, seed=seed, independent_seed=seed+1, shots=shots,
               distance=3, rounds=25, stim_version=stim.__version__,
               num_measurements=circuit.num_measurements,
               num_detectors=circuit.num_detectors,
               logical_record_indices=indices,
               logical_positive_count=int(labels.sum()))
    for name, det, obs in (
        ("same_record", repeated_d, repeated_o),
        ("same_seed_sampler", same_d, same_o),
        ("different_seed_sampler", other_d, other_o)):
        row[name + "_detector_mismatch_shots"] = mismatch_rows(detectors, det)
        row[name + "_label_mismatch_shots"] = mismatch_rows(labels, obs)
    row["parity_label_mismatch_shots"] = mismatch_rows(labels, parity)
    row["inverted_label_mismatch_shots"] = mismatch_rows(labels, ~labels)
    row["same_seed_sampler_vs_parity_mismatch_shots"] = mismatch_rows(same_o, parity)
    return row


def summarize(rows):
    positive_ok = all(
        r["same_record_detector_mismatch_shots"] == 0
        and r["same_record_label_mismatch_shots"] == 0
        and r["parity_label_mismatch_shots"] == 0
        and r["inverted_label_mismatch_shots"] == r["shots"]
        for r in rows)
    mismatches = sum(r["same_seed_sampler_label_mismatch_shots"] for r in rows)
    return {
        "positive_controls_passed": positive_ok,
        "same_seed_terminal_label_mismatch_shots": mismatches,
        "terminal_pairing_observation": (
            "controls_failed" if not positive_ok else
            "same_seed_terminal_pairing_refuted" if mismatches else
            "no_terminal_label_mismatch_observed"),
        "direct_reuse_of_all_round_training_labels": "not_established",
        "intermediate_rounds_tested": False,
        "limitations": [
            "Only final round 25 is directly checked; rounds 1..24 are not sampled.",
            "A terminal mismatch refutes direct row pairing for this configuration.",
            "Zero terminal mismatches do not establish intermediate trajectory identity.",
            "Same seed is not a cross-sampler or cross-version trajectory guarantee.",
            "No-noise independent labels can agree trivially; this is not pairing evidence.",
            "Different-seed mismatches are reported, not assumed or required.",
            "Generic Stim CSS/CX diagnostic is not paper SI1000 or Pauli+ reproduction.",
            "No decoder accuracy, LEPR, training or paper performance claim is measured.",
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    dest = parser.add_mutually_exclusive_group(required=True)
    dest.add_argument("--outdir", type=Path)
    dest.add_argument("--output", type=Path, help="Path ending in metrics.json")
    parser.add_argument("--p", nargs="+", type=float, default=[0, .003, .008])
    parser.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 42])
    parser.add_argument("--shots", type=int, default=4096)
    args = parser.parse_args(argv)
    if args.output:
        if args.output.name != "metrics.json":
            parser.error("--output must end in metrics.json")
        args.outdir = args.output.parent
    for p in args.p:
        for seed in args.seeds:
            validate(p, seed, args.shots)
    if len(set(args.p)) != len(args.p) or len(set(args.seeds)) != len(args.seeds):
        parser.error("duplicate p or seeds would repeat points")
    paths = [args.outdir / name for name in ("metrics.json", "comparison.csv")]
    if any(path.exists() for path in paths):
        raise FileExistsError("output exists; choose a fresh --outdir")
    rows = [run_point(p, seed, args.shots) for p in args.p for seed in args.seeds]
    import numpy as np
    import stim
    metrics = {
        "scope": "AlphaQubit third-party terminal trajectory diagnostic",
        "source": SOURCE,
        "source_scope": "public generator, lines 15-62; no third-party source imported",
        "stim_version": stim.__version__, "numpy_version": np.__version__,
        "configuration": {"distance": 3, "rounds": 25, "p": args.p,
                          "seeds": args.seeds, "shots": args.shots,
                          "noise": {"after_clifford_depolarization": "p",
                                    "after_reset_flip_probability": "2*p",
                                    "before_measure_flip_probability": 0.0,
                                    "before_round_data_depolarization": "p/10"}},
        "acceptance": "exact per-shot equality (zero mismatches), no statistical tolerance",
        "summary": summarize(rows), "points": rows,
    }
    args.outdir.mkdir(parents=True, exist_ok=True)
    with paths[1].open("w", newline="") as stream:
        writer = csv.DictWriter(stream, lineterminator="\n", fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    paths[0].write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n")
    return 0 if metrics["summary"]["positive_controls_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
