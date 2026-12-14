"""Ideal statevector replay of the two archived Schuld--Fingerhuth--Petruccione circuits."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re

import numpy as np

PAPER = [[0.729, 0.629, 0.371], [0.913, 0.547, 0.453]]
METRICS = ["p_acc", "p_class0_given_acc", "p_class1_given_acc"]
SINGLE = {
    "h": np.array([[1, 1], [1, -1]]) / math.sqrt(2),
    "t": np.diag([1, np.exp(1j * math.pi / 4)]),
    "tdg": np.diag([1, np.exp(-1j * math.pi / 4)]),
    "x": np.array([[0, 1], [1, 0]]),
    "s": np.diag([1, 1j])
}


def rotate(theta):
    c, s = math.cos(theta / 2), math.sin(theta / 2)
    return np.array([[c, -s], [s, c]])


def replay(source):
    state = None
    angles = []
    for line in source.splitlines():
        line = line.partition("//")[0].strip().rstrip(";")
        if not line or line.startswith(("include ", "barrier ", "creg ", "measure ")):
            continue
        if line.startswith("qreg "):
            qbits = int(re.fullmatch(r"qreg q\[(\d+)\]", line)[1])
            state = np.zeros(2 ** qbits, dtype=complex)
            state[0] = 1
            continue
        op, operands = line.split(" ")
        qubits = [int(x) for x in re.findall(r"q\[(\d+)\]", operands)]
        if op.startswith("u3"):
            numerator, denominator = re.fullmatch(r"u3\(([-\d.]+)/(\d+),0,0\)", op).groups()
            angle = float(numerator) / int(denominator)
            angles.append(angle)
            matrix = rotate(angle)
        elif op == "cx":
            matrix = SINGLE["x"]
        else:
            matrix = SINGLE[op]
        target_mask = 1 << qubits[-1]
        for i in range(len(state)):
            if i & target_mask or (op == "cx" and not i & (1 << qubits[0])):
                continue
            indices = [i, i | target_mask]
            state[indices] = matrix @ state[indices]
    probabilities = np.abs(state) ** 2
    assert abs(sum(probabilities) - 1) < 1e-13
    # QASM uses q0 for ancilla and q2 for class after the SWAP.
    joint = [sum(p for i, p in enumerate(probabilities) if i % 2 == 0 and (i >> 2) % 2 == cls)
             for cls in (0, 1)]
    return [sum(joint), *(j / sum(joint) for j in joint)], angles


def analytical(test, train1):
    training = np.array([[0, 1], train1])
    joint = np.sum((test + training) ** 2, axis=1) / 8
    return np.array([sum(joint), *(joint / sum(joint))])


def normalize(x):
    return np.array(x) / np.linalg.norm(x)


def run(author):
    results = []
    for idx, paper in enumerate(PAPER):
        path = author / "old_qasm_files" / f"x{idx}_class0_classification.qasm"
        actual, angles = replay(path.read_text())
        theta_test = 2 * abs(angles[0])
        theta_train1 = 4 * abs(angles[2])
        test = rotate(theta_test)[:, 0]
        train1 = rotate(theta_train1)[:, 0]
        expected = analytical(test, train1)
        assert np.allclose(expected, actual, rtol=0, atol=1e-14)
        rounded_test = [[-0.549, 0.836], [0.053, 0.999]][idx]
        from_printed_vectors = analytical(normalize(rounded_test), normalize([0.789, 0.615]))
        results.append(dict(
            iris_sample=[28,36][idx],
            qasm=path.name,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            radians={"test": theta_test, "train1": theta_train1},
            actual_test=test.tolist(), actual_train=[[0, 1], train1.tolist()],
            analytical_cross_check=expected.tolist(),
            normalized_printed_vector_diagnostic=from_printed_vectors.tolist(),
            metrics={name: {"paper": ref, "statevector": value, "delta": value-ref,
                             "rounded": f"{value:.3f}", "match": f"{value:.3f}" == f"{ref:.3f}"}
                     for name, ref, value in zip(METRICS, paper, actual)}
        ))
    return results


if __name__ == "__main__":
    args = argparse.ArgumentParser(__doc__)
    args.add_argument("author", type=Path)
    args.add_argument("output", type=Path)
    cfg = args.parse_args()
    numbers = run(cfg.author)
    cfg.output.write_text(json.dumps(numbers, indent=2) + "\n")
    for row in numbers:
        print("Iris", row["iris_sample"])
        for metric, result in row["metrics"].items():
            print(f"{metric:20} {result['paper']:.3f} {result['statevector']:.12f}"
                  f" {result['delta']:+.12f} {result['rounded']} {result['match']}")
