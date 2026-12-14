"""Offline BB72 whole-stream bootstrap; does not decode or infer author error bars."""
import argparse
from collections import Counter
import csv
from itertools import combinations_with_replacement
import json
from math import factorial, isfinite
from pathlib import Path
import graphqec_band as band

SEED = 250219971  # Enumeration uses no RNG; used by sampling tests only.
COMMIT = "51c40743d9cb83a468c4512e34752ea807f1ce21"
SHA = "b1cab7acaafb7eb2b128b566cd14d606c5185910c4380b2f17e97974e40028b5"
REF = {0.005: (6116, 37034, 0.006646518870959517, 10),
       0.0055: (9036, 54814, 0.010003523067172837, 11)}


def rate(total, shots):
    """q=total/(12*shots), L=(1-(1-2q)**(1/6))/2; real branch 0<=q<=1/2."""
    if shots <= 0 or not isfinite(total) or not 0 <= total <= 6*shots:
        raise ValueError("invalid rate domain")
    return (1-(1-total/(6*shots))**(1/6))/2


def multisets(n):
    if type(n) is not int or n < 1:
        raise ValueError("positive stream count required")
    for indices in combinations_with_replacement(range(n), n):
        weight = factorial(n)
        for c in Counter(indices).values():
            weight //= factorial(c)
        yield indices, weight


def distribution(streams):
    """Equal-probability resampling of whole (error-bit total, shots) streams."""
    if not streams or any(type(t) is not int or type(n) is not int or
                          n <= 0 or not 0 <= t <= 6*n for t, n in streams):
        raise ValueError("invalid stream counts")
    out = Counter()
    for indices, weight in multisets(len(streams)):
        out[rate(sum(streams[i][0] for i in indices),
                 sum(streams[i][1] for i in indices))] += weight
    return sorted(out.items())


def quantile(dist, num):
    """Inverse weighted empirical CDF at num/1000, no interpolation."""
    target = (sum(w for _, w in dist)*num+999)//1000
    acc = 0
    for value, weight in sorted(dist):
        acc += weight
        if acc >= target:
            return value
    raise ValueError("empty distribution")


def interval(dist):
    return [quantile(dist, 25), quantile(dist, 975)]


def independent_interval(a, b, dp):
    """Exact product weights; locate percentile and snap to actual support.

    Eighty floating bisections bracket the CDF jump; final selection uses
    integer CDF counts at nearby actual differences, without Monte Carlo.
    """
    # Row for fixed A: sorted B-A. CDF uses actual floating differences.
    bv = [v for v, _ in b]
    prefix = [0]
    for _, w in b:
        prefix.append(prefix[-1]+w)
    def upper(x, av):
        lo, hi = 0, len(bv)
        while lo < hi:
            mid = (lo+hi)//2
            if bv[mid]-av <= x:
                lo = mid+1
            else:
                hi = mid
        return lo
    def count(x):
        return sum(w*prefix[upper(x, av)] for av, w in a)
    mass = sum(w for _, w in a)*prefix[-1]
    result = []
    for num in (25, 975):
        target = (mass*num+999)//1000
        lo, hi = bv[0]-a[-1][0]-1, bv[-1]-a[0][0]+1
        for _ in range(80):
            mid = (lo+hi)/2
            if count(mid) >= target:
                hi = mid
            else:
                lo = mid
        candidates = set()
        for av, _ in a:
            i = upper(hi, av)
            candidates.update(bv[j]-av for j in range(max(0, i-2), min(len(bv), i+2)))
        # Binary search candidate support with exact integer cumulative mass.
        values = sorted(candidates)
        left, right = 0, len(values)-1
        while left < right:
            mid = (left+right)//2
            if count(values[mid]) >= target:
                right = mid
            else:
                left = mid+1
        result.append(values[left]/dp)
    return result


def streams(row):
    return [(sum(i*c for i, c in enumerate(r["wrong_bits_histogram"])),
             sum(r["wrong_bits_histogram"])) for r in row["ranks"]]


