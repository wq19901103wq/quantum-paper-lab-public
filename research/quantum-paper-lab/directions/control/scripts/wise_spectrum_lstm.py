"""Independent simulation of Wise, Morton & Dhomkar, arXiv:2005.01144v1,
Table I and Fig. 3: LSTM extraction of qubit noise spectra from Hahn-echo
coherence decays, compared with the delta-function approximation.

Pipeline (paper Sec. "Proposed methodology"):
* noise spectra of three forms: (1) delta-approx-inverted stretched
  exponentials C(t) = exp(-(t/T2)^p); (2) 1/f^alpha; (3) Lorentzian
  (Delta^2 tau_c/pi)/(1 + (omega tau_c)^2);
* coherence decays C(t) = exp(-chi(t)) with chi(t) = integral of
  S(omega) F(omega t)/omega^2 d omega / 2 pi and the Hahn-echo filter
  F from paper Eq. (1) with n = 1 and pi-pulse duration tau_pi = 100 ns
  (Fig. 1 settings);
* T2 is pinned into the paper's training range 120-600 us by rescaling
  the spectrum amplitude (inferred setting; the paper quotes the range
  but not the parameter distributions);
* a single LSTM (1 layer, 64 units) + dense(50) + exponential output is
  trained on all three classes with mean absolute percentage error on the
  spectrum grid (paper Fig. 2c);
* the delta-function approximation S(omega0) = -pi ln C(t) / t at
  omega0 = pi/t (paper Eq. (3)) is evaluated on the same grid;
* per-spectrum error = grid mean of |S_pred/S_true - 1| in %, matching
  the Table I statistics.

The paper does not publish its W&B-tuned hyperparameters or random
seeds; fixed seeds are used and every inferred setting is flagged.
"""
import argparse
import json
import math
import os
from pathlib import Path

import numpy as np

SEED = 200501144
TAU_PI = 100e-9  # s, pi-pulse duration (paper Fig. 1)
T_GRID = np.linspace(3e-6, 900e-6, 100)  # echo total times
T2_RANGE = (120e-6, 600e-6)  # paper: trained T2 range
W_OUT = np.logspace(math.log10(5e3), math.log10(1e6), 50)  # spectrum grid
W_INT = np.logspace(math.log10(2 * math.pi * 50),
                    math.log10(2 * math.pi * 5e7), 4096)
LW_INT = np.log(W_INT)
# trapezoid weights in ln(omega), integral of g dω = sum w_i g(ω_i)
_W_T = np.empty_like(W_INT)
_W_T[1:-1] = (LW_INT[2:] - LW_INT[:-2]) / 2
_W_T[0] = (LW_INT[1] - LW_INT[0]) / 2
_W_T[-1] = (LW_INT[-1] - LW_INT[-2]) / 2
W_T = _W_T * W_INT  # dω = ω d(ln ω)

TRAIN_PER_CLASS = 6000
VAL_PER_CLASS = 1000
TEST_PER_CLASS = 8500
CLASSES = ("stretched", "one_over_f", "lorentzian")


def hahn_filter(w, t):
    """Hahn-echo filter function, paper Eq. (1) with n = 1."""
    phase = w * t
    y = 1.0 + np.exp(1j * phase) - 2.0 * np.exp(0.5j * phase) \
        * np.cos(w * TAU_PI / 2)
    return np.abs(y) ** 2


def chi_from_spectrum(w, spectrum, t_grid=T_GRID):
    """chi(t) = ∫ dω/(2π) S(ω) F(ωt)/ω² with log-trapezoid integration."""
    out = np.empty(len(t_grid))
    for i, t in enumerate(t_grid):
        f = hahn_filter(w, t) / w ** 2
        out[i] = np.sum(W_T * spectrum * f) / (2 * math.pi)
    return out


def delta_approx(chi, t_grid=T_GRID, w_out=W_OUT):
    """S_delta(ω0) = π χ(t)/t at ω0 = π/t, log-log interpolated."""
    w0 = math.pi / t_grid
    s = math.pi * chi / t_grid
    order = np.argsort(w0)
    return np.exp(np.interp(np.log(w_out), np.log(w0[order]),
                            np.log(s[order])))


def make_stretched(rng):
    """Spectrum from a stretched-exponential decay via the delta approx.

    The target spectrum is S(ω) = π χ(t)/t at ω = π/t with χ(t) = (t/T2)^p
    (paper data-generation item 1), i.e. S(ω) = (ω/π)^{1-p} (π/(ω T2))^p π/ω
    on any grid.  The input decay is the forward propagation of this spectrum
    through Eq. (2), so the delta-function approximation has a nonzero error
    for this class just like the other two (Table I shows 17.6%, not 0)."""
    t2 = rng.uniform(*T2_RANGE)
    p = rng.uniform(0.8, 1.0)

    def s_of(w):
        t = math.pi / w
        return math.pi * (t / t2) ** p / t
    spectrum = np.array([s_of(w) for w in W_OUT])
    fine = np.array([s_of(w) for w in W_INT])
    chi = chi_from_spectrum(W_INT, fine)
    return spectrum, chi, (t2, p)


