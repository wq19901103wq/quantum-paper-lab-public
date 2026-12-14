"""Independent simulation of Fujii & Nakajima, arXiv:1602.08159v2, Appendix A1
Fig. 11(a)(b), the six-qubit "timer" delayed-spike task.

Model / reuse
-------------
The quantum reservoir is the same six-qubit disordered-ensemble dynamics used by
scripts/fujii_narma.py (itself the six-qubit generalisation of
scripts/fujii_reservoir_capacity.py): J/Delta = 1, h/Delta = 0.5, tau*Delta = 1,
one uniform[-J/2, J/2] coupling per unordered pair, ten shared substeps per input
interval, and the (1+Z_i)/2 expectations read at the substep ends selected for
each V = 1, 2, 5, 10.  Hamiltonian, substep propagators, single-step Kraus
evolution, pure-input injection and the substep sampling table are imported from
fujii_narma.

Timer task layout
-----------------
Each trajectory has 800 input steps k = 1..800.  The input is a step function
u_k = 0 for k < 500 and u_k = 1 for k >= 500, injected as the pure qubit state
sqrt(1-u)|0> + sqrt(u)|1> (u in {0, 1} -> |0> and |1> respectively).  The first
400 steps are washed out; the kept rows are k = 401..800 (400 rows).  The
original appendix writes "400 to 800"; we take rows 401..800 and document the
convention.

For a delay d in 0..300 the target of the timer task is a single spike: it is 1
at k = 500 + d and 0 elsewhere.  All delays and all V share the same trajectories:
only the readout feature selection and the target column change.

Per-instance protocol
---------------------
10 random coupling instances are drawn from the fixed base seed 160208159
(SeedSequence([SEED, index]).spawn(2) -> coupling stream, then Haar stream).
Every instance uses 5 independent Haar pure initial states for training and
another 5 Haar pure states for evaluation.  The full six-qubit Haar pure state
is drawn once per trial and its partial trace over the input qubit becomes the
initial residual sigma (the model replaces the input qubit every step, so only
the residual marginal matters).

A shared linear readout with an intercept is trained on the 5 training
trajectories (2000 kept rows) for all 301 delays at once (matrix pseudoinverse,
rcond = 1e-15), so each V needs only one lstsq call.  For every evaluation
trajectory and every delay the squared Pearson correlation between prediction
and the single-spike target is computed over that trajectory's 400 kept rows;
the 5 evaluation trials are averaged, then the 10 systems are averaged and the
population standard deviation of the 10 system means is reported.  The capacity
for each V is the sum over d = 0..300 of the system-mean squared correlation.
Fig. 11(a) displays d = 0..100; Fig. 11(b) shows the total capacity.

Outputs
-------
--output writes metrics.json and a comparison.csv next to it (UTF-8, LF, no NaN,
paper_reproduced = false).  --reference (default results/fujii-timer-20261215/
reference.csv) gives the independently extracted paper values with header
V,delay,paper, where delay is an integer or "total" for the total capacity.
Per-point tolerance 0.02, total-capacity tolerance 1.0.

The pure-standard-library helpers (input/target layout, correlation, layered
averaging, capacity, comparison limits) run without NumPy; the quantum
propagation parts require NumPy and are exercised by the integration run.
"""
import argparse
import csv
import json
import math
import sys
from pathlib import Path

try:
    import numpy as np
except ImportError:  # pragma: no cover - pure-stdlib import path
    np = None

try:
    import fujii_narma as fn
except ImportError:  # pragma: no cover
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import fujii_narma as fn

# --- fixed experimental settings -------------------------------------------

SEED = 160208159
N_QUBITS = 6
SUBSTEPS = 10
RCOND = 1e-15

STEP_TOTAL = 800
ONSET = 500          # input turns on (u=1) at k = ONSET and stays 1
WASHOUT = 400        # steps k = 1..400 discarded
N_KEPT = STEP_TOTAL - WASHOUT          # 400 kept rows k = 401..800
FIRST_KEPT = WASHOUT + 1               # 401

N_INSTANCES = 10
N_TRAIN_TRIALS = 5
N_EVAL_TRIALS = 5

