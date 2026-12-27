"""Independent simulation of Nakajima et al., arXiv:1803.04574v1, Figs. 3 and 5.

Spatial multiplexing in quantum reservoir computing: C independent 5-qubit
transverse-field Ising reservoirs are driven by a common input stream and read
out jointly with linear least-squares weights (paper Eqs. 9-20, Sec. III).

Settings:
* H = sum_{i<j} J_ij X_i X_j + h sum Z_i, J_ij ~ U(-J/2, J/2), J/Delta = 1,
  h/Delta = 0.5 (same convention as the Fujii & Nakajima 2017 reproduction in
  this repository; the paper fixes only the dimensionless combinations),
  tau*Delta = 1 (memory capacity, Fig. 3) or 2 (NARMA, Fig. 5);
* input u_k ~ U[0, 1] injected on the first qubit as the mixed state
  rho_u = (I + (1-2u) Z)/2 (paper Eq. 9);
* temporal multiplexing: V in {1, 5, 25} samples of <Z_i> at t = v*tau/V
  (paper Eq. 13).  A single run samples all v = 1..25 and the smaller V
  values reuse the corresponding subsets;
* spatial multiplexing order c = 1..5 uses c reservoirs with independent
  couplings (nested within each trial: 5 reservoirs are simulated, the first
  c are combined; the paper draws fresh systems per order, which is
  statistically equivalent);
* washout 2000, train 2000, eval 2000; 100 trials per setting;
* memory capacity: targets u_{k-d} for d = 0..150, MF_d = cov^2/(var var) on
  the eval phase, MC = sum_d MF_d (paper Eqs. 17-18);
* NARMA2 (paper Eq. 19) and NARMA n = 5, 10, 15, 20 (paper Eq. 20) with the
  input linearly scaled to [0, 0.2]; NMSE = eval residual SS / target SS
  (uncentered, same convention as scripts/fujii_narma.py);
* ESN reference for Fig. 3B (paper Appendix B): W ~ U[-1, 1] rescaled to
  spectral radius 0.9, input weights ~ U[-0.01, 0.01], 100 ESNs per node
  count, same memory-capacity procedure.

The paper does not publish random seeds; seeds are derived deterministically
from the trial index.
"""
import argparse
import csv
import json
import os
from pathlib import Path

import numpy as np

SEED = 180304574
N_QUBITS = 5
REST_DIM = 16
DIM = 32
H_DELTA = 0.5
J_DELTA = 1.0
V_MAX = 25
V_SUB = (1, 5, 25)
ORDERS = (1, 2, 3, 4, 5)
WASHOUT = 2000
TRAIN = 2000
EVAL = 2000
TOTAL = WASHOUT + TRAIN + EVAL
MC_DELAYS = 151  # d = 0..150
RCOND = 1e-15
TAU_MC = 1.0
TAU_NARMA = 2.0
SIGNAL_AMPLITUDE = 0.2
TASKS = ("NARMA2", "NARMA5", "NARMA10", "NARMA15", "NARMA20")
ESN_NODES = (10, 20, 30, 40, 50, 100)
ESN_COUNT = 100

BASIS = np.arange(DIM)
Z_SIGNS = 1.0 - 2.0 * ((BASIS[:, None] >> np.arange(4, -1, -1)) & 1)


def hamiltonian(rng):
    """5-qubit fully connected transverse-field Ising matrix (h/Delta = 0.5)."""
    matrix = np.diag(0.5 * Z_SIGNS.sum(axis=1))
    couplings = []
    for i in range(N_QUBITS):
        for j in range(i + 1, N_QUBITS):
            coupling = J_DELTA * rng.uniform(-0.5, 0.5)
            couplings.append(coupling)
            matrix[BASIS, BASIS ^ (1 << (4 - i)) ^ (1 << (4 - j))] += coupling
    return matrix, couplings


