"""Compare the seven Zenodo 18014961 encoders with Lahiri Table I and the archived simulation."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

import stim

from lahiri_code_switch import resources
from lahiri_surface import corrections, encoder, fault_groups, ideal, layout, support, target


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "references/zenodo-18014961"
ARCHIVE = ROOT / "results/lahiri-surface-20261213-r3/metrics.json"
ARCHIVE_SHA256 = "1399bd84c712cba2150a132cd40c2c9167a5b716f4472fca80e50e51d8641c5f"
# Table I, v2 p. 6 (d=7 numbers from v1 p. 6). No silent2 entry for d=3.
FIELDS = ("available_ancillas", "used_ancillas", "detectors", "depth", "two_qubit_gates",
          "silent1", "silent2")
TABLE = {
    ("ME", 3): (8, 4, 0, 7, 12, 16),
    ("ME", 5): (24, 12, 0, 7, 40, 64, 19936),
    ("ME", 7): (48, 24, 0, 7, 84, 144, 107904),
    ("ME", 9): (80, 40, 0, 7, 144, 256, 345312),
    ("UEA", 5): (24, 12, 0, 18, 52, 64, 24864),
    ("UEA", 7): (48, 24, 0, 26, 108, 144, 132864),
    ("UEA", 9): (80, 40, 0, 34, 184, 256, 422560),
}


def preparation(circuit, d, method):
    """Read only the clean Z encoders. Check the destructive verification tail before separating it."""
    x, z = layout(d)
    n = d*d
    data = list(range(n))
    steps = [g for g in circuit if g.name not in ("QUBIT_COORDS", "TICK")]
    me = method == "ME"
    prefix = ["R", "RX"] if me else ["RX", "R"]
    suffix = (["MX", "R"] if me else []) + ["M"] + ["DETECTOR"]*len(z) + ["OBSERVABLE_INCLUDE"]
    middle = steps[2:-len(suffix)]
    if [g.name for g in steps] != prefix + ["CX"]*len(middle) + suffix:
        raise ValueError("Unexpected operation or preparation boundary")

    def qubits(gate):
        ts = gate.targets_copy()
        if gate.gate_args_copy() or any(not t.is_qubit_target or t.is_inverted_result_target for t in ts):
            raise ValueError(f"Expected plain qubits: {gate}")
        return [t.value for t in ts]

    def parity(gate):
        ts = gate.targets_copy()
        if any(not t.is_measurement_record_target or not -n <= t.value < 0 for t in ts):
            raise ValueError("Verification used a non-data record")
        return sorted(n + t.value for t in ts)

    m, *detectors, obs = steps[-len(z)-2:]
    if (qubits(m) != data or sorted(map(parity, detectors)) != sorted(map(support, z.values()))
            or obs.gate_args_copy() != [0] or parity(obs) != data):
        raise ValueError("Unexpected Z checks or logical observable")
    init = {g.name: qubits(g) for g in steps[:2]}
    reset, plus = init["R"], init["RX"]
    ops = [("H", q) for q in plus]
    for g in middle:
        qs = qubits(g)
        ops.extend(("CX", a, b) for a, b in zip(qs[::2], qs[1::2], strict=True))
    if me:
        mx, clear = map(qubits, steps[-len(suffix):][:2])
        if (sorted(reset) != data or sorted(plus) != sorted(x) or sorted(mx) != sorted(x)
                or sorted(clear) != sorted(x)):
            raise ValueError("Wrong initialization or MX wires")
        ops.extend(("H", a) for a in mx)
        ops.extend(("M", a) for a in mx)
    elif sorted(reset + plus) != list(range(2*n-1)):
        raise ValueError("Wrong UEA initialization")
    return ops


def wires(ops):
    """Ignore interleavings on disjoint wires, preserving CX direction and local ordering."""
    lines = defaultdict(list)
    for op in ops:
        for q in op[1:]:
            lines[q].append(op)
    return lines


def compare(method, d, archive):
    me = method == "ME"
    name = f"measurement_encoding_Z_L{d}.stim" if me else f"unitary_encoding_Z_L{d}_with_ancilla.stim"
    source = (SOURCE / name).read_bytes()
    circuit = stim.Circuit(source.decode())
    ops = preparation(circuit, d, method)
    n, total = d*d, 2*d*d-1
    x, z = layout(d)
    checks, units = target(n, x, z)
    key = f"ME-ancilla-3201-d{d}" if me else f"UEA-d{d}"
    old = archive[key]
    ref = encoder(d, x, z, "ME-ancilla" if me else "UEA", x_order=(3, 2, 0, 1))
    lines = wires(ops)
    if lines != wires([op for op in ref if op[0] != "Z_IF"]):
        raise ValueError(f"Wire mismatch: {name}")

    # Add a local Pauli frame, indexed by the actual MX order, not the layout order.
    mx = [a for gate, a, *_ in ops if gate == "M"]
    paths = corrections(x) if me else {}
    for q in range(n):
        controls = tuple(i for i, a in enumerate(mx) if q in paths[a])
        if controls:
            ops.append(("Z_IF", q, controls))
    flags, branches = ideal(ops, checks, z)
    explicit = resources(ops, n, total)
    explicit["detectors"] = len(flags)
    if branches != old["ideal_branches"] or any(v != old["metrics"][k] for k, v in explicit.items()):
        raise ValueError(f"Archived resource or branch mismatch: {key}")

    # Keep one group per location so the exclusion of same-location fault pairs is preserved.
    def signatures(gates):
        return Counter((kind, tuple(group)) for kind, group in
                       fault_groups(gates, total, units, flags, len(checks)-len(x)))

    groups = signatures(ops)
    faults = sum(len(group)*count for (_, group), count in groups.items())
    if groups != signatures(ref) or faults != old["single_faults"]:
        raise ValueError(f"Fault signatures changed: {key}")
    paper = dict(zip(FIELDS, TABLE[method, d]))
    metrics = resources(ops, n, total, conditional_layers=0)
    metrics["detectors"] = len(flags)
    metrics.update({k: v for k, v in old["metrics"].items() if k.startswith("silent")})
    result = dict(source=name, sha256=sha256(source).hexdigest(), archive_key=key,
                  source_ticks=circuit.num_ticks, matched_wires=len(lines),
                  matched_single_faults=faults, ideal_branches=branches, paper=paper, metrics=metrics,
                  delta={k: metrics[k]-v for k, v in paper.items()})
    if me:
        result.update(mx_order=mx, explicit_depth=explicit["depth"],
                      explicit_depth_delta=explicit["depth"]-paper["depth"])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    cached = ARCHIVE.read_bytes()
    if sha256(cached).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("Expected the original r3 simulation results")
    archive = json.loads(cached)
    results = dict(doi="10.5281/zenodo.18014961", archive=str(ARCHIVE.relative_to(ROOT)),
                   archive_sha256=ARCHIVE_SHA256, me_depth="software frame after MX",
                   rows={f"{m}-d{d}": compare(m, d, archive) for m, d in TABLE})
    args.output.write_text(json.dumps(results, indent=2) + "\n")
