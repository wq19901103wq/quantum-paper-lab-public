#!/usr/bin/env python3
"""ED8a rounds: decomposed vs undecomposed DEM MWPM on fixed tracked circuits.

This is an independent sampling entry point for the Bluvstein et al. Neutral
Atom paper Extended Data Fig. 8a comparison. It re-samples the already tracked
p=0.006 rotated-surface-code circuits

    results/neutral-atom-rounds-20261101/circuits/d{d}-r{n}.stim

for every (distance, rounds) in d in {3, 5, 7, 9} and rounds in
{4, 8, 12, 16, 20} (20 points), 200,000 independent shots per point,
seed = 2026121500 + 100*distance + rounds, batch = 10,000. Each sampled batch
is decoded twice from the same detectors/observables:

  * a decomposed detector-error-model matching graph ("standard", the formal
    ED8a decoder setting kept from the earlier run), and
  * an undecomposed detector-error-model matching graph ("undecomposed",
    diagnostic only; hyperedges ignored by PyMatching).

Every circuit file is verified against the ``circuit_sha256`` recorded in
``results/neutral-atom-rounds-20261101/records.jsonl`` before it is sampled
(the tracked hash is the sha256 of the circuit text without the single trailing
newline that the file adds). A mismatch aborts the point.

For each point the script records, for both decoder settings, the integer
logical error count and the per-round LEPR (with first-order standard error and
Wilson-95 converted bounds), plus the pairwise prediction-change /
only-standard / only-undecomposed / both-wrong counts and a deterministic
sampling summary (num detectors/observables and the sha256 of the sampled
detector/observable streams). It then assembles adjacent-distance suppression
ratios with approximate 95% intervals, the 4->20-round relative decrease
1 - r(20)/r(4) compared with the paper figure reading ranges, and the
descriptive maximum decrease over the sampled rounds.

All 20-point results are written directly to ``--output`` (metrics.json) and to
a sibling ``comparison.csv`` (LF). No timing or other non-deterministic fields
are written. numpy/stim/pymatching are imported lazily inside the sampling
functions so the statistics, CSV writer, circuit-hash checks and error checks
can be tested with the standard library alone.
"""
import argparse
import csv
import hashlib
import json
import math
import platform
from pathlib import Path

GRID_DISTANCES = (3, 5, 7, 9)
GRID_ROUNDS = (4, 8, 12, 16, 20)
SHOTS_PER_POINT = 200_000
BATCH = 10_000
SEED_BASE = 2026121500
SETTINGS = ("standard", "undecomposed")

QEC_DIR = Path(__file__).resolve().parents[1]
DEFAULT_RESULTS = QEC_DIR / "results" / "neutral-atom-rounds-20261101"
DEFAULT_READINGS = QEC_DIR / "references" / "neutral-atom-ed8a-figure-readings.json"


def seed_for(distance, rounds):
    """Fixed seed rule for one (distance, rounds) point."""
    return SEED_BASE + 100 * distance + rounds


def lepr(probability, rounds):
    """One logical qubit: invert parity accumulation across n rounds."""
    if not 0.0 <= probability < 0.5:
        raise ValueError("LEPR requires logical error probability below 1/2")
    return -0.5 * math.expm1(math.log1p(-2 * probability) / rounds)


def wilson(errors, shots):
    """Two-sided Wilson 95% interval for a binomial rate from integer counts."""
    if isinstance(errors, bool) or isinstance(shots, bool) \
            or not isinstance(errors, int) or not isinstance(shots, int):
        raise ValueError("errors and shots must be integer counts")
    if shots <= 0 or not 0 <= errors <= shots:
        raise ValueError("require shots > 0 and 0 <= errors <= shots")
    z = 1.959963984540054
    p = errors / shots
    scale = 1 + z * z / shots
    center = (p + z * z / (2 * shots)) / scale
    radius = z * math.sqrt(p * (1 - p) / shots + z * z / (4 * shots * shots)) / scale
    return [max(0.0, center - radius), min(1.0, center + radius)]


def summarize(errors, shots, rounds):
    """Per-point error probability, LEPR, first-order SE and Wilson-95 LEPR."""
    p = errors / shots
    derivative = (1 - 2 * p) ** (1 / rounds - 1) / rounds
    return dict(errors=errors, logical_error_probability=p, lepr=lepr(p, rounds),
                lepr_standard_error=derivative * math.sqrt(p * (1 - p) / shots),
                lepr_wilson95=[lepr(bound, rounds) for bound in wilson(errors, shots)])


