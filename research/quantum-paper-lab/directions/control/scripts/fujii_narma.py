"""Independent simulation of Fujii & Nakajima, arXiv:1602.08159v2, Appendix A2 Table I.

The 25 entries are test-set NMSE for the 6-qubit NARMA tasks (NARMA2 and NARMA5/10/
15/20) with a linear-regression baseline (LR) on the raw current input and four quantum
reservoir readouts at V = 1, 2, 5, 10 virtual nodes per input interval.

This module follows the Hamiltonian / sampling / washout conventions of
scripts/fujii_reservoir_capacity.py generalized from five to six qubits:

* pairwise coupling drawn once for every unordered pair from uniform[-J/2, J/2]
  (J/Delta = 1), longitudinal field h/Delta = 0.5, tau*Delta = 1;
* state = density matrix of the six-qubit chain; each input step replaces the first
  qubit with the *pure* state sqrt(1-u)|0> + sqrt(u)|1> (u = s/0.2) tensored with the
  partial trace of the remaining five qubits (never a classical mixture);
* the interval is split into ten shared substeps; at the end of the substeps selected
  for each V the expectation of (1+Z_i)/2 is read for all six qubits;
* washout 1000, train 3000, test 1000; linear readout with intercept, pseudoinverse
  with rcond = 1e-15; NMSE = test residual SS / test target SS.

"""
import argparse
import csv
import json
import math
from pathlib import Path

try:
    import numpy as np
except ImportError:  # pragma: no cover - pure-stdlib import path
    np = None

# ----------------------------------------------------------------------------
# Public constants (paper table and fixed experimental settings)
# ----------------------------------------------------------------------------

SEED = 160208159
N_QUBITS = 6
REST_DIM = 2 ** (N_QUBITS - 1)
SUBSTEPS = 10
WASHOUT = 1000
TRAIN = 3000
TEST = 1000
TOTAL = WASHOUT + TRAIN + TEST
RCOND = 1e-15
J_DELTA = 1.0
H_DELTA = 0.5
TAU_DELTA = 1.0
SIGNAL_AMPLITUDE = 0.2

V_SET = (1, 2, 5, 10)
TASKS = ("N2", "N5", "N10", "N15", "N20")
READOUTS = ("LR", "V1", "V2", "V5", "V10")

# Paper values from Appendix A2 Table I (two significant figures as printed).
PAPER_TABLE = {
    "N2": {"LR": 1.7e-5, "V1": 1e-5, "V2": 4.7e-6, "V5": 1.7e-7, "V10": 4.9e-8},
    "N5": {"LR": 3e-3, "V1": 4.6e-4, "V2": 7.1e-5, "V5": 2.8e-5, "V10": 7.6e-6},
    "N10": {"LR": 2.6e-3, "V1": 2e-4, "V2": 9.2e-5, "V5": 3e-5, "V10": 1.3e-5},
    "N15": {"LR": 2.7e-3, "V1": 6.7e-4, "V2": 3.1e-4, "V5": 1.2e-4, "V10": 4e-5},
    "N20": {"LR": 2.3e-3, "V1": 1.2e-3, "V2": 2.6e-4, "V5": 1.3e-4, "V10": 3.8e-5},
}

# Eq. (18) / generalised-NARMA orders for the tasks other than NARMA2.
TASK_ORDER = {"N2": 2, "N5": 5, "N10": 10, "N15": 15, "N20": 20}
TASK_EQUATION = {"N2": 17, "N5": 18, "N10": 18, "N15": 18, "N20": 18}


def readout_V(ro):
    """Return the V value for a readout key, or 0 for the LR baseline."""
    if ro == "LR":
        return 0
    return int(ro[1:])


def substep_indices(v):
    """Substep end indices (0-based rows of the 10-substep readout grid) for V.

    The step is sampled at substeps step, 2*step, ..., SUBSTEPS, i.e. symmetric
    segment ends.  V=1 samples at the single end of the whole interval.
    """
    if v not in V_SET:
        raise ValueError("unsupported V: %r" % (v,))
    step = SUBSTEPS // v
    return [m - 1 for m in range(step, SUBSTEPS + 1, step)]


# ----------------------------------------------------------------------------
# Pure-standard-library: signal, NARMA targets, input state, NMSE, limits
# ----------------------------------------------------------------------------


