"""Compare matching graphs on saved ED8a diagnostic shots; no new sampling."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pymatching
import stim

from inspect_neutral_atom_rounds import fault_arrays
from neutral_atom_rounds import lepr


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def analyze(results, diagnostics):
    original = json.loads((diagnostics / "diagnostics.json").read_text())
    assert sha256(results / "metrics.json") == original["parent_metrics_sha256"]
    rows, inputs = [], [diagnostics / "diagnostics.json", Path(__file__)]
    for row in original["diagnostics"]:
        d, n = row["distance"], row["rounds"]
        circuit_path = results / "circuits" / f"d{d}-r{n}.stim"
        sample_path = diagnostics / f"d{d}-r{n}-diagnostic.npz"
        inputs.extend([circuit_path, sample_path])
        circuit = stim.Circuit.from_file(circuit_path)
        raw = circuit.detector_error_model()
        graphs = [pymatching.Matching.from_detector_error_model(model) for model in
                  (circuit.detector_error_model(decompose_errors=True), raw)]
        edges = [{(u, v): a for u, v, a in graph.edges()} for graph in graphs]
        common = set(edges[0]) & set(edges[1])
        changed_weights = sum(abs(edges[0][k]["weight"]-edges[1][k]["weight"]) > 1e-10
                              for k in common)
        dets, obs, _ = fault_arrays(raw)
        single_predictions = [g.decode_batch(dets) for g in graphs]
        failures = [np.flatnonzero(np.any(p != obs, axis=1)) for p in single_predictions]
        assert len(failures[0]) == row["single_dem_faults_failed"] == 0
        example = None
        if len(failures[1]):
            index = int(failures[1][0])
            fault = [op for op in raw.flattened() if op.type == "error"][index]
            explanation = circuit.explain_detector_error_model_errors(
                dem_filter=stim.DetectorErrorModel(str(fault)),
                reduce_to_one_representative_error=True)[0]
            example = dict(raw_dem_instruction=str(fault),
                           detectors=np.flatnonzero(dets[index]).tolist(),
                           observable=obs[index].tolist(),
                           predictions=[p[index].tolist() for p in single_predictions],
                           matching_edges=[g.decode_to_edges_array(dets[index]).tolist() for g in graphs],
                           representative_physical_fault=str(explanation))
        with np.load(sample_path, allow_pickle=False) as sample:
            truth = sample["observables"]
            wrong = []
            for graph, key in zip(graphs, ("predictions", "predictions_undecomposed")):
                prediction = graph.decode_batch(sample["detectors"])
                assert np.array_equal(prediction, sample[key])
                wrong.append(np.any(prediction != truth, axis=1))
            shots = len(truth)
            counts = [int(v.sum()) for v in wrong]
            assert counts == [row["counts"]["errors"], row["undecomposed_sensitivity"]["counts"]["errors"]]
            delta = wrong[1].astype(int) - wrong[0].astype(int)
            mean, se = float(delta.mean()), float(delta.std(ddof=1)/np.sqrt(shots))
        rows.append(dict(distance=d, rounds=n, shots=shots, errors=counts,
                         lepr=[lepr(k/shots, n) for k in counts],
                         undecomposed_minus_decomposed_probability=mean,
                         paired_difference_approx95=[mean-1.96*se, mean+1.96*se],
                         matching_edges=[g.num_edges for g in graphs], common_edges=len(common),
                         common_edges_with_changed_weight=changed_weights,
                         extra_undecomposed_edges=len(set(edges[1])-set(edges[0])),
                         raw_hyperedges_ignored=row["raw_hyperedges"],
                         single_fault_failures=[len(f) for f in failures],
                         failed_raw_faults_with_more_than_two_detectors=int(np.count_nonzero(
                             dets[failures[1]].sum(axis=1) > 2)),
                         first_single_fault_failure=example))
    ratios = []
    for n in (4, 20):
        a, b = [r for r in rows if r["rounds"] == n]
        assert (a["distance"], b["distance"]) == (3, 5)
        for j, method in enumerate(("decomposed", "undecomposed")):
            value = a["lepr"][j]/b["lepr"][j]
            relative_variance = 0
            for r in (a, b):
                p = r["errors"][j]/r["shots"]
                derivative = (1-2*p)**(1/n-1)/n
                relative_variance += derivative**2*p*(1-p)/r["shots"]/r["lepr"][j]**2
            se = value*np.sqrt(relative_variance)
            ratios.append(dict(rounds=n, method=method, ratio=value,
                               standard_error=float(se), approx95=[value-1.96*se, value+1.96*se]))
    changes = []
    for method in ("decomposed", "undecomposed"):
        a, b = [r for r in ratios if r["method"] == method]
        decrease = 1-b["ratio"]/a["ratio"]
        se = b["ratio"]/a["ratio"]*np.sqrt(sum((r["standard_error"]/r["ratio"])**2 for r in (a, b)))
        changes.append(dict(method=method, decrease=float(decrease),
                            approx95=[decrease-1.96*se, decrease+1.96*se]))
    return dict(scope="Same-shot matching-graph sensitivity, not an author-configuration identification",
                new_shots=0, reused_diagnostic_shots=original["new_diagnostic_noisy_shots"],
                method_order=["decompose_errors=True", "undecomposed DEM; hyperedges ignored"],
                versions=original["versions"], inputs_sha256={str(p):sha256(p) for p in inputs},
                rows=rows, ratios=ratios, decreases=changes, paper_reproduced=False,
                sources=["https://pymatching.readthedocs.io/en/stable/api.html#pymatching.Matching.from_detector_error_model",
                         "https://www.nature.com/articles/s41586-025-09848-5/figures/14"],
                limitations=["The author ED8a graph construction remains unknown.",
                             "Intervals are pointwise sampling approximations, not simultaneous intervals.",
                             "A larger ratio can result from worse d3 decoding, not improved d5 decoding.",
                             "Only d3/d5 diagnostic endpoints are compared; no full-grid replacement."])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--diagnostics", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    result = analyze(args.results, args.diagnostics)
    with args.output.open("x") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    for row in result["ratios"]:
        print(f"{row['method']} r{row['rounds']}: ratio={row['ratio']:.5f}, 95%={row['approx95']}")
    for row in result["decreases"]:
        print(f"{row['method']}: decrease={100*row['decrease']:.2f}%, 95%={row['approx95']}")


if __name__ == "__main__":
    main()
