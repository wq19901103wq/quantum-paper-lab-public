"""Offline BB72 low-noise five-point multi-chunk comparison, standard library only.

The host samples the five low-noise BB72 points (p=.001, .0015, .002, .0025, .003)
under the locked Stim 1.15.0 / ldpc 2.3.6 stack as consecutive 10000-shot chunks
per rank and writes them to chunks.json.  This script validates the chunks, forms
the balanced allocation used for the table (first r of eight ranks receive one
extra chunk, where q,r = divmod(shots//10000, 8)), exhausts all C(8,r) balanced
allocations for allocation sensitivity, and merges the five new points with the
archived nine-point locked table into a fourteen-point comparison.

Author per-stream chunk allocation and stopping are not public, so all samples
are fixed and none are filtered.

CLI:
  python3 -B scripts/graphqec_multichunk.py \
      --raw chunks.json \
      --locked results/graphqec-locked-20261215/metrics.json \
      --output dir/metrics.json
"""
import argparse
from collections import Counter
import csv
import json
from itertools import combinations
from math import hypot, isfinite
from pathlib import Path

import graphqec_band as band
from graphqec_locked import CSV_FIELDNAMES, LOCKED
from graphqec_neighbor import COMMIT, SHA

CHUNK = 10000
RANKS = 8
FIRST_SEED = 424242
LOCKED_POINTS = [0.0035, 0.004, 0.0045, 0.005, 0.0055, 0.006, 0.0065, 0.007, 0.0075]
SOURCE = "graphqec-multichunk-20261215/chunks.json"

# full_acc_results.csv header-inclusive rows 2-6 (same source SHA as the locked table).
LOW = {
    0.001: dict(shots=7_960_000, author_failed_shots=1004, author_failed_qubits=6406, line=2),
    0.0015: dict(shots=1_810_000, author_failed_shots=1032, author_failed_qubits=6547, line=3),
    0.002: dict(shots=650_000, author_failed_shots=1076, author_failed_qubits=6621, line=4),
    0.0025: dict(shots=310_000, author_failed_shots=1183, author_failed_qubits=7474, line=5),
    0.003: dict(shots=160_000, author_failed_shots=1435, author_failed_qubits=8948, line=6),
}
CHUNK_FIELDS = {"p", "rank", "index", "seed", "wrong_bits_histogram"}


