"""QKeras 1--8 bit quantization of the SNAP qudit MLP (arXiv:2506.03323v1 Sec. 2.3.1).

Evaluates both post-training quantization (PTQ) of the fine-tuned 48-12-24
Pareto MLP (1,796 parameters, close to the paper's 1,608-parameter KD model)
and pre-training quantization (QAT) with QKeras quantized_bits(k, 0) on
weights and biases, and quantized_relu on hidden activations. QKeras inference outputs are propagated
through the exact 15-dimensional closed system (five 3x3 blocks) and compared
with the paper's reported 1e-2 mean-infidelity boundary for bits 1--3 vs 4--8.
"""
import argparse
import hashlib
import json
import os
import platform
import resource
import sys
import time
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
os.environ.setdefault("TF_USE_LEGACY_KERAS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("TF_NUM_INTRAOP_THREADS", "2")
os.environ.setdefault("TF_NUM_INTEROP_THREADS", "2")

import numpy as np
from scipy.interpolate import BSpline

try:
    import tensorflow as tf
    from tensorflow import keras
    from qkeras import QActivation, QDense, quantized_bits, quantized_relu
except ImportError:  # Allows propagator tests without the optional QKeras environment.
    tf = keras = QActivation = QDense = quantized_bits = quantized_relu = None


def snap_operators(duration=.290, segments=512, chi_mhz=5., xi_mhz=200.):
    """Same local open quadratic B-spline knots and 5x3 blocks as qudit_snap.py."""
    degree, coefficients = 2, 16
    knots = np.r_[np.zeros(degree + 1),
                  np.linspace(0., duration, coefficients - degree + 1)[1:-1],
                  np.full(degree + 1, duration)]
    t = (np.arange(segments) + .5) * duration / segments
    basis = BSpline.design_matrix(t, knots, degree).toarray()
    b = np.diag(np.sqrt([1., 2.]), 1).astype(complex)
    occ = np.arange(3)
    diagonal = -chi_mhz * np.arange(5)[:, None] * occ[None, :] \
        - xi_mhz * occ[None, :] * (occ[None, :] - 1)
    h0 = np.array([np.diag(row) for row in diagonal]) * (2 * np.pi)
    return basis, h0, b + b.conj().T, 1j * (b - b.conj().T), duration / segments


def evaluate_coefficients(coefficients, angles, operators, batch_size=250):
    """Exact midpoint exponentials; transmon leakage is kept, never renormalized."""
    basis, h0, hx, hy, dt = operators
    infidelities, leakages = [], []
    for start in range(0, len(angles), batch_size):
        theta = coefficients[start:start + batch_size]
        alpha = angles[start:start + batch_size]
        iq = basis @ theta.reshape(-1, 2, 16).transpose(0, 2, 1)
        state = np.broadcast_to(np.eye(3, dtype=complex),
                                (len(theta), 5, 3, 3)).copy()
        for step_index in range(basis.shape[0]):
            h = (h0[None] + iq[:, step_index, 0, None, None, None] * hx[None]
                 + iq[:, step_index, 1, None, None, None] * hy[None])
            values, vectors = np.linalg.eigh(dt * h)
            step = (vectors * np.exp(-1j * values)[..., None, :]) @ vectors.conj().swapaxes(-1, -2)
            state = step @ state
        logical = state[:, :, 0, 0]
        target = np.exp(1j * alpha[:, None] * (np.arange(5) == 1))
        overlap = np.abs(np.einsum('ni,ni->n', target.conj(), logical)) / 5
        infidelities.append(1 - overlap ** 2)
        leakages.append(1 - np.mean(np.abs(logical) ** 2, axis=1))
    return np.concatenate(infidelities), np.concatenate(leakages)


def build_qat_model(widths, bits, weights=None, biases=None, *, legacy_signed=False, extra_sign=False):
    """QKeras Sequential model with integer_bits=0 on all weights, biases and ReLUs."""
    signed_bits = bits + int(extra_sign)
    activation = quantized_bits if legacy_signed else quantized_relu
    layers, dense_layers = [], []
    for i, width in enumerate(widths):
        kwargs = {"input_shape": (1,)} if i == 0 else {}
        dense = QDense(width, kernel_quantizer=quantized_bits(signed_bits, 0),
                       bias_quantizer=quantized_bits(signed_bits, 0), **kwargs)
        layers.extend([dense, QActivation(activation(bits, 0))])
        dense_layers.append(dense)
    output = QDense(32, kernel_quantizer=quantized_bits(signed_bits, 0),
                    bias_quantizer=quantized_bits(signed_bits, 0))
    layers.append(output)
    dense_layers.append(output)
    model = keras.Sequential(layers)
    if weights is not None:
        for dense, kernel, bias in zip(dense_layers, weights, biases):
            dense.set_weights([kernel, bias])
    return model, dense_layers


def evaluate_model(model, split_angles, center, scale, operators):
    x = (split_angles / np.pi)[:, None].astype(np.float32)
    coeff = model.predict(x, batch_size=512, verbose=0).astype(np.float64) * scale + center
    infidelity, leakage = evaluate_coefficients(coeff, split_angles, operators)
    return {"mean_infidelity": float(infidelity.mean()),
            "max_infidelity": float(infidelity.max()),
            "mean_ancilla_leakage": float(leakage.mean()),
            "paper_mean_below_1e-2": bool(infidelity.mean() < 1e-2)}, coeff


def main():
    if tf is None:
        raise SystemExit("QKeras and TensorFlow are required; use the isolated qkeras environment.")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", type=Path, required=True, help="Archived 10,000-label dataset.npz")
    ap.add_argument("--weights", type=Path, required=True, help="Exported fine-tuned JAX MLP weights")
    ap.add_argument("--widths", type=int, nargs="+", default=[48, 12, 24])
    ap.add_argument("--bits", type=int, nargs="+", default=list(range(1, 9)))
    ap.add_argument("--epochs", type=int, default=50)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--seed", type=int, default=20261102)
    ap.add_argument("--holdout", type=int, default=1000)
    ap.add_argument("--holdout-seed", type=int, default=20261216)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--legacy-signed", action="store_true",
                    help="Replay the historical signed activation instead of quantized ReLU.")
    args = ap.parse_args()
    if args.output.exists():
        ap.error("output must not exist")
    args.output.mkdir(parents=True)
    started = time.perf_counter()
    run = {"status": "running", "paper_reproduced": False, "command": sys.argv,
           "experiment": {"id": "control-qudit-snap-quantize", "direction": "control",
                          "script": "scripts/qudit_snap_quantize.py", "environment": ".deps/qkeras-venv"},
           "versions": {"python": platform.python_version(), "tensorflow": tf.__version__,
                        "numpy": np.__version__, "qkeras": "0.9.0"},
           "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (args.output / "run.json").write_text(json.dumps(run, indent=2) + "\n")

    data = np.load(args.data)
    angles, smoothed = data["angles"], data["smoothed"]
    train_idx, dev_idx, test_idx = data["train"], data["dev"], data["test"]
    saved = np.load(args.weights)
    n_layers = len(args.widths) + 1
    weights = [saved[f"w{i}"] for i in range(0, 2 * n_layers, 2)]
    biases = [saved[f"w{i}"] for i in range(1, 2 * n_layers, 2)]
    center, scale = saved["center"], saved["scale"]
    holdout_angles = np.random.default_rng(args.holdout_seed).uniform(-np.pi, np.pi, args.holdout)
    operators = snap_operators()
    x_train = (angles[train_idx] / np.pi)[:, None].astype(np.float32)
    x_dev = (angles[dev_idx] / np.pi)[:, None].astype(np.float32)
    y_train = ((smoothed[train_idx] - center) / scale).astype(np.float32)
    y_dev = ((smoothed[dev_idx] - center) / scale).astype(np.float32)

    results = []
    for bits in args.bits:
        tf.keras.utils.set_random_seed(args.seed + bits)
        ptq_model, _ = build_qat_model(args.widths, bits, weights, biases, legacy_signed=args.legacy_signed)
        ptq_test, _ = evaluate_model(ptq_model, angles[test_idx], center, scale, operators)
        ptq_holdout, _ = evaluate_model(ptq_model, holdout_angles, center, scale, operators)

        model, dense_layers = build_qat_model(args.widths, bits, weights, biases, legacy_signed=args.legacy_signed)
        model.compile(optimizer=keras.optimizers.legacy.Adam(1e-3), loss="mse")
        history = model.fit(x_train, y_train, validation_data=(x_dev, y_dev),
                            epochs=args.epochs, batch_size=args.batch, verbose=0,
                            callbacks=[keras.callbacks.EarlyStopping(
                                monitor="val_loss", patience=8, restore_best_weights=True)])
        qat_test, test_coeff = evaluate_model(model, angles[test_idx], center, scale, operators)
        qat_holdout, holdout_coeff = evaluate_model(model, holdout_angles, center, scale, operators)
        row = {"bits": bits, "best_epoch": int(np.argmin(history.history["val_loss"]) + 1),
               "best_dev_mse": float(min(history.history["val_loss"])),
               "ptq": {"test": ptq_test, "holdout": ptq_holdout},
               "qat": {"test": qat_test, "holdout": qat_holdout}}
        results.append(row)
        np.savez(args.output / f"qat-{bits}bit-holdout.npz", angles=holdout_angles,
                 coefficients=holdout_coeff, infidelity=qat_holdout["mean_infidelity"])
        print(json.dumps({"bits": bits, "ptq_test_mean": ptq_test["mean_infidelity"],
                          "qat_test_mean": qat_test["mean_infidelity"],
                          "qat_holdout_mean": qat_holdout["mean_infidelity"]}), flush=True)

    metrics = {"scope": "QKeras PTQ and QAT of fine-tuned local MLP",
               "activation": "signed" if args.legacy_signed else "quantized_relu",
               "paper_reference": "arXiv:2506.03323v1 Sec. 2.3.1, Figs. 15-17: bits 1-3 mean >1e-2, bits 4-8 mean <1e-2",
               "local_differences": [
                   "Local regenerated labels and spline knots; original labels and random-3 KD weights unavailable.",
                   "QAT starts from the 10-round fine-tuned local Pareto MLP (1,796 params) rather than author's random 3 KD model.",
                   "Evaluation uses the exact 15D closed-system propagator without HLS4ML rounding."],
               "epochs": args.epochs, "seed": args.seed, "results": results,
               "seconds": time.perf_counter() - started,
               "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    (args.output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    lines = ["bits,ptq_test_mean_infidelity,qat_test_mean_infidelity,qat_test_max_infidelity,"
             "qat_holdout_mean_infidelity,qat_holdout_max_infidelity,ptq_paper_threshold_met,qat_paper_threshold_met"]
    for row in results:
        pt, qt, qh = row["ptq"]["test"], row["qat"]["test"], row["qat"]["holdout"]
        lines.append(f"{row['bits']},{pt['mean_infidelity']:.8g},{qt['mean_infidelity']:.8g},{qt['max_infidelity']:.8g},"
                     f"{qh['mean_infidelity']:.8g},{qh['max_infidelity']:.8g},"
                     f"{pt['paper_mean_below_1e-2']},{qt['paper_mean_below_1e-2']}")
    (args.output / "comparison.csv").write_text("\n".join(lines) + "\n")
    run.update(status="passed", exit_code=0, seconds=metrics["seconds"])
    (args.output / "run.json").write_text(json.dumps(run, indent=2) + "\n")


if __name__ == "__main__":
    main()
