"""Compare BB72 BP-OSD runs with the published counts, treating a shot as a cluster."""
import argparse
import csv
import hashlib
import json
from math import hypot, isclose, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "results"
BAND = ROOT / "graphqec-band-20261215"
PILOT = ROOT / "graphqec-comparison-grid-20261209"
HIGH = ROOT / "graphqec-bposd-budget-20261211"
TABLE = {"BPOSD": 0.00665, "GraphQEC": 0.00153}
PANEL = [(BAND / "raw", [0.0035, 0.004, 0.0045]), (BAND / "table1", [0.005]), (BAND / "locked", [0.005]), (BAND / "alternate", [0.005]), (HIGH, [0.0075])]


def squares(failed, total):
    """Extrema of sum(K²), with exactly failed nonzero K, each in 1..12."""
    if not 0 <= failed <= total <= 12 * failed:
        raise ValueError("inconsistent number of block and bit errors")
    if not failed:
        return 0, 0
    # Move one unit from large to small to minimize, or the reverse to maximize.
    a, b = divmod(total, failed)
    q, r = divmod(total - failed, 11)
    return (failed - b) * a*a + b * (a+1)**2, 144*q + (failed-q) + 2*r + r*r


def rate_and_se(n, total, ss):
    """Delta-method error for the sample mean of K, transformed to a per-round LER."""
    if n < 2 or not 0 <= total < 6*n or n*ss < total**2:
        raise ValueError("invalid BB72 moments")
    base = 1 - total / (6*n)
    var = (n*ss - total**2) / (n*(n-1))
    return (1 - base**(1/6))/2, base**(-5/6) * sqrt(var/n) / 72


def compare(row, seed=424242):
    n, s, f = row["shots"], row["failed_qubits"], row["failed_shots"]
    if n != row["author_shots"] or n != 80000:
        raise ValueError("shot budget")
    if [rank["seed"] for rank in row["ranks"]] != list(range(seed, seed+8)):
        raise ValueError("missing or duplicate rank")
    hist = [0]*13
    for rank in row["ranks"]:
        h = rank["wrong_bits_histogram"]
        if len(h) != 13 or any(type(x) is not int or x < 0 for x in h) or sum(h) != 10000:
            raise ValueError("rank histogram")
        hist = [a+b for a, b in zip(hist, h)]
    if n-hist[0] != f or sum(i*h for i, h in enumerate(hist)) != s:
        raise ValueError("histogram disagrees with counts")
    local, se = rate_and_se(n, s, sum(i*i*h for i, h in enumerate(hist)))
    af, at = row["author_failed_shots"], row["author_failed_qubits"]
    if af > n:
        raise ValueError("author failures exceed shots")
    low, high = squares(af, at)
    author, se_min = rate_and_se(n, at, low)
    _, se_max = rate_and_se(n, at, high)
    if not all(isclose(v, row[k], abs_tol=1e-15, rel_tol=0)
               for v, k in [(local, "per_round"), (author, "author_per_round")]):
        raise ValueError("rate disagrees with counts")
    d = local-author
    narrow, wide = [3*hypot(se, x) for x in (se_min, se_max)]
    return dict(p=row["p"], shots=n, author_per_round=author, local_per_round=local,
                difference=d, local_se=se, author_se_min=se_min, author_se_max=se_max,
                narrow_3se=narrow, wide_3se=wide,
                verdict="within" if abs(d)<narrow else "outside" if abs(d)>wide else "undetermined",
                author_failed_qubits=at, failed_qubits=s, bit_count_difference=s-at,
                author_failed_shots=af, failed_shots=f, block_count_difference=f-af,
                author_block_rate=af/n, local_block_rate=f/n, block_rate_difference=(f-af)/n)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def input_digests(upstream):
    """Replay only the detector sampler, not decoding. Hash complete ordered bit matrices."""
    import sys
    sys.path.insert(0, str(upstream.resolve()))
    import stim
    from graphqec.qecc import get_code
    run = read(BAND / "table1" / "run.json")
    cfg = run["config"]
    if read(upstream / "configs/benchmark/bposd_acc/BB72.json") != cfg:
        raise ValueError("BB72 configuration changed")
    spec = cfg["code"].copy()
    code = get_code(spec.pop("code_type"), **spec)
    dem = code.get_dem(5, physical_error_rate=0.005)
    ranks = []
    for seed in range(424242, 424250):
        syn, obs, _ = dem.compile_sampler(seed=seed).sample(10000)
        ranks.append(dict(seed=seed, syndrome=hashlib.sha256(syn.tobytes()).hexdigest(),
                          observables=hashlib.sha256(obs.tobytes()).hexdigest()))
    return dict(stim=stim.__version__, shots_per_rank=10000, p=0.005,
                detectors=dem.num_detectors, observables=dem.num_observables, ranks=ranks)


