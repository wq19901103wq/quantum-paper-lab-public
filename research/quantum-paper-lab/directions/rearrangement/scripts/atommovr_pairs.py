#!/usr/bin/env python3
"""Offline Fig.5c analysis; Python standard library, no pickle or simulation."""
import argparse
import ast
import csv
import hashlib
import json
import math
from pathlib import Path
import struct
import zipfile

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / "results/atommovr-fig5c-20261210"
AUTHOR = ROOT / "results/atommovr-fig5c-author-20261106/metrics.json"
N = [4, 16, 36, 64, 100, 144]
ALG = ["InsideOut", "NaiveParHung"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_npy(raw):
    """Read only primitive C-order NPY v1/v2/v3 with exact payload length."""
    require(raw[:6] == b"\x93NUMPY", "NPY magic")
    version = tuple(raw[6:8])
    require(version in [(1, 0), (2, 0), (3, 0)], "NPY version")
    width = 2 if version == (1, 0) else 4
    require(len(raw) >= 8 + width, "truncated NPY")
    size = int.from_bytes(raw[8:8 + width], "little")
    end = 8 + width + size
    require(end <= len(raw) and size <= 65536, "NPY header size")
    header = ast.literal_eval(raw[8 + width:end].decode("utf8" if version == (3, 0) else "latin1"))
    require(isinstance(header, dict) and header.get("fortran_order") is False, "C order required")
    shape = header.get("shape")
    require(isinstance(shape, tuple) and all(type(x) is int and x >= 0 for x in shape), "NPY shape")
    formats = {"|u1": "B", "|b1": "?", "<i8": "q", "<f8": "d", ">i8": ">q", ">f8": ">d"}
    descr = header.get("descr")
    require(isinstance(descr, str) and descr in formats, "unsupported dtype (objects forbidden)")
    fmt = formats[descr]
    fmt = fmt if fmt.startswith(">") else "<" + fmt
    count = math.prod(shape)
    require(len(raw) - end == count * struct.calcsize(fmt), "NPY payload size")
    return shape, [v[0] for v in struct.iter_unpack(fmt, raw[end:])]


def transition_bounds(small, large, shots):
    """Sharp Frechet bounds from success marginal counts."""
    return {"recovery": [max(0, large-small), min(shots-small, large)],
            "new_failure": [max(0, small-large), min(small, shots-large)]}


def transitions(left, right):
    require(len(left) == len(right), "transition lengths")
    return {"recovery": sum(not x and y for x, y in zip(left, right)),
            "new_failure": sum(x and not y for x, y in zip(left, right))}


ENDPOINTS = ROOT / "results/atommovr-pairs-20261215/endpoints.csv"


def read_endpoints(path, wrong, shots):
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    require(len(rows) == shots*len(N), "missing endpoints")
    summaries = {}
    for i, n in enumerate(N):
        vac = err = only_vac = only_err = both = 0
        for j, row in enumerate(rows[i*shots:(i+1)*shots]):
            require((int(row["n_targets"]), int(row["shot"])) == (n,j), "endpoint order")
            a, b = int(row["vacant"]), int(row["wrong_species"])
            require(min(a,b) >= 0 and a+b == wrong[i][j], "endpoint mismatch")
            vac += a
            err += b
            only_vac += a > 0 and b == 0
            only_err += b > 0 and a == 0
            both += min(a,b) > 0
        summaries[n] = dict(vacant_sites=vac, wrong_species_sites=err, vacancy_only=only_vac,
                            wrong_species_only=only_err, both=both)
    return summaries


def analyze(local=LOCAL, author_path=AUTHOR):
    local = Path(local)
    author_path = Path(author_path)
    metric = json.loads((local / "metrics.json").read_text())
    author = json.loads(author_path.read_text())
    require(metric["algorithms"] == author["algorithms"] == ALG, "algorithm order")
    require(metric["n_targets"] == author["n_targets"] == N, "target order")
    shots = metric["shots_per_algorithm_point"]
    require(shots == author["shots_per_algorithm_point"] == 1000, "paper budget")
    fields = {}
    with zipfile.ZipFile(local / "arrays.npz") as archive:
        for name in ("filling_fraction", "wrong_places", "atoms_in_array", "n_targets"):
            shape, values = read_npy(archive.read(name + ".npy"))
            require(shape == (2, 6, shots), name + " shape")
            fields[name] = [[values[(a*6+p)*shots:(a*6+p+1)*shots]
                             for p in range(6)] for a in range(2)]
    shape, pool = read_npy((local / "initial-pool.npy").read_bytes())
    require(shape == (shots, 20, 20, 2), "pool shape")
    require(all(x in (0, 1) for x in pool), "binary pool")
    require(all(pool[i] + pool[i+1] <= 1 for i in range(0, len(pool), 2)), "dual occupancy")
    counts = [[sum(pool[s*800+c:(s+1)*800:2]) for c in range(2)] for s in range(shots)]
    # Verify scheduler's deterministic point/batch ordering against every saved column.
    with zipfile.ZipFile(local / "batches.zip") as archive:
        batch_files = [archive.read(n) for n in sorted(archive.namelist()) if n.endswith(".json")]
    require(len(batch_files) == 240, "expected 240 batches")
    coverage = [[False]*shots for _ in N]
    for raw in batch_files:
        batch = json.loads(raw)
        p, lo, hi = batch["point"], batch["shot_start"], batch["shot_stop"]
        require(0 <= p < 6 and 0 <= lo < hi <= shots, "batch coordinates")
        require(batch["target_side"]**2 == N[p] and batch["shots_per_algorithm"] == hi-lo, "batch size")
        require(not any(coverage[p][lo:hi]), "duplicate shots")
        coverage[p][lo:hi] = [True]*(hi-lo)
        for a in range(2):
            for field in fields:
                require(fields[field][a][p][lo:hi] == batch["results"][a][field], "batch column mismatch")
    require(all(all(x) for x in coverage), "missing shots")
    require(min(sum(c) for c in counts) >= max(N), "possible reload")
    endpoints = read_endpoints(ENDPOINTS, fields["wrong_places"][1], shots)
    rows, algorithms = [], []
    for a, name in enumerate(ALG):
        successes, points, flags = [], [], []
        for p, target in enumerate(N):
            fill = fields["filling_fraction"][a][p]
            require(all(math.isfinite(f) and 0 <= f <= 1 for f in fill), "fill range")
            require(fields["n_targets"][a][p] == [target]*shots, "target counts")
            deficits = [round((1-f)*target) for f in fill]
            require(all(abs((1-f)*target-d) <= 1e-8 for f, d in zip(fill, deficits)), "fractional site")
            wrong = fields["wrong_places"][a][p]
            require(all(type(w) is int and 0 <= w <= target for w in wrong), "wrong places range")
            success = [f == 1 for f in fill]
            s = sum(success)
            successes.append(s)
            flags.append(success)
            require(s == metric["successes"][a][p], "metric successes")
            require(abs(s/shots-metric["success_rate"][a][p]) < 1e-12, "metric rate")
            ar = author["successes"][a][p]
            require(abs(ar/shots-author["success_rate"][a][p]) < 1e-12, "author rate")
            insufficient = [sum(c[k] < target//2 for c in counts) for k in range(2)]
            mismatch = sum(total != sum(c) for total, c in zip(fields["atoms_in_array"][a][p], counts))
            point = dict(n_targets=target, successes=s, failures=shots-s,
                         initial_insufficient_by_species=insufficient,
                         initial_insufficient_either=sum(any(x < target//2 for x in c) for c in counts),
                         failure_with_pool_supply_sufficient=sum(not ok and min(c) >= target//2 for ok, c in zip(success, counts)),
                         unfilled_or_wrong_sites_total=sum(deficits),
                         wrong_places_equals_deficit=wrong == deficits,
                         wrong_places_total=sum(wrong),
                         wrong_species_sites_total_bounds=[0, sum(deficits)],
                         vacant_target_sites_total_bounds=[0, sum(deficits)],
                         final_total_differs_from_saved_initial=mismatch)
            split = endpoints[target] if a == 1 else {k: 0 for k in endpoints[target]}
            require(wrong == deficits, "unexpected deficit")
            require(sum(split[k] for k in ("vacancy_only", "wrong_species_only", "both")) == shots-s,
                    "inconsistent failure split")
            point["endpoint_counts"] = split
            points.append(point)
            rows.append(dict(algorithm=name, n_targets=target, shots=shots, local_successes=s,
                             author_successes=ar, local_rate=s/shots, author_rate=ar/shots,
                             difference_pp=100*(s-ar)/shots, failures=shots-s,
                             deficit_sites=sum(deficits), **split, pool_insufficient_either=point["initial_insufficient_either"]))
        adjacent = [dict(from_n=N[p], to_n=N[p+1],
                         same_column=transitions(flags[p], flags[p+1]),
                         arbitrary_pairing_bounds=transition_bounds(successes[p], successes[p+1], shots))
                    for p in range(5)]
        endpoint = transitions(flags[0], flags[-1])
        algorithms.append(dict(algorithm=name, points=points, adjacent=adjacent,
                               same_column_endpoint=endpoint,
                               same_column_nonmonotone_failure_shots=sum(
                                   any(not flags[p][s] and flags[q][s] for p in range(6) for q in range(p+1, 6))
                                   for s in range(shots)),
                               local_endpoint_change_pp=100*(successes[-1]-successes[0])/shots,
                               author_endpoint_change_pp=100*(author["successes"][a][-1]-author["successes"][a][0])/shots,
                               endpoint_change_difference_pp=100*((successes[-1]-successes[0])-
                                   (author["successes"][a][-1]-author["successes"][a][0]))/shots))
    files = [ENDPOINTS, local / "batches.zip", local / "initial-pool.npy", local / "arrays.npz", local / "metrics.json", author_path,
             ROOT / "scripts/run_atommovr_fig5c.py"]
    return dict(scope="Fig.5c, same draws, baseline endpoint replay", shots_per_algorithm_point=shots,
                pairing_status="fixed benchmark copies each input, no reload; local shots paired, author not paired",
                decomposition_note="bounds from original fields only; endpoint counts from instrumented replay of NaiveParHung, InsideOut had zero deficits",
                initial_species_min=[min(c[k] for c in counts) for k in range(2)],
                initial_species_max=[max(c[k] for c in counts) for k in range(2)],
                algorithms=algorithms,
                sha256={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}), rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="DIR/metrics.json")
    args = parser.parse_args()
    metrics, rows = analyze()
    require(args.output.name == "metrics.json", "output must be DIR/metrics.json")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, lineterminator="\n", fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({"output": str(args.output), "algorithms": [
        {k: a[k] for k in ("algorithm", "adjacent", "same_column_nonmonotone_failure_shots",
                           "local_endpoint_change_pp", "author_endpoint_change_pp", "endpoint_change_difference_pp")}
        for a in metrics["algorithms"]]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