def ratio_stats(a, b):
    """Adjacent-distance ratio and approximate 95% interval from shot counts.

    ``a`` and ``b`` are point summaries with integer ``errors``, ``shots`` and
    ``rounds``. First-order propagation over the independent distance samples.
    """
    pa, pb = a["errors"] / a["shots"], b["errors"] / b["shots"]
    ga, gb = lepr(pa, a["rounds"]), lepr(pb, b["rounds"])
    dga = (1 - 2 * pa) ** (1 / a["rounds"] - 1) / a["rounds"]
    dgb = (1 - 2 * pb) ** (1 / b["rounds"] - 1) / b["rounds"]
    va = dga * dga * pa * (1 - pa) / a["shots"]
    vb = dgb * dgb * pb * (1 - pb) / b["shots"]
    relative = math.sqrt(va / ga / ga + vb / gb / gb)
    return dict(ratio=ga / gb, standard_error=ga / gb * relative,
                lower=ga / gb - 1.96 * ga / gb * relative,
                upper=ga / gb + 1.96 * ga / gb * relative)


def decrease(r4, r20):
    """1 - ratio(r20)/ratio(r4); positive means worse suppression from 4 to 20."""
    value = 1 - r20["ratio"] / r4["ratio"]
    relative = math.sqrt((r20["standard_error"] / r20["ratio"]) ** 2
                         + (r4["standard_error"] / r4["ratio"]) ** 2)
    magnitude = (r20["ratio"] / r4["ratio"]) * relative
    return dict(value=value, standard_error=magnitude,
                lower=value - 1.96 * magnitude, upper=value + 1.96 * magnitude)


def paper_decrease_range(r4_range, r20_range):
    """Propagate the two reading ranges: 1 - r20/r4 over (lo4,hi4)x(lo20,hi20)."""
    lo4, hi4 = r4_range
    lo20, hi20 = r20_range
    return [1 - hi20 / lo4, 1 - lo20 / hi4]


def circuit_sha256_text(text):
    """Tracked circuit hash: strip the single formatting newline before hashing."""
    if text.endswith("\n"):
        text = text[:-1]
    return hashlib.sha256(text.encode()).hexdigest()


def load_tracked_hashes(records_path):
    """Map (distance, rounds) -> circuit_sha256 from the earlier run records."""
    if not records_path.is_file():
        raise FileNotFoundError(f"records.jsonl not found: {records_path}")
    tracked = {}
    for line in records_path.read_text().splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        sha = rec.get("circuit_sha256")
        if sha:
            tracked[(rec["distance"], rec["rounds"])] = sha
    return tracked


def sample_point(circuit_path, distance, rounds, *, shots=SHOTS_PER_POINT, batch=BATCH,
                 seed=None, tracked_sha256=None):
    """Sample one point and decode the same shots with both matching graphs.

    numpy/stim/pymatching are imported here (lazily) so the rest of this module
    stays testable with only the standard library.
    """
    import numpy as np
    import pymatching
    import stim

    text = circuit_path.read_text()
    sha = circuit_sha256_text(text)
    if tracked_sha256 is not None and sha != tracked_sha256:
        raise ValueError(
            f"circuit {circuit_path.name} sha256 {sha} does not match tracked "
            f"circuit_sha256 {tracked_sha256}; refusing to sample")
    circuit = stim.Circuit(text)
    standard = pymatching.Matching.from_detector_error_model(
        circuit.detector_error_model(decompose_errors=True))
    undecomposed = pymatching.Matching.from_detector_error_model(
        circuit.detector_error_model(decompose_errors=False))
    sampler = circuit.compile_detector_sampler(seed=seed)
    counts = dict(standard_errors=0, undecomposed_errors=0, changed_predictions=0,
                  only_standard=0, only_undecomposed=0, both_errors=0)
    det_hash, obs_hash = hashlib.sha256(), hashlib.sha256()
    for offset in range(0, shots, batch):
        dets, obs = sampler.sample(min(batch, shots - offset), separate_observables=True)
        det_hash.update(dets.tobytes())
        obs_hash.update(obs.tobytes())
        pred = standard.decode_batch(dets)
        alt = undecomposed.decode_batch(dets)
        std_wrong = np.any(pred != obs, axis=1)
        unc_wrong = np.any(alt != obs, axis=1)
        changed = np.any(pred != alt, axis=1)
        counts["standard_errors"] += int(np.count_nonzero(std_wrong))
        counts["undecomposed_errors"] += int(np.count_nonzero(unc_wrong))
        counts["changed_predictions"] += int(np.count_nonzero(changed))
        counts["only_standard"] += int(np.count_nonzero(std_wrong & ~unc_wrong))
        counts["only_undecomposed"] += int(np.count_nonzero(~std_wrong & unc_wrong))
        counts["both_errors"] += int(np.count_nonzero(std_wrong & unc_wrong))
    return dict(**counts, circuit_sha256=sha, num_detectors=circuit.num_detectors,
                num_observables=circuit.num_observables,
                sampling_summary=dict(shots=shots, batch=batch, seed=seed,
                                      detector_sha256=det_hash.hexdigest(),
                                      observable_sha256=obs_hash.hexdigest()))