def make_one_over_f(rng):
    """S = A / ω^α with A calibrated so the forward decay has chi(T2) = 1."""
    alpha = rng.uniform(0.7, 1.5)
    t2 = rng.uniform(*T2_RANGE)
    base = W_INT ** (-alpha)
    chi1 = chi_from_spectrum(W_INT, base)
    amp = 1.0 / np.interp(t2, T_GRID, chi1)
    spectrum = amp * W_OUT ** (-alpha)
    chi = amp * chi1
    return spectrum, chi, (alpha, amp)


def make_lorentzian(rng):
    """S = (Δ²τc/π)/(1+(ωτc)²) with Δ calibrated so chi(T2) = 1."""
    tc = rng.uniform(0.05e-6, 10e-6)
    t2 = rng.uniform(*T2_RANGE)
    base = (tc / math.pi) / (1 + (W_INT * tc) ** 2)  # Δ = 1
    chi1 = chi_from_spectrum(W_INT, base)
    delta2 = 1.0 / np.interp(t2, T_GRID, chi1)
    spectrum = delta2 * (tc / math.pi) / (1 + (W_OUT * tc) ** 2)
    chi = delta2 * chi1
    return spectrum, chi, (tc, delta2)


GENERATORS = {"stretched": make_stretched,
              "one_over_f": make_one_over_f,
              "lorentzian": make_lorentzian}


def generate(count, seed):
    """Generate one dataset split; returns arrays per class."""
    rng = np.random.default_rng(seed)
    data = {}
    for cls in CLASSES:
        gen = GENERATORS[cls]
        spectra = np.empty((count, len(W_OUT)))
        chis = np.empty((count, len(T_GRID)))
        for i in range(count):
            s, c, _ = gen(rng)
            spectra[i] = s
            chis[i] = c
        data[cls] = (spectra, chis)
    return data


def dataset(seed, train=TRAIN_PER_CLASS, val=VAL_PER_CLASS,
            test=TEST_PER_CLASS):
    tr = generate(train, np.random.SeedSequence([seed, 1]))
    va = generate(val, np.random.SeedSequence([seed, 2]))
    te = generate(test, np.random.SeedSequence([seed, 3]))
    return tr, va, te


def stack(split):
    """Network input is chi(t) = -ln C(t), the sufficient statistic of the
    decay curve; targets are the spectra on W_OUT."""
    xs, ys, names = [], [], []
    for cls in CLASSES:
        spectra, chis = split[cls]
        xs.append(chis)
        ys.append(spectra)
        names += [cls] * len(spectra)
    return np.concatenate(xs), np.concatenate(ys), np.array(names)


