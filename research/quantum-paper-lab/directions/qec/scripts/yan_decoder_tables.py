"""Reproduce the FP32 parameter counts (Table 9) and uniform MWPM column (Table 19)."""
import argparse
import hashlib
import importlib.metadata
import platform
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pymatching

from decoder_metrics import logical_error_counts, wilson
from run_author_neural import make_model, save_json


# Columns are ordered by d=3,5,7,9 (Table 9), or p=.005,.004,.003,.002,.001 (Table 19).
TABLE9 = {
    "cnn": (145801, 487497, 8844305, 32463505),
    "tcn": (103297, 103297, 411393, 411393),
    "transformer": (219585, 219585, 871297, 871297),
}
TABLE19 = {
    5: ((1.42, .01), (.76, .02), (.32, .00), (.10, .00), (.01, .00)),
    7: ((.99, .03), (.43, .03), (.14, .00), (.03, .00), (.00, .00)),
}
BUDGET = ((.005, 50_000), (.004, 50_000), (.003, 200_000), (.002, 500_000), (.001, 5_000_000))
CHUNK = 10_000


def parameter_counts(author):
    rows = []
    for index, d in enumerate((3, 5, 7, 9)):
        circuit = author.make_surface_code_circuit(d, d, .005)
        ratio = .5 if d < 7 else 1.
        for name, reference in TABLE9.items():
            model = make_model(author, name, circuit, None, d, d, ratio)
            observed = sum(p.numel() for p in model.parameters())
            row = dict(model=name, d=d, ratio=ratio, paper=reference[index],
                       observed=observed, delta=observed - reference[index])
            if name == "cnn":
                row["mapper_thw"] = [model.mapper.max_t, model.mapper.max_h, model.mapper.max_w]
                row["fc1_shape"] = list(model.fc1.weight.shape)
            rows.append(row)
    return rows


def decode(circuit, matching, shots, seed):
    sampler = circuit.compile_detector_sampler(seed=seed)
    errors = 0
    for start in range(0, shots, CHUNK):
        syndromes, truth = sampler.sample(min(CHUNK, shots - start), separate_observables=True)
        predicted = matching.decode_batch(syndromes)
        errors += logical_error_counts(predicted, truth)["errors"]
    return dict(seed=seed, shots=shots, errors=errors, ler_pct=100 * errors / shots)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Author repository checkout")
    parser.add_argument("--output", type=Path, required=True, help="New run directory")
    args = parser.parse_args()
    source = args.source.resolve()
    sys.path.insert(0, str(source))
    import qec_decoder as author

    if Path(author.__file__).resolve().parent != source / "qec_decoder":
        raise ValueError("Imported author code does not match --source")
    output = args.output
    output.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    run = dict(status="running", started_utc=datetime.now(timezone.utc).isoformat(),
               command=sys.argv, paper_reproduced=False, paper="arXiv:2605.12046v1",
               scope="Table 9 FP32 and Table 19 MWPM only", chunk_shots=CHUNK,
               source_commit=subprocess.check_output(["git", "-C", source, "rev-parse", "HEAD"], text=True).strip(),
               source_sha256={f.name: hashlib.sha256(f.read_bytes()).hexdigest()
                              for f in sorted((source / "qec_decoder").glob("*.py"))},
               runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               python=platform.python_version(), platform=platform.platform(),
               versions={k: importlib.metadata.version(k) for k in
                         ("torch", "numpy", "scipy", "stim", "pymatching", "brevitas")})
    save_json(output / "run.json", run)
    counts = parameter_counts(author)
    save_json(output / "table9.json", counts)
    rows = []
    for d, reference in TABLE19.items():
        for index, (p, shots) in enumerate(BUDGET):
            circuit = author.make_surface_code_circuit(d, d, p)
            matching = pymatching.Matching.from_detector_error_model(
                circuit.detector_error_model(decompose_errors=True))
            replicates = [decode(circuit, matching, shots, 2026121100 + 100 * d + 3 * index + k)
                          for k in range(3)]
            rates = [sample["ler_pct"] for sample in replicates]
            errors = sum(sample["errors"] for sample in replicates)
            paper, paper_sd = reference[index]
            row = dict(d=d, p=p, repeats=replicates, paper_pct=paper, paper_sd_pp=paper_sd,
                       mean_pct=statistics.mean(rates), sample_sd_pp=statistics.stdev(rates),
                       delta_pp=statistics.mean(rates) - paper, pooled_errors=errors,
                       pooled_wilson95_pct=[100 * x for x in wilson(errors, shots * 3)])
            rows.append(row)
            save_json(output / "table19.json", rows)
            print(f"d={d} p={p} errors={errors}/{3 * shots} LER={row['mean_pct']:.5f}%", flush=True)
    metrics = dict(total_shots=sum(rep["shots"] for row in rows for rep in row["repeats"]),
                   table19_rows=len(rows), max_abs_delta_pp=max(abs(row["delta_pp"]) for row in rows),
                   table9_exact=sum(row["delta"] == 0 for row in counts), table9_rows=len(counts))
    save_json(output / "metrics.json", metrics)
    run.update(status="passed", exit_code=0, finished_utc=datetime.now(timezone.utc).isoformat(),
               elapsed_seconds=round(time.monotonic() - start, 3))
    save_json(output / "run.json", run)


if __name__ == "__main__":
    main()
