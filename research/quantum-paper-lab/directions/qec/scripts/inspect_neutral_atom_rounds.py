"""Inspect ED8a intermediates; keep diagnostic shots separate from the old run.

Use stored circuits, independent measurement-record XORs, single DEM faults,
and Stim's native noise generator as cross-checks. No parameter fitting.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np
import pymatching
import stim

from decoder_metrics import logical_error_counts
from neutral_atom_rounds import lepr


def record_map(circuit):
    """Resolve rec[-k] to absolute measurement columns, without a simulator."""
    measured, detectors, observable = [], [], []
    for op in circuit:
        if op.name in ("M", "MR"):
            measured.extend(t.value for t in op.targets_copy())
        elif op.name in ("DETECTOR", "OBSERVABLE_INCLUDE"):
            columns = [len(measured) + t.value for t in op.targets_copy()]
            assert all(0 <= k < len(measured) for k in columns)
            if op.name == "DETECTOR":
                detectors.append(columns)
            else:
                assert op.gate_args_copy() == [0]
                observable.extend(columns)
    return measured, detectors, observable


def native_noise_equivalent(d, n):
    """Independent noise insertion via Stim's generator.

    A Z reset/readout depolarizing channel has effective X error 2p/3.
    Remove native H noise and the first data idle to match the stored model.
    The final native ancilla reset cannot affect any later observable.
    """
    circuit = stim.Circuit.generated(
        "surface_code:rotated_memory_z", distance=d, rounds=n,
        after_clifford_depolarization=.006,
        before_round_data_depolarization=.006,
        after_reset_flip_probability=.004,
        before_measure_flip_probability=.004).flattened()
    result, data_idles = stim.Circuit(), 0
    for op in circuit:
        if op.name == "DEPOLARIZE1":
            # Only full-data idle channels have d^2 targets; others follow H.
            if len(op.targets_copy()) != d*d:
                continue
            data_idles += 1
            if data_idles == 1:
                continue
        result.append(op)
    return result


def fault_arrays(dem):
    errors = [op for op in dem.flattened() if op.type == "error"]
    dets = np.zeros((len(errors), dem.num_detectors), dtype=np.uint8)
    obs = np.zeros((len(errors), dem.num_observables), dtype=np.uint8)
    probabilities = np.array([op.args_copy()[0] for op in errors])
    for k, op in enumerate(errors):
        for target in op.targets_copy():
            if target.is_relative_detector_id():
                dets[k, target.val] ^= 1
            elif target.is_logical_observable_id():
                obs[k, target.val] ^= 1
    return dets, obs, probabilities


def inspect(circuit, d, n, shots, seed, output):
    coords = circuit.get_final_qubit_coordinates()
    data = [q for q, xy in coords.items() if int(xy[0]) % 2 and int(xy[1]) % 2]
    ideal = stim.Circuit.generated("surface_code:rotated_memory_z", distance=d, rounds=n).flattened()
    mapping = record_map(circuit)
    assert mapping == record_map(ideal), "measurement column or detector changed"
    raw = circuit.detector_error_model()
    dem = circuit.detector_error_model(decompose_errors=True)
    matching = pymatching.Matching.from_detector_error_model(dem)
    equivalent = native_noise_equivalent(d, n).detector_error_model()
    equivalent_dem = raw.approx_equals(equivalent, atol=1e-12)
    assert equivalent_dem, "independent noise construction disagrees"
    single_dets, single_obs, probabilities = fault_arrays(raw)
    single_failed = logical_error_counts(matching.decode_batch(single_dets), single_obs)["errors"]
    # Exact marginal probabilities under the stored circuit's independent DEM.
    exact = (1 - np.prod(np.where(single_dets, 1 - 2*probabilities[:, None], 1), axis=0))/2
    exact_obs = (1 - np.prod(np.where(single_obs, 1 - 2*probabilities[:, None], 1), axis=0))/2
    noiseless_dets, noiseless_obs = circuit.without_noise().compile_detector_sampler(seed=seed).sample(256, separate_observables=True)
    assert not noiseless_dets.any() and not noiseless_obs.any()
    measurements = circuit.compile_sampler(seed=seed).sample(shots)
    dets, obs = circuit.compile_m2d_converter().convert(measurements=measurements, separate_observables=True)
    relative = measurements ^ circuit.reference_sample()
    manual_dets = np.column_stack([np.logical_xor.reduce(relative[:, cols], axis=1) for cols in mapping[1]])
    manual_obs = np.logical_xor.reduce(relative[:, mapping[2]], axis=1)[:, None]
    assert np.array_equal(dets, manual_dets) and np.array_equal(obs, manual_obs)
    predicted = matching.decode_batch(dets)
    counts = logical_error_counts(predicted, obs)
    joint = np.bincount(2*obs[:, 0].astype(int) + predicted[:, 0], minlength=4).reshape(2, 2)
    assert counts["errors"] == int(joint[0, 1] + joint[1, 0])
    # Documented PyMatching trap: undecomposed hyperedges are silently ignored.
    undecomposed = pymatching.Matching.from_detector_error_model(raw)
    alt = undecomposed.decode_batch(dets)
    alt_counts = logical_error_counts(alt, obs)
    np.savez_compressed(output / f"d{d}-r{n}-diagnostic.npz", measurements=measurements,
                        detectors=dets, observables=obs, predictions=predicted,
                        predictions_undecomposed=alt, exact_detector_probability=exact)
    gates = Counter()
    for op in circuit:
        if op.name in ("R", "M", "H", "DEPOLARIZE1", "CX", "DEPOLARIZE2"):
            gates[op.name] += len(op.targets_copy()) // (2 if op.name in ("CX", "DEPOLARIZE2") else 1)
    dc = circuit.get_detector_coordinates()
    groups = {}
    empirical = dets.mean(axis=0)
    for label, times in (("initial", {0}), ("bulk", set(range(1, n))), ("final", {n})):
        indices = [i for i, xyz in dc.items() if int(xyz[2]) in times]
        if indices:
            groups[label] = dict(count=len(indices), exact_mean=float(exact[indices].mean()),
                                 sampled_mean=float(empirical[indices].mean()))
    residual = (empirical-exact)/np.sqrt(exact*(1-exact)/shots)
    edges = matching.edges()
    failed_indices = np.flatnonzero(predicted[:, 0] != obs[:, 0])[:5]
    row = dict(distance=d, rounds=n, shots=shots, seed=seed,
               active_qubits=len(coords), data_qubits=len(data), ancilla_qubits=len(coords)-len(data),
               stim_qubit_index_extent=circuit.num_qubits, measurements=circuit.num_measurements,
               detectors=circuit.num_detectors, observables=circuit.num_observables,
               gate_locations=dict(gates), data_idle_layers=n-1,
               raw_dem_mechanisms=raw.num_errors, decomposed_dem_mechanisms=dem.num_errors,
               raw_hyperedges=int(np.count_nonzero(single_dets.sum(axis=1)>2)),
               matching_edges=matching.num_edges, matching_nodes=matching.num_nodes,
               boundary_edges=sum(v is None for u, v, a in edges),
               observable_labelled_edges=sum(0 in a["fault_ids"] for u, v, a in edges),
               single_dem_faults_tested=len(single_dets), single_dem_faults_failed=single_failed,
               graphlike_distance=len(circuit.shortest_graphlike_error()),
               independent_native_noise_dem_equal=equivalent_dem,
               measurement_map_unchanged=True, manual_record_xor_equal=True,
               noiseless_shots=256, noiseless_detector_or_observable_flips=0,
               array_shapes={"measurements":list(measurements.shape), "detectors":list(dets.shape),
                             "observables":list(obs.shape), "predictions":list(predicted.shape)},
               detector_groups=groups, detector_max_abs_standardized_residual=float(abs(residual).max()),
               exact_uncorrected_probability=float(exact_obs[0]),
               joint_counts_obs_rows_prediction_columns=joint.tolist(), counts=counts,
               lepr=lepr(counts["errors"]/shots, n),
               undecomposed_sensitivity=dict(edges=undecomposed.num_edges, counts=alt_counts,
                   lepr=lepr(alt_counts["errors"]/shots, n),
                   changed_predictions=int(np.count_nonzero(predicted!=alt)),
                   only_standard_wrong=int(np.count_nonzero((predicted!=obs)&(alt==obs))),
                   only_undecomposed_wrong=int(np.count_nonzero((alt!=obs)&(predicted==obs)))),
               first_failed_shots=[dict(index=int(i), detectors=np.flatnonzero(dets[i]).tolist(),
                   observable=int(obs[i, 0]), prediction=int(predicted[i, 0])) for i in failed_indices])
    print(f"d{d} r{n}: measurements={row['measurements']} detectors={row['detectors']} "
          f"edges={row['matching_edges']} single_fault_fail={single_failed}/{len(single_dets)} "
          f"errors={counts['errors']}/{shots} joint={joint.tolist()} "
          f"undecomposed_errors={alt_counts['errors']}", flush=True)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    metrics = json.loads((args.results/"metrics.json").read_text())
    old = []
    for r in metrics["records"]:
        if r["rounds"] in (1, 4, 20):
            p = r["logical_errors"]/r["shots"]
            independent_lepr = (1-(1-2*p)**(1/r["rounds"]))/2
            assert abs(independent_lepr-r["lepr"]) < 1e-14
            old.append({**{k:r[k] for k in ("distance", "rounds", "shots", "logical_errors", "no_decoder_errors")},
                        "logical_error_probability":p, "lepr":independent_lepr})
    rows = []
    for n in (1, 4, 20):
        for d in (3, 5):
            c = stim.Circuit.from_file(args.results/"circuits"/f"d{d}-r{n}.stim")
            rows.append(inspect(c, d, n, 50000, 2026110200+100*d+n, args.output))
    result = dict(scope="ED8a intermediate diagnosis; independent diagnostic samples, not a replacement run",
                  command=sys.argv, versions=dict(stim=stim.__version__, pymatching=pymatching.__version__, numpy=np.__version__),
                  script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  parent_metrics_sha256=hashlib.sha256((args.results/"metrics.json").read_bytes()).hexdigest(),
                  formal_run_reused_shots=metrics["total_shots"], new_diagnostic_noisy_shots=300000,
                  new_diagnostic_noiseless_shots=1536, old_endpoints=old, diagnostics=rows,
                  elapsed_seconds=time.perf_counter()-started,
                  limitations="No author ED8a circuit or shot-level reference; graph sensitivity is not a replacement for the paper decoder.")
    (args.output/"diagnostics.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    main()
