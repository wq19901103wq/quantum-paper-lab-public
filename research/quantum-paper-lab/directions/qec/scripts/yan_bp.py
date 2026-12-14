"""Table 18 classical baselines; fixed local interpretation, no training or selection.

python3 -B yan_bp.py --source AUTHOR_CHECKOUT --output NEW/metrics.json
Requires the author's dependencies plus stim==1.16.0 and ldpc==2.4.1.
"""
import argparse
import csv
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys

COMMIT = "aeca633b4c30022193dfe1b18a41e860d3496b87"
PAPER = {3: {"BP": 9.96, "BP+OSD": 2.05}, 5: {"BP": 23.64, "BP+OSD": 1.59}}
SEEDS = (17, 29, 43)
SHOTS = 50000


def new_counts():
    return dict.fromkeys(("shots", "bp_errors", "osd_errors", "bp_residual",
                          "osd_residual", "bp_only", "osd_only", "both", "neither",
                          "prediction_disagreement", "converged", "nonconverged",
                          "zero_syndrome", "converged_bp_errors",
                          "nonconverged_bp_errors", "converged_osd_errors",
                          "nonconverged_osd_errors", "convergence_residual_mismatch"), 0)


def count_shot(c, bp_error, osd_error, bp_residual, osd_residual,
               converged, zero, disagreement):
    c["shots"] += 1
    for key, value in (("bp_errors", bp_error), ("osd_errors", osd_error),
                       ("bp_residual", bp_residual), ("osd_residual", osd_residual),
                       ("prediction_disagreement", disagreement), ("zero_syndrome", zero)):
        c[key] += int(value)
    pair = ("both" if osd_error else "bp_only") if bp_error else (
        "osd_only" if osd_error else "neither")
    c[pair] += 1
    group = "converged" if converged else "nonconverged"
    c[group] += 1
    c[group + "_bp_errors"] += int(bp_error)
    c[group + "_osd_errors"] += int(osd_error)
    c["convergence_residual_mismatch"] += int(bool(converged) == bool(bp_residual))


def summarize(d, repeats):
    if len(repeats) != 3 or len({r["seed"] for r in repeats}) != 3:
        raise ValueError("Require three distinct seeds")
    if any(r["shots"] <= 0 for r in repeats) or len({r["shots"] for r in repeats}) != 1:
        raise ValueError("Require equal positive budgets")
    total = sum(r["shots"] for r in repeats)
    rows = []
    for name, prefix in (("BP", "bp"), ("BP+OSD", "osd")):
        rates = [100 * r[prefix + "_errors"] / r["shots"] for r in repeats]
        p_hat = sum(r[prefix + "_errors"] for r in repeats) / total
        tolerance = .005 + 300 * math.sqrt(p_hat * (1 - p_hat) / total)
        mean = statistics.mean(rates)
        rows.append(dict(d=d, algorithm=name, shots=total, paper_pct=PAPER[d][name],
                         mean_pct=mean, sample_sd_pp=statistics.stdev(rates),
                         delta_pp=mean - PAPER[d][name], tolerance_pp=tolerance,
                         within_descriptive_tolerance=abs(mean - PAPER[d][name]) <= tolerance,
                         residual_nonzero_pct=100 * sum(r[prefix + "_residual"] for r in repeats) / total))
    paired = {k: sum(r[k] for r in repeats) for k in
              ("bp_only", "osd_only", "both", "neither", "prediction_disagreement")}
    paired["bp_minus_osd_pp"] = 100 * (paired["bp_only"] - paired["osd_only"]) / total
    return dict(d=d, repeats=repeats, comparison=rows, paired=paired)


def decode_one(decoder, syndrome, n_errors, np):
    # ldpc may retain previous bp_decoding/converge on the zero-syndrome path.
    if not np.any(syndrome):
        zero = np.zeros(n_errors, dtype=np.uint8)
        return zero, zero.copy(), True, True
    final = np.asarray(decoder.decode(syndrome), dtype=np.uint8).copy()
    bp = np.asarray(decoder.bp_decoding, dtype=np.uint8).copy()
    return bp, final, bool(decoder.converge), False