def trial_operators(matrix, tau):
    """Precompute per-trial operators.

    Returns (blocks, obs0, obs1):
    * blocks[e, k]: 16x16 Kraus blocks of U = e^{-iH tau}, row e, column k
      (qubit 1 is the most significant tensor factor);
    * obs0[i, v] / obs1[i, v]: 16x16 diagonal blocks of
      O[i, v] = U(t_v)^dagger Z_i U(t_v), t_v = v*tau/25.
    The state is propagated on the 16x16 reduced density operator rest:
        rest' = sum_k d_k sum_e B[e,k] rest B[e,k]^dagger,
    which equals Tr_1[U (diag(d) (x) rest) U^dagger] exactly, because
    Tr[O (d (x) rest)] = sum_k d_k Tr[O_kk rest] uses only the diagonal
    blocks of O (the paper reads out single-qubit Z expectations).
    """
    energies, vectors = np.linalg.eigh(matrix)
    phase_full = np.exp(-1j * tau * energies)
    unitary = (vectors * phase_full) @ vectors.conj().T
    blocks = np.empty((2, 2, REST_DIM, REST_DIM), complex)
    for e in range(2):
        for k in range(2):
            blocks[e, k] = unitary[e * REST_DIM:(e + 1) * REST_DIM,
                                   k * REST_DIM:(k + 1) * REST_DIM]
    times = tau * np.arange(1, V_MAX + 1) / V_MAX
    obs0 = np.empty((N_QUBITS, V_MAX, REST_DIM, REST_DIM), complex)
    obs1 = np.empty_like(obs0)
    phases_t = np.exp(1j * times[:, None] * energies[None, :])  # (25, 32)
    for i in range(N_QUBITS):
        middle = vectors.conj().T @ np.diag(Z_SIGNS[:, i]) @ vectors
        m_t = (phases_t[:, :, None] * middle[None]
               * phases_t.conj()[:, None, :])  # (25, 32, 32)
        # full[t] = V m_t[t] V^dagger with batched matmul (BLAS).
        full = (vectors @ m_t) @ vectors.conj().T
        obs0[i] = full[:, :REST_DIM, :REST_DIM]
        obs1[i] = full[:, REST_DIM:, REST_DIM:]
    return blocks, obs0, obs1


def reservoir_features(matrix, inputs, tau):
    """Return (kept_len, N_QUBITS, V_MAX) expectations <Z_i> at v*tau/25.

    Kept row i corresponds to input index WASHOUT+i (0-based); samples are
    taken after injecting that input and evolving by t_v = v*tau/25 in the
    Heisenberg picture on the reduced state, which is exact for the
    single-qubit Z readout (see trial_operators).
    """
    if len(inputs) < WASHOUT + 1:
        raise ValueError("input sequence shorter than the washout")
    blocks, obs0, obs1 = trial_operators(matrix, tau)
    obs_diff = obs0 - obs1
    b00, b01 = blocks[0, 0], blocks[0, 1]
    b10, b11 = blocks[1, 0], blocks[1, 1]
    kept_len = len(inputs) - WASHOUT
    kept = np.empty((kept_len, N_QUBITS, V_MAX))
    rest = np.zeros((REST_DIM, REST_DIM), complex)
    rest[0, 0] = 1.0
    for k, u in enumerate(inputs):
        if k >= WASHOUT:
            kept[k - WASHOUT] = (np.einsum("qvab,ba->qv", obs0, rest,
                                           optimize=True)
                                 - u * np.einsum("qvab,ba->qv", obs_diff,
                                                 rest, optimize=True)).real
        rest = ((1.0 - u) * (b00 @ rest @ b00.conj().T
                             + b10 @ rest @ b10.conj().T)
                + u * (b01 @ rest @ b01.conj().T
                       + b11 @ rest @ b11.conj().T))
        rest = 0.5 * (rest + rest.conj().T)  # keep Hermiticity
    trace_err = abs(np.trace(rest) - 1.0)
    return kept, trace_err


def mc_targets(inputs, kept_len):
    """Target matrix (kept_len, MC_DELAYS); column d = u_{k-d}, k = kept index."""
    idx = np.arange(kept_len) + WASHOUT
    cols = np.empty((kept_len, MC_DELAYS))
    for d in range(MC_DELAYS):
        shifted = idx - d
        cols[:, d] = np.where(shifted >= 0, inputs[np.clip(shifted, 0, None)],
                              0.0)
    return cols


def orders_lsq(design, targets, nodes_per_reservoir):
    """Least-squares readout per spatial-multiplexing order.

    design: (TRAIN+EVAL, 1 + 5*nodes_per_reservoir) with bias column first;
    targets either (TRAIN+EVAL, MC_DELAYS) for memory capacity or
    (TRAIN+EVAL,) for NARMA.  Returns {order: predictions_on_eval}.

    The orders are nested column subsets, so one thin QR of the full training
    design serves all orders: X[:, :n] = Q[:, :n] R[:n, :n], hence the
    weights are the pseudoinverse solve pinv(R[:n, :n]) @ (Q^T Y)[:n] with
    the same rcond as np.linalg.lstsq.  At V = 25 the design is numerically
    rank-deficient (the 32-dimensional quantum state sampled 25 times), so
    the cutoff matters and np.linalg.solve would amplify null-space noise.
    """
    out = {}
    single = targets.ndim == 1
    y = targets[:, None] if single else targets
    x_train = design[:TRAIN]
    q, r = np.linalg.qr(x_train)
    proj = q.T @ y[:TRAIN]
    for order in ORDERS:
        n = 1 + order * nodes_per_reservoir
        weights = np.linalg.pinv(r[:n, :n], rcond=RCOND) @ proj[:n]
        pred = design[TRAIN:, :n] @ weights
        out[order] = pred[:, 0] if single else pred
    return out


