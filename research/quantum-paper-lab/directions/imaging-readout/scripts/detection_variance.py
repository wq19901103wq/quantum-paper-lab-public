"""Compare archived estimator variances to arXiv:2409.16856v1 Figs. 6–10.

Use read_detection_variance.py to extract the 192 reference values. Both
Gauss–Newton variants use the same Fig. 10. Keep the two SR settings separate.
For each method fit the slope b of the two class means' difference against
seconds through the origin. Multiply both class variances by (2881/b)^2.
The paper gives the photoelectron rate but not the full scaling procedure.
Report per-exposure normalization and the GN camera gain as sensitivities.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DETECTION_METRICS = ROOT / "results/author-detection-full-20261102/metrics.json"
DEFAULT_PHASE_METRICS = ROOT / "results/author-phase-detection-full-20261102/metrics.json"

# Paper §IV.E calibration: photoelectron slope from two-class Gaussian fits.
# 2881 pe/s and gain 0.11 e-/ADU are recorded for provenance; the per-method
# origin-slope scaling is the main estimate and the direct gain is only the
# GN sensitivity column.
PE_PER_S = 2881.0
PE_PER_MS = PE_PER_S / 1000.0
GAIN_E_PER_ADU = 0.11
EXPOSURES_MS = (5, 10, 15, 20, 25, 30, 35, 40, 50, 60, 70, 80)
KINDS = ("empty", "occupied")
METHODS = ("roi", "wiener10", "rl2", "rl3", "rl4", "sr_phase", "sr_npr", "gn")

# Input CSV method -> PDF figure.  Reject a reference that disagrees.
EXPECTED_FIGURE = {
    "roi": 6, "wiener10": 7, "rl2": 8, "rl3": 8, "rl4": 8,
    "sr_phase": 9, "sr_npr": 9, "gn": 10,
}
ALL_FIGURES = (6, 7, 8, 9, 10)

DETECTION_SOURCE = "results/author-detection-full-20261102/metrics.json"
PHASE_SOURCE = "results/author-phase-detection-full-20261102/metrics.json"

# input method -> archive variants (kept separate).
INPUT_VARIANTS = {
    "roi": ("roi",),
    "wiener10": ("wiener10",),
    "rl2": ("rl2",),
    "rl3": ("rl3",),
    "rl4": ("rl4",),
    "sr_phase": ("sr_phase",),
    "sr_npr": ("sr_npr",),
    "gn": ("gn_paper", "gn_camera"),
}
VARIANT_SOURCE = {
    "roi": DETECTION_SOURCE, "wiener10": DETECTION_SOURCE,
    "rl2": DETECTION_SOURCE, "rl3": DETECTION_SOURCE,
    "rl4": DETECTION_SOURCE, "sr_npr": DETECTION_SOURCE,
    "sr_phase": PHASE_SOURCE,
    "gn_paper": DETECTION_SOURCE, "gn_camera": DETECTION_SOURCE,
}

# Configurations present in the paper figure captions but absent from the
# archived runs; they are reported outside the comparison.
MISSING_CONFIGURATIONS = [
    {"figure": 6, "method": "roi", "variant": "roi_radius2",
     "note": "archive ran only radius-5 ROI; the Fig. 6 radius-2 variant is not archived"},
    {"figure": 7, "method": "wiener10", "variant": "wiener3",
     "note": "archive ran only Wiener balance 10; balance 3 is not archived"},
    {"figure": 7, "method": "wiener10", "variant": "wiener35",
     "note": "archive ran only Wiener balance 10; balance 35 is not archived"},
    {"figure": 7, "method": "wiener10", "variant": "wiener_unsupervised",
     "note": "no unsupervised Wiener variant is archived"},
]
REVIEW_FIELDS = ("empty_mean", "empty_var", "occupied_mean", "occupied_var",
                 "fp", "fn", "empty_sites", "occupied_sites")
HEADERS = ("figure", "method", "kind", "exposure_ms", "paper", "tolerance")


def canonical_exposure(value) -> float:
    return round(float(value), 6)


def _valid_float(value, name):
    if value is None:
        raise ValueError(f"missing {name}")
    try:
        value = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{name} not a number: {value!r}") from error
    if not math.isfinite(value):
        raise ValueError(f"{name} not finite")
    return value


def load_reference(path: Path) -> list:
    """Read and validate the Fig. 6-10 reference CSV (192 rows)."""
    with open(path, newline="", encoding="utf8") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError("reference CSV is empty")
    for header in HEADERS:
        if header not in rows[0]:
            raise ValueError(f"reference CSV missing column {header!r}")

    def _float(name, minimum):
        try:
            value = float(raw[name])
        except (TypeError, ValueError) as error:
            raise ValueError(f"reference row {index}: {name} not a number") from error
        if not math.isfinite(value):
            raise ValueError(f"reference row {index}: {name} not finite")
        if value < minimum:
            raise ValueError(f"reference row {index}: {name} below {minimum}")
        return value

    out = []
    seen = set()
    for index, raw in enumerate(rows):
        figure = float(_float("figure", 0.0))
        if figure != int(figure) or int(figure) not in ALL_FIGURES:
            raise ValueError(f"reference row {index}: figure not in {ALL_FIGURES}")
        figure = int(figure)
        method = raw["method"].strip()
        if method not in METHODS:
            raise ValueError(f"reference row {index}: method {method!r} "
                             f"not in {sorted(METHODS)}")
        if EXPECTED_FIGURE[method] != figure:
            raise ValueError(f"reference row {index}: method {method!r} expects "
                             f"figure {EXPECTED_FIGURE[method]}, got {figure}")
        kind = raw["kind"].strip()
        if kind not in KINDS:
            raise ValueError(f"reference row {index}: kind {kind!r} not empty/occupied")
        exposure_ms = canonical_exposure(_float("exposure_ms", 0.0))
        if exposure_ms not in EXPOSURES_MS:
            raise ValueError(f"reference row {index}: exposure_ms {exposure_ms} "
                             f"not in {list(EXPOSURES_MS)}")
        paper = _float("paper", 0.0)
        tolerance = _float("tolerance", 0.0)
        key = (figure, method, kind, exposure_ms)
        if key in seen:
            raise ValueError(f"duplicate reference row {key}")
        seen.add(key)
        out.append({"figure": figure, "method": method, "kind": kind,
                    "exposure_ms": exposure_ms, "paper": paper,
                    "tolerance": tolerance})
    if len(out) != len(METHODS) * len(EXPOSURES_MS) * len(KINDS):
        raise ValueError(f"reference has {len(out)} rows; expected "
                         f"{len(METHODS) * len(EXPOSURES_MS) * len(KINDS)}")
    return out


def review_sr_npr(detection_records: list, phase_records: list) -> dict:
    """Compare the second run's sr_npr with the first run's on identical frames."""
    first = {canonical_exposure(r["exposure_ms"]): r
             for r in detection_records if r.get("algorithm") == "sr_npr"}
    second = {canonical_exposure(r["exposure_ms"]): r
              for r in phase_records if r.get("algorithm") == "sr_npr"}
    rows = []
    max_abs = {field: 0.0 for field in REVIEW_FIELDS}
    for exposure in sorted(set(first) & set(second)):
        row = {"exposure_ms": exposure}
        for field in REVIEW_FIELDS:
            difference = second[exposure][field] - first[exposure][field]
            row[field + "_diff"] = difference
            max_abs[field] = max(max_abs[field], abs(difference))
        rows.append(row)
    missing_first = sorted(set(second) - set(first))
    missing_second = sorted(set(first) - set(second))
    return {
        "compared_exposures": sorted(set(first) & set(second)),
        "missing_in_first": missing_first,
        "missing_in_second": missing_second,
        "rows": rows,
        "max_abs_diff": max_abs,
        "identical": (not missing_first and not missing_second
                      and all(value == 0 for value in max_abs.values())),
    }


def gather_variants(detection_records: list, phase_records: list) -> dict:
    """Index both archives by (algorithm, exposure) and select the 9 variants."""
    det = {(r.get("algorithm"), canonical_exposure(r["exposure_ms"])): r
           for r in detection_records}
    ph = {(r.get("algorithm"), canonical_exposure(r["exposure_ms"])): r
          for r in phase_records}
    variants = {}
    for variant in VARIANT_SOURCE:
        table = det if VARIANT_SOURCE[variant] == DETECTION_SOURCE else ph
        records = {}
        missing = []
        for exposure in EXPOSURES_MS:
            record = table.get((variant, exposure))
            if record is None:
                missing.append(exposure)
                continue
            for field in ("empty_mean", "empty_var", "occupied_mean",
                          "occupied_var"):
                _valid_float(record[field], f"{variant}/{field}")
            records[exposure] = record
        if missing:
            raise ValueError(f"variant {variant!r} missing exposures: {missing}")
        variants[variant] = {"source": VARIANT_SOURCE[variant],
                             "is_gn": variant.startswith("gn"),
                             "records": records}
    return variants


def compute_variant_model(variant_info: dict) -> dict:
    """Origin-slope calibration (main scale) plus per-exposure sensitivities."""
    records = variant_info["records"]
    deltas = {}
    for exposure in EXPOSURES_MS:
        delta = _valid_float(records[exposure]["occupied_mean"], "occupied_mean") \
            - _valid_float(records[exposure]["empty_mean"], "empty_mean")
        if delta <= 0:
            raise ValueError(f"variant {list(records.values())[0].get('algorithm', '?')}: "
                             f"non-positive mean difference at {exposure} ms")
        deltas[exposure] = delta
    seconds = [exposure / 1000.0 for exposure in EXPOSURES_MS]
    numer = sum(seconds[i] * deltas[exposure]
                for i, exposure in enumerate(EXPOSURES_MS))
    denom = sum(t * t for t in seconds)
    slope_b = numer / denom
    gain_eq = PE_PER_S / slope_b
    main_factor = gain_eq * gain_eq
    sensitivities = {}
    for exposure in EXPOSURES_MS:
        if variant_info["is_gn"]:
            sensitivities[exposure] = GAIN_E_PER_ADU ** 2
        else:
            factor = PE_PER_MS * exposure / deltas[exposure]
            sensitivities[exposure] = factor * factor
    return {"source": variant_info["source"],
            "slope_b": slope_b, "gain_eq": gain_eq, "main_factor": main_factor,
            "deltas": deltas, "sensitivities": sensitivities,
            "records": records}


def within_half_width(main_var: float, paper: float, tolerance: float) -> bool:
    """True when the main variance estimate lies inside the line half width."""
    if main_var is None or not math.isfinite(main_var) \
            or not math.isfinite(paper) or not math.isfinite(tolerance) \
            or main_var < 0 or paper < 0 or tolerance < 0:
        raise ValueError("invalid variance comparison inputs")
    return abs(main_var - paper) <= tolerance


def build_rows(reference: list, models: dict) -> tuple:
    """Return (rows, curves).  One row per reference point per archive variant."""
    rows = []
    for ref in reference:
        for variant in INPUT_VARIANTS[ref["method"]]:
            model = models[variant]
            record = model["records"].get(ref["exposure_ms"])
            row = {
                "figure": ref["figure"],
                "method": ref["method"],
                "variant": variant,
                "kind": ref["kind"],
                "exposure_ms": ref["exposure_ms"],
                "source": model["source"],
                "slope_b": model["slope_b"],
                "gain_eq": model["gain_eq"],
                "paper_var": ref["paper"],
                "tolerance": ref["tolerance"],
                "local_missing": record is None,
            }
            if record is not None:
                var = ("occupied_var" if ref["kind"] == "occupied"
                       else "empty_var")
                raw_var = _valid_float(record[var], var)
                main_var = raw_var * model["main_factor"]
                sens_factor = model["sensitivities"][ref["exposure_ms"]]
                row.update({
                    "delta": model["deltas"][ref["exposure_ms"]],
                    "main_factor": model["main_factor"],
                    "raw_var": raw_var,
                    "main_var": main_var,
                    "main_diff": main_var - ref["paper"],
                    "within_half_width": within_half_width(
                        main_var, ref["paper"], ref["tolerance"]),
                    "sensitivity_factor": sens_factor,
                    "sensitivity_var": raw_var * sens_factor,
                    "per_exposure_var": raw_var * (PE_PER_MS * ref["exposure_ms"]
                                                   / model["deltas"][ref["exposure_ms"]])**2,
                })
            rows.append(row)

    curves = {}
    for row in rows:
        key = (row["figure"], row["variant"], row["kind"])
        cell = curves.setdefault(key, {"compared": 0, "within_half_width": 0})
        if not row["local_missing"]:
            cell["compared"] += 1
            if row["within_half_width"]:
                cell["within_half_width"] += 1
    for row in rows:
        key = (row["figure"], row["variant"], row["kind"])
        cell = curves[key]
        row["curve_compared"] = cell["compared"]
        row["curve_within"] = cell["within_half_width"]
        row["curve_qualified"] = (cell["compared"] == len(EXPOSURES_MS)
                                  and cell["within_half_width"] == len(EXPOSURES_MS))
    return rows, curves


def verify_gn_direct_variance(variants: dict) -> dict:
    """For GN variants, check stored ADU^2*0.11^2 equals the archived e^-2."""
    report = {}
    for variant in ("gn_paper", "gn_camera"):
        max_empty = max_occupied = 0.0
        for record in variants[variant]["records"].values():
            if "empty_var_e2" in record and "occupied_var_e2" in record:
                raw_e = record["empty_var"] * GAIN_E_PER_ADU ** 2
                raw_o = record["occupied_var"] * GAIN_E_PER_ADU ** 2
                max_empty = max(max_empty, abs(raw_e - record["empty_var_e2"]))
                max_occupied = max(max_occupied, abs(raw_o - record["occupied_var_e2"]))
        report[variant] = {
            "max_abs_empty_var_delta": max_empty,
            "max_abs_occupied_var_delta": max_occupied,
            "consistent": max_empty <= 1e-9 and max_occupied <= 1e-9,
        }
    return report


def _to_csv_value(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("non-finite value cannot be written to csv")
    return value


def _display_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT.resolve()))
    except ValueError:
        try:
            return os.path.relpath(path.resolve(), ROOT.resolve())
        except ValueError:
            return str(path)


def _assert_no_nonfinite(obj, path=""):
    if isinstance(obj, float):
        if not math.isfinite(obj):
            raise ValueError(f"non-finite value at {path}: {obj}")
    elif isinstance(obj, dict):
        for key, value in obj.items():
            _assert_no_nonfinite(value, f"{path}.{key}")
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            _assert_no_nonfinite(value, f"{path}[{index}]")


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, required=True,
                        help="output metrics.json path; comparison.csv is "
                             "written next to it")
    parser.add_argument("--reference", type=Path, required=True,
                        help="Fig. 6-10 CSV "
                             "figure,method,kind,exposure_ms,paper,tolerance")
    parser.add_argument("--detection-metrics", type=Path,
                        default=DEFAULT_DETECTION_METRICS,
                        help="first archived run (default: author-detection-"
                             "full-20261102/metrics.json)")
    parser.add_argument("--phase-metrics", type=Path,
                        default=DEFAULT_PHASE_METRICS,
                        help="phase archived run (default: author-phase-"
                             "detection-full-20261102/metrics.json)")
    args = parser.parse_args(argv)

    def resolve(path):
        return path if path.is_absolute() else ROOT / path

    out_path = resolve(args.output)
    reference_path = resolve(args.reference)
    detection_path = resolve(args.detection_metrics)
    phase_path = resolve(args.phase_metrics)
    outputs = {out_path.resolve(), out_path.with_name("comparison.csv").resolve()}
    if len(outputs) != 2 or outputs & {p.resolve() for p in
                                       (reference_path, detection_path, phase_path)}:
        parser.error("metrics and CSV outputs must be distinct from each other "
                     "and from inputs")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    def sha256(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    detection = json.loads(detection_path.read_text(encoding="utf8"))
    phase = json.loads(phase_path.read_text(encoding="utf8"))
    reference = load_reference(reference_path)
    variants = gather_variants(detection["records"], phase["records"])
    models = {variant: compute_variant_model(info)
              for variant, info in variants.items()}
    rows, curves = build_rows(reference, models)
    review = review_sr_npr(detection["records"], phase["records"])
    gn_verify = verify_gn_direct_variance(variants)

    curves_payload = {}
    for (figure, variant, kind), cell in sorted(curves.items()):
        curves_payload[f"fig{figure}/{variant}/{kind}"] = {
            "figure": figure, "variant": variant, "kind": kind,
            "compared": cell["compared"],
            "within_half_width": cell["within_half_width"],
            "line_qualified": (cell["compared"] == len(EXPOSURES_MS)
                               and cell["within_half_width"] == len(EXPOSURES_MS)),
        }

    variants_payload = {}
    for variant in sorted(variants):
        model = models[variant]
        variants_payload[variant] = {
            "source": variants[variant]["source"],
            "slope_b": model["slope_b"],
            "gain_eq": model["gain_eq"],
            "deltas": model["deltas"],
            "sensitivity_factors": model["sensitivities"],
        }

    payload = {
        "paper_reproduced": False,
        "paper": "https://arxiv.org/abs/2409.16856v1",
        "figure": "Fig. 6-10 (per-class estimator variance, v1 PDF pp. 6-7)",
        "paper_reference": "Original markers from read_detection_variance.py",
        "scope": "Archived simulation. Local scale assumption from the published 2881 pe/s rate.",
        "inputs": {
            "detection_metrics": _display_path(detection_path),
            "detection_metrics_sha256": sha256(detection_path),
            "phase_metrics": _display_path(phase_path),
            "phase_metrics_sha256": sha256(phase_path),
            "reference": _display_path(reference_path),
            "reference_sha256": sha256(reference_path),
        },
        "calibration": {
            "paper_pe_per_s": PE_PER_S,
            "gain_e_per_adu": GAIN_E_PER_ADU,
            "exposures_ms": list(EXPOSURES_MS),
            "main_estimate": ("per-method origin slope b of occupied_mean-"
                              "empty_mean against seconds; ADU^2 variance "
                              "multiplied by (2881/b)^2"),
            "sensitivity": ("non-GN: per-exposure (2.881*exposure_ms/delta)^2; "
                            "GN: direct gain 0.11^2"),
            "half_width_criterion": "|main_var - paper_var| <= tolerance",
            "line_qualified": "all 12 exposures of the curve inside the half width",
        },
        "verification": {
            "gn_direct_gain_variance": gn_verify,
        },
        "sr_npr_review": review,
        "missing_configurations": MISSING_CONFIGURATIONS,
        "variants": variants_payload,
        "curves": curves_payload,
        "record_count": len(rows),
    }
    _assert_no_nonfinite(payload)
    out_path.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n",
                        encoding="utf8")

    fieldnames = [
        "figure", "method", "variant", "kind", "exposure_ms", "source",
        "delta", "slope_b", "gain_eq", "main_factor", "raw_var", "main_var",
        "paper_var", "tolerance", "main_diff", "within_half_width",
        "sensitivity_factor", "sensitivity_var", "per_exposure_var",
        "curve_compared", "curve_within", "curve_qualified", "local_missing",
    ]
    with out_path.with_name("comparison.csv").open("w", newline="",
                                                   encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames,
                                lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: _to_csv_value(row.get(key))
                             for key in fieldnames})

    qualified = {k: v["line_qualified"] for k, v in sorted(curves_payload.items())}
    print(json.dumps({
        "paper_reproduced": False,
        "record_count": len(rows),
        "reference_marker_count": len(reference),
        "sr_npr_review_identical": review["identical"],
        "curves_qualified": qualified,
        "missing_configurations": len(MISSING_CONFIGURATIONS),
        "output": str(out_path),
        "comparison_csv": str(out_path.with_name("comparison.csv")),
    }, indent=2, allow_nan=False), flush=True)


if __name__ == "__main__":
    main()