def versions():
    out = {"python": platform.python_version()}
    for name in ("numpy", "stim", "pymatching"):
        try:
            mod = __import__(name)
            out[name] = getattr(mod, "__version__", None)
        except Exception:
            out[name] = None
    return out


def as_count(point, setting):
    return dict(errors=point[setting]["errors"], shots=point["shots"], rounds=point["rounds"])


def assemble_metrics(rows, readings, *, distances, rounds_list, shots, batch, seed_base,
                     circuits_dir, records_path, readings_source):
    """Assemble records, ratios, 4->20 decreases and descriptive grid maxima."""
    def portable(path):
        path = Path(path).resolve()
        return str(path.relative_to(QEC_DIR)) if path.is_relative_to(QEC_DIR) else path.name

    lookup = {(r["distance"], r["rounds"]): r for r in rows}
    ratio_by = {}
    ratio_rows = []
    for d in distances[:-1]:
        nxt = d + 2
        for n in rounds_list:
            per = {}
            for setting in SETTINGS:
                rs = ratio_stats(as_count(lookup[(d, n)], setting),
                                 as_count(lookup[(nxt, n)], setting))
                per[setting] = rs
                ratio_by[(d, n, setting)] = rs
            ratio_rows.append(dict(distance=d, next_distance=nxt, rounds=n, **per))

    paper_series = {s["distance"]: s for s in readings["series"]}
    reference = min(rounds_list)
    endpoint = max(rounds_list)
    decrease_rows = []
    for d in distances[:-1]:
        nxt = d + 2
        paper = paper_series[d]
        r4_range = paper["ratio_reading_ranges"]["4"]
        r20_range = paper["ratio_reading_ranges"]["20"]
        dec_range = paper_decrease_range(r4_range, r20_range)
        per, overlaps = {}, {}
        for setting in SETTINGS:
            dec = decrease(ratio_by[(d, reference, setting)], ratio_by[(d, endpoint, setting)])
            per[setting] = dec
            overlaps[setting] = dec["lower"] <= dec_range[1] and dec["upper"] >= dec_range[0]
        decrease_rows.append(dict(
            distance=d, next_distance=nxt, standard=per["standard"],
            undecomposed=per["undecomposed"],
            paper_decrease_reading_range=dec_range,
            paper_ratio_reading_ranges={"4": r4_range, "20": r20_range},
            paper_source=portable(readings_source), local_vs_paper=overlaps,
            decrease_definition=f"1 - ratio({endpoint})/ratio({reference}); "
                                f"positive means worse suppression"))

    max_rows = []
    for d in distances[:-1]:
        nxt = d + 2
        for setting in SETTINGS:
            peak = max(ratio_by[(d, n, setting)]["ratio"] for n in rounds_list)
            peak_rounds = [n for n in rounds_list if ratio_by[(d, n, setting)]["ratio"] == peak]
            candidates = []
            for n in rounds_list:
                if n <= reference:
                    continue
                candidates.append((n, decrease(ratio_by[(d, reference, setting)],
                                               ratio_by[(d, n, setting)])))
            best = max(c["value"] for _, c in candidates)
            winners = [(n, c) for n, c in candidates if c["value"] == best]
            first = winners[0][1]
            max_rows.append(dict(
                distance=d, next_distance=nxt, setting=setting, max_decrease=best,
                peak_ratio=peak, rounds_at_peak_ratio=peak_rounds,
                rounds_at_max=[n for n, _ in winners],
                max_decrease_approx95=[first["lower"], first["upper"]],
                note="descriptive maximum over the sampled rounds > reference; "
                     "per-point interval, not simultaneous"))

    paper_series_out = [
        {"distance": s["distance"], "next_distance": s["next_distance"],
         "ratio_reading_ranges": s["ratio_reading_ranges"]}
        for s in readings["series"] if s["distance"] in distances]
    return dict(
        task="ED8a_rounds_matching_grid",
        paper_reproduced=False,
        scope=f"Fixed tracked p=0.006 surface-code circuits; {len(rows)} (distance, rounds) points, "
              f"{shots} independent shots each; every sampled batch decoded by decomposed-DEM "
              "MWPM (formal) and undecomposed-DEM MWPM (diagnostic).",
        physical_error_probability=0.006,
        grid=dict(distances=list(distances), rounds=list(rounds_list), shots=shots, batch=batch,
                  seed_base=seed_base, seed_rule="seed_base + 100*distance + rounds"),
        decoder="PyMatching ordinary MWPM, correlations disabled; decomposed DEM is the formal "
                "ED8a setting; undecomposed DEM is diagnostic only (hyperedges ignored).",
        circuit_source=portable(circuits_dir), records_source=portable(records_path),
        circuit_checks=dict(points=len(rows), all_circuits_match_tracked_sha256=True),
        paper_readings=dict(source=portable(readings_source), series=paper_series_out),
        versions=versions(),
        records=rows, ratios=ratio_rows, decrease_4_to_20=decrease_rows,
        max_decrease_over_sampled_rounds=max_rows,
        total_shots=sum(r["shots"] for r in rows), reused_shots=0,
        selection="Grid, shots, seeds, batch and decoder settings fixed before sampling; all "
                  "20 points retained; no fitting or selection of settings.",
        limitations=[
            "Original ED8a circuit, exact point values, DEM/matching configuration, shots, "
            "seeds and software versions remain unavailable to this project.",
            "Paper readings are conservative image-read ranges, not author data or confidence "
            "intervals.",
            "Local intervals are pointwise approximate 95% intervals; ratios and decreases "
            "share the four-round reference, so they are not simultaneous over the whole grid.",
            "Closer agreement of the undecomposed diagnostic with the figure does not establish "
            "the author decoder setting; decomposed DEM remains the formal result.",
        ])


