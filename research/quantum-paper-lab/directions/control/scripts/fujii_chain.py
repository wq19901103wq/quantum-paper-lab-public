"""Fujii & Nakajima, arXiv:1602.08159v2, Fig. 6 (p. 9): the five-qubit 1D
open-chain nearest-neighbour Ising reservoir (STM and PC capacities).

Compare six V at fixed tau. Clipped points cannot pass a complete curve.
The PC sensitivity without d=0 does not enter the paper comparison.
"""
import argparse
import csv
import json
import math
import multiprocessing
from pathlib import Path

try:
    import numpy as np
except ImportError:  # pragma: no cover - pure-stdlib import path
    np = None

from read_fujii_chain import CLIPPED

# ---------------------------------------------------------------------------
# Fixed experimental settings
# ---------------------------------------------------------------------------

SEED = 160208159
N_QUBITS = 5
N_INSTANCES = 20
VIRTUAL_NODES = (1, 2, 5, 10, 25, 50)
TAUS = (1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 64.0)
TASKS = ("STM", "PC")
# d = 0..500 for both tasks; the 500th element (index 500) is the background.
DELAYS = {task: list(range(501)) for task in TASKS}

WASHOUT = 1000
TRAIN = 3000
TEST = 1000
TOTAL = WASHOUT + TRAIN + TEST
RCOND = 1e-15

H_DELTA = 0.5
COUPLING_SCALE = 1.0
EDGES = ((0, 1), (1, 2), (2, 3), (3, 4))
# Shared substep grid; every V in VIRTUAL_NODES divides N_SUBSTEPS_FEATURES.
N_SUBSTEPS_FEATURES = 50

RMSE_LIMITS = {"STM": 1.75, "PC": 0.20}
READING_ALLOWANCE = {"STM": 0.02, "PC": 0.005}

# ---------------------------------------------------------------------------
# Pure-standard-library: reference validation and comparison statistics
# ---------------------------------------------------------------------------


def mean(values):
    if not values:
        raise ValueError("mean of empty sequence")
    return math.fsum(values) / len(values)


def sample_std(values):
    """Sample standard deviation (ddof=1), matching the existing comparisons."""
    if len(values) < 2:
        raise ValueError("sample_std needs at least two values")
    m = mean(values)
    return math.sqrt(math.fsum((x - m) ** 2 for x in values) / (len(values) - 1))


def expected_combinations():
    """Set of (task, tau, v) keys the reference CSV must contain exactly."""
    return {(task, tau, v) for task in TASKS
            for tau in TAUS for v in VIRTUAL_NODES}


