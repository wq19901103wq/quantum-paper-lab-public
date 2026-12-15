"""Keep the full physical TCd3 circuit when reading only Z detectors."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from collections import Counter

import numpy as np
import stim

from graphqec_color import DATA
from sample_graphqec_color import COMMIT, digest, install, sample
from sample_graphqec_versions import evaluate


def fill_idles(circuit):
    """Only change idle lists within CX layers. Keep SPAM and readout unchanged."""
    output = stim.Circuit()
    all_ids = set(range(circuit.num_qubits))
    missing, active = Counter(), set()
    for op in circuit.flattened():
        if op.name == "CX":
            active.update(t.value for t in op.targets_copy())
        if op.name == "DEPOLARIZE1" and active:
            idle = all_ids - active
            recorded = {t.value for t in op.targets_copy()}
            if not recorded <= idle:
                raise ValueError("noise applied to an active qubit")
            missing.update(idle - recorded)
            output.append("DEPOLARIZE1", sorted(idle), op.gate_args_copy())
            active.clear()
        else:
            if op.name == "TICK" and active:
                raise ValueError("layer without idle instruction")
            output.append(op)
    return output, dict(sorted(missing.items()))


def project_z(circuit):
    # First and final checks are Z only. Two interior rounds are ZZZXXX.
    out = stim.Circuit()
    i = 0
    for op in circuit.flattened():
        if op.name == "DETECTOR":
            i += 1
            if i in (7, 8, 9, 13, 14, 15):
                continue
        out.append(op)
    if i != 18:
        raise ValueError("unexpected ZX geometry")
    return out


def point(row):
    from graphqec.qecc import get_code
    from sample_graphqec_color import decoder

    def circuit(b):
        code = get_code("TriangleColorCode", profile_name="[[7,1,3]]", check_basis=b)
        return code.get_syndrome_circuit(2, physical_error_rate=row["p"])

    original = circuit("Z")
    full = circuit("ZX")
    if digest(str(original.detector_error_model()).encode()) != row["dem_sha256"]:
        raise ValueError("original input mismatch")
    fixed, missing = fill_idles(original)
    if fixed != project_z(full):
        raise ValueError("physical circuit differs from Z projection of ZX")
    dem = fixed.detector_error_model()
    raw = evaluate(row, 3000, dem)
    pred = np.unpackbits(np.frombuffer(bytes.fromhex(raw["lookup"]), dtype=np.uint8))
    replay = sample(
        "BPOSD",
        dem,
        row["shots"],
        decoder("BPOSD", None, dem, None),
        pred.astype(np.int8),
    )
    print(row["p"], missing, replay["errors"], flush=True)
    return dict(**raw, missing=missing, **replay)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.upstream.resolve()
    git = ["git", "-C", str(root)]
    if subprocess.check_output(
        git + ["rev-parse", "HEAD"], text=True
    ).strip() != COMMIT or subprocess.check_output(
        git + ["status", "--porcelain", "--", "graphqec"]
    ):
        raise ValueError("expected unmodified upstream")
    sys.path.insert(0, str(root))
    install()
    rows = json.loads((DATA / "counts.json").read_text())["rows"]
    data = [
        point(r)
        for r in sorted(rows, key=lambda x: x["p"] != 0.005)
        if r["method"] == "BPOSD"
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