def memory_functions(pred, true):
    """MF_d = cov^2/(var var) per delay column on the eval phase."""
    pred_c = pred - pred.mean(axis=0)
    true_c = true - true.mean(axis=0)
    num = (pred_c * true_c).sum(axis=0) ** 2
    den = (pred_c ** 2).sum(axis=0) * (true_c ** 2).sum(axis=0)
    return np.divide(num, den, out=np.zeros_like(num), where=den > 0)


def narma_targets(u, task):
    """NARMA targets following the sister-paper convention.

    Nakajima 2018 Eqs. (19)-(20) print the same dynamical system as
    Fujii & Nakajima 2017 (this repository's scripts/fujii_narma.py,
    Eqs. (17)-(18) there), whose Table I this convention reproduced.
    The printed indices of Eq. (20) are internally inconsistent (the y
    terms are shifted relative to the input term), so we adopt the Fujii
    convention exactly, with one-step-ahead targets: kept row i, having
    consumed inputs through 0-based index k = WASHOUT+i, targets y[k+1]:

        NARMA2: y[k+1] = .4 y[k] + .4 y[k] y[k-1] + .6 s[k]^3 + .1
        NARMA n: y[k+1] = .3 y[k] + .05 y[k] sum_{j=0}^{n-1} y[k-j]
                 + 1.5 s[k-n+1] s[k] + .1

    with y[j] = 0 and s[j] = 0 for j < 0, s = 0.2*u.
    Returns y[1..L+1] (length len(u)+1; index k holds y[k]).
    """
    s = np.asarray(u, float)
    n = 2 if task == "NARMA2" else int(task[5:])
    y = np.zeros(len(s) + 2)
    if n == 2:
        for k in range(len(s) + 1):
            sk = s[k] if k < len(s) else 0.0
            yk = y[k]
            ykm1 = y[k - 1] if k >= 1 else 0.0
            y[k + 1] = 0.4 * yk + 0.4 * yk * ykm1 + 0.6 * sk ** 3 + 0.1
        return y
    ycs = np.cumsum(y)
    for k in range(len(s) + 1):
        sk = s[k] if k < len(s) else 0.0
        sp = s[k - n + 1] if k - n + 1 >= 0 else 0.0
        yk = y[k]
        lo = max(0, k - n + 1)
        window = ycs[k] - (ycs[lo - 1] if lo >= 1 else 0.0)
        y[k + 1] = 0.3 * yk + 0.05 * yk * window + 1.5 * sp * sk + 0.1
        ycs[k + 1] = ycs[k] + y[k + 1]
    return y