def run_repeat(circuit, matrices, d, seed, shots=SHOTS):
    import numpy as np
    from ldpc import BpOsdDecoder
    h, logical = matrices.check_matrix, matrices.observables_matrix
    decoder = BpOsdDecoder(h, error_channel=matrices.priors.tolist(), max_iter=2*d,
                          bp_method="product_sum", schedule="parallel",
                          osd_method="osd_cs", osd_order=2)
    sampler = circuit.compile_detector_sampler(seed=seed)
    counts = new_counts()
    for start in range(0, shots, 1000):
        syndromes, truths = sampler.sample(min(1000, shots-start), separate_observables=True)
        for syndrome, truth in zip(syndromes, truths):
            bp, osd, converged, zero = decode_one(decoder, syndrome, h.shape[1], np)
            bp_pred = np.asarray(logical @ bp).ravel() % 2
            osd_pred = np.asarray(logical @ osd).ravel() % 2
            count_shot(counts, np.any(bp_pred != truth), np.any(osd_pred != truth),
                       np.any((np.asarray(h @ bp).ravel() % 2) != syndrome),
                       np.any((np.asarray(h @ osd).ravel() % 2) != syndrome),
                       converged, zero, np.any(bp_pred != osd_pred))
    return dict(seed=seed, **counts)


def write_outputs(output, payload):
    output = Path(output)
    csv_path = output.parent / "comparison.csv"
    if output.name == "comparison.csv" or output.exists() or csv_path.exists():
        raise FileExistsError("Use fresh paths; existing results are never overwritten")
    text = json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        f.write(text)
    rows = [r for group in payload["distances"] for r in group["comparison"]]
    with csv_path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    source = args.source.resolve()
    commit = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    if commit != COMMIT:
        raise ValueError("Wrong author commit")
    dirty = subprocess.check_output(["git", "-C", str(source), "status", "--porcelain",
                                     "--", "qec_decoder", ":(exclude)qec_decoder/__pycache__/**"], text=True)
    if dirty.strip():
        raise ValueError("Author qec_decoder must be unmodified")
    versions = {k: importlib.metadata.version(k) for k in ("stim", "ldpc", "numpy", "scipy")}
    if versions["stim"] != "1.16.0" or versions["ldpc"] != "2.4.1":
        raise ValueError("Require stim 1.16.0 and ldpc 2.4.1")
    sys.path.insert(0, str(source))
    import qec_decoder as author
    if Path(author.__file__).resolve().parent != source / "qec_decoder":
        raise ValueError("Wrong author module")
    from ldpc.ckt_noise.dem_matrices import detector_error_model_to_check_matrices
    payload = dict(paper_reproduced=False,
                   scope="Appendix E Figure 8 / Table 18 classical baselines; no GNN training",
                   paper_source="PMLR 306 yan26g Table 18; values checked by task owner",
                   interpretation="Fixed local settings; public author BP implementation and hyperparameters unavailable",
                   source_commit=commit, versions=versions, seeds=list(SEEDS),
                   shots_per_seed=SHOTS, p=.005, rounds="d", training=None, selection=None,
                   decoder=dict(max_iter="2*d", bp_method="product_sum", schedule="parallel",
                                osd_method="osd_cs", osd_order=2),
                   model="author data.py rotated surface-code Z memory; four noise probabilities .005",
                   dem="decompose_errors=False; allow_undecomposed_hyperedges=True",
                   formulas=dict(logical_error="any((L @ correction mod 2) != observable truth)",
                                 residual="any((H @ correction mod 2) != syndrome)",
                                 delta_pp="three-seed mean percent minus paper percent",
                                 tolerance_pp=".005 + 3*100*sqrt(p_hat*(1-p_hat)/150000)",
                                 paired="100*(BP-only errors - OSD-only errors)/shots"),
                   limitations=["Tolerance describes agreement only, not reproduction success",
                                "Zero syndrome uses zero corrections and converged=True without reading stale state",
                                "All nonconverged shots included; no training or best-run selection"],
                   distances=[])
    for d in (3, 5):
        circuit = author.make_surface_code_circuit(d, d, .005)
        dem = circuit.detector_error_model(decompose_errors=False)
        matrices = detector_error_model_to_check_matrices(dem, allow_undecomposed_hyperedges=True)
        group = summarize(d, [run_repeat(circuit, matrices, d, seed) for seed in SEEDS])
        group["circuit_sha256"] = hashlib.sha256(str(circuit).encode()).hexdigest()
        group["dem_sha256"] = hashlib.sha256(str(dem).encode()).hexdigest()
        group["check_shape"] = list(matrices.check_matrix.shape)
        payload["distances"].append(group)
    payload["author_data_sha256"] = hashlib.sha256((source / "qec_decoder/data.py").read_bytes()).hexdigest()
    write_outputs(args.output, payload)


if __name__ == "__main__":
    main()
