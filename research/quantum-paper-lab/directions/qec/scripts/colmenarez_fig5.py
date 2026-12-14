"""Resample Colmenarez et al. Fig. 5 using the published Stim circuits (Zenodo 18014961)."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import math
from pathlib import Path
import platform
import time
from zipfile import ZipFile

import numpy as np
import pymatching
import stim

from decoder_metrics import logical_error_counts, wilson

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / ".upstream/zenodo-18014961/surface_code_encodings.zip"
SHA = "c9f3d465ee495d51e403725b28a0dcfb68d2a085a57734a0dfd2b657c5a7bd25"
SCHEMES = {"measurement_encoding": "ME", "unitary_encoding_with_ancilla": "UEA",
           "unitary_encoding_without_ancilla": "UE"}
BATCH = 100_000


def inputs(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("Expected Zenodo 18014961 v1")
    with ZipFile(path) as z:
        items = {}
        for name in z.namelist():
            if "/noisy_circuits/" not in name or "/Z/" not in name or not name.endswith(".stim"):
                continue
            _, _, code, scheme, _, distance, file = name.split("/")
            layout = code.removesuffix("_surface_code")
            index = int(file.split("_noisy_p")[1].split("_")[0])
            key = (layout, SCHEMES[scheme], int(distance[1:]), index)
            if key in items:
                raise ValueError(key)
            items[key] = z.read(name).decode()
    expected = {(l, s, d, j) for l in ("rotated", "unrotated") for s in SCHEMES.values()
                for d in range(3, 12, 2) for j in range(15)}
    if items.keys() != expected:
        raise ValueError("Incomplete Z grid")
    return items


def inspect(c, index):
    """Count only entangling layers. Check whether moving late reset errors changes the DEM."""
    layers, active, pairs, checks = 0, set(), 0, 0
    probs = set()
    ops = [i for i in c if i.name != "QUBIT_COORDS"]
    for i in ops:
        if i.name == "TICK":
            active.clear()
        if i.name == "CX":
            targets = [t.value for t in i.targets_copy()]
            if active.intersection(targets) or len(set(targets)) != len(targets):
                raise ValueError("Qubit reused inside a CX layer")
            layers += int(not active)
            active.update(targets)
            pairs += len(targets) // 2
        if i.name == "MX":
            checks += len(i.targets_copy())
        if i.name in ("DEPOLARIZE2", "X_ERROR", "Z_ERROR"):
            probs.update(i.gate_args_copy())
    p, = probs
    if not math.isclose(p, 10**(-3 + index/7), rel_tol=5e-6) or c.num_observables != 1:
        raise ValueError((index, p))
    late = [i.name for i in ops[:5]] == ["RX", "R", "CX", "Z_ERROR", "X_ERROR"]
    if late:
        first = [t.value for t in ops[2].targets_copy()]
        controls, targets = set(first[::2]), set(first[1::2])
        for expected, forbidden, error in ((controls, targets, ops[3]), (targets, controls, ops[4])):
            actual = {t.value for t in error.targets_copy()}
            if not expected <= actual or forbidden & actual:
                raise ValueError("Noncommuting reset error")
        moved = stim.Circuit()
        for op in ops[:2] + ops[3:5] + [ops[2]] + ops[5:]:
            moved.append(op)
        if not c.detector_error_model().approx_equals(moved.detector_error_model(), atol=1e-12):
            raise ValueError("Moving reset noise changes the error model")
    return dict(cx=pairs, depth=layers, checks=checks, late_reset=late), p


def sample(job):
    key, text, seed = job
    layout, scheme, d, index = key
    c = stim.Circuit(text)
    structure, p = inspect(c, index)
    sampler = c.compile_detector_sampler(seed=seed)
    decoder = pymatching.Matching.from_detector_error_model(c.detector_error_model(decompose_errors=False))
    shots = 5_000_000 if index <= 7 else 1_000_000
    errors = 0
    for _ in range(shots // BATCH):
        events, flips = sampler.sample(BATCH, separate_observables=True)
        errors += logical_error_counts(decoder.decode_batch(events), flips)["errors"]
    return dict(layout=layout, scheme=scheme, d=d, index=index, p=p, seed=seed, shots=shots,
                errors=errors, pL=errors/shots, wilson95=wilson(errors, shots), **structure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=7)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    started = time.monotonic()
    data = inputs(args.archive)
    jobs = [(key, data[key], 20261213000+n) for n, key in enumerate(sorted(data))]
    for key, text, _ in jobs:
        inspect(stim.Circuit(text), key[-1])
    jobs.sort(key=lambda j: (j[0][2], j[0][3]), reverse=True)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    rows = []
    with args.output.with_name("counts.jsonl").open("x") as log, ProcessPoolExecutor(args.workers) as pool:
        for row in pool.map(sample, jobs):
            print(json.dumps(row), file=log, flush=True)
            rows.append(row)
            if len(rows) % 30 == 0:
                print(len(rows), round(time.monotonic()-started, 1), flush=True)
    result = dict(archive_sha256=SHA, batch=BATCH, workers=args.workers, python=platform.python_version(),
                  machine=platform.machine(), numpy=np.__version__, stim=stim.__version__,
                  pymatching=pymatching.__version__, elapsed_seconds=time.monotonic()-started,
                  shots=sum(r["shots"] for r in rows), points=rows)
    with args.output.open("x") as f:
        json.dump(result, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