def signal_at(k):
    """s_k for the deterministic driving signal, k >= 1 (1-indexed)."""
    w = 2.0 * math.pi / 100.0
    return 0.1 * (1.0
                  + math.sin(w * 2.11 * k)
                  * math.sin(w * 3.73 * k)
                  * math.sin(w * 4.11 * k))


def generate_signal(length):
    """Return [s_1, ..., s_length]."""
    return [signal_at(k) for k in range(1, length + 1)]


def input_amplitudes(u):
    """Amplitudes (a, b) of the pure input state a|0> + b|1>, u = |b|^2.

    A tiny floating-point tolerance clamps u that is within 1e-12 of the [0, 1]
    range; genuinely out-of-range values still raise ValueError.
    """
    if not 0.0 - 1e-12 <= u <= 1.0 + 1e-12:
        raise ValueError("input u = %r outside [0, 1]" % (u,))
    if u < 0.0:
        u = 0.0
    elif u > 1.0:
        u = 1.0
    return math.sqrt(1.0 - u), math.sqrt(u)


def input_pure_density(u):
    """2x2 density matrix (list of rows) of the injected pure input qubit."""
    a, b = input_amplitudes(u)
    return [[a * a, a * b], [b * a, b * b]]


def has_expected_coherence(dm, u):
    """Check that the injected qubit carries coherence (|0>/|1> off-diagonal term)."""
    m = max(math.fabs(dm[0][1]), math.fabs(dm[1][0]))
    return math.fabs(m - math.sqrt(u * (1.0 - u))) < 1e-15


def narma_targets(s, order, equation):
    """Return y[0..L+1] (y[t] = y_t of the scalar task) for a signal list s.

    Negative-time values are zero: s_0 = 0 and y_t = 0 for t <= 0.  The returned
    list has length len(s) + 2, indices 0 .. L+1, with y[0] = y_0 = 0.

    equation == 17 uses the NARMA2 recurrence
        y_{k+1} = .4 y_k + .4 y_k y_{k-1} + .6 s_k^3 + .1
    equation == 18 uses the generalised recurrence of order ``order``
        y_{k+1} = .3 y_k + .05 y_k * sum_{j=0}^{order-1} y_{k-j}
                  + 1.5 s_{k-order+1} s_k + .1
    """
    L = len(s)
    y = [0.0] * (L + 2)
    if equation == 17:
        for k in range(0, L + 1):
            sk = s[k - 1] if k >= 1 else 0.0
            ykm1 = y[k - 1] if k >= 1 else 0.0
            y[k + 1] = 0.4 * y[k] + 0.4 * y[k] * ykm1 + 0.6 * sk ** 3 + 0.1
    else:
        for k in range(0, L + 1):
            sk = s[k - 1] if k >= 1 else 0.0
            sp = s[k - order] if k - order >= 0 else 0.0
            total = math.fsum(y[k - j] for j in range(order) if k - j >= 0)
            y[k + 1] = 0.3 * y[k] + 0.05 * y[k] * total + 1.5 * sp * sk + 0.1
    return y


def aligned_targets(y, washout=WASHOUT):
    """Targets for the 4000 readout rows kept after the washout.

    Row i corresponds to the input at 1-indexed step k = washout+1+i and its
    target is y_{k+1}, so the result is [y[washout+2] .. y[L+1]].
    """
    L = len(y) - 2
    return [y[k + 1] for k in range(washout + 1, L + 1)]


def nmse(residuals, targets):
    """Test-set NMSE = sum(residual^2) / sum(target^2), uncentred."""
    if len(residuals) != len(targets):
        raise ValueError("inconsistent test sample counts")
    err = math.fsum(r * r for r in residuals)
    den = math.fsum(t * t for t in targets)
    if den == 0.0:
        raise ArithmeticError("zero test-target square sum")
    return err / den


def two_digit_limit(value):
    """Half of the last digit place when ``value`` is quoted with 2 significant figures.

    E.g. 1.7e-5 -> 0.5e-6 = 5e-7; 4.9e-8 -> 5e-10, 3e-3 -> 5e-5.
    """
    if value <= 0:
        raise ValueError("non-positive paper value: %r" % (value,))
    exponent = math.floor(math.log10(value)) - 1
    return 0.5 * 10.0 ** exponent


def monotone_decreasing(order_sequence):
    """True when the values strictly decrease from LR toward increasing V."""
    values = [order_sequence[ro] for ro in READOUTS]
    return all(a > b for a, b in zip(values, values[1:]))