def validate(folder, p, config=None):
    run = band.read(folder/"run.json")
    records = band.read(folder/"metrics.json")["records"]
    if (run["status"] != "passed" or run["commit"] != COMMIT or
            run["source_csv_sha256"] != SHA or
            (run["stim"], run["ldpc"]) != ("1.15.0", "2.3.6")):
        raise ValueError("incomplete run, source, commit or version mismatch")
    cfg = run["config"]
    if (cfg["code"] != dict(code_type="ETHBBCode", profile_name="[[72,12,6]]", check_basis="Z") or
            cfg["decoder"] != dict(name="BPOSD", max_iter=3000, osd_order=10) or
            cfg["dataset"]["seed"] != 424242 or cfg["dataset"]["rmax_range"] != 5 or
            cfg["distributed"]["ntasks_per_node"] != 8 or
            any(cfg["metrics"][k] != v for k, v in
                dict(chunk_size=10000, batch_size=25, num_fails_required=1000).items()) or
            (config is not None and cfg != config)):
        raise ValueError("author configuration mismatch")
    if len(records) != 1 or records[0]["p"] != p:
        raise ValueError("expected one complete point")
    row = records[0]
    for k in ("shots", "author_shots", "failed_shots", "failed_qubits",
              "author_failed_shots", "author_failed_qubits"):
        if type(row[k]) is not int or row[k] < 0:
            raise ValueError("invalid integer count")
    f, t, center, _ = REF[p]
    if (row["author_failed_shots"], row["author_failed_qubits"], row["author_per_round"]) != (f, t, center):
        raise ValueError("author CSV reference mismatch")
    result = band.compare(row)
    if "difference" in row and (not isfinite(row["difference"]) or
                              abs(row["difference"]-result["difference"]) > 1e-15):
        raise ValueError("stored difference mismatch")
    return row, result, cfg


def calculate(raw, locked=band.BAND/"locked"):
    old, a, cfg = validate(locked, 0.005)
    new, b, _ = validate(raw, 0.0055, cfg)
    sa, sb = streams(old), streams(new)
    da, db = distribution(sa), distribution(sb)
    for row, dist in ((a, da), (b, db)):
        row["local_bootstrap_low"], row["local_bootstrap_high"] = interval(dist)
        row["author_csv_line"] = REF[row["p"]][3]
        row["paper_table1_center"] = 0.00665 if row["p"] == 0.005 else None
        row["paper_table1_difference"] = row["local_per_round"]-0.00665 if row["p"] == 0.005 else None
        row["paper_reproduced"] = False
    dp = 0.0005
    paired = Counter()
    for indices, weight in multisets(8):
        x = rate(sum(sa[i][0] for i in indices), 80000)
        y = rate(sum(sb[i][0] for i in indices), 80000)
        paired[(y-x)/dp] += weight
    author = (b["author_per_round"]-a["author_per_round"])/dp
    local = (b["local_per_round"]-a["local_per_round"])/dp
    return dict(paper_reproduced=False, records=[a, b], source_csv_sha256=SHA,
                inputs=dict(commit=COMMIT,
                            stim="1.15.0", ldpc="2.3.6"),
                bootstrap=dict(unit="whole 10000-shot stream", streams=8, multisets=6435,
                               ordered_resamples=8**8, seed_for_sampling_tests=SEED,
                               quantile="inverse weighted CDF at .025 and .975",
                               scope="local sampling only; no author uncertainty inferred"),
                slope=dict(local=local, author_csv=author, difference=local-author,
                           paired_interval=interval(sorted(paired.items())),
                           independent_interval=independent_interval(da, db, dp),
                           scope="same-seed pairing is an assumption, not proof of identical noise"),
                limitations=["This comparison reads saved BP+OSD counts. Table 1 only covers p=.005.",
                             "Pointwise verdict unchanged; bootstrap is descriptive."])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=band.ROOT/"graphqec-neighbor-20261215/raw")
    parser.add_argument("--locked", type=Path, default=band.BAND/"locked")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = calculate(args.raw, args.locked)
    payload = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+"\n"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(payload, encoding="utf-8", newline="\n")
    with args.output.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=result["records"][0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["records"])


if __name__ == "__main__":
    main()
