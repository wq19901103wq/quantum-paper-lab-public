"""Fig. 8, arXiv:1602.08159v2 p.11: STM/PC versus reservoir size.

Offline comparison needs only Python's standard library. Simulation additionally
needs NumPy/SciPy. N=5 is always copied from the Fig.5 middle archive, never run.
No parameter search, seed selection or change to the d=0..500 capacity.
"""
import argparse
import csv
import json
import math
import multiprocessing
import os
from pathlib import Path
from statistics import mean, stdev

ROOT = Path(__file__).resolve().parents[1]
MIDDLE = ROOT / "results/fujii-middle-20261214/trials.json"
ARCHIVE = ROOT / "results/fujii-size-20261215/trials.json"
SEED = 160208159
SIZES = tuple(range(2, 8))
TAUS = (1, 2, 4, 8, 16, 32, 64, 128)
VS = (1, 2, 5, 10, 25, 50)
TASKS = ("STM", "PC")
DELAYS = {task: list(range(501)) for task in TASKS}
PROTOCOL = {
    "base_seed": SEED, "coupling_sum": "i < j", "J_over_Delta": 1,
    "h_over_Delta": 0.5, "washout_train_test": [1000, 3000, 1000],
    "rcond": 1e-15, "capacity": "sum d=0..500 of r2(d)-r2(500)",
    "sample_times": "v*tau/V, v=1..V", "instances": 20,
}
RMSE = {"STM": 1.25, "PC": 0.50}
ALLOWANCE = {"STM": 0.02, "PC": 0.005}


def expected_keys():
    return {(t, tau, v, n) for t in TASKS for tau in TAUS for v in VS for n in SIZES}


