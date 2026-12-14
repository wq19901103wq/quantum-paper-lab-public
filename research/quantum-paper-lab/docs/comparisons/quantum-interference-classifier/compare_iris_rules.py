"""Compare the Table II interpretations of arXiv:1703.10793v2 on paired Iris splits."""

import argparse
import json
from pathlib import Path

import numpy as np

from simulate import SEED, SPLITS, features, iris_pairs, partitions


def compare(vectors, stratified):
    # Use squared distances for Eq. (1) and squared sums for the circuit.
    distance_sq = np.sum((vectors[:, None] - vectors[None, :]) ** 2, axis=2)
    sum_sq = np.sum((vectors[:, None] + vectors[None, :]) ** 2, axis=2)
    np.testing.assert_allclose(sum_sq + distance_sq, 4, atol=1e-12, rtol=0)
    labels = np.where(np.arange(len(vectors)) < 50, -1, 1)
    errors = {"circuit": [], "equation_1": []}
    accepts, balanced_splits, disagreements = [], 0, 0
    for train, test in partitions(stratified):
        m = len(train)
        index = np.ix_(test, train)
        joint = sum_sq[index] / (4 * m)
        circuit_score = (joint * labels[train]).sum(axis=1)
        eq1_score = ((1 - distance_sq[index] / (4 * m)) * labels[train]).sum(axis=1)
        label_sum = labels[train].sum()
        np.testing.assert_allclose(eq1_score, circuit_score + (1 - 1 / m) * label_sum,
                                   rtol=0, atol=1e-12)
        if np.min(np.abs(circuit_score)) < 1e-12 or np.min(np.abs(eq1_score)) < 1e-12:
            raise ValueError("Handle tied scores explicitly before comparing predictions")
        circuit_pred, eq1_pred = np.sign(circuit_score), np.sign(eq1_score)
        if label_sum == 0:
            balanced_splits += 1
            np.testing.assert_array_equal(circuit_pred, eq1_pred)
        elif not np.all(eq1_pred == np.sign(label_sum)):
            raise ValueError("Eq. (1) must choose the majority for unbalanced unit-vector inputs")
        disagreements += int(np.count_nonzero(circuit_pred != eq1_pred))
        for key, pred in [("circuit", circuit_pred), ("equation_1", eq1_pred)]:
            errors[key].append(int(np.count_nonzero(pred != labels[test])))
        accepts.append(float(joint.sum(axis=1).mean()))

    metrics = {}
    for key, wrong in errors.items():
        rates = np.array(wrong) / 20
        metrics[key] = {"total_wrong": sum(wrong), "mean_test_error": float(rates.mean()),
                        "variance_test_error": float(rates.var())}
    metrics["circuit"]["mean_p_acc"] = float(np.mean(accepts))
    return {"predictions": 20 * SPLITS, "balanced_splits": balanced_splits,
            "different_predictions": disagreements, **metrics}


def always_wrong_when_held_out(vectors, test_counts):
    """Maximize each held-out query's true-class margin over all 40+40 training sets."""
    gram = np.einsum("ik,jk->ij", vectors, vectors)
    labels = np.arange(len(vectors)) >= 50
    witnesses = []
    for i, row in enumerate(gram):
        own = (labels == labels[i]) & (np.arange(len(vectors)) != i)
        other = labels != labels[i]
        # In a balanced training set the constant terms in the margin cancel.
        best_margin = (np.sort(row[own])[-40:].sum() - np.sort(row[other])[:40].sum()) / 160
        if best_margin < -1e-12:
            # The ordered subset starts at UCI row 51 (one-based).
            witnesses.append({"iris_data_row": 51 + i, "max_true_minus_other_joint": float(best_margin),
                              "stratified_test_appearances": int(test_counts[i])})
    return witnesses


def run(iris_zip):
    points = iris_pairs(iris_zip)["iris_23"]
    encoded = features(points, False)
    copies = (encoded[:, :, None] * encoded[:, None, :]).reshape(len(points), -1)
    copy_inner = np.einsum("ik,jk->ij", copies, copies)
    single_inner = np.einsum("ik,jk->ij", encoded, encoded)
    np.testing.assert_allclose(copy_inner, single_inner ** 2, rtol=0, atol=1e-12)
    test_counts = np.bincount(np.concatenate([test for _, test in partitions(True)]), minlength=len(points))
    result = {"seed": SEED, "splits_per_setting": SPLITS, "training_size": 80, "test_size": 20}
    for key, vectors in [("unmapped", encoded), ("map_then_standardize", features(points, True)),
                         ("copy_encoded_state", copies)]:
        result[key] = {name: compare(vectors, stratified)
                       for name, stratified in [("random", False), ("stratified", True)]}
        result[key]["always_wrong_if_held_out_in_40_40"] = always_wrong_when_held_out(vectors, test_counts)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iris_zip", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(run(args.iris_zip), indent=2, allow_nan=False) + "\n")