def write_comparison_csv(path, metrics):
    """Write a long-format comparison.csv with LF line endings."""
    with open(path, "w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        def write_row(row):
            writer.writerow(row + [""] * (10 - len(row)))

        write_row(["record_type", "distance", "next_distance", "rounds", "setting",
                         "metric", "value", "lower", "upper", "note"])
        for r in metrics["records"]:
            d, n = r["distance"], r["rounds"]
            for setting in SETTINGS:
                s = r[setting]
                write_row(["point", d, "", n, setting, "errors", s["errors"]])
                write_row(["point", d, "", n, setting, "logical_error_probability",
                                 s["logical_error_probability"]])
                write_row(["point", d, "", n, setting, "lepr", s["lepr"], "", "",
                                 f'se={s["lepr_standard_error"]}'])
                write_row(["point", d, "", n, setting, "lepr_wilson95", "",
                                 s["lepr_wilson95"][0], s["lepr_wilson95"][1]])
            for metric in ("changed_predictions", "only_standard", "only_undecomposed",
                           "both_errors"):
                write_row(["point_pairwise", d, "", n, "pairwise", metric,
                                 r["pairwise"][metric]])
        for r in metrics["ratios"]:
            for setting in SETTINGS:
                s = r[setting]
                write_row(["ratio", r["distance"], r["next_distance"], r["rounds"],
                                 setting, "ratio", s["ratio"], s["lower"], s["upper"]])
        for r in metrics["decrease_4_to_20"]:
            lo, hi = r["paper_decrease_reading_range"]
            write_row(["paper_decrease", r["distance"], r["next_distance"], "", "",
                             "decrease_reading_range", "", lo, hi])
            for setting in SETTINGS:
                s = r[setting]
                write_row(["decrease", r["distance"], r["next_distance"], "", setting,
                                 "decrease_4_to_20", s["value"], s["lower"], s["upper"],
                                 f'overlaps_paper={r["local_vs_paper"][setting]}'])
        for r in metrics["max_decrease_over_sampled_rounds"]:
            rounds_at_max = "/".join(str(x) for x in r["rounds_at_max"])
            write_row(["max_decrease", r["distance"], r["next_distance"], "", r["setting"],
                             "max_decrease", r["max_decrease"],
                             r["max_decrease_approx95"][0], r["max_decrease_approx95"][1],
                             f"rounds_at_max={rounds_at_max}"])


def run_grid(results_dir, readings_path, *, distances=GRID_DISTANCES, rounds_list=GRID_ROUNDS,
             shots=SHOTS_PER_POINT, batch=BATCH, seed_base=SEED_BASE):
    """Verify every circuit against records.jsonl, then sample and decode it."""
    circuits_dir = results_dir / "circuits"
    records_path = results_dir / "records.jsonl"
    if not results_dir.is_dir() or not circuits_dir.is_dir():
        raise FileNotFoundError(f"tracked results directory not found: {results_dir}")
    if not readings_path.is_file():
        raise FileNotFoundError(f"paper readings not found: {readings_path}")
    readings = json.loads(readings_path.read_text())
    tracked = load_tracked_hashes(records_path)
    for d in distances:
        for n in rounds_list:
            circuit_path = circuits_dir / f"d{d}-r{n}.stim"
            if not circuit_path.is_file():
                raise FileNotFoundError(f"missing circuit: {circuit_path}")
            tracked_sha = tracked.get((d, n))
            if tracked_sha is None:
                raise ValueError(f"records.jsonl has no circuit_sha256 for d={d} rounds={n}")
            sha = circuit_sha256_text(circuit_path.read_text())
            if sha != tracked_sha:
                raise ValueError(
                    f"circuit {circuit_path.name} sha256 {sha} does not match tracked "
                    f"circuit_sha256 {tracked_sha}; refusing to sample")
    rows = []
    for d in distances:
        for n in rounds_list:
            circuit_path = circuits_dir / f"d{d}-r{n}.stim"
            tracked_sha = tracked[(d, n)]
            seed = seed_base + 100 * d + n
            counts = sample_point(circuit_path, d, n, shots=shots, batch=batch, seed=seed,
                                  tracked_sha256=tracked_sha)
            rows.append(dict(
                distance=d, rounds=n, shots=shots, seed=seed,
                circuit_sha256=counts["circuit_sha256"],
                num_detectors=counts["num_detectors"], num_observables=counts["num_observables"],
                standard=summarize(counts["standard_errors"], shots, n),
                undecomposed=summarize(counts["undecomposed_errors"], shots, n),
                pairwise={k: counts[k] for k in ("changed_predictions", "only_standard",
                                                 "only_undecomposed", "both_errors")},
                sampling_summary=counts["sampling_summary"]))
            print(f"d={d} rounds={n:2d} standard={counts['standard_errors']:6d} "
                  f"undecomposed={counts['undecomposed_errors']:6d} "
                  f"changed={counts['changed_predictions']:6d}", flush=True)
    return assemble_metrics(rows, readings, distances=distances, rounds_list=rounds_list,
                            shots=shots, batch=batch, seed_base=seed_base,
                            circuits_dir=circuits_dir, records_path=records_path,
                            readings_source=readings_path)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True,
                        help="path of the metrics.json to write; comparison.csv is written beside it")
    parser.add_argument("--results", type=Path, default=DEFAULT_RESULTS,
                        help="directory containing circuits/ and records.jsonl "
                             "(default: the tracked ED8a run)")
    parser.add_argument("--readings", type=Path, default=DEFAULT_READINGS,
                        help="paper reading-ranges JSON "
                             "(default: references/neutral-atom-ed8a-figure-readings.json)")
    parser.add_argument("--shots", type=int, default=SHOTS_PER_POINT,
                        help=f"independent shots per point (default {SHOTS_PER_POINT})")
    parser.add_argument("--batch", type=int, default=BATCH,
                        help=f"sampler batch size (default {BATCH})")
    args = parser.parse_args(argv)
    if args.output.exists():
        parser.error("output must not exist")
    if args.shots <= 0 or args.batch <= 0:
        parser.error("--shots and --batch must be positive")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    metrics = run_grid(args.results, args.readings, shots=args.shots, batch=args.batch)
    args.output.write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n")
    write_comparison_csv(args.output.with_name("comparison.csv"), metrics)
    print(json.dumps(dict(status="passed", total_shots=metrics["total_shots"],
                          points=len(metrics["records"]),
                          circuit_checks=metrics["circuit_checks"])))


if __name__ == "__main__":
    main()
