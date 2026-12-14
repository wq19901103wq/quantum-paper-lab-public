"""Recheck every scored block and compare Table 1's oracle-prior MWPM."""
import argparse
import functools
import json
from pathlib import Path

import cmda_drift as drift

PAPER = dict(gradual_moderate=1.31, gradual_severe=2.38, sudden_moderate=1.77,
             sudden_severe=3.14, heterogeneous=1.09)


def verify(folder):
    data = json.loads((folder / "metrics.json").read_text())
    circuit = drift.DEFAULT_CIRCUIT.read_text()
    qubits = drift.physical_qubits(circuit)
    fixed, _ = drift._build_matcher(circuit)
    oracle = functools.lru_cache(maxsize=512)(drift._build_matcher)
    results = {}
    for name, paper in PAPER.items():
        records = data["conditions"][name]["records"]
        if [r["seed"] for r in records] != list(range(10)):
            raise ValueError("Requires ten archived seeds")
        counts = []
        for record in records:
            seed = record["seed"]
            schedule = drift.build_sudden_schedule(seed, 320, qubits)
            scalers = drift.build_block_scalers(name, seed, 20, 300, qubits, schedule)
            fixed_errors, current_errors = [], []
            for b in range(20, 320):
                scaled = drift.scale_circuit(circuit, scalers[b])
                matcher, _ = oracle(scaled)
                obs = drift._sample_block(scaled, drift.block_seed(seed, b), 100)
                fixed_errors.append(drift._decode_block(fixed, *obs))
                current_errors.append(drift._decode_block(matcher, *obs))
            if fixed_errors != record["block_errors"]:
                raise ValueError(f"Stationary-prior counts changed at {name} seed {seed}")
            counts.append(sum(current_errors))
        summary = drift.summarize_rates([e / 300 for e in counts], paper, 0., errors_per_seed=counts)
        results[name] = dict(paper_percent=paper, errors_by_seed=counts, summary=summary,
                             saved_errors=sum(r["logical_errors"] for r in records) - sum(counts))
    output = dict(paper_reproduced=False, model="Per-block circuit MWPM, known drift",
                  fixed_blocks_verified=len(PAPER)*10*300, results=results)
    (folder / "oracle.json").write_text(json.dumps(output, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="fresh cmda_drift.py result directory")
    verify(parser.parse_args().folder)