# ----------------------------------------------------------------------------
# NumPy-dependent quantum simulation
# ----------------------------------------------------------------------------


def hamiltonian(rng, n_qubits=N_QUBITS, j_delta=J_DELTA, h_delta=H_DELTA):
    """Disordered-ensemble Hamiltonian on n_qubits (6), conventions of
    fujii_reservoir_capacity.hamiltonian generalised to six qubits.

    Diagonal:  h/Delta * sum_i Z_i  (Z-eigenvalue +1 for |0>, -1 for |1>).
    Off-diagonal: one uniform[-0.5, 0.5] coupling per unordered pair (i < j),
    acting as a bit-flip on the two spins (XX-style hopping), J/Delta prefactor 1.
    """
    dim = 2 ** n_qubits
    basis = np.arange(dim)
    bit_pos = 1 << np.arange(n_qubits - 1, -1, -1)   # MSB = first qubit
    p_zero = ((basis[:, None] & bit_pos) == 0).astype(float)
    matrix = np.diag(h_delta * (2.0 * p_zero - 1.0).sum(axis=1))
    couplings = []
    for i in range(n_qubits):
        for j in range(i + 1, n_qubits):
            coupling = rng.uniform(-0.5, 0.5)
            couplings.append(coupling)
            mask = (1 << (n_qubits - 1 - i)) | (1 << (n_qubits - 1 - j))
            matrix[basis, basis ^ mask] += j_delta * coupling
    return np.asarray(matrix), couplings


def _rest_pzero():
    """(32, 5) projector masks, column i <-> original qubit i+2 of the six."""
    rs = np.arange(REST_DIM)
    return ((rs[:, None] & (1 << np.arange(REST_DIM.bit_length() - 2, -1, -1))) == 0).astype(float)


REST_PZERO = _rest_pzero() if np is not None else None


def _full_pzero(n_qubits=N_QUBITS):
    """(64, 6) projector masks for all six qubits, MSB-first bit order."""
    dim = 2 ** n_qubits
    b = np.arange(dim)
    return ((b[:, None] & (1 << np.arange(n_qubits - 1, -1, -1))) == 0).astype(float)


FULL_PZERO = _full_pzero() if np is not None else None


def substep_propagators(matrix, tau=TAU_DELTA, substeps=SUBSTEPS):
    """List of ten (2,2,32,32) blocks of U(tau * m / substeps)."""
    energies, vectors = np.linalg.eigh(np.asarray(matrix))
    dt = tau / substeps
    blocks = []
    for m in range(1, substeps + 1):
        prop = (vectors * np.exp(-1j * dt * m * energies)) @ vectors.conj().T
        blocks.append(prop.reshape(2, REST_DIM, 2, REST_DIM).transpose(0, 2, 1, 3))
    return blocks


def step_features(blocks, sigma, u):
    """One input step.

    Injects the pure first-qubit state sqrt(1-u)|0> + sqrt(u)|1> tensored with the
    five-qubit residual marginal ``sigma``, evolves over the shared substep grid, and
    returns (readouts, sigma_new, trace_err).  readouts has shape (SUBSTEPS, 6): row m is the
    (1+Z_i)/2 expectation of all six qubits at the end of substep m+1.  sigma_new is
    the residual (first qubit traced out) after the full interval.
    """
    a0, a1 = input_amplitudes(u)
    n_steps = len(blocks)
    readouts = np.empty((n_steps, N_QUBITS), dtype=float)
    sigma_new = None
    trace_err = 0.0
    for idx, blk in enumerate(blocks):
        k0 = a0 * blk[0, 0] + a1 * blk[0, 1]
        k1 = a0 * blk[1, 0] + a1 * blk[1, 1]
        t0 = k0 @ sigma @ k0.conj().T
        t1 = k1 @ sigma @ k1.conj().T
        marginal = t0 + t1
        tr0 = float(np.real(np.trace(t0)))
        tr1 = float(np.real(np.trace(t1)))
        trace_err = max(trace_err, math.fabs(tr0 + tr1 - 1.0))
        if idx == n_steps - 1:
            sigma_new = marginal
        rest_val = marginal.diagonal().real
        readouts[idx, 0] = tr0
        readouts[idx, 1:] = (REST_PZERO.T @ rest_val)
    if sigma_new is None:
        raise ArithmeticError("no substeps")
    return readouts, sigma_new, trace_err


