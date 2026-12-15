"""Offline BB72 nine-point single-version (locked) comparison plus five cross-version pairs.

The host re-runs the four points that originally only existed under Stim 1.16.0 /
ldpc 2.4.1 (.0035, .004, .0045, .0075) under the author-locked versions
(Stim 1.15.0 / ldpc 2.3.6) into results/graphqec-locked-20261215/raw.  Those four
points plus the five previously archived locked points form the nine-point table.
Five points (.0035, .004, .0045, .005, .0075) have both the version-A and the
locked version-B counts and are additionally compared across versions, keeping
the per-seed (per 10000-shot rank) comparison.

Standard library only.  All computation is deterministic; JSON output is finite.
"""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
from graphqec_neighbor import COMMIT, SHA
from graphqec_tail import band, REF, summary, validate as validate_archive

CSV_FIELDNAMES = [
    "kind", "p", "shots", "author_per_round", "local_per_round", "difference",
    "local_se", "author_se_min", "author_se_max", "narrow_3se", "wide_3se", "verdict",
    "author_failed_qubits", "failed_qubits", "bit_count_difference",
    "author_failed_shots", "failed_shots", "block_count_difference",
    "author_block_rate", "local_block_rate", "block_rate_difference",
    "version_a_rate", "version_b_rate", "cross_difference",
    "paper_difference_a", "paper_difference_b", "verdict_a", "verdict_b",
    "version_a", "version_b", "stim", "ldpc", "first_seed", "author_csv_line",
    "source", "paper_reproduced"]

LOCKED = "stim=1.15.0,ldpc=2.3.6"
PAIR_POINTS = [0.0035, 0.004, 0.0045, 0.005, 0.0075]


def lock_source(p):
    if p in (0.0035, 0.004, 0.0045, 0.0075):
        return "graphqec-locked-20261215/raw"
    if p == 0.005:
        return "graphqec-band-20261215/locked"
    if p == 0.0055:
        return "graphqec-neighbor-20261215/raw"
    if p in (0.006, 0.0065, 0.007):
        return "graphqec-tail-20261215/raw"
    raise ValueError("no locked source for p=" + str(p))


def validate(folder, expected, versions):
    """Read one fixed-budget folder; return (result, streams, raw record) per point."""
    rows = validate_archive(folder, expected, versions)
    records = band.read(Path(folder) / "metrics.json")["records"]
    return [(r, streams, original) for (r, streams), original in zip(rows, records, strict=True)]


def schema_row():
    return dict.fromkeys(CSV_FIELDNAMES)


def locked_row(p, d):
    row = schema_row()
    row.update(d["result"])
    row.update(kind="locked", version_b=LOCKED, stim=d["versions"][0],
               ldpc=d["versions"][1], first_seed=424242, author_csv_line=REF[p][3],
               source=d["source"], paper_reproduced=False)
    return row


def pair_row(p, pa, pb):
    ra, rb = pa["result"], pb["result"]
    row = locked_row(p, pb)
    row.update(kind="pair", version_a_rate=ra["local_per_round"], version_b_rate=rb["local_per_round"],
               cross_difference=rb["local_per_round"] - ra["local_per_round"],
               paper_difference_a=ra["difference"], paper_difference_b=rb["difference"],
               verdict_a=ra["verdict"], verdict_b=rb["verdict"],
               version_a="stim=%s,ldpc=%s" % pa["versions"],
               source=pa["source"] + "|" + pb["source"])
    return row


def lock_stream(p, row, versions):
    out = dict(row)
    out.update(p=p, stim=versions[0], ldpc=versions[1])
    return out


def pair_streams(p, pa, pb):
    va, vb = pa["versions"], pb["versions"]
    out = []
    for rank, (x, y) in enumerate(zip(pa["record"]["ranks"], pb["record"]["ranks"])):
        ha, hb = x["wrong_bits_histogram"], y["wrong_bits_histogram"]
        n = sum(hb)
        fa = sum(i * c for i, c in enumerate(ha))
        fb = sum(i * c for i, c in enumerate(hb))
        ta = sum(i * i * c for i, c in enumerate(ha))
        tb = sum(i * i * c for i, c in enumerate(hb))
        ra, _ = band.rate_and_se(n, fa, ta)
        rb, _ = band.rate_and_se(n, fb, tb)
        out.append(dict(p=p, rank=rank, seed=x["seed"], shots=n,
                        failed_shots_a=n - ha[0], failed_shots_b=n - hb[0],
                        failed_qubits_a=fa, failed_qubits_b=fb,
                        failed_qubits_difference=fb - fa,
                        per_round_a=ra, per_round_b=rb, per_round_difference=rb - ra,
                        version_a="stim=" + va[0] + ",ldpc=" + va[1],
                        version_b="stim=" + vb[0] + ",ldpc=" + vb[1]))
    return out


def pair_summary(pairs):
    def sign(x):
        return "b>a" if x > 0 else ("b<a" if x < 0 else "b==a")
    return dict(points=len(pairs), shots=sum(r["shots"] for r in pairs),
                verdict_counts=dict(Counter(r["verdict"] for r in pairs)),
                cross_sign_counts=dict(Counter(sign(r["cross_difference"]) for r in pairs)),
                max_absolute_cross_difference=max(abs(r["cross_difference"]) for r in pairs))


