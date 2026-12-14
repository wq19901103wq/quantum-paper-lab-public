"""Reproduce Tables I and II of arXiv:1703.10793v2. See README for inputs."""

import argparse
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from pypdf import PdfReader
from qiskit import qasm2
from qiskit.quantum_info import Statevector

SEED = 170310793
SHOTS = 8192
SPLITS = 1000
QASM_HASHES = [
    "f1068a38e92c1bfbf0a0bc3b1e105745024201f36adf03c1fe717ab7ef1bc20e",
    "db29c9a5b0aa78b7f2a0d65f0da3fc129a202be2896ba9e70399aff7942f543d",
]


def check_file(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Input differs from the archived source: {path}")


def table_one(qasm_dir):
    rows = []
    for index, fingerprint in enumerate(QASM_HASHES):
        path = qasm_dir / f"x{index}_class0_classification.qasm"
        check_file(path, fingerprint)
        circuit = qasm2.loads("OPENQASM 2.0;\n" + path.read_text())
        state = Statevector.from_instruction(circuit.remove_final_measurements(inplace=False))
        # Qiskit marginal index = ancilla + 2 * class (class is q2 after SWAP).
        prob = state.probabilities(qargs=[0, 2])
        counts = np.random.default_rng(SEED + index).multinomial(SHOTS, prob)
        exact_acc, accepted = prob[0] + prob[2], counts[0] + counts[2]
        if not np.isclose(prob.sum(), 1) or accepted == 0:
            raise ValueError("Invalid measurement distribution")
        rows.append({
            "input": path.name, "seed": SEED + index,
            "counts_by_ancilla_plus_twice_class": counts.tolist(),
            "exact": [exact_acc, prob[0] / exact_acc, prob[2] / exact_acc],
            "sampled": [accepted / SHOTS, counts[0] / accepted, counts[2] / accepted],
        })
    return rows


def circles_from_figure(path):
    check_file(path, "904c112cd9c8d65903de765aae962a47d25c1bda866924f35f79cc911bbc48cf")
    groups = PdfReader(path).pages[0]["/Resources"]["/XObject"]["/x6"]["/Resources"]["/XObject"]
    # Left-panel axis intersection in the same PDF coordinate frame (x22 and x23).
    origin = np.array([75.559, 77.176])
    points = []
    for key in ("/x27", "/x28"):  # outer circles, inner triangles
        boxes = re.findall(rb"([\d.]+) ([\d.]+) ([\d.]+) (-[\d.]+) re W n", groups[key].get_data())
        if len(boxes) != 50:
            raise ValueError(f"Expected 50 markers in {key}, found {len(boxes)}")
        bounds = np.array(boxes, dtype=float)
        points.extend(bounds[:, :2] + bounds[:, 2:] / 2 - origin)
    return np.array(points)


def features(data, quadratic):
    if quadratic:
        data = (data[:, :, None] * data[:, None, :]).reshape(len(data), -1)
    standardized = (data - data.mean(axis=0)) / data.std(axis=0)
    return standardized / np.linalg.norm(standardized, axis=1, keepdims=True)


def partitions(stratified):
    rng = np.random.default_rng(SEED)
    for _ in range(SPLITS):
        if stratified:
            first, second = rng.permutation(50), 50 + rng.permutation(50)
            yield np.r_[first[:40], second[:40]], np.r_[first[40:], second[40:]]
        else:
            permutation = rng.permutation(100)
            yield permutation[:80], permutation[80:]


def score(data, quadratic, stratified):
    vectors = features(data, quadratic)
    # Born weight of index m and accepted ancilla, up to 1/M.
    weights = (1 + np.einsum("ik,jk->ij", vectors, vectors)) / 2
    if not np.all(np.isfinite(weights)) or weights.min() < -1e-12 or weights.max() > 1 + 1e-12:
        raise ValueError("Invalid interference weights")
    errors, accepts = [], []
    for train, test in partitions(stratified):
        classes = np.array([train < 50, train >= 50], dtype=float).T
        joint = weights[np.ix_(test, train)] @ classes / len(train)
        errors.append(int(np.count_nonzero(joint.argmax(axis=1) != (test >= 50))))
        accepts.append(float(joint.sum(axis=1).mean()))
    rates = np.asarray(errors) / 20
    return {
        "error": float(rates.mean()), "variance": float(rates.var()), "p_acc": float(np.mean(accepts)),
        "total_wrong": sum(errors), "test_predictions": len(rates) * 20,
        "splits_by_number_wrong_0_to_20": np.bincount(errors, minlength=21).tolist(),
    }


def iris_pairs(iris_zip):
    check_file(iris_zip, "d11fe30213d36434a0879aab7cb00ce3c812eb7ba2495874438abff7b7b762e9")
    with ZipFile(iris_zip) as source:
        records = [row.split(",") for row in source.read("iris.data").decode().splitlines() if row]
    species = np.array([row[4] for row in records])
    data = np.array([row[:4] for row in records], dtype=float)
    names = ["Iris-setosa", "Iris-versicolor", "Iris-virginica"]
    pairs = {}
    for left, right in [(0, 1), (0, 2), (1, 2)]:
        pair = [data[species == names[i]] for i in (left, right)]
        if any(block.shape != (50, 4) for block in pair):
            raise ValueError("Unexpected Iris measurements")
        pairs[f"iris_{left+1}{right+1}"] = np.vstack(pair)
    return pairs


def table_two(iris_zip, circles):
    pairs = iris_pairs(iris_zip)
    pairs["circles"] = circles
    results = {}
    for name, points in pairs.items():
        for quadratic in ([False, True] if name in ("iris_23", "circles") else [False]):
            key = name + ("_quadratic" if quadratic else "")
            results[key] = {label: score(points, quadratic, stratified)
                            for label, stratified in [("random", False), ("stratified", True)]}
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("qasm_dir", "iris_zip", "fig4_pdf", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    circles = circles_from_figure(args.fig4_pdf)
    output = {"seed": SEED, "shots_per_circuit": SHOTS, "splits_per_task": SPLITS,
              "table_I": table_one(args.qasm_dir), "table_II": table_two(args.iris_zip, circles),
              "fig4_left_centers_relative_to_origin_pdf_units": circles.round(6).tolist()}
    args.output.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n")