def load_reference(path):
    result = {}
    with open(path, newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["task", "tau", "v", "n", "paper", "sd"]:
            raise ValueError("reference header must be task,tau,v,n,paper,sd")
        for row in reader:
            key = (row["task"], float(row["tau"]), int(row["v"]), int(row["n"]))
            if key in result:
                raise ValueError("duplicate reference point")
            paper, sd = row["paper"].strip(), row["sd"].strip()
            if bool(paper) != bool(sd):
                raise ValueError("clipped paper and sd must both be blank")
            values = (float(paper), float(sd)) if paper else (None, None)
            if paper and (not all(math.isfinite(x) for x in values) or values[1] < 0):
                raise ValueError("nonfinite reference or negative SD")
            result[key] = values
    if set(result) != expected_keys():
        raise ValueError("reference must contain exactly the 576 Fig.8 points")
    return result


def middle_trials(path=MIDDLE):
    data = json.loads(Path(path).read_text())
    for key in ("base_seed", "rcond", "coupling_sum", "washout_train_test", "capacity", "sample_times"):
        expected = ("sum over d=0..500 of r2(d)-r2(500)"
                    if key == "capacity" else PROTOCOL[key])
        if data.get(key) != expected:
            raise ValueError("middle archive protocol mismatch: " + key)
    trials = []
    for trial in data["trials"]:
        rows = [row for row in trial["rows"] if row["tau"] in TAUS]
        trials.append(dict(trial, n=5, rows=rows, source="fujii-middle-20261214/trials.json"))
    validate_trials(trials, sizes=(5,))
    return trials


def validate_trials(trials, sizes=SIZES):
    seen = set()
    for trial in trials:
        key = trial["n"], trial["index"]
        if key in seen or key[0] not in sizes or key[1] not in range(20):
            raise ValueError("duplicate or unexpected instance")
        seen.add(key)
        rows = trial["rows"]
        if len(rows) != len(TAUS) or {r["tau"] for r in rows} != set(TAUS):
            raise ValueError("instance must contain eight distinct tau")
        if len(trial["couplings"]) != key[0] * (key[0]-1) // 2:
            raise ValueError("incorrect coupling count")
        for row in rows:
            if not math.isfinite(row["trace_error"]) or row["trace_error"] >= 1e-9:
                raise ValueError("density trace drift")
            error = row.get("full_density_max_abs_error", 0)
            if not math.isfinite(error) or error >= 1e-11:
                raise ValueError("direct evolution disagreement")
            for v in VS:
                for task in TASKS:
                    for field in ("total", "delay_zero", "raw_delay_500"):
                        if not math.isfinite(row["V%d" % v][task][field]):
                            raise ValueError("nonfinite capacity")
    if seen != {(n, i) for n in sizes for i in range(20)}:
        raise ValueError("archive requires 20 instances per size")


def hamiltonian(n, rng):
    import numpy as np
    basis = np.arange(1 << n)
    pzero = ((basis[:, None] & (1 << np.arange(n-1, -1, -1))) == 0).astype(float)
    matrix = np.diag(0.5 * (2*pzero-1).sum(axis=1))
    couplings = []
    for i in range(n):
        for j in range(i+1, n):
            coupling = float(rng.uniform(-0.5, 0.5))
            couplings.append(coupling)
            matrix[basis, basis ^ (1 << (n-1-i)) ^ (1 << (n-1-j))] += coupling
    return matrix, couplings


def features(matrix, bits, discard, tau, nodes=50, chunk=128):
    """Retained-state channel; bounded readout blocks avoid history[bit_mask].

    At N=7 the largest array is 4000*64*64 complex128 (262 MB).
    Operators use 23 MB; construction is one time/spin at a time. Together
    with readouts, targets and least squares this stays well below 1 GB,
    with single-thread BLAS and one instance per process.
    """
    import numpy as np
    dim = len(matrix)
    n = dim.bit_length()-1
    m = dim // 2
    energy, vectors = np.linalg.eigh(matrix)
    evolutions = (vectors * np.exp(-1j * tau * np.arange(1, nodes+1)[:, None, None]
                                   * energy / nodes)) @ vectors.T
    kraus = evolutions[-1].reshape(2, m, 2, m).transpose(2, 0, 1, 3).copy()
    state = np.zeros((m, m), complex)
    state[0, 0] = 1
    history = np.empty((len(bits)-discard, m, m), complex)
    trace_error = 0.
    for k, bit in enumerate(bits):
        if k >= discard:
            history[k-discard] = state
        op = kraus[bit]
        state = (op @ state @ op.conj().transpose(0, 2, 1)).sum(axis=0)
        trace_error = max(trace_error, float(abs(state.trace()-1)))
    if trace_error >= 1e-9:
        raise ArithmeticError("density trace drift")
    pzero = ((np.arange(dim)[:, None] & (1 << np.arange(n-1, -1, -1))) == 0)
    observed = np.empty((len(history), nodes, n))
    for bit in (0, 1):
        operators = np.empty((nodes, n, m, m), complex)
        for t, evolution in enumerate(evolutions):
            block = evolution[:, bit*m:(bit+1)*m]
            for spin in range(n):
                operators[t, spin] = block.conj().T @ (pzero[:, spin, None] * block)
        flat = operators.swapaxes(-1, -2).reshape(nodes*n, m*m).T
        for start in range(0, len(history), chunk):
            stop = min(start+chunk, len(history))
            indices = np.flatnonzero(bits[discard+start:discard+stop] == bit)+start
            values = history[indices].reshape(len(indices), m*m) @ flat
            observed[indices] = values.real.reshape(len(indices), nodes, n)
    return observed, trace_error


def direct_check(matrix, tau, nodes=50):
    import numpy as np
    from scipy.linalg import expm
    bits = np.array([0, 1, 1, 0, 1, 0, 0, 1])
    fast, _ = features(matrix, bits, 0, tau, nodes, chunk=3)
    dim = len(matrix)
    n = dim.bit_length()-1
    m = dim//2
    pzero = ((np.arange(dim)[:, None] & (1 << np.arange(n-1, -1, -1))) == 0)
    unitary = expm(-1j*matrix*tau/nodes)
    full = np.zeros((dim, dim), complex)
    full[0, 0] = 1
    error = 0.
    for k, bit in enumerate(bits):
        memory = full.reshape(2, m, 2, m).trace(axis1=0, axis2=2)
        full = np.kron(np.diag([1-bit, bit]), memory)
        for v in range(nodes):
            full = unitary @ full @ unitary.conj().T
            error = max(error, float(np.max(np.abs(fast[k, v]-full.diagonal().real @ pzero))))
    if error >= 1e-11:
        raise ArithmeticError("direct evolution disagreement")
    return error


def simulate_instance(job):
    n, index = job
    if n == 5:
        raise ValueError("N=5 must reuse the middle archive")
    import numpy as np
    from fujii_middle import scores
    from fujii_reservoir_capacity import targets
    coupling_seed, input_seed = np.random.SeedSequence([SEED, index]).spawn(2)
    matrix, couplings = hamiltonian(n, np.random.default_rng(coupling_seed))
    bits = np.random.default_rng(input_seed).integers(2, size=5000, dtype=np.int64)
    output = targets(bits, DELAYS)
    rows = []
    for tau in TAUS:
        readings, error = features(matrix, bits, 1000, tau)
        row = {"tau": tau, "trace_error": error}
        if index == 0:
            row["full_density_max_abs_error"] = direct_check(matrix, tau)
        for v in VS:
            row["V%d" % v] = scores(readings[:, 50//v-1::50//v], output)
        rows.append(row)
        del readings
    return {"n": n, "index": index, "couplings": couplings, "rows": rows}


def save_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, allow_nan=False, indent=2)+"\n")
    temporary.replace(path)


def simulate(output_dir, workers):
    if not 1 <= workers <= 4:
        raise ValueError("workers must be in 1..4")
    # Set before importing NumPy in this process or spawn children.
    for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
                 "VECLIB_MAXIMUM_THREADS", "BLIS_NUM_THREADS"):
        os.environ[name] = "1"
    middle = middle_trials()
    trials = []
    for n in SIZES:
        cache = Path(output_dir) / ("trials-N%d.json" % n)
        if n == 5:
            current = middle
        elif cache.exists():
            data = json.loads(cache.read_text())
            if data.get("protocol") != PROTOCOL:
                raise ValueError("cache protocol mismatch")
            current = data["trials"]
        else:
            jobs = [(n, i) for i in range(20)]
            if workers == 1:
                current = [simulate_instance(job) for job in jobs]
            else:
                with multiprocessing.get_context("spawn").Pool(workers) as pool:
                    current = pool.map(simulate_instance, jobs)
        validate_trials(current, sizes=(n,))
        save_json(cache, {"protocol": PROTOCOL, "trials": current})
        trials.extend(current)
        print("completed N=%d (20 instances)" % n, flush=True)
    data = {"protocol": PROTOCOL, "trials": trials}
    save_json(Path(output_dir)/"trials.json", data)
    return data