def _evolve_direct(matrix, substep_step):
    """Reusable dense propagator exp(-i H dt) for the 64-dim verification."""
    energies, vectors = np.linalg.eigh(np.asarray(matrix))
    return (vectors * np.exp(-1j * substep_step * energies)) @ vectors.conj().T


def direct_verify(matrix, blocks, short_u, tau=TAU_DELTA, substeps=SUBSTEPS):
    """Independent full-64-dim verification of the Kraus step_features.

    Propagates the full six-qubit density matrix substep by substep and compares
    every substep-end readout and the propagated residual marginal with the Kraus
    implementation on the same short input sequence.
    """
    ublock = _evolve_direct(matrix, tau / substeps)
    max_read = 0.0
    max_sigma = 0.0
    # full-64-dim direct simulation
    full = np.zeros((2 ** N_QUBITS, 2 ** N_QUBITS), dtype=complex)
    full[0, 0] = 1.0
    expect = FULL_PZERO
    sigma_ks = full[:REST_DIM, :REST_DIM].copy()
    for u in short_u:
        a, b = input_amplitudes(u)
        rho = np.array([[a * a, a * b], [b * a, b * b]])
        mem = full[:REST_DIM, :REST_DIM] + full[REST_DIM:, REST_DIM:]
        full = np.kron(np.asarray(rho, dtype=complex), mem)
        fast_rows, sigma_ks, _ = step_features(blocks, sigma_ks, u)
        for m in range(substeps):
            full = ublock @ full @ ublock.conj().T
            direct_read = full.diagonal().real @ expect
            max_read = max(max_read, float(np.max(np.abs(fast_rows[m] - direct_read))))
        direct_residual = full[:REST_DIM, :REST_DIM] + full[REST_DIM:, REST_DIM:]
        max_sigma = max(max_sigma, float(np.max(np.abs(sigma_ks - direct_residual))))
    return max_read, max_sigma


def coherence_check():
    """Verify the injected qubit is a pure coherent state, not a classical mixture."""
    checks = {}
    for u in (0.2, 0.5, 0.8):
        dm = input_pure_density(u)
        aa, bb = input_amplitudes(u)
        checks["u%.2f" % u] = {
            "u": u,
            "trace": dm[0][0] + dm[1][1],
            "off_diagonal": dm[0][1],
            "expected_off_diagonal": aa * bb,
            "pure_ok": has_expected_coherence(dm, u),
            "classical_off_diagonal": 0.0,
        }
    return checks


def fit_nmse(features, targets_local, train=TRAIN, test=TEST, rcond=RCOND):
    """Linear fit with intercept and NMSE on the test slice (uncentred)."""
    feats = np.asarray(features, dtype=float)
    if feats.ndim == 1:
        feats = feats[:, None]
    tgt = np.asarray(targets_local, dtype=float)
    n = feats.shape[0]
    design = np.column_stack([np.ones(n), feats])
    train_rows = np.arange(0, train)
    test_rows = np.arange(train, train + test)
    coef, _resid, _rank, _sv = np.linalg.lstsq(design[train_rows], tgt[train_rows],
                                                rcond=rcond)
    pred = design[test_rows] @ coef
    resid = pred - tgt[test_rows]
    return nmse(resid, tgt[test_rows])