V_SET = (1, 2, 5, 10)
DELAYS = tuple(range(0, 301))          # d = 0..300, includes d = 300
FIG11A_DELAYS = tuple(range(0, 101))   # shown in Fig. 11(a)

POINT_TOL = 0.02
TOTAL_TOL = 1.0

DEFAULT_REFERENCE = "results/fujii-timer-20261215/reference.csv"

# Short input sequence for the independent 64-dim direct verification; exercises
# both input values.
VERIFY_US = (0.0, 0.0, 1.0, 1.0, 0.0, 1.0)


# ----------------------------------------------------------------------------
# Pure-standard-library layout / signal / target
# ----------------------------------------------------------------------------


def timer_u(k):
    """Input amplitude u_k for step k (1-indexed): 0 for k<500, 1 for k>=500."""
    if k < 1:
        raise ValueError("step k must be >= 1, got %r" % (k,))
    return 1.0 if k >= ONSET else 0.0


def generate_uu(length=STEP_TOTAL):
    """u_1 .. u_length as floats."""
    return [timer_u(k) for k in range(1, length + 1)]


def spike_row(d, onset=ONSET, washout=WASHOUT, n_kept=N_KEPT):
    """0-based row inside the kept window (k = washout+1 .. STEP_TOTAL) of the
    single-spike target for delay d.  The spike is at k = onset + d.
    """
    row = (onset + d) - (washout + 1)
    if not 0 <= row < n_kept:
        raise ValueError(
            "spike for d=%d at k=%d falls outside kept rows k=%d..%d"
            % (d, onset + d, washout + 1, washout + n_kept))
    return row


def validate_layout(step_total=STEP_TOTAL, onset=ONSET, washout=WASHOUT,
                    delays=DELAYS, n_kept=N_KEPT):
    """Boundary-timing sanity checks for the whole timer layout."""
    if not (onset > washout and onset + max(delays) <= step_total
            and onset >= 1 and n_kept == step_total - washout):
        raise ValueError("timer layout inconsistent")
    for k in range(1, step_total + 1):
        if timer_u(k) != (0.0 if k < onset else 1.0):
            raise ValueError("timer input step function broken at k=%d" % k)
    for d in delays:
        spike_row(d, onset=onset, washout=washout, n_kept=n_kept)
    return True


def single_spike_target(n, row):
    """Length-n list with a single 1 at ``row`` and zeros elsewhere."""
    if not 0 <= row < n:
        raise ValueError("row %d out of range for length %d" % (row, n))
    y = [0.0] * n
    y[row] = 1.0
    return y


def target_row(d):
    """Row of the spike inside a 400-row trajectory for delay d."""
    return spike_row(d)


# ----------------------------------------------------------------------------
# Pure-standard-library statistics / aggregation
# ----------------------------------------------------------------------------


def mean(values):
    if not values:
        raise ValueError("mean of empty sequence")
    return math.fsum(values) / len(values)


def population_std(values):
    """Population (ddof=0) standard deviation."""
    if not values:
        raise ValueError("population_std of empty sequence")
    m = mean(values)
    return math.sqrt(math.fsum((x - m) ** 2 for x in values) / len(values))


def corr_squared(pred, target):
    """Squared Pearson correlation coefficient between two equal-length lists."""
    if len(pred) != len(target):
        raise ValueError("inconsistent sample counts: %d vs %d"
                         % (len(pred), len(target)))
    n = len(pred)
    if n == 0:
        return 0.0
    mp = math.fsum(pred) / n
    mt = math.fsum(target) / n
    sp = math.fsum((x - mp) ** 2 for x in pred)
    st = math.fsum((t - mt) ** 2 for t in target)
    cv = math.fsum((x - mp) * (t - mt) for x, t in zip(pred, target))
    den = math.sqrt(sp * st)
    if den == 0.0:
        return 0.0
    r = cv / den
    return r * r


def total_capacity(curve):
    """Sum of the delay-resolved values (capacity over d = 0..300)."""
    return math.fsum(curve)


