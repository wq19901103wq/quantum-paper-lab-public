"""Fig. 10 readout noise: simulate or reanalyse clouds, without assigning paper parameters.

Run from control/: python3 scripts/fujii_noise.py --reference reference.csv
--ideal results/fujii-middle-20261214/trials.json --simulate --workers 4
--output results/noise/metrics.json
Offline: replace --simulate with --trials results/noise/trials.json.
NumPy/SciPy are needed only for simulation; comparison uses the standard library.
"""
import argparse
import csv
import json
import math
from pathlib import Path
import statistics

TAUS = (.5, 1., 2., 4.)
VS = (1, 2, 5, 10, 25, 50)
SIGMAS = (0., 1e-6, 1e-5, 1e-4, 1e-3)
MODELS = ("variance", "std")
N = 20
SEED = 160208159
FIELDS = ("sigma", "point", "stm", "pc", "stm_sd", "pc_sd")


def read_reference(path):
    """Accept 1..24 anonymous points per color; never infer tau or V."""
    groups = {s: [] for s in SIGMAS}
    with Path(path).open(newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(FIELDS):
            raise ValueError("reference columns must be " + ",".join(FIELDS))
        for raw in reader:
            row = {k: (raw[k] if k == "point" else float(raw[k])) for k in FIELDS}
            sigma = row["sigma"]
            if sigma not in groups or not row["point"]:
                raise ValueError("Unknown sigma or empty point")
            if any(not math.isfinite(row[k]) for k in FIELDS if k != "point"):
                raise ValueError("Reference values must be finite")
            if row["stm_sd"] < 0 or row["pc_sd"] < 0:
                raise ValueError("SD cannot be negative")
            groups[sigma].append(row)
    for sigma, rows in groups.items():
        if not 1 <= len(rows) <= 24 or len({r["point"] for r in rows}) != len(rows):
            raise ValueError(f"sigma={sigma:g}: require 1..24 unique points")
    return groups


def maximum_matching(paper, local):
    """Maximum cardinality matching with a separate tolerance on each axis."""
    edges, details = [], {}
    for i, p in enumerate(paper):
        neighbors = []
        for j, q in enumerate(local):
            d = {}
            for axis, allowance in (("stm", .02), ("pc", .005)):
                d["delta_" + axis] = q[axis] - p[axis]
                d["limit_" + axis] = 3 * math.hypot(p[axis+"_sd"], q[axis+"_sd"]) / math.sqrt(N) + allowance
            if all(abs(d["delta_"+a]) <= d["limit_"+a] for a in ("stm", "pc")):
                neighbors.append(j)
                details[i, j] = d
        edges.append(neighbors)
    owners = {}

    def augment(i, seen):
        for j in edges[i]:
            if j in seen:
                continue
            seen.add(j)
            if j not in owners or augment(owners[j], seen):
                owners[j] = i
                return True
        return False

    for i in range(len(paper)):
        augment(i, set())
    pairs = sorted((i, j, details[i, j]) for j, i in owners.items())
    return pairs


def _finite(value):
    value = float(value)
    if not math.isfinite(value):
        raise ValueError("Non-finite trial score")
    return value


def clouds(trials, model=None, sigma=0., omit_zero=False):
    """Validate all 20 instances and summarize the predeclared 4 x 6 grid."""
    if len(trials) != N or {t["index"] for t in trials} != set(range(N)):
        raise ValueError("Require exactly 20 unique trial indices 0..19")
    samples = {(tau, v): {"stm": [], "pc": []} for tau in TAUS for v in VS}
    for trial in trials:
        rows = [r for r in trial["rows"] if r["tau"] in TAUS]
        if len(rows) != len(TAUS) or {r["tau"] for r in rows} != set(TAUS):
            raise ValueError("Require the four declared tau values exactly once")
        for row in rows:
            scores = row if model is None else row[model][f"{sigma:g}"]
            for v in VS:
                for task in ("STM", "PC"):
                    entry = scores[f"V{v}"][task]
                    total = _finite(entry["total"])
                    if omit_zero and task == "PC":
                        total -= _finite(entry["delay_zero"])
                    samples[row["tau"], v][task.lower()].append(total)
    result = []
    for (tau, v), axes in samples.items():
        point = {"point": f"tau={tau:g};V={v}", "tau": tau, "V": v}
        for axis, values in axes.items():
            point[axis] = statistics.mean(values)
            point[axis+"_sd"] = statistics.stdev(values)
        result.append(point)
    return result


def compare(reference, ideal, noisy):
    summaries, records = [], []
    # Each interpretation and PC convention gets its own independent matching.
    for model in MODELS:
        for omit in (False, True):
            name = model + ("_pc_without_d0" if omit else "")
            for sigma in SIGMAS:
                paper = reference[sigma]
                local = clouds(ideal["trials"], omit_zero=omit) if sigma == 0 else clouds(
                    noisy["trials"], model, sigma, omit)
                pairs = maximum_matching(paper, local)
                used_p, used_l = {i for i, _, _ in pairs}, {j for _, j, _ in pairs}
                summaries.append({
                    "model": name, "sigma": sigma, "paper_count": len(paper),
                    "simulation_count": len(local), "matched_count": len(pairs),
                    "paper_minus_simulation_count": len(paper)-len(local),
                    "unmatched_paper": [p["point"] for i, p in enumerate(paper) if i not in used_p],
                    "unmatched_simulation": [p["point"] for j, p in enumerate(local) if j not in used_l],
                })
                entries = [(i, j, d, "matched") for i, j, d in pairs]
                entries += [(i, None, {}, "unmatched_paper") for i in range(len(paper)) if i not in used_p]
                entries += [(None, j, {}, "unmatched_simulation") for j in range(len(local)) if j not in used_l]
                for i, j, delta, status in entries:
                    record = {"model": name, "sigma": sigma, "status": status}
                    for prefix, point in (("paper", paper[i] if i is not None else {}),
                                          ("simulation", local[j] if j is not None else {})):
                        record.update({prefix+"_"+k: point.get(k, "") for k in
                                       ("point", "stm", "pc", "stm_sd", "pc_sd")})
                    record.update(delta)
                    records.append(record)
    return {"source": "arXiv:1602.08159v2 p13 Fig.10",
            "scope": "cloud distribution diagnostic only; no ESN or whole-paper acceptance",
            "rule": "maximum one-to-one matching; each axis abs(delta) <= "
                    "3*hypot(paper_sd,simulation_sd)/sqrt(20)+allowance",
            "allowance": {"stm": .02, "pc": .005},
            "selection": "all 24 predeclared tau,V points; no parameter assignment to paper points",
            "groups": summaries}, records


def simulate_trial(index):
    # Keep the comparison/import path usable in a standard-library-only environment.
    import numpy as np
    from fujii_middle import scores
    from fujii_capacity_sweep import DELAYS
    from fujii_reservoir_capacity import features, hamiltonian, targets

    coupling_seed, input_seed = np.random.SeedSequence([SEED, index]).spawn(2)
    matrix, couplings = hamiltonian(np.random.default_rng(coupling_seed), False)
    bits = np.random.default_rng(input_seed).integers(2, size=5000, dtype=np.int64)
    output = targets(bits, DELAYS)
    rows = []
    for ti, tau in enumerate(TAUS):
        readings, trace_error = features(matrix, bits, 1000, False, tau, 50)
        # Independent at every time/node/spin, including both train and test.
        # Same normals across sigma interpretations and V subsets for sensitivity.
        rng = np.random.default_rng(np.random.SeedSequence([SEED, index, 10, ti]))
        normals = rng.standard_normal(readings.shape)
        row = {"tau": tau, "trace_error": trace_error}
        fits = {}
        for model in MODELS:
            row[model] = {}
            for sigma in SIGMAS[1:]:
                std = math.sqrt(sigma) if model == "variance" else sigma
                if std not in fits:
                    noisy = readings + std * normals
                    fits[std] = {f"V{v}": scores(noisy[:, 50//v-1::50//v], output) for v in VS}
                row[model][f"{sigma:g}"] = fits[std]
        rows.append(row)
    print(f"Noise reservoir {index+1}/{N}", flush=True)
    return {"index": index, "couplings": couplings, "rows": rows}


def simulate(workers):
    from concurrent.futures import ProcessPoolExecutor
    if workers == 1:
        trials = list(map(simulate_trial, range(N)))
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            trials = list(pool.map(simulate_trial, range(N)))
    return {"base_seed": SEED, "washout_train_test": [1000, 3000, 1000],
            "tau": TAUS, "V": VS, "sigma": SIGMAS[1:],
            "capacity": "sum d=0..500 of r2(d)-r2(500); PC d0 sensitivity from same fit",
            "models": {"variance": "std=sqrt(sigma)", "std": "std=sigma"},
            "noise_seed": "SeedSequence([160208159,index,10,tau_index])",
            "noise_pairing": "same full 50-node standard normals across sigma,model,V",
            "coupling_input_seed": "SeedSequence([160208159,index]).spawn(2)",
            "readout": "all train and test (1+Z)/2 signals; independent Gaussian; no clipping",
            "trials": trials}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--ideal", type=Path, default=Path(__file__).resolve().parents[1]
                        / "results/fujii-middle-20261214/trials.json")
    parser.add_argument("--output", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--simulate", action="store_true")
    mode.add_argument("--trials", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args(argv)
    if args.workers < 1:
        parser.error("--workers must be positive")
    # Check inputs before launching an expensive full simulation.
    reference = read_reference(args.reference)
    ideal = json.loads(args.ideal.read_text())
    for omit in (False, True):
        clouds(ideal["trials"], omit_zero=omit)
    destinations = [args.output.resolve(), args.output.with_name("comparison.csv").resolve()]
    if args.simulate:
        destinations.append(args.output.with_name("trials.json").resolve())
    inputs = {args.ideal.resolve(), args.reference.resolve()}
    if args.trials:
        inputs.add(args.trials.resolve())
    if len(set(destinations)) != len(destinations) or inputs.intersection(destinations):
        parser.error("Output files must be distinct and must not overwrite inputs")
    noisy = simulate(args.workers) if args.simulate else json.loads(args.trials.read_text())
    # Preserve expensive simulation output even if a later comparison fails.
    if args.simulate:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.with_name("trials.json").write_text(json.dumps(noisy, indent=2, allow_nan=False)+"\n")
    metrics, records = compare(reference, ideal, noisy)
    metrics["inputs"] = {"reference": args.reference.name, "ideal": args.ideal.name,
                         "trials": "trials.json" if args.simulate else args.trials.name}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")
    columns = ["model", "sigma", "status"] + [
        prefix+"_"+k for prefix in ("paper", "simulation")
        for k in ("point", "stm", "pc", "stm_sd", "pc_sd")] + [
        "delta_stm", "delta_pc", "limit_stm", "limit_pc"]
    with args.output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


if __name__ == "__main__":
    main()