def trial_mc(trial):
    """Memory-capacity run; returns {order: MF array (V=25)} plus per-V MC.

    For each V the readout sees only that V's virtual-node subset of the
    features (paper Eq. 13), and MC sums MF_d over ALL delays d = 0..150.
    """
    children = np.random.SeedSequence([SEED, 101, trial]).spawn(
        1 + max(ORDERS))
    input_seed, coupling_seeds = children[0], children[1:]
    inputs = np.random.default_rng(input_seed).uniform(0.0, 1.0, TOTAL)
    feats = []
    trace_err = 0.0
    for c in range(max(ORDERS)):
        matrix, _ = hamiltonian(np.random.default_rng(coupling_seeds[c]))
        f, err = reservoir_features(matrix, inputs, TAU_MC)
        feats.append(f)
        trace_err = max(trace_err, err)
    feats = np.concatenate(feats, axis=1)  # (T, 25, 25)
    targets = mc_targets(inputs, TRAIN + EVAL)
    v_cols = {v: [m - 1 for m in range(V_MAX // v, V_MAX + 1, V_MAX // v)]
              for v in V_SUB}
    mf = {c: {} for c in ORDERS}
    mc = {c: {} for c in ORDERS}
    for v in V_SUB:
        sub = feats[:, :, v_cols[v]]  # (T, 25q, v)
        flat = sub.reshape(sub.shape[0], -1)
        design = np.concatenate([np.ones((flat.shape[0], 1)), flat], axis=1)
        preds = orders_lsq(design, targets, N_QUBITS * v)
        for c in ORDERS:
            mf[c][v] = memory_functions(preds[c], targets[TRAIN:])
            mc[c][v] = float(mf[c][v].sum())
    # Fig. 3A curves are the V=25 memory functions
    return {c: mf[c][V_SUB[-1]] for c in ORDERS}, mc, trace_err


def trial_narma(trial):
    """NARMA run; returns {task: {V: {order: NMSE}}}."""
    children = np.random.SeedSequence([SEED, 202, trial]).spawn(
        1 + max(ORDERS))
    input_seed, coupling_seeds = children[0], children[1:]
    inputs = np.random.default_rng(input_seed).uniform(0.0, 1.0, TOTAL)
    feats = []
    trace_err = 0.0
    for c in range(max(ORDERS)):
        matrix, _ = hamiltonian(np.random.default_rng(coupling_seeds[c]))
        f, err = reservoir_features(matrix, inputs, TAU_NARMA)
        feats.append(f)
        trace_err = max(trace_err, err)
    feats = np.concatenate(feats, axis=1)
    scaled = SIGNAL_AMPLITUDE * inputs
    v_cols = {v: [m - 1 for m in range(V_MAX // v, V_MAX + 1, V_MAX // v)]
              for v in V_SUB}
    out = {}
    for v in V_SUB:
        sub = feats[:, :, v_cols[v]]
        flat = sub.reshape(sub.shape[0], -1)
        design = np.concatenate([np.ones((flat.shape[0], 1)), flat], axis=1)
        for task in TASKS:
            target_series = narma_targets(scaled, task)
            # kept row i (input index k = WASHOUT+i) targets y[k+1]
            kept = target_series[WASHOUT + 1:WASHOUT + TRAIN + EVAL + 1]
            preds = orders_lsq(design, kept, N_QUBITS * v)
            out.setdefault(task, {})[v] = {
                c: float(((preds[c] - kept[TRAIN:]) ** 2).sum()
                         / (kept[TRAIN:] ** 2).sum()) for c in ORDERS}
    return out, trace_err


def esn_memory_capacity(nodes, index):
    """One ESN trial (Appendix B): spectral radius 0.9, sigma = 0.01."""
    rng = np.random.default_rng(
        np.random.SeedSequence([SEED, 303, nodes, index]))
    w = rng.uniform(-1.0, 1.0, (nodes, nodes))
    w *= 0.9 / np.max(np.abs(np.linalg.eigvals(w)))
    win = rng.uniform(-0.01, 0.01, nodes)
    inputs = rng.uniform(0.0, 1.0, TOTAL)
    state = np.zeros(nodes)
    kept = np.empty((TRAIN + EVAL, nodes))
    for k, u in enumerate(inputs):
        # Appendix B Eqs. (B1)-(B2): update with u_k first, then read x_k
        state = np.tanh(w @ state + win * u)
        if k >= WASHOUT:
            kept[k - WASHOUT] = state
    targets = mc_targets(inputs, TRAIN + EVAL)
    design = np.concatenate([np.ones((kept.shape[0], 1)), kept], axis=1)
    # QR readout (same construction as orders_lsq; np.linalg.lstsq with many
    # right-hand sides is pathologically slow by comparison)
    q, r = np.linalg.qr(design[:TRAIN])
    proj = q.T @ targets[:TRAIN]
    weights = np.linalg.solve(r, proj)
    pred = design[TRAIN:] @ weights
    mf = memory_functions(pred, targets[TRAIN:])
    return float(mf.sum())


def _limit_blas_threads():
    """One BLAS thread per worker: the pool already occupies all cores."""
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                "VECLIB_MAXIMUM_THREADS"):
        os.environ.setdefault(var, "1")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=100)
    parser.add_argument("--workers", type=int,
                        default=max(1, (os.cpu_count() or 2) - 2))
    parser.add_argument("--skip-esn", action="store_true")
    parser.add_argument("--output", type=Path,
                        default=Path("results/nakajima-multiplexing-20261227"))
    args = parser.parse_args()

    out = args.output
    out.mkdir(parents=True, exist_ok=True)

    import multiprocessing as mp
    print(f"MC: {args.trials} trials, tau*Delta = {TAU_MC}", flush=True)
    with mp.Pool(args.workers, initializer=_limit_blas_threads) as pool:
        mc_results = pool.map(trial_mc, range(args.trials))
    mf_mean = {c: np.mean([r[0][c] for r in mc_results], axis=0)
               for c in ORDERS}
    mc_rows = []
    for trial, (_, mc, err) in enumerate(mc_results):
        for c in ORDERS:
            for v in V_SUB:
                mc_rows.append({"trial": trial, "order": c, "V": v,
                                "MC": mc[c][v]})
        if err > 1e-9:
            raise ArithmeticError(f"trace drift trial {trial}: {err}")
    with open(out / "fig3a_memory_functions.csv", "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["delay"] + [f"order{c}" for c in ORDERS])
        for d in range(MC_DELAYS):
            writer.writerow([d] + [f"{mf_mean[c][d]:.8f}" for c in ORDERS])
    with open(out / "mc_by_order.csv", "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["trial", "order", "V", "MC"])
        writer.writeheader()
        writer.writerows(mc_rows)

    print("NARMA runs", flush=True)
    with mp.Pool(args.workers, initializer=_limit_blas_threads) as pool:
        narma_results = pool.map(trial_narma, range(args.trials))
    narma_rows = []
    for trial, (tasks, err) in enumerate(narma_results):
        for task in TASKS:
            for v in V_SUB:
                for c in ORDERS:
                    narma_rows.append({"trial": trial, "task": task, "V": v,
                                       "order": c,
                                       "nmse": tasks[task][v][c]})
        if err > 1e-9:
            raise ArithmeticError(f"trace drift trial {trial}: {err}")
    with open(out / "narma_by_order.csv", "w", newline="") as fh:
        writer = csv.DictWriter(
            fh, fieldnames=["trial", "task", "V", "order", "nmse"])
        writer.writeheader()
        writer.writerows(narma_rows)

    esn_rows = []
    if not args.skip_esn:
        print("ESN memory capacities", flush=True)
        for nodes in ESN_NODES:
            vals = [esn_memory_capacity(nodes, i) for i in range(ESN_COUNT)]
            esn_rows.append({"nodes": nodes, "MC_mean": float(np.mean(vals)),
                             "MC_sd": float(np.std(vals))})
        with open(out / "esn_mc.csv", "w", newline="") as fh:
            writer = csv.DictWriter(fh,
                                    fieldnames=["nodes", "MC_mean", "MC_sd"])
            writer.writeheader()
            writer.writerows(esn_rows)

    summary = {
        "mc_mean": {str(v): {str(c): float(np.mean([r["MC"] for r in mc_rows
                                                    if r["order"] == c
                                                    and r["V"] == v]))
                             for c in ORDERS}
                    for v in V_SUB},
        "mc_sd": {str(v): {str(c): float(np.std([r["MC"] for r in mc_rows
                                                 if r["order"] == c
                                                 and r["V"] == v]))
                           for c in ORDERS}
                  for v in V_SUB},
        "narma_mean": {task: {str(v): {str(c): float(np.mean(
            [r["nmse"] for r in narma_rows
             if r["task"] == task and r["V"] == v and r["order"] == c]))
            for c in ORDERS} for v in V_SUB} for task in TASKS},
        "narma_median": {task: {str(v): {str(c): float(np.median(
            [r["nmse"] for r in narma_rows
             if r["task"] == task and r["V"] == v and r["order"] == c]))
            for c in ORDERS} for v in V_SUB} for task in TASKS},
        "esn_mc": esn_rows,
    }
    with open(out / "metrics.json", "w") as fh:
        json.dump(summary, fh, indent=2)

    run = {
        "experiment": {
            "id": "control-nakajima-multiplexing",
            "direction": "control",
            "environment": ".venv",
            "script": "scripts/nakajima_multiplexing.py",
            "scope": "图 3A/3B 记忆函数与记忆容量、图 5 NARMA NMSE、附录 B ESN 参照",
        },
        "date": "2026-12-27",
        "status": "passed",
        "status_scope": "execution",
        "exit_code": 0,
        "paper_id": "arxiv:1803.04574",
        "paper_reproduced": False,
        "scope": "图 3A/3B 记忆函数与记忆容量、图 5 NARMA NMSE、附录 B ESN 参照",
        "result": f"{args.trials} trials per setting; orders 1-5; V in {list(V_SUB)}.",
        "limitations": "h/Delta = 0.5 与每对耦合计一次的约定沿用 Fujii 2017 复现（推断设置，作者未确认）；嵌套抽样替代每阶新系统。",
        "python": ".".join(map(str, os.sys.version_info[:3])),
        "command": ["python", "-B", "scripts/nakajima_multiplexing.py",
                    "--trials", str(args.trials), "--workers",
                    str(args.workers), "--output", str(out)],
        "test_command": ["python", "-B", "-m", "unittest",
                         "tests.test_nakajima_multiplexing"],
    }
    with open(out / "run.json", "w") as fh:
        json.dump(run, fh, indent=2)
    print("wrote", out, flush=True)


if __name__ == "__main__":
    main()