def allocation(p):
    """Balanced 8-rank allocation q,r = divmod(shots//10000, 8)."""
    q, r = divmod(LOW[p]["shots"] // CHUNK, RANKS)
    return q, r


def load_chunks(path):
    """Validate and index chunks by (p, rank, index); reject gaps, extras, duplicates."""
    data = band.read(path)
    if not isinstance(data, dict) or not isinstance(data.get("chunks"), list):
        raise ValueError('expected a JSON object with a "chunks" list')
    chunks = {p: {} for p in LOW}
    for item in data["chunks"]:
        if not isinstance(item, dict) or not CHUNK_FIELDS.issubset(item):
            raise ValueError("chunk missing required fields " + ", ".join(sorted(CHUNK_FIELDS)))
        p = item["p"]
        rank, index, seed = item["rank"], item["index"], item["seed"]
        hist = item["wrong_bits_histogram"]
        if p not in chunks:
            raise ValueError("unexpected p=%r" % (p,))
        if type(rank) is not int or not 0 <= rank < RANKS:
            raise ValueError("invalid rank=%r" % (rank,))
        if type(index) is not int or index < 0:
            raise ValueError("invalid index=%r" % (index,))
        if seed != FIRST_SEED + rank:
            raise ValueError("seed=%r does not match rank=%r" % (seed, rank))
        if (not isinstance(hist, list) or len(hist) != 13
                or any(type(x) is not int or x < 0 for x in hist)
                or sum(hist) != CHUNK):
            raise ValueError("invalid wrong_bits_histogram")
        key = (rank, index)
        if key in chunks[p]:
            raise ValueError("duplicate chunk p=%r rank=%r index=%r" % (p, rank, index))
        chunks[p][key] = hist
    for p in LOW:
        q, r = allocation(p)
        blocks = q + (1 if r else 0)
        for rank in range(RANKS):
            seen = sorted(index for (r0, index) in chunks[p] if r0 == rank)
            if seen != list(range(blocks)):
                raise ValueError("incomplete or extra blocks p=%r rank=%r (%d)" % (p, rank, len(seen)))
    return chunks


def aggregate(chunks, keys):
    hist = [0] * 13
    for key in keys:
        for i, count in enumerate(chunks[key]):
            hist[i] += count
    return hist


def compare_point(p, chunks, extra_ranks):
    """One balanced allocation: ranks in extra_ranks get q+1 chunks, the rest q."""
    author = LOW[p]
    n = author["shots"]
    q, r = allocation(p)
    if len(extra_ranks) != r:
        raise ValueError("allocation requires exactly %d extra ranks" % r)
    extra = set(extra_ranks)
    keys = []
    for rank in range(RANKS):
        blocks = q + (1 if rank in extra else 0)
        keys.extend((rank, index) for index in range(blocks))
    hist = aggregate(chunks[p], keys)
    if sum(hist) != n:
        raise ValueError("shot budget mismatch")
    failed_shots = n - hist[0]
    failed_qubits = sum(i * c for i, c in enumerate(hist))
    ss = sum(i * i * c for i, c in enumerate(hist))
    local, local_se = band.rate_and_se(n, failed_qubits, ss)
    af, at = author["author_failed_shots"], author["author_failed_qubits"]
    if af > n:
        raise ValueError("author failures exceed shots")
    low_ss, high_ss = band.squares(af, at)
    author_rate, author_se_min = band.rate_and_se(n, at, low_ss)
    _, author_se_max = band.rate_and_se(n, at, high_ss)
    difference = local - author_rate
    narrow = 3 * hypot(local_se, author_se_min)
    wide = 3 * hypot(local_se, author_se_max)
    verdict = ("within" if abs(difference) < narrow else
               "outside" if abs(difference) > wide else "undetermined")
    return dict(shots=n, author_per_round=author_rate, local_per_round=local,
                difference=difference, local_se=local_se, author_se_min=author_se_min,
                author_se_max=author_se_max, narrow_3se=narrow, wide_3se=wide,
                verdict=verdict, author_failed_qubits=at, failed_qubits=failed_qubits,
                bit_count_difference=failed_qubits - at,
                author_failed_shots=af, failed_shots=failed_shots,
                block_count_difference=failed_shots - af,
                author_block_rate=af / n, local_block_rate=failed_shots / n,
                block_rate_difference=(failed_shots - af) / n)


def sensitivity(p, chunks):
    """Exhaust every balanced allocation; report spread and verdict counts."""
    q, r = allocation(p)
    results = [compare_point(p, chunks, combo)
               for combo in combinations(range(RANKS), r)]
    best = min(results, key=lambda c: c["difference"])
    worst = max(results, key=lambda c: c["difference"])
    return dict(allocations=len(results),
                combinations="C(%d,%d)" % (RANKS, r),
                blocks_per_stream=q + (1 if r else 0),
                min_difference=best["difference"], max_difference=worst["difference"],
                min_local_per_round=min(c["local_per_round"] for c in results),
                max_local_per_round=max(c["local_per_round"] for c in results),
                min_verdict=best["verdict"], max_verdict=worst["verdict"],
                verdict_counts=dict(Counter(c["verdict"] for c in results)))


def multichunk_row(p, c):
    row = dict.fromkeys(CSV_FIELDNAMES)
    row.update(c, kind="multichunk", p=p,
               version_b=LOCKED, stim="1.15.0", ldpc="2.3.6", first_seed=FIRST_SEED,
               author_csv_line=LOW[p]["line"], source=SOURCE, paper_reproduced=False)
    return row


def stream_rows(p, chunks):
    """Per-rank aggregates under the main balanced allocation."""
    q, r = allocation(p)
    rows = []
    for rank in range(RANKS):
        blocks = q + (1 if rank < r else 0)
        hist = aggregate(chunks[p], [(rank, index) for index in range(blocks)])
        n = blocks * CHUNK
        total = sum(i * c for i, c in enumerate(hist))
        ss = sum(i * i * c for i, c in enumerate(hist))
        rate, se = band.rate_and_se(n, total, ss)
        rows.append(dict(p=p, rank=rank, seed=FIRST_SEED + rank, shots=n,
                         failed_shots=n - hist[0], failed_qubits=total,
                         sum_squared_wrong_bits=ss, per_round=rate, se=se,
                         stim="1.15.0", ldpc="2.3.6"))
    return rows


def read_locked(path):
    """Reuse the nine archived locked rows and their streams verbatim."""
    data = band.read(path)
    records = data.get("records")
    if not isinstance(records, list):
        raise ValueError("locked file has no records list")
    rows = [r for r in records if isinstance(r, dict) and r.get("kind") == "locked"]
    if not rows or any(r.get("p") not in LOCKED_POINTS for r in rows):
        raise ValueError("unexpected locked kind or p")
    if sorted(r["p"] for r in rows) != LOCKED_POINTS:
        raise ValueError("locked records do not cover the nine archived points")
    for r in rows:
        for key in ("author_per_round", "local_per_round", "difference", "narrow_3se", "wide_3se"):
            if not isfinite(r.get(key)):
                raise ValueError("nonfinite locked %s" % key)
    streams = data.get("streams")
    if not isinstance(streams, list):
        raise ValueError("locked file has no streams list")
    meta = dict(source_csv_sha256=data.get("source_csv_sha256"),
                author_commit=data.get("author_commit"))
    if meta != dict(source_csv_sha256=SHA, author_commit=COMMIT):
        raise ValueError("unexpected locked source")
    if len(streams) != 72 or any(r["version_b"] != LOCKED for r in rows):
        raise ValueError("unexpected streams or software versions")
    return rows, meta, streams


def summary(rows):
    return dict(points=len(rows), shots=sum(r["shots"] for r in rows),
                author_shots=sum(r["shots"] for r in rows),
                verdict_counts=dict(Counter(r["verdict"] for r in rows)),
                max_absolute_difference=max(abs(r["difference"]) for r in rows))


def calculate(raw, locked):
    chunks = load_chunks(raw)
    locked_rows, meta, locked_streams = read_locked(locked)
    records, streams, sens = [], [], {}
    for p in sorted(LOW):
        q, r = allocation(p)
        sens[str(p)] = sensitivity(p, chunks)
        records.append(multichunk_row(p, compare_point(p, chunks, tuple(range(r)))))
        streams.extend(stream_rows(p, chunks))
    records.extend(locked_rows)
    records.sort(key=lambda r: r["p"])
    streams.extend(locked_streams)
    by_source = {}
    for source in sorted({r["source"] for r in records}):
        selected = [r for r in records if r["source"] == source]
        by_source[source] = dict(rates=[r["p"] for r in selected], **summary(selected))
    return dict(
        paper_reproduced=False, paper="2502.19971v2",
        scope="BB72 BP-OSD five low-noise multi-chunk points (p=.001.. .003) merged "
              "with the archived nine-point locked-version table (Stim 1.15.0 / "
              "ldpc 2.3.6) into a fourteen-point pointwise comparison.",
        records=records, streams=streams, sensitivity=sens,
        summary=summary(records), by_source=by_source,
        formula="K=wrong logical bits per shot; q=T/(12N); L=(1-(1-2q)^(1/6))/2",
        uncertainty="Shot-cluster delta SE from K moments; author SE extrema from "
                    "block/bit totals; narrow/wide=3*hypot(local_se,author_se_min/max).",
        boundary="0<=T<6N; shots//10000 blocks balanced across eight seeds 424242..424249 "
                 "as q,r=divmod(blocks,8); equality to either bound is undetermined.",
        source_locator="full_acc_results.csv header-inclusive lines 2-15",
        source_csv_sha256=meta["source_csv_sha256"], author_commit=meta["author_commit"],
        limitations=[
            "Low-noise multi-chunk author per-stream allocation and stopping order are "
            "not public; the main table uses the balanced q/r rule (first r ranks get one "
            "extra 10000-shot chunk) and sensitivity exhausts all C(8,r) balanced "
            "allocations.",
            "Low points are the host's fixed-budget runs without distributed-time or "
            "failure-count stopping; all samples are fixed and none are filtered.",
            "Low-point author counts are taken as supplied from full_acc_results.csv "
            "header-inclusive rows 2-6; the CSV was not re-read in this offline step.",
            "The nine locked rows and their streams are reused verbatim from the archived "
            "locked metrics.json; their provenance is validated by graphqec_locked, not "
            "re-derived here.",
            "Locked version (Stim 1.15.0 / ldpc 2.3.6) is checked by the sampler for the low-noise "
            "runs and labeled accordingly.",
            "BP+OSD baseline only; paper status is not asserted."])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True, help="chunks.json from the host")
    parser.add_argument("--locked", type=Path, required=True,
                        help="results/graphqec-locked-20261215/metrics.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = calculate(args.raw, args.locked)
    payload = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(payload, encoding="utf-8", newline="\n")
    with args.output.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDNAMES, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["records"])


if __name__ == "__main__":
    main()
