"""Schuld, Sweke & Meyer (2008.08605v2). Exact, batched PennyLane circuits."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from itertools import product
from pathlib import Path

import numpy as np
import pennylane as qml
from pennylane import numpy as qnp

OUT = Path(__file__).resolve().parents[1] / "results/schuld-encoding-20261227"
ROWS = ("none", "A1", "A5", "B1", "B5")
F3 = ("match", "scale", "degree")
F4 = ("S1", "S3", "S5", "P3", "P5")
SEEDS = range(42, 47)


def save(path, header, rows):
    with path.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header.split())
        w.writerows(rows)


def target(x, degree, frequency=1, sign=-1):
    phase = np.arange(1, degree+1)[:, None] * frequency * x
    series = (np.cos(phase) + sign*np.sin(phase)).sum(axis=0)
    return 0.1*series if degree == 5 else 0.1+0.3*series


def model(kind, r, layers=3, scale=1):
    wires = range(1 if kind == "S" else r)
    shape = {"S": (r+1, 3), "A": (2, layers, r, 3), "B": (2, layers, r), "none": (0,)}[kind]

    def block(w):
        if kind == "A":
            qml.StronglyEntanglingLayers(w, wires=wires)
        else:
            qml.BasicEntanglerLayers(w, wires=wires)

    @qml.qnode(qml.device("default.qubit", wires=wires), interface="autograd", diff_method="backprop")
    def circuit(w, x):
        if kind == "S":
            for j in range(r):
                qml.Rot(*w[j], wires=0)
                qml.RX(scale*x, wires=0)
            qml.Rot(*w[-1], wires=0)
        else:
            if kind != "none":
                block(w[0])
            for j in wires:
                qml.RX(x, wires=j)
            if kind != "none":
                block(w[1])
        return qml.expval(qml.PauliZ(0))

    return circuit, shape


def spectrum(circuit, w, size):
    grid = np.arange(size)*(2*np.pi/size)
    return np.fft.rfft(np.asarray(circuit(w, grid)))/size


class Adam2020(qml.AdamOptimizer):
    """PennyLane v0.11 initialized the moments with g and g² on the first update."""
    def _update_accumulation(self, index, grad):
        if self.t == 1:
            self.fm[index], self.sm[index] = grad, grad**2
        else:
            super()._update_accumulation(index, grad)


def train(job):
    arm, panel, seed = job
    example = arm.startswith("demo")
    degree = (2 if panel == "degree" else 1) if panel in F3 else 5
    scale = 2 if panel == "scale" else 1
    r = 1 if panel in F3 else int(panel[1])
    x = np.linspace(-6, 6, 50 if panel in F3 and not example else 70)
    y = target(x, degree, 2, 1) if arm == "caption" else target(x, degree)
    circuit, shape = model("A" if panel.startswith("P") else "S", r, scale=scale)
    random = np.random.RandomState(seed)
    w = qnp.array(2*np.pi*random.random_sample(shape), requires_grad=True)
    optimizer = (qml.AdamOptimizer if arm in ("demo40", "modern") else Adam2020)(0.3, 0.9, 0.99, 1e-8)
    steps = 60 if example else (100 if panel in F3 else 200)
    history = []
    for step in range(steps+1):
        prediction = np.asarray(circuit(w, x))
        mse = np.mean((prediction-y)**2)
        history.append((*job, step, mse, mse/2))
        if step < steps:
            batch = random.randint(len(x), size=25)
            w = optimizer.step(lambda a: qnp.mean((circuit(a, x[batch])-y[batch])**2)/2, w)

    n = np.arange(1, r+1) * scale
    phase = x[:, None]*n
    basis = np.column_stack((np.ones_like(x), np.cos(phase), np.sin(phase)))
    residual = basis @ np.linalg.lstsq(basis, y, rcond=None)[0] - y
    c = abs(spectrum(circuit, w, 65))
    summary = (*job, steps, np.sqrt(history[60][4]), np.sqrt(mse),
               np.sqrt(np.mean(residual**2)), c[n[-1]], max(c[n[-1]+1:]))
    return history, [(*job, *p) for p in zip(x, y, prediction)], summary


def fit(out, workers):
    jobs = [("demo11", "match", 42), ("demo40", "match", 42)]
    for arm, panels in (("main", F3+F4), ("caption", F4)):
        jobs.extend(product([arm], panels, SEEDS))
    with ProcessPoolExecutor(workers) as pool:
        records = list(pool.map(train, jobs))
    for i, (name, fields) in enumerate([
        ("loss", "step mse half_mse"), ("curves", "x target prediction"),
        ("training", "steps rmse60 rmse lower_bound last_harmonic above_band")]):
        rows = [rec[i] for rec in records]
        save(out / (name+".csv"), "arm panel seed "+fields,
             rows if i == 2 else (row for group in rows for row in group))


def sample(out):
    random = np.random.RandomState(42)
    rows = []
    for label in ROWS:
        kind, layers = ("none", 0) if label == "none" else (label[0], int(label[1]))
        circuit, shape = model(kind, 4, layers)
        for sample_id in range(100):
            w = random.uniform(0, 2*np.pi, shape)
            c = spectrum(circuit, w, 11)
            dense = spectrum(circuit, w, 65)
            for k, z in enumerate(c):
                rows.append((label, sample_id, k, z.real, z.imag, abs(z-dense[k]), max(abs(dense[5:]))))
    save(out / "samples.csv", "row sample k real imag grid_error above_four", rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    fit(args.out, args.workers)
    sample(args.out)