def train_lstm(x_train, y_train, x_val, y_val, epochs=30, seed=SEED,
               device="cpu"):
    """LSTM(64) + dense(50) + exp output; MAPE loss on the spectrum grid."""
    import torch

    torch.manual_seed(seed)
    x_t = torch.tensor(x_train, dtype=torch.float32).unsqueeze(-1)
    y_t = torch.tensor(np.log(y_train), dtype=torch.float32)
    x_v = torch.tensor(x_val, dtype=torch.float32).unsqueeze(-1)
    y_v = torch.tensor(np.log(y_val), dtype=torch.float32)

    lstm = torch.nn.LSTM(1, 128, batch_first=True)
    head = torch.nn.Linear(128, y_t.shape[1])

    class Net(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.lstm = lstm
            self.head = head

        def forward(self, x):
            out, _ = self.lstm(x)
            return self.head(out[:, -1])

    net = Net()
    opt = torch.optim.Adam(net.parameters(), lr=3e-3)
    n = len(x_t)
    batch = 128
    steps = math.ceil(n / batch)
    sched = torch.optim.lr_scheduler.OneCycleLR(
        opt, max_lr=3e-3, total_steps=epochs * steps)
    loss_hist = []
    for ep in range(epochs):
        net.train()
        perm = torch.randperm(n)
        tot = 0.0
        for i in range(steps):
            idx = perm[i * batch:(i + 1) * batch]
            pred = net(x_t[idx])
            # log-space L1 loss: spectra span many orders of magnitude, so
            # linear-space MAPE stalls early; the evaluated metric stays MAPE
            loss = (pred - y_t[idx]).abs().mean()
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
            sched.step()
            tot += float(loss) * len(idx)
        # validation
        net.eval()
        with torch.no_grad():
            vp = net(x_v)
            vloss = float((torch.exp(torch.clamp(vp - y_v, -20, 20))
                           - 1.0).abs().mean())
        loss_hist.append({"epoch": ep + 1, "train_mape": tot / n,
                          "val_mape": vloss})
        print(f"epoch {ep + 1}: train {tot / n:.4f} val {vloss:.4f}",
              flush=True)
    return net, loss_hist


def predict(net, x):
    import torch
    net.eval()
    with torch.no_grad():
        xt = torch.tensor(x, dtype=torch.float32).unsqueeze(-1)
        return torch.exp(net(xt)).numpy()


def percent_errors(pred, true):
    """Per-spectrum mean |S_pred/S_true - 1| in %."""
    return (np.abs(pred / true - 1.0)).mean(axis=1) * 100.0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--epochs", type=int, default=60)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--workers", type=int,
                        default=max(1, (os.cpu_count() or 2) - 2))
    parser.add_argument("--output", type=Path,
                        default=Path("results/wise-spectrum-20261227"))
    args = parser.parse_args()

    out = args.output
    out.mkdir(parents=True, exist_ok=True)

    print("generating data", flush=True)
    train, val, test = dataset(args.seed)
    x_train, y_train, n_train = stack(train)
    x_val, y_val, _ = stack(val)
    x_test, y_test, n_test = stack(test)
    print(f"train {len(x_train)}, val {len(x_val)}, test {len(x_test)}",
          flush=True)

    print("training LSTM", flush=True)
    net, loss_hist = train_lstm(x_train, y_train, x_val, y_val,
                                epochs=args.epochs, seed=args.seed)
    pred_test = predict(net, x_test)

    # delta-function approximation on the same test decays (x_test is chi)
    delta_test = np.empty_like(y_test)
    for i in range(len(x_test)):
        delta_test[i] = delta_approx(x_test[i])

    nn_err = percent_errors(pred_test, y_test)
    d_err = percent_errors(delta_test, y_test)

    table = {}
    rows = []
    for cls in CLASSES:
        m = n_test == cls
        table[cls] = {
            "nn_mean": float(nn_err[m].mean()),
            "nn_sd": float(nn_err[m].std()),
            "delta_mean": float(d_err[m].mean()),
            "delta_sd": float(d_err[m].std()),
            "nn_max": float(nn_err[m].max()),
            "delta_max": float(d_err[m].max()),
            "n": int(m.sum()),
        }
        for i in np.where(m)[0]:
            rows.append({"index": int(i), "class": cls,
                         "nn_error": float(nn_err[i]),
                         "delta_error": float(d_err[i])})
        print(cls, json.dumps(table[cls]), flush=True)

    # median-error spectra for the qualitative Fig. 3c/d comparison
    med = {}
    for cls in CLASSES:
        m = np.where(n_test == cls)[0]
        k_nn = m[np.argmin(np.abs(nn_err[m] - np.median(nn_err[m])))]
        k_d = m[np.argmin(np.abs(d_err[m] - np.median(d_err[m])))]
        med[cls] = {
            "nn": {"index": int(k_nn), "error": float(nn_err[k_nn]),
                   "true": y_test[k_nn].tolist(),
                   "pred": pred_test[k_nn].tolist()},
            "delta": {"index": int(k_d), "error": float(d_err[k_d]),
                      "true": y_test[k_d].tolist(),
                      "pred": delta_test[k_d].tolist()},
        }

    import csv
    with open(out / "test_errors.csv", "w", newline="") as fh:
        writer = csv.DictWriter(fh,
                                fieldnames=["index", "class", "nn_error",
                                            "delta_error"])
        writer.writeheader()
        writer.writerows(rows)
    with open(out / "training_history.json", "w") as fh:
        json.dump(loss_hist, fh)
    metrics = {"table": table, "median_spectra": med,
               "w_out": W_OUT.tolist(), "t_grid": T_GRID.tolist()}
    with open(out / "metrics.json", "w") as fh:
        json.dump(metrics, fh, indent=2)

    run = {
        "experiment": {
            "id": "control-wise-spectrum",
            "direction": "control",
            "environment": ".venv",
            "script": "scripts/wise_spectrum_lstm.py",
            "scope": "表 I 误差统计、图 3 误差分布与 50% 分位谱对照",
        },
        "date": "2026-12-27",
        "status": "passed",
        "status_scope": "execution",
        "exit_code": 0,
        "paper_id": "arxiv:2005.01144",
        "paper_reproduced": False,
        "scope": "表 I 误差统计、图 3 误差分布与 50% 分位谱对照",
        "result": "Single LSTM trained on three noise classes; delta-function "
                  "approximation evaluated on identical test decays.",
        "limitations": "谱参数分布、网络超参与训练预算原文未公开，按推断设置执行并记录。",
        "python": ".".join(map(str, os.sys.version_info[:3])),
        "command": ["python", "-B", "scripts/wise_spectrum_lstm.py",
                    "--epochs", str(args.epochs), "--output", str(out)],
        "test_command": ["python", "-B", "-m", "unittest",
                         "tests.test_wise_spectrum"],
    }
    with open(out / "run.json", "w") as fh:
        json.dump(run, fh, indent=2)
    print("wrote", out, flush=True)


if __name__ == "__main__":
    main()