def compare(data, reference):
    trials = data["trials"]
    validate_trials(trials)
    # Forbid silently replacing the required existing N5 runs.
    if sorted((t for t in trials if t["n"] == 5), key=lambda t: t["index"]) != middle_trials():
        raise ValueError("N=5 differs from required middle archive")
    values, pc = {}, {}
    for trial in trials:
        for row in trial["rows"]:
            for v in VS:
                for task in TASKS:
                    key = (task, row["tau"], v, trial["n"])
                    score = row["V%d" % v][task]
                    values.setdefault(key, []).append(score["total"])
                    if task == "PC":
                        pc.setdefault(key, []).append(score["total"]-score["delay_zero"])
    rows, supplemental = [], []
    for key in sorted(reference):
        task, tau, v, n = key
        local, sd = mean(values[key]), stdev(values[key])
        paper, paper_sd = reference[key]
        delta = None if paper is None else local-paper
        limit = None if paper is None else 3*math.hypot(sd, paper_sd)/math.sqrt(20)+ALLOWANCE[task]
        rows.append(dict(task=task, tau=tau, v=v, n=n, paper=paper, sd=paper_sd,
                         local=local, local_sd=sd, delta=delta, limit=limit,
                         within_limit=None if delta is None else abs(delta) <= limit))
        if task == "PC":
            supplemental.append(dict(tau=tau, v=v, n=n, local=mean(pc[key]),
                                     local_sd=stdev(pc[key]),
                                     delta=None if paper is None else mean(pc[key])-paper))
    curves = []
    for task in TASKS:
        for v in VS:
            for tau in TAUS:
                points = [r for r in rows if (r["task"], r["v"], r["tau"]) == (task, v, tau)]
                visible = [r for r in points if r["delta"] is not None]
                rmse = math.sqrt(mean([r["delta"]**2 for r in visible])) if visible else None
                passed = sum(r["within_limit"] is True for r in visible)
                curves.append(dict(task=task, v=v, tau=tau, visible=len(visible),
                                   points_within=passed, rmse=rmse, rmse_limit=RMSE[task],
                                   passed=passed == 6 and rmse is not None and rmse <= RMSE[task]))
    metrics = dict(paper="arXiv:1602.08159v2 p.11 Fig.8", paper_reproduced=False,
                   protocol=PROTOCOL, rmse_limits=RMSE, reading_allowance=ALLOWANCE,
                   rule="six N points at fixed task,V,tau; all within combined 3SE + allowance and RMSE",
                   curves=curves, points=rows, pc_without_d0_supplement_only=supplemental,
                   max_trace_error=max(r["trace_error"] for t in trials for r in t["rows"]),
                   direct_checks=[dict(n=t["n"], tau=r["tau"], error=r["full_density_max_abs_error"])
                                  for t in trials for r in t["rows"] if "full_density_max_abs_error" in r])
    return metrics, rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--trials", type=Path, help="archive to recompute (no simulation)")
    parser.add_argument("--simulate", action="store_true")
    parser.add_argument("--workers", type=int, default=4, choices=range(1, 5))
    args = parser.parse_args(argv)
    if args.simulate and args.trials:
        parser.error("--simulate and --trials are mutually exclusive")
    reference = load_reference(args.reference)
    data = simulate(args.output.parent, args.workers) if args.simulate else json.loads(
        (args.trials or ARCHIVE).read_text())
    if data.get("protocol") != PROTOCOL:
        raise ValueError("archive protocol mismatch")
    metrics, rows = compare(data, reference)
    metrics["reference"] = args.reference.name
    save_json(args.output, metrics)
    with args.output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print("wrote metrics and comparison.csv; %d/96 curves passed" %
          sum(c["passed"] for c in metrics["curves"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
