"""Evaluate the complete TCd3 Z-syndrome distribution, without Monte Carlo error."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

from sample_graphqec_color import COMMIT, decoder, digest, install, sample


def distribution(bits, mechanisms):
    probs = np.zeros(1 << bits)
    probs[0] = 1.
    indices = np.arange(len(probs))
    for mask, p in mechanisms:
        if not 0 <= mask < len(probs) or not 0 <= p <= 1:
            raise ValueError("invalid error mechanism")
        probs = (1-p)*probs + p*probs[indices ^ mask]
    if abs(probs.sum()-1) > 1e-11 or probs.min() < 0:
        raise ArithmeticError("invalid probability mass")
    return probs


def point(row):
    from graphqec.qecc import get_code
    code = get_code("TriangleColorCode", profile_name="[[7,1,3]]", check_basis="Z")
    dem = code.get_dem(2, physical_error_rate=row["p"])
    d = dem.num_detectors
    if (d, dem.num_observables) != (12, 1):
        raise ValueError("unexpected DEM dimensions")
    mechanisms = []
    for op in dem.flattened():
        if op.type != "error":
            continue
        mask = 0
        for t in op.targets_copy():
            if t.is_relative_detector_id():
                mask ^= 1 << t.val
            elif t.is_logical_observable_id():
                mask ^= 1 << (d+t.val)
            elif not t.is_separator():
                raise ValueError(t)
        mechanisms.append((mask, op.args_copy()[0]))
    table = distribution(d+1, mechanisms).reshape(2, -1)
    ids = np.arange(1 << d)
    syndromes = ((ids[:, None] >> np.arange(d)) & 1).astype(bool)
    decode = decoder("BPOSD", code, dem, None)
    predictions = decode(syndromes)[:, 0].astype(np.int8)
    replay = sample("BPOSD", dem, row["shots"], decode, predictions.copy())
    if replay["new"] or any(row[k] != v for k, v in replay.items() if k != "new"):
        raise ValueError("inconsistent sampled predictions")
    q = table[1-predictions, ids].sum()
    print(row["p"], q, flush=True)
    return dict(p=row["p"], probability=float(q), normalization=float(table.sum()),
                mechanisms=len(mechanisms), distinct_masks=len(set(m for m, p in mechanisms)),
                lookup_sha256=digest(predictions.tobytes()), replay_sha256=replay["predictions_sha256"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("upstream", "counts", "output"):
        parser.add_argument("--"+arg, type=Path, required=True)
    args = parser.parse_args()
    root = args.upstream.resolve()
    if subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip() != COMMIT:
        raise ValueError("wrong checkout")
    rows = json.loads(args.counts.read_text())["rows"]
    sys.path.insert(0, str(root))
    install()
    results = [point(r) for r in rows if r["method"] == "BPOSD"]
    args.output.write_text(json.dumps(results, indent=2)+"\n")


if __name__ == "__main__":
    main()