def system_curve(trial_r2_lists, delays=DELAYS):
    """Mean over evaluation trials of each delay's squared correlation.

    ``trial_r2_lists`` is a list (one per evaluation trial) of lists aligned to
    ``delays``.  Returns a delay-aligned list.
    """
    if not trial_r2_lists:
        raise ValueError("no evaluation trials")
    n = len(delays)
    return [mean([trial[i] for trial in trial_r2_lists])
            for i in range(n)]


def aggregate_systems(system_curves, delays=DELAYS):
    """Mean curve and population std curve over the instances.

    ``system_curves`` is a list (one per instance) of delay-aligned lists.
    """
    if not system_curves:
        raise ValueError("no systems")
    n = len(delays)
    mean_curve = [mean([sc[i] for sc in system_curves]) for i in range(n)]
    std_curve = [population_std([sc[i] for sc in system_curves])
                 for i in range(n)]
    return mean_curve, std_curve


# ----------------------------------------------------------------------------
# Comparison / ordering helpers (pure stdlib)
# ----------------------------------------------------------------------------


def parse_delay(token):
    stripped = token.strip()
    if stripped == "total":
        return "total"
    return int(stripped)


def load_reference(path):
    """Read a reference.csv into a list of (V, delay, paper).  delay is an int
    or the string "total".  Returns None when the file is absent.
    """
    path = Path(path)
    if not path.is_file():
        return None
    rows = []
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        required = {"V", "delay", "paper"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError("reference.csv must have header V,delay,paper")
        for line in reader:
            v = int(line["V"])
            if v not in V_SET:
                raise ValueError("unsupported V in reference: %r" % (v,))
            delay = parse_delay(line["delay"])
            if delay != "total" and delay not in DELAYS:
                raise ValueError("delay %r outside 0..300" % (delay,))
            paper = float(line["paper"])
            rows.append((v, delay, paper))
    return rows


def compare_point(local, paper, tolerance):
    """Absolute tolerance check; returns (delta, within)."""
    delta = local - paper
    return delta, math.fabs(delta) <= tolerance


def capacity_ordering(capacities):
    """V list sorted by descending total capacity."""
    return sorted(capacities, key=lambda v: capacities[v], reverse=True)


# ----------------------------------------------------------------------------
# NumPy-dependent quantum simulation
# ----------------------------------------------------------------------------


def _require_numpy():
    if np is None:
        raise RuntimeError("NumPy is required for the quantum simulation")


def haar_full_state(rng):
    """Independent Haar pure state on six qubits.

    Returns (rho_full, sigma_residual): rho_full is the 64x64 density matrix of
    the Haar state; sigma_residual is its 32x32 partial trace over the input
    qubit (qubit 1), which is the state that feeds the step-wise evolution.
    """
    _require_numpy()
    dim = 1 << N_QUBITS
    z = rng.standard_normal(dim) + 1j * rng.standard_normal(dim)
    z /= math.sqrt(float(np.vdot(z, z).real))
    rho = np.outer(z, z.conj())
    sigma = rho.reshape(2, fn.REST_DIM, 2, fn.REST_DIM).trace(axis1=0, axis2=2)
    return np.asarray(rho, dtype=complex), np.asarray(sigma, dtype=complex)


def _spawn_rngs(index):
    seq = np.random.SeedSequence([SEED, index])
    cseed, hseed = seq.spawn(2)
    return np.random.default_rng(cseed), np.random.default_rng(hseed)


def _unitary_step(matrix, dt):
    energies, vectors = np.linalg.eigh(np.asarray(matrix))
    return (vectors * np.exp(-1j * dt * energies)) @ vectors.conj().T


def evolve_readouts(matrix, blocks, sigma0):
    """Run the full 800-step timer trajectory from initial residual sigma0.

    Returns (grid, max_trace_err): grid has shape (400, 10, 6) and holds the
    kept rows k = 401..800; row i holds the 10-substep by six-qubit readouts.
    """
    _require_numpy()
    sigma = np.array(sigma0, dtype=complex, copy=True)
    kept = []
    max_tr = 0.0
    for k in range(1, STEP_TOTAL + 1):
        readouts, sigma, trace_err = fn.step_features(blocks, sigma, timer_u(k))
        max_tr = max(max_tr, trace_err)
        if k > WASHOUT:
            kept.append(readouts)
    return np.asarray(kept), max_tr


def direct_verify(matrix, blocks, rho_full, sigma0, u_list=VERIFY_US,
                  tau=fn.TAU_DELTA, substeps=SUBSTEPS):
    """Independent full-64-dim verification of the Kraus step_features from a
    Haar initial state on a short binary input sequence.
    """
    _require_numpy()
    ublock = _unitary_step(matrix, tau / substeps)
    expect = fn.FULL_PZERO
    full = np.array(rho_full, dtype=complex, copy=True)
    sigma_fast = np.array(sigma0, dtype=complex, copy=True)
    max_read = 0.0
    max_sigma = 0.0
    for u in u_list:
        a, b = fn.input_amplitudes(u)
        mem = full[:fn.REST_DIM, :fn.REST_DIM] + full[fn.REST_DIM:, fn.REST_DIM:]
        rho = np.array([[a * a, a * b], [b * a, b * b]], dtype=complex)
        full = np.kron(rho, mem)
        fast_rows, sigma_fast, _ = fn.step_features(blocks, sigma_fast, u)
        for m in range(substeps):
            full = ublock @ full @ ublock.conj().T
            direct_read = full.diagonal().real @ expect
            max_read = max(max_read, float(np.max(np.abs(fast_rows[m]
                                                         - direct_read))))
        direct_residual = (full[:fn.REST_DIM, :fn.REST_DIM]
                           + full[fn.REST_DIM:, fn.REST_DIM:])
        max_sigma = max(max_sigma, float(np.max(np.abs(sigma_fast
                                                       - direct_residual))))
    return max_read, max_sigma


def _columnwise_corr_squared(P, Y):
    """Squared Pearson correlation per column of (n, m) arrays P and Y."""
    mp = P.mean(axis=0)
    mt = Y.mean(axis=0)
    cP = P - mp
    cY = Y - mt
    den = np.sqrt((cP * cP).sum(axis=0) * (cY * cY).sum(axis=0))
    r2 = np.zeros(P.shape[1], dtype=float)
    nz = den > 0.0
    r2[nz] = ((cP * cY).sum(axis=0)[nz] / den[nz]) ** 2
    return r2


def _feature_slice(grid, idxs, n_feat):
    return grid[:, idxs, :].reshape(N_KEPT, n_feat)


def simulate_instance(index, n_train=N_TRAIN_TRIALS, n_eval=N_EVAL_TRIALS):
    """One coupling instance.

    Returns (per_v_trial_r2, meta) where per_v_trial_r2[v] is a list of
    ``n_eval`` trial results (each a delay-aligned list of squared correlations)
    and meta carries the couplings, max trace error, matrix/blocks and the first
    Haar full state for a direct check.
    """
    _require_numpy()
    coupler_rng, haar_rng = _spawn_rngs(index)
    matrix, couplings = fn.hamiltonian(coupler_rng)
    blocks = fn.substep_propagators(matrix)

    train_states = [haar_full_state(haar_rng) for _ in range(n_train)]
    eval_states = [haar_full_state(haar_rng) for _ in range(n_eval)]

    train_grids = []
    max_tr = 0.0
    for _, sigma0 in train_states:
        grid, tr = evolve_readouts(matrix, blocks, sigma0)
        max_tr = max(max_tr, tr)
        train_grids.append(grid)
    eval_grids = []
    for _, sigma0 in eval_states:
        grid, tr = evolve_readouts(matrix, blocks, sigma0)
        max_tr = max(max_tr, tr)
        eval_grids.append(grid)

    n_delays = len(DELAYS)
    per_v_trial_r2 = {}
    for v in V_SET:
        idxs = fn.substep_indices(v)
        n_feat = N_QUBITS * v
        X_all = np.concatenate(
            [_feature_slice(g, idxs, n_feat) for g in train_grids], axis=0)
        design = np.column_stack([np.ones(X_all.shape[0]), X_all])
        Y_train = np.zeros((X_all.shape[0], n_delays))
        for j, d in enumerate(DELAYS):
            row = spike_row(d)
            for t in range(n_train):
                Y_train[t * N_KEPT + row, j] = 1.0
        weights, _, _, _ = np.linalg.lstsq(design, Y_train, rcond=RCOND)

        Y_eval = np.zeros((N_KEPT, n_delays))
        for j, d in enumerate(DELAYS):
            Y_eval[spike_row(d), j] = 1.0
        trial_r2 = []
        for g in eval_grids:
            X_eval = _feature_slice(g, idxs, n_feat)
            design_eval = np.column_stack([np.ones(N_KEPT), X_eval])
            pred = design_eval @ weights
            r2 = _columnwise_corr_squared(pred, Y_eval)
            trial_r2.append([float(r2[j]) for j in range(n_delays)])
        per_v_trial_r2[v] = trial_r2

    meta = {
        "index": index,
        "couplings": couplings,
        "max_trace_error": max_tr,
        "matrix": matrix,
        "blocks": blocks,
        "first_rho_full": train_states[0][0],
        "first_sigma0": train_states[0][1],
    }
    return per_v_trial_r2, meta


def simulate(n_instances=N_INSTANCES):
    """Full timer-task simulation: ten instances, layered averaging."""
    _require_numpy()
    validate_layout()
    systems = {v: [] for v in V_SET}
    all_couplings = []
    max_trace = 0.0
    direct = None
    for index in range(n_instances):
        per_v_trial_r2, meta = simulate_instance(index, N_TRAIN_TRIALS,
                                                 N_EVAL_TRIALS)
        all_couplings.append(meta["couplings"])
        max_trace = max(max_trace, meta["max_trace_error"])
        for v in V_SET:
            systems[v].append(system_curve(per_v_trial_r2[v], DELAYS))
        if index == 0:
            read_err, sigma_err = direct_verify(
                meta["matrix"], meta["blocks"],
                meta["first_rho_full"], meta["first_sigma0"])
            direct = {"max_readout_abs_error": read_err,
                      "max_sigma_abs_error": sigma_err}
        print("reservoir %d/%d" % (index + 1, n_instances), flush=True)

    if direct is not None:
        for name, err in (("direct readout", direct["max_readout_abs_error"]),
                          ("direct sigma", direct["max_sigma_abs_error"])):
            if err >= 1e-9:
                raise ArithmeticError("%s verification failed: %g"
                                      % (name, err))
    if max_trace >= 1e-9:
        raise ArithmeticError("density matrix trace drift: %g" % max_trace)

    curves = {}
    for v in V_SET:
        mean_curve, std_curve = aggregate_systems(systems[v], DELAYS)
        per_instance_capacity = [total_capacity(sc) for sc in systems[v]]
        curves[v] = {
            "d": list(DELAYS),
            "mean": mean_curve,
            "std": std_curve,
            "per_instance": systems[v],
            "per_instance_capacity": per_instance_capacity,
            "total_capacity": float(mean(per_instance_capacity)),
            "std_of_instance_capacity": population_std(per_instance_capacity),
        }
    return {"systems": systems, "curves": curves,
            "couplings": all_couplings, "max_trace_error": max_trace,
            "direct_verification": direct}


# ----------------------------------------------------------------------------
# Output building
# ----------------------------------------------------------------------------


def build_comparison_rows(result, reference_rows):
    curves = result["curves"]
    rows = []
    for v, delay, paper in reference_rows:
        if delay == "total":
            loc = curves[v]["total_capacity"]
            limit = TOTAL_TOL
            kind = "total"
            local_std = curves[v]["std_of_instance_capacity"]
        else:
            i = DELAYS.index(delay)
            loc = curves[v]["mean"][i]
            limit = POINT_TOL
            kind = "point"
            local_std = curves[v]["std"][i]
        delta, within = compare_point(loc, paper, limit)
        rows.append({
            "V": v, "delay": delay, "kind": kind,
            "paper": paper, "local": loc, "delta": delta,
            "limit": limit, "within_limit": within,
            "local_std": local_std,
        })
    return rows


def ordering_section(result, reference_rows):
    capacities = {v: result["curves"][v]["total_capacity"] for v in V_SET}
    local_order = capacity_ordering(capacities)
    paper_totals = {v: paper for v, delay, paper in reference_rows
                    if delay == "total"}
    paper_order = None
    matches = None
    if set(paper_totals) == set(V_SET):
        paper_order = capacity_ordering(paper_totals)
        matches = local_order == paper_order
    return {
        "local_capacity": capacities,
        "local_order": local_order,
        "paper_totals": paper_totals,
        "paper_order": paper_order,
        "local_matches_paper_order": matches,
    }


def write_outputs(result, output_path, reference_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    reference_rows = load_reference(reference_path)

    comparison = {
        "reference_present": reference_rows is not None,
        "per_point_tolerance": POINT_TOL,
        "total_capacity_tolerance": TOTAL_TOL,
        "rows": build_comparison_rows(result, reference_rows or []),
    }
    ordering = ordering_section(result, reference_rows or [])

    metrics = {
        "seed": SEED,
        "paper_reproduced": False,
        "paper": "Fujii & Nakajima, arXiv:1602.08159v2, Appendix A1 Fig. 11(a)(b), "
                 "six-qubit timer task",
        "conditions": {
            "n_qubits": N_QUBITS,
            "J_over_Delta": 1.0,
            "h_over_Delta": 0.5,
            "tau_Delta": 1.0,
            "couplings": ["each unordered pair once, uniform[-0.5, 0.5]"],
            "input": "u_k=0 for k<500, 1 for k>=500; pure sqrt(1-u)|0>+sqrt(u)|1> injection",
            "initial_states": "independent Haar pure state per trial; partial trace "
                              "over the input qubit feeds the residual",
            "seed_rule": "SeedSequence([SEED, index]).spawn(2): couplings, then Haar states",
            "shared_substeps": SUBSTEPS,
            "V_set": list(V_SET),
            "sampling": {str(v): [m + 1 for m in fn.substep_indices(v)] for v in V_SET},
            "step_total": STEP_TOTAL,
            "washout": WASHOUT,
            "kept_rows": "k=%d..%d (paper writes 400 to 800; 401..800 used)"
                         % (FIRST_KEPT, STEP_TOTAL),
            "delays": list(DELAYS),
            "fig11a_delay_range": [0, 100],
            "target": "single spike at k=500+d",
            "rcond": RCOND,
            "train_trajectories_per_instance": N_TRAIN_TRIALS,
            "eval_trajectories_per_instance": N_EVAL_TRIALS,
            "n_instances": len(result["systems"][V_SET[0]]),
            "metric": "per-eval-trajectory squared Pearson correlation; mean over 5 "
                      "eval trials, then over 10 systems; population std over systems",
            "capacity": "sum over d=0..300 of system-mean squared correlation",
        },
        "reference_path": str(reference_path),
        "comparison": comparison,
        "ordering": ordering,
        "curves": result["curves"],
        "couplings": result["couplings"],
        "max_trace_error": result["max_trace_error"],
        "direct_verification": result["direct_verification"],
    }
    output_path.write_text(json.dumps(metrics, allow_nan=False, indent=2) + "\n")

    csv_path = output_path.with_name("comparison.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh, fieldnames=["V", "delay", "kind", "paper", "local", "delta",
                            "limit", "within_limit", "local_std"],
            lineterminator="\n")
        writer.writeheader()
        for row in comparison["rows"]:
            writer.writerow(row)
    return csv_path


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="fujii_timer.py", description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, required=True,
                        help="path to metrics.json; comparison.csv is written "
                             "next to it")
    parser.add_argument("--reference", type=Path,
                        default=Path(DEFAULT_REFERENCE),
                        help="paper extraction CSV (V,delay,paper); default %s"
                             % DEFAULT_REFERENCE)
    parser.add_argument("--instances", type=int, default=N_INSTANCES,
                        choices=range(1, N_INSTANCES + 1),
                        help="number of random coupling instances (default 10)")
    args = parser.parse_args(argv)
    result = simulate(args.instances)
    csv_path = write_outputs(result, args.output, args.reference)
    print("wrote %s and %s" % (args.output, csv_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())