def calculate(raw=band.ROOT / "graphqec-locked-20261215/raw",
              locked=band.BAND / "locked",
              neighbor=band.ROOT / "graphqec-neighbor-20261215/raw",
              tail=band.ROOT / "graphqec-tail-20261215/raw",
              low=band.BAND / "raw",
              table1=band.BAND / "table1",
              high=band.HIGH):
    locked_panels = [
        ("raw", raw, [0.0035, 0.004, 0.0045, 0.0075], ("1.15.0", "2.3.6")),
        ("locked", locked, [0.005], ("1.15.0", "2.3.6")),
        ("neighbor", neighbor, [0.0055], ("1.15.0", "2.3.6")),
        ("tail", tail, [0.006, 0.0065, 0.007], ("1.15.0", "2.3.6"))]
    version_a_panels = [
        ("low", low, [0.0035, 0.004, 0.0045], ("1.16.0", "2.4.1"),
         "graphqec-band-20261215/raw"),
        ("table1", table1, [0.005], ("1.16.0", "2.4.1"),
         "graphqec-band-20261215/table1"),
        ("high", high, [0.0075], ("1.16.0", "2.4.1"),
         "graphqec-bposd-budget-20261211")]
    locked_data = {}
    for _, folder, points, version in locked_panels:
        for result, streams, record in validate(folder, points, version):
            p = result["p"]
            locked_data[p] = dict(result=result, streams=streams, record=record,
                                  versions=version, source=lock_source(p))
    version_a = {}
    for _, folder, points, version, source in version_a_panels:
        for result, streams, record in validate(folder, points, version):
            version_a[result["p"]] = dict(result=result, streams=streams, record=record,
                                          versions=version, source=source)
    records = [locked_row(p, locked_data[p]) for p in sorted(locked_data)]
    streams = [lock_stream(p, s, locked_data[p]["versions"])
               for p in sorted(locked_data) for s in locked_data[p]["streams"]]
    pairs, pair_streams_out = [], []
    for p in PAIR_POINTS:
        if p not in locked_data or p not in version_a:
            raise ValueError("pair point %s lacks version A or locked data" % p)
        pairs.append(pair_row(p, version_a[p], locked_data[p]))
        pair_streams_out.extend(pair_streams(p, version_a[p], locked_data[p]))
    by_source = {}
    for source in sorted({r["source"] for r in records}):
        selected = [r for r in records if r["source"] == source]
        by_source[source] = dict(rates=[r["p"] for r in selected], **summary(selected))
    return dict(paper_reproduced=False, paper="2502.19971v2",
                scope="BB72 BP-OSD nine-point locked-version table (Stim 1.15.0 / ldpc 2.3.6) "
                      "plus five cross-version pairs with per-seed streams.",
                records=records, streams=streams, pairs=pairs, pair_streams=pair_streams_out,
                summary=summary(records), by_source=by_source, pairs_summary=pair_summary(pairs),
                source_csv_sha256=SHA, author_commit=COMMIT,
                source_locator="full_acc_results.csv header-inclusive lines 7-15",
                formula="K=wrong logical bits per shot; q=T/(12N); L=(1-(1-2q)^(1/6))/2",
                uncertainty="Shot-cluster delta SE from K moments; author SE extrema from "
                            "block/bit totals; narrow/wide=3*hypot(local_se,author_se_min/max).",
                boundary="0<=T<6N; N=80000; eight seeds 424242..424249 each 10000 shots. "
                         "Equality to either bound is undetermined.",
                limitations=[
                    "Four points (.0035,.004,.0045,.0075) are the host's locked-version reruns in "
                    "graphqec-locked-20261215/raw; the other five locked points reuse earlier "
                    "fixed-budget archives. No single fresh 720000-shot run.",
                    "The version-A to locked change moves Stim and ldpc together (1.16.0/2.4.1 to "
                    "1.15.0/2.3.6) and may change decoder workers/compilation, so cross difference "
                    "is not a pure decoder effect.",
                    "Same-seed pairing across versions is an assumption, not proof of identical "
                    "noise streams; per-seed counts are listed separately.",
                    "Fixed budgets do not reconstruct distributed-time/failure-count stopping.",
                    "Nine of fourteen author configuration points only; published p>=.008 is "
                    "outside this configuration.",
                    "BP+OSD baseline only, no neural training or full-paper reproduction."])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name, default in [
            ("raw", band.ROOT / "graphqec-locked-20261215/raw"),
            ("locked", band.BAND / "locked"),
            ("neighbor", band.ROOT / "graphqec-neighbor-20261215/raw"),
            ("tail", band.ROOT / "graphqec-tail-20261215/raw"),
            ("low", band.BAND / "raw"),
            ("table1", band.BAND / "table1"),
            ("high", band.HIGH)]:
        parser.add_argument("--" + name, type=Path, default=default)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = calculate(args.raw, args.locked, args.neighbor, args.tail,
                       args.low, args.table1, args.high)
    payload = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(payload, encoding="utf-8", newline="\n")
    with args.output.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDNAMES, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["records"] + result["pairs"])


if __name__ == "__main__":
    main()