def input_matches():
    sets = []
    for name, version in [("table1", "1.16.0"), ("locked", "1.15.0")]:
        data = read(BAND / name / "inputs.json")
        if (data["stim"] != version or data["shots_per_rank"] != 10000
                or data["p"] != 0.005 or data["observables"] != 12
                or [r["seed"] for r in data["ranks"]] != list(range(424242, 424250))):
            raise ValueError("wrong sampler or seeds")
        sets.append([(r["syndrome"], r["observables"]) for r in data["ranks"]])
    first, second = sets
    return [[i for i, x in enumerate(first) if x == y] for y in second]


def calculate():
    pilot = read(PILOT / "metrics.json")
    grid = {(r["p"], r["method"]): r for r in pilot["records"]}
    rows, table_hist = [], {}
    for folder, expected in PANEL:
        run = read(folder / "run.json")
        if (run["status"] != "passed" or run["source_csv_sha256"] != pilot["author_csv_sha256"]
                or run["commit"] != "51c40743d9cb83a468c4512e34752ea807f1ce21"):
            raise ValueError(f"incomplete run or incompatible source in {folder.name}")
        expected_versions = ("1.15.0", "2.3.6") if folder.name in {"locked", "alternate"} else ("1.16.0", "2.4.1")
        if (run["stim"], run["ldpc"]) != expected_versions:
            raise ValueError("unexpected Stim / ldpc versions")
        records = read(folder / "metrics.json")["records"]
        if [r["p"] for r in records] != expected:
            raise ValueError("wrong noise grid")
        for r in records:
            seed = 524242 if folder.name == "alternate" else 424242
            if run["config"]["dataset"]["seed"] != seed:
                raise ValueError("wrong initial seed")
            a = compare(r, seed)
            p = a["p"]
            a.update(first_seed=seed, stim=run["stim"], ldpc=run["ldpc"])
            if p == 0.005:
                table_hist[folder.name] = [x["wrong_bits_histogram"] for x in r["ranks"]]
            for method in TABLE:
                old = grid[p, method]
                ref = old["author_logical_failure_rate_per_round"]
                if old["shots"] != 1024 or (method == "BPOSD" and ref != r["author_per_round"]):
                    raise ValueError("pilot source mismatch")
                a[method+"_author"] = ref
                a[method+"_author_shots"] = old["author_shots"]
                a[method+"_pilot"] = old["logical_failure_rate_per_round"]
                a[method+"_pilot_difference"] = a[method+"_pilot"] - ref
            rows.append(a)
    point, locked, alternate = [r for r in rows if r["p"] == 0.005]
    first, second = table_hist["table1"], table_hist["locked"]
    # Equality of histograms cannot establish shot-level identity.
    matches = [[i for i, x in enumerate(first) if x == y] for y in second]
    return dict(paper_reproduced=False, scope="BB72 BP-OSD fixed budgets only",
                source_csv_sha256=pilot["author_csv_sha256"], records=rows,
                table1=dict(p=0.005, printed=TABLE,
                            bposd_difference=point["local_per_round"] - TABLE["BPOSD"],
                            locked_difference=locked["local_per_round"] - TABLE["BPOSD"],
                            locked_minus_current=locked["local_per_round"] - point["local_per_round"],
                            matching_current_ranks_for_each_locked_rank=matches,
                            input_matches_for_each_locked_rank=input_matches(),
                            alternate_difference=alternate["local_per_round"] - TABLE["BPOSD"],
                            nn_pilot_difference=point["GraphQEC_pilot"] - TABLE["GraphQEC"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--sampler", type=Path, help="Only fingerprint inputs using the specified upstream tree")
    args = parser.parse_args()
    output = args.output
    if args.sampler:
        fingerprints = input_digests(args.sampler)
        output.write_text(json.dumps(fingerprints, indent=2)+"\n")
        raise SystemExit(0)
    result = calculate()
    output.parent.mkdir(exist_ok=True, parents=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    with output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=result["records"][0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["records"])