def load_reference(path):
    """Read the 84-line reference CSV into a dict keyed by (task, tau, v).

    Returns {key: {"task", "tau", "v", "paper", "paper_sd"}}.  Parsing and
    finite-value checks happen here; completeness is checked separately by
    validate_reference.
    """
    path = Path(path)
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        required = {"task", "tau", "v", "paper", "paper_sd"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError(
                "reference must have header task,tau,v,paper,paper_sd "
                "(got %r)" % (reader.fieldnames,))
        result = {}
        for line_no, row in enumerate(reader, start=2):
            task = (row["task"] or "").strip()
            if task not in TASKS:
                raise ValueError("line %d: unsupported task %r" % (line_no, task))
            try:
                tau = float(row["tau"])
                v = int(row["v"])
                clipped = (task, tau, v) in CLIPPED and row["paper"] == row["paper_sd"] == ""
                paper = None if clipped else float(row["paper"])
                paper_sd = None if clipped else float(row["paper_sd"])
            except (TypeError, ValueError) as exc:
                raise ValueError("line %d: non-numeric field: %s" % (line_no, exc)) from exc
            if not clipped and not (math.isfinite(paper) and math.isfinite(paper_sd)):
                raise ValueError("line %d: non-finite paper or paper_sd" % line_no)
            if not clipped and paper_sd < 0.0:
                raise ValueError("line %d: negative paper_sd" % line_no)
            key = (task, tau, v)
            if key in result:
                raise ValueError("line %d: duplicate key %r" % (line_no, key))
            result[key] = {"task": task, "tau": tau, "v": v,
                           "paper": paper, "paper_sd": paper_sd}
    return result


def validate_reference(reference):
    """Require exactly the 84 expected combinations, no more and no less."""
    expected = expected_combinations()
    present = set(reference)
    missing = expected - present
    extra = present - expected
    problems = []
    if missing:
        problems.append("missing %d combinations, e.g. %s"
                        % (len(missing), sorted(missing)[:5]))
    if extra:
        problems.append("unexpected %d combinations, e.g. %s"
                        % (len(extra), sorted(extra)[:5]))
    if problems:
        raise ValueError("; ".join(problems))
    return True


def evaluate_point(local_mean, local_sd, paper, paper_sd, task,
                   n_instances=N_INSTANCES):
    """Per-point tolerance: delta and the 3-combined-mean-SE limit + allowance."""
    if paper is None:
        return None, None, None
    delta = local_mean - paper
    limit = (3.0 * math.hypot(paper_sd, local_sd) / math.sqrt(n_instances)
             + READING_ALLOWANCE[task])
    return delta, limit, math.fabs(delta) <= limit


def line_rmse(deltas):
    if not deltas:
        raise ValueError("line RMSE requires at least one delta")
    return math.sqrt(math.fsum(d * d for d in deltas) / len(deltas))


def aggregate_local(trials):
    """Per-(task, tau, v) mean, sample SD and per-instance totals.

    ``trials`` is the list of per-instance dicts produced by simulate().
    """
    accumulated = {}
    for trial in trials:
        for row in trial["rows"]:
            for v in VIRTUAL_NODES:
                for task in TASKS:
                    key = (task, row["tau"], v)
                    accumulated.setdefault(key, []).append(
                        row["V%d" % v][task]["total"])
    local = {}
    for (task, tau, v), values in accumulated.items():
        local.setdefault(task, {}).setdefault(str(v), {})[str(tau)] = {
            "mean": mean(values), "sd": sample_std(values),
            "per_instance": [float(x) for x in values]}
    return local


def build_comparison_rows(local, reference):
    """One comparison row per reference point, in a fixed output order."""
    rows = []
    for key in sorted(reference, key=lambda k: (TASKS.index(k[0]), *k[1:])):
        ref = reference[key]
        task, tau, v = key
        loc = local[task][str(v)][str(tau)]
        delta, limit, within = evaluate_point(
            loc["mean"], loc["sd"], ref["paper"], ref["paper_sd"], task)
        rows.append({
            "task": task, "tau": tau, "v": v,
            "paper": ref["paper"], "paper_sd": ref["paper_sd"],
            "local": loc["mean"], "local_sd": loc["sd"],
            "delta": delta, "limit": limit, "within_limit": within,
        })
    return rows


def summarize_curves(rows):
    """Compare visible points. Only complete curves can pass."""
    result = {}
    for task in TASKS:
        curves = {}
        for tau in TAUS:
            points = [r for r in rows if r["task"] == task and r["tau"] == tau]
            deltas = [p["delta"] for p in points if p["delta"] is not None]
            count = sum(p["within_limit"] is True for p in points)
            rmse = line_rmse(deltas)
            curves[str(int(tau))] = {
                "rmse": rmse, "rmse_limit": RMSE_LIMITS[task],
                "within_limit": count, "n_points": len(deltas),
                "passed": count == len(VIRTUAL_NODES) and rmse <= RMSE_LIMITS[task],
            }
        result[task] = {
            "curves": curves,
            "points_within": sum(c["within_limit"] for c in curves.values()),
            "total_points": sum(c["n_points"] for c in curves.values()),
            "curves_passed": sum(c["passed"] for c in curves.values()),
            "total_curves": len(TAUS),
        }
    return result


def pc_sensitivity(trials, reference):
    """Same fitted model, remove the background-adjusted zero-delay term."""
    rows = []
    for tau in TAUS:
        for v in VIRTUAL_NODES:
            scores = [r["V%d" % v]["PC"] for trial in trials for r in trial["rows"]
                      if r["tau"] == tau]
            values = [s["total"] - s["delay_zero"] for s in scores]
            paper = reference["PC", tau, v]["paper"]
            rows.append(dict(tau=tau, v=v, mean=mean(values), sd=sample_std(values),
                             delta=None if paper is None else mean(values)-paper))
    return rows


def _require_numpy():
    if np is None:
        raise RuntimeError("NumPy is required for the quantum simulation")


def _spawn_rngs(index):
    coupling_seed, input_seed = np.random.SeedSequence([SEED, index]).spawn(2)
    return np.random.default_rng(coupling_seed), np.random.default_rng(input_seed)


def chain_hamiltonian(rng, coupling_scale=COUPLING_SCALE, h_delta=H_DELTA):
    """Five-qubit 1D open-chain nearest-neighbour Ising Hamiltonian.

    Diagonal: h_delta * sum_i Z_i (Z-eigenvalue +1 for |0>, -1 for |1>), which
    is the same transverse-field convention as
    fujii_reservoir_capacity.hamiltonian.  Off-diagonal: exactly one
    uniform[-0.5, 0.5] coupling per nearest-neighbour edge, acting as a
    bit-flip on the two spins (XX-style hopping), with coupling_scale = 1.
    """
    _require_numpy()
    from fujii_reservoir_capacity import BASIS, P_ZERO
    matrix = np.diag(h_delta * (2.0 * P_ZERO - 1.0).sum(axis=1))
    couplings = []
    for i, j in EDGES:
        coupling = float(rng.uniform(-0.5, 0.5)) * coupling_scale
        couplings.append(coupling)
        mask = (1 << (4 - i)) | (1 << (4 - j))
        matrix[BASIS, BASIS ^ mask] += coupling
    return np.asarray(matrix), couplings


def simulate_instance(index):
    """One random instance across all 7 tau and 6 V values.

    Returns a JSON-safe dict: couplings, per-tau rows with trace errors, the
    direct full-state verification on instance 0, and the per-V scores
    (rank + STM/PC totals) = the per-seed per-point capacities.
    """
    _require_numpy()
    from fujii_middle import scores
    from fujii_reservoir_capacity import direct_check, features, targets

    coupling_rng, input_rng = _spawn_rngs(index)
    matrix, couplings = chain_hamiltonian(coupling_rng)
    bits = input_rng.integers(2, size=TOTAL, dtype=np.int64)
    output = targets(bits, DELAYS)

    rows = []
    for tau in TAUS:
        readings, trace_error = features(matrix, bits, WASHOUT, False, tau,
                                         N_SUBSTEPS_FEATURES)
        row = {"tau": tau, "trace_error": trace_error}
        if index == 0:
            row["full_density_max_abs_error"] = direct_check(
                matrix, False, tau, N_SUBSTEPS_FEATURES)
        for v in VIRTUAL_NODES:
            stride = N_SUBSTEPS_FEATURES // v
            row["V%d" % v] = scores(readings[:, stride - 1::stride], output)
        rows.append(row)
    return {"index": index, "couplings": couplings, "rows": rows}


def simulate(n_instances=N_INSTANCES, workers=1):
    """Run n_instances random reservoirs, optionally in parallel by instance.

    Instance order is fixed (index 0..n-1) regardless of ``workers``.
    """
    _require_numpy()
    if workers <= 1:
        trials = [simulate_instance(index) for index in range(n_instances)]
    else:
        ctx = multiprocessing.get_context("spawn")
        with ctx.Pool(processes=workers) as pool:
            trials = list(pool.map(simulate_instance, range(n_instances)))
    return {"base_seed": SEED, "n_instances": n_instances,
            "workers": workers, "trials": trials}


def collect_physical(trials):
    """Trace-drift maximum and the instance-0 full-state verification."""
    max_trace = 0.0
    direct = {}
    for trial in trials:
        for row in trial["rows"]:
            max_trace = max(max_trace, row["trace_error"])
            if "full_density_max_abs_error" in row:
                direct[str(row["tau"])] = row["full_density_max_abs_error"]
    if max_trace >= 1e-9:
        raise ArithmeticError("density matrix trace drift: %g" % max_trace)
    for tau, err in direct.items():
        if err >= 1e-11:
            raise ArithmeticError("full-density readout disagrees at tau=%s: %g"
                                  % (tau, err))
    return {"max_trace_error": max_trace,
            "index0_full_density_max_abs_error_per_tau": direct}


# ---------------------------------------------------------------------------
# Output building (pure stdlib)
# ---------------------------------------------------------------------------

CSV_FIELDS = ["task", "tau", "v", "paper", "paper_sd", "local", "local_sd",
              "delta", "limit", "within_limit"]


def build_metrics(trials, local, rows, summaries, physical, reference,
                  reference_path):
    return {
        "seed": SEED,
        "paper_reproduced": False,
        "paper": "Fujii & Nakajima, arXiv:1602.08159v2, p.9 Fig. 6, "
                 "five-qubit 1D open-chain nearest-neighbour Ising STM and PC",
        "source": "paper means/SDs coordinated from arXiv:1602.08159v2 p.9 Fig. 6",
        "conditions": {
            "topology": "5-qubit 1D open chain",
            "edges": [list(e) for e in EDGES],
            "couplings": "each of the 4 edges independent uniform[-0.5, 0.5] "
                         "(J/Delta = 1), counted once",
            "h_over_Delta": H_DELTA,
            "V_set": list(VIRTUAL_NODES),
            "tau": list(TAUS),
            "n_instances": len(trials["trials"]),
            "steps": TOTAL,
            "washout_train_test": [WASHOUT, TRAIN, TEST],
            "background_delay": 500,
            "capacity": "sum over d=0..500 of r2(d)-r2(500)",
            "rcond": RCOND,
            "seed_rule": "SeedSequence([SEED, index]).spawn(2): couplings, then input",
            "sample_times": "v*tau/V for v=1..V (subsampled from a shared "
                            "%d-substep grid)" % N_SUBSTEPS_FEATURES,
        },
        "rule": ("six visible points at fixed tau, all abs(delta) <= 3*hypot(paper_sd, local_sd)/sqrt(20) "
                 "+ reading_allowance and line RMSE <= rmse_limit"),
        "rmse_limits": RMSE_LIMITS,
        "reading_allowance": READING_ALLOWANCE,
        "reference": {
            "file": Path(reference_path).name,
            "rows_loaded": len(reference),
            "expected_rows": len(expected_combinations()),
            "validated": True,
        },
        "results": summaries,
        "local": local,
        "trials": trials["trials"],
        "physical_checks": physical,
    }


def write_outputs(metrics, rows, output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(metrics, allow_nan=False, indent=2) + "\n")
    csv_path = output_path.with_name("comparison.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({name: row[name] for name in CSV_FIELDS})
    return csv_path


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="fujii_chain.py", description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, required=True,
                        help="path to metrics.json; comparison.csv is written "
                             "next to it")
    parser.add_argument("--reference", type=Path, required=True,
                        help="84-row CSV: task,tau,v,paper,paper_sd")
    parser.add_argument("--workers", type=int, default=1,
                        help="parallel instances via a spawn Pool (default 1)")
    args = parser.parse_args(argv)
    if args.workers < 1:
        raise ValueError("--workers must be >= 1")

    reference = load_reference(args.reference)
    validate_reference(reference)
    if {k for k, r in reference.items() if r["paper"] is None} != CLIPPED:
        parser.error("Incorrect clipping mask for Fig. 6")
    trials = simulate(N_INSTANCES, args.workers)
    local = aggregate_local(trials["trials"])
    rows = build_comparison_rows(local, reference)
    summaries = summarize_curves(rows)
    physical = collect_physical(trials["trials"])
    metrics = build_metrics(trials, local, rows, summaries, physical,
                            reference, args.reference)
    metrics["pc_d1_to_500_diagnostic_only"] = pc_sensitivity(trials["trials"], reference)
    csv_path = write_outputs(metrics, rows, args.output)
    print("wrote %s and %s" % (args.output, csv_path))
    for task in TASKS:
        s = summaries[task]
        print("%s: %d/%d points within limit, %d/%d curves passed"
              % (task, s["points_within"], s["total_points"],
                 s["curves_passed"], s["total_curves"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