def simulate():
    """Full run: couplings, shared-substep reservoir state, NMSE table, checks."""
    if np is None:
        raise RuntimeError("NumPy is required for this module")
    rng = np.random.default_rng(SEED)
    matrix, couplings = hamiltonian(rng)
    blocks = substep_propagators(matrix)

    sig = generate_signal(TOTAL)
    targets = {task: np.asarray(aligned_targets(narma_targets(sig, TASK_ORDER[task],
                                                              TASK_EQUATION[task])))
               for task in TASKS}

    sigma = np.zeros((REST_DIM, REST_DIM), dtype=complex)
    sigma[0, 0] = 1.0
    all_rows = []          # (4000, SUBSTEPS, 6) after washout
    max_trace = 0.0
    for k in range(1, TOTAL + 1):
        u = sig[k - 1] / SIGNAL_AMPLITUDE
        readouts, sigma, trace_err = step_features(blocks, sigma, u)
        max_trace = max(max_trace, trace_err)
        if k > WASHOUT:
            all_rows.append(readouts)
    readout_grid = np.asarray(all_rows)     # (4000, 10, 6)

    features_by_v = {}
    for v in V_SET:
        idxs = substep_indices(v)
        features_by_v[v] = readout_grid[:, idxs, :].reshape(TOTAL - WASHOUT, 6 * v)

    local = {task: {} for task in TASKS}
    sig_kept = np.asarray(sig[WASHOUT:])    # LR feature per kept row
    for task in TASKS:
        tgt = targets[task]
        local[task]["LR"] = fit_nmse(sig_kept, tgt)
        for v in V_SET:
            local[task]["V%d" % v] = fit_nmse(features_by_v[v], tgt)

    # Short-sequence independent 64-dim verification (deterministic first 6 u).
    short_u = [sig[i] / SIGNAL_AMPLITUDE for i in range(6)]
    direct_read_err, direct_sigma_err = direct_verify(matrix, blocks, short_u)

    if max(max_trace, direct_read_err, direct_sigma_err) >= 1e-9:
        raise ArithmeticError("density matrix or substep check failed")

    return {
        "seed": SEED,
        "paper_reproduced": False,
        "paper": "Fujii & Nakajima, arXiv:1602.08159v2, Appendix A2 Table I",
        "conditions": {
            "n_qubits": N_QUBITS,
            "J_over_Delta": J_DELTA, "h_over_Delta": H_DELTA, "tau_Delta": TAU_DELTA,
            "couplings": ["each unordered pair once, uniform[-0.5, 0.5]"],
            "input": "pure sqrt(1-u)|0> + sqrt(u)|1> with u=s/0.2, partial-trace residual",
            "initial_state": "all zero (residual |00000>)",
            "shared_substeps": SUBSTEPS,
            "V_set": list(V_SET),
            "sampling": {v: [m + 1 for m in substep_indices(v)] for v in V_SET},
            "washout_train_test": [WASHOUT, TRAIN, TEST],
            "rcond": RCOND,
            "nmse": "test residual SS / test target SS",
        },
        "paper_table": PAPER_TABLE,
        "local_nmse": local,
        "couplings": couplings,
        "max_trace_error": max_trace,
        "direct_verification": {
            "steps": 6, "substeps": SUBSTEPS,
            "max_readout_abs_error": direct_read_err,
            "max_sigma_abs_error": direct_sigma_err,
        },
        "coherence_check": coherence_check(),
    }


def build_comparison(result):
    """Rows for comparison.csv and the per-item comparison section."""
    local = result["local_nmse"]
    rows = []
    items = {}
    for task in TASKS:
        items[task] = {}
        for ro in READOUTS:
            paper = PAPER_TABLE[task][ro]
            loc = local[task][ro]
            limit = two_digit_limit(paper)
            delta = loc - paper
            row = {
                "task": task, "readout": ro, "V": readout_V(ro),
                "paper_nmse": paper, "local_nmse": loc, "delta": delta,
                "limit": limit, "within_limit": math.fabs(delta) <= limit,
                "paper_over_lr": paper / PAPER_TABLE[task]["LR"],
                "local_over_lr": loc / local[task]["LR"],
            }
            rows.append(row)
            items[task][ro] = row
    return rows, items


def ordering_section(result):
    out = {}
    for task in TASKS:
        paper = {ro: PAPER_TABLE[task][ro] for ro in READOUTS}
        local = {ro: result["local_nmse"][task][ro] for ro in READOUTS}
        out[task] = {
            "paper_monotone_decreasing": monotone_decreasing(paper),
            "local_monotone_decreasing": monotone_decreasing(local),
            "paper_order": sorted(READOUTS, key=lambda ro: paper[ro]),
            "local_order": sorted(READOUTS, key=lambda ro: local[ro]),
            "paper_best": min(READOUTS, key=lambda ro: paper[ro]),
            "local_best": min(READOUTS, key=lambda ro: local[ro]),
        }
    return out


def write_outputs(result, output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    rows, items = build_comparison(result)
    result["comparison"] = items
    result["ordering"] = ordering_section(result)
    output_path.write_text(json.dumps(result, allow_nan=False, indent=2) + "\n")
    csv_path = output_path.with_name("comparison.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return csv_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True,
                        help="path to metrics.json; comparison.csv is written next to it")
    args = parser.parse_args()
    out_path = Path(args.output)
    result = simulate()
    csv_path = write_outputs(result, out_path)
    print("wrote %s and %s" % (out_path, csv_path))
