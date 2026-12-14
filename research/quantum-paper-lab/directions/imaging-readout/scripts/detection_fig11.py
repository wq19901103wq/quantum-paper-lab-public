#!/usr/bin/env python3
"""Local archived detection FP/FN vs arXiv:2409.16856v1 Fig. 11ab paper markers.

This script does NOT run any simulation and does not modify the archived runs.
It reads the two tracked result files

  results/author-detection-full-20261102/metrics.json         (8 methods)
  results/author-phase-detection-full-20261102/metrics.json   (sr_phase, and a
      re-evaluation of sr_npr on the identical saved frames)

and compares the conditional false-positive (FP = fp/empty_sites) and
false-negative (FN = fn/occupied_sites) rates with every visible Fig. 11ab
marker that the integrator supplies through ``--reference``.

Reference CSV columns
  kind,method,exposure_ms,x_pt,y_pt,pt_per_decade
    kind   : FP | FN
    method : GNS | ROI | RL | SR | Wiener
    y_pt   : positive downward distance from the y=1 origin, in pt
    error  = 10**(-y_pt/pt_per_decade)

Method-variant split (10 local variants, all kept separate; the paper has 5
curves per kind):
  GNS    : gn_paper  (first run), gn_camera (first run)
  ROI    : roi       (first run)
  RL     : rl2, rl3, rl4 (first run)
  SR     : sr_npr (first run), sr_phase (second run)
           + sr_npr_2nd (second run, review duplicate of sr_npr)
  Wiener : wiener10  (first run)

Conventions
  * Each local point is placed at its recorded exposure_ms.  The paper figure
    x-axis is used as-is (approximately 4.6647 pt/ms); the paper photoelectron
    slope 2881 pe/s is only recorded as the nominal calibration, and no
    exposure is shifted to make a point match.
  * Vertical difference: offset_pt = pt_per_decade*log10(local_rate/paper_error).
    within_half_width = |offset_pt| <= 0.19925 pt (half line width).
    The ~2 pt point radius is descriptive only and never used as a pass test.
  * Zero local rates get no pseudo values: offset_pt is left empty, the row is
    marked local_zero and is not counted as within the half width.
  * Exposures 50..80 ms are outside the figure: they are archived as
    local-only rows and never mixed into a lowest-value curve.

Agreed scope
  metrics : archived record verification (conditional-rate recomputation and
            160000 sites per algorithm per exposure), per-variant/per-kind
            FP/FN comparison with Fig. 11ab, local-only statistics for the
            outside-figure exposures, and the review of the second run's
            sr_npr against the first run's sr_npr;
  baseline: integrator-provided marker read (--reference) and the two archived
            metrics.json inputs;
  tolerance: half line width 0.19925 pt; zero rates not counted;
  budget  : a single deterministic standard-library pass over the archives and
            reference rows; no resampling, no training.

Usage (run from the direction directory):
  python3 -B scripts/detection_fig11.py \\
      --output    results/detection-fig11-replay/metrics.json \\
      --reference results/detection-fig11-20261215/reference.csv
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DETECTION_METRICS = ROOT / "results/author-detection-full-20261102/metrics.json"
DEFAULT_PHASE_METRICS = ROOT / "results/author-phase-detection-full-20261102/metrics.json"

# Paper-figure calibration (from the integrator's read and arXiv:2409.16856v1
# p. 8, Fig. 11): horizontal axis ~4.6647 pt/ms, half line width 0.19925 pt,
# descriptive point radius ~2 pt.  The paper's photoelectron-exposure slope is
# ~2881 pe/s; it is stored for provenance only and never used to shift points.
PT_PER_MS = 4.6647
HALF_WIDTH_PT = 0.19925
POINT_RADIUS_PT = 2.0
PE_PER_S = 2881.0
EXPECTED_SITES_PER_EXPOSURE = 160000
KINDS = ("FP", "FN")
HEADERS = ("kind", "method", "exposure_ms", "x_pt", "y_pt", "pt_per_decade")

# Paper Fig. 11ab method groups -> local archived variants.
PAPER_METHODS = {
    "GNS": ("gn_paper", "gn_camera"),
    "ROI": ("roi",),
    "RL": ("rl2", "rl3", "rl4"),
    "SR": ("sr_npr", "sr_phase", "sr_npr_2nd"),
    "Wiener": ("wiener10",),
}
VARIANT_GROUP = {v: g for g, variants in PAPER_METHODS.items() for v in variants}

DETECTION_SOURCE = "results/author-detection-full-20261102/metrics.json"
PHASE_SOURCE = "results/author-phase-detection-full-20261102/metrics.json"

# The review duplicate is kept in the per-variant table but is excluded from the
# paper-hit counts so that the identical sr_npr series is not double-counted.
REVIEW_VARIANTS = ("sr_npr_2nd",)


def canonical_exposure(exposure) -> float:
    return round(float(exposure), 6)


def paper_error_from_reference(row: dict) -> float:
    return 10.0 ** (-float(row["y_pt"]) / float(row["pt_per_decade"]))


def load_reference(path: Path) -> list:
    """Read and validate the integrator reference CSV (Fig. 11ab markers)."""
    with open(path, newline="", encoding="utf8") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError("reference CSV is empty")
    for header in HEADERS:
        if header not in rows[0]:
            raise ValueError(f"reference CSV missing column {header!r}")
    out = []
    for index, raw in enumerate(rows):
        kind = raw["kind"].strip().upper()
        if kind not in KINDS:
            raise ValueError(f"reference row {index}: kind {kind!r} not FP/FN")
        method = raw["method"].strip()
        if method not in PAPER_METHODS:
            raise ValueError(f"reference row {index}: method {method!r} "
                             f"not in {sorted(PAPER_METHODS)}")

        def _float(name, minimum=None):
            try:
                value = float(raw[name])
            except (TypeError, ValueError) as error:
                raise ValueError(f"reference row {index}: {name} not a number") from error
            if not math.isfinite(value):
                raise ValueError(f"reference row {index}: {name} not finite")
            if minimum is not None and value < minimum:
                raise ValueError(f"reference row {index}: {name} below {minimum}")
            return value

        exposure_ms = canonical_exposure(_float("exposure_ms", 0.0))
        x_pt = _float("x_pt")
        y_pt = _float("y_pt", 0.0)
        pt_per_decade = _float("pt_per_decade", 1e-300)
        out.append({
            "kind": kind,
            "method": method,
            "exposure_ms": exposure_ms,
            "x_pt": x_pt,
            "y_pt": y_pt,
            "pt_per_decade": pt_per_decade,
            "paper_error": paper_error_from_reference(raw),
        })
    if len({(r["kind"], r["method"], r["exposure_ms"]) for r in out}) != len(out):
        raise ValueError("duplicate reference point")
    return out


def verify_svg(path, reference):
    """Compare the archived points to pdftocairo's SVG of v1 p. 8."""
    colors = {"rgb(0%, 0%, 100%)": "GNS", "rgb(100%, 0%, 0%)": "ROI",
              "rgb(0%, 100%, 0%)": "RL", "rgb(75%, 50%, 25%)": "SR",
              "rgb(75%, 0%, 25%)": "Wiener"}
    panels = {"38.171": ("FP", 157.942281 / 5),
              "236.152": ("FN", 152.363625 / 5)}
    expected = {(r["kind"], r["method"], r["exposure_ms"]):
                (r["x_pt"], r["y_pt"], r["pt_per_decade"]) for r in reference}
    found = set()
    for line in ElementTree.parse(path).iter("{http://www.w3.org/2000/svg}path"):
        method = colors.get(line.get("stroke"))
        d = line.get("d", "")
        if not method or not d.startswith("M 23.3") or line.get("stroke-width") != "0.3985":
            continue
        kind, scale = panels[line.get("transform").split(", ")[-1].rstrip(")")]
        vertices = re.findall(r"[ML] ([\d.]+) -([\d.]+)", d)
        for i, (x, y) in enumerate(vertices[:8], 1):
            key = (kind, method, 5 * i)
            dose = float(x) * 120 / 194.2734375
            if abs(dose - 5 * i * PE_PER_S / 1000) >= 0.02 or key in found:
                raise ValueError(f"unexpected SVG grid at {key}")
            if key not in expected or any(abs(a - b) > 1e-6 for a, b in
                                          zip((float(x), float(y), scale), expected[key])):
                raise ValueError(f"reference differs from SVG at {key}")
            found.add(key)
    if len(found) != 80 or found != set(expected):
        raise ValueError("expected all 80 Fig. 11 algorithm points")


def recompute_rates(record: dict) -> tuple:
    """(fp_rate, fn_rate) recomputed from raw counts in an archived record."""
    return (record["fp"] / record["empty_sites"],
            record["fn"] / record["occupied_sites"])


def verify_records(records: list) -> dict:
    """Recompute conditional rates and site totals; return mismatch report."""
    report = {
        "records_checked": len(records),
        "rate_consistent": True,
        "sites_consistent": True,
        "max_abs_fp_rate_delta": 0.0,
        "max_abs_fn_rate_delta": 0.0,
        "rate_mismatches": [],
        "site_mismatches": [],
    }
    for record in records:
        fp_rate, fn_rate = recompute_rates(record)
        delta_fp = abs(fp_rate - record["false_positive_rate"])
        delta_fn = abs(fn_rate - record["false_negative_rate"])
        report["max_abs_fp_rate_delta"] = max(report["max_abs_fp_rate_delta"], delta_fp)
        report["max_abs_fn_rate_delta"] = max(report["max_abs_fn_rate_delta"], delta_fn)
        if delta_fp > 1e-9 or delta_fn > 1e-9:
            report["rate_consistent"] = False
            report["rate_mismatches"].append({
                "algorithm": record["algorithm"],
                "exposure_ms": canonical_exposure(record["exposure_ms"]),
                "fp_rate": fp_rate,
                "fn_rate": fn_rate,
                "false_positive_rate": record["false_positive_rate"],
                "false_negative_rate": record["false_negative_rate"],
            })
        sites = record["empty_sites"] + record["occupied_sites"]
        if sites != EXPECTED_SITES_PER_EXPOSURE:
            report["sites_consistent"] = False
            report["site_mismatches"].append({
                "algorithm": record["algorithm"],
                "exposure_ms": canonical_exposure(record["exposure_ms"]),
                "total_sites": sites,
                "expected_sites": EXPECTED_SITES_PER_EXPOSURE,
            })
    return report


def build_variants(detection_records: list, phase_records: list) -> dict:
    """Group local records into the 10 named variants, keyed by exposure."""
    variants = {variant: {"group": VARIANT_GROUP[variant],
                          "source": None, "records": {}}
                for variant in VARIANT_GROUP}
    for record in detection_records:
        algorithm = record["algorithm"]
        variant = "sr_npr" if algorithm == "sr_npr" else algorithm
        variants[variant]["source"] = DETECTION_SOURCE
        variants[variant]["records"][canonical_exposure(record["exposure_ms"])] = record
    for record in phase_records:
        algorithm = record["algorithm"]
        variant = {"sr_phase": "sr_phase", "sr_npr": "sr_npr_2nd"}[algorithm]
        variants[variant]["source"] = PHASE_SOURCE
        variants[variant]["records"][canonical_exposure(record["exposure_ms"])] = record
    return variants


def compare_point(local_rate: float, paper_error: float,
                  pt_per_decade: float, half_width_pt: float = HALF_WIDTH_PT) -> dict:
    """Vertical Fig. 11 distance of one local point below/above the paper point.

    local_rate == 0 has no finite log-distance: offset is None, the point is not
    within the half width, and no pseudo count is fabricated.
    """
    if local_rate < 0 or paper_error <= 0 or not math.isfinite(local_rate) \
            or not math.isfinite(paper_error) or pt_per_decade <= 0:
        raise ValueError("invalid comparison inputs")
    if local_rate == 0:
        return {"offset_pt": None, "within_half_width": False, "local_zero": True}
    offset = pt_per_decade * math.log10(local_rate / paper_error)
    return {"offset_pt": offset,
            "within_half_width": abs(offset) <= half_width_pt,
            "local_zero": False}


def sr_npr_review(detection_records: list, phase_records: list) -> dict:
    """Compare the second run's sr_npr with the first run's (identical frames)."""
    first = {canonical_exposure(r["exposure_ms"]): r
             for r in detection_records if r["algorithm"] == "sr_npr"}
    second = {canonical_exposure(r["exposure_ms"]): r
              for r in phase_records if r["algorithm"] == "sr_npr"}
    fields = ("fp", "fn", "empty_sites", "occupied_sites",
              "false_positive_rate", "false_negative_rate")
    rows = []
    max_abs_diff = {field: 0 for field in fields}
    for exposure_ms in sorted(set(first) & set(second)):
        left, right = first[exposure_ms], second[exposure_ms]
        row = {"exposure_ms": exposure_ms}
        for field in fields:
            diff = right[field] - left[field]
            row[field + "_diff"] = diff
            max_abs_diff[field] = max(max_abs_diff[field], abs(diff))
        rows.append(row)
    missing_first = sorted(set(second) - set(first))
    missing_second = sorted(set(first) - set(second))
    return {
        "compared_exposures": sorted(set(first) & set(second)),
        "missing_in_first": missing_first,
        "missing_in_second": missing_second,
        "rows": rows,
        "max_abs_diff": max_abs_diff,
        "identical": (not missing_first and not missing_second
                      and all(value == 0 for value in max_abs_diff.values())),
    }


def _exposure_union(variants: dict, reference: list) -> list:
    exposures = {canonical_exposure(r["exposure_ms"]) for r in reference}
    for info in variants.values():
        exposures.update(info["records"])
    return sorted(exposures)


def build(detection_records: list, phase_records: list, reference: list) -> tuple:
    """Return (rows, summary) for all variants and exposures.

    Rows with a matching paper marker expose the point-by-point comparison;
    rows for the outside-figure exposures (50..80 ms) are archived local-only.
    """
    variants = build_variants(detection_records, phase_records)
    reference_by = {(r["method"], r["kind"], r["exposure_ms"]): r for r in reference}
    exposures = _exposure_union(variants, reference)
    rows = []
    for variant in sorted(variants):
        info = variants[variant]
        group = info["group"]
        records_by_exposure = info["records"]
        for exposure_ms in exposures:
            record = records_by_exposure.get(exposure_ms)
            present = record is not None
            for kind in KINDS:
                ref = reference_by.get((group, kind, exposure_ms))
                row = {
                    "kind": kind,
                    "method": group,
                    "variant": variant,
                    "source": info["source"],
                    "exposure_ms": exposure_ms,
                    "nominal_dose_e_2881": exposure_ms * PE_PER_S / 1000.0,
                    "in_paper": bool(ref is not None and present),
                    "local_missing": not present,
                }
                if present:
                    fp_rate, fn_rate = recompute_rates(record)
                    rate = fp_rate if kind == "FP" else fn_rate
                    row.update({
                        "local_rate": rate,
                        "fp": record["fp"],
                        "fn": record["fn"],
                        "empty_sites": record["empty_sites"],
                        "occupied_sites": record["occupied_sites"],
                    })
                else:
                    row.update({"local_rate": None, "fp": None, "fn": None,
                                "empty_sites": None, "occupied_sites": None})
                if ref is not None and present:
                    row.update({
                        "paper_error": ref["paper_error"],
                        "reference_x_pt": ref["x_pt"],
                        "reference_y_pt": ref["y_pt"],
                        "pt_per_decade": ref["pt_per_decade"],
                        "rate_delta": rate - ref["paper_error"],
                    })
                    row.update(compare_point(rate, ref["paper_error"],
                                             ref["pt_per_decade"]))
                else:
                    row.update({
                        "paper_error": None,
                        "reference_x_pt": None,
                        "reference_y_pt": None,
                        "pt_per_decade": None,
                        "rate_delta": None,
                        "offset_pt": None,
                        "within_half_width": None,
                        "local_zero": bool(present and (
                            (record["fp"] == 0) if kind == "FP"
                            else (record["fn"] == 0))),
                    })
                rows.append(row)
    return rows, summarize(rows)


def summarize(rows: list) -> dict:
    """Per-group/per-variant hit tables, zero observations, local-only rows."""
    hits = {}
    by_variant = {}
    zero_observations = []
    local_only = []
    for row in rows:
        group, variant, kind = row["method"], row["variant"], row["kind"]
        zero = bool(row["local_zero"])
        if row["in_paper"]:
            if variant not in REVIEW_VARIANTS:
                cell = hits.setdefault(group, {}).setdefault(
                    kind, {"compared": 0, "within_half_width": 0, "zero_local": 0})
                cell["compared"] += 1
                if zero:
                    cell["zero_local"] += 1
                elif row["within_half_width"]:
                    cell["within_half_width"] += 1
            vcell = by_variant.setdefault(variant, {}).setdefault(
                kind, {"compared": 0, "within_half_width": 0, "zero_local": 0,
                       "offset_pt_min": None, "offset_pt_max": None})
            vcell["compared"] += 1
            if zero:
                vcell["zero_local"] += 1
                zero_observations.append({"method": group, "variant": variant,
                                          "kind": kind,
                                          "exposure_ms": row["exposure_ms"]})
            else:
                offset = row["offset_pt"]
                vcell["offset_pt_min"] = (offset if vcell["offset_pt_min"] is None
                                          else min(vcell["offset_pt_min"], offset))
                vcell["offset_pt_max"] = (offset if vcell["offset_pt_max"] is None
                                          else max(vcell["offset_pt_max"], offset))
                if row["within_half_width"]:
                    vcell["within_half_width"] += 1
        else:
            local_only.append({
                "method": group,
                "variant": variant,
                "kind": kind,
                "exposure_ms": row["exposure_ms"],
                "local_rate": row["local_rate"],
                "fp": row["fp"],
                "fn": row["fn"],
                "empty_sites": row["empty_sites"],
                "occupied_sites": row["occupied_sites"],
                "local_zero": zero,
            })
    return {
        "hits": hits,
        "by_variant": by_variant,
        "zero_observations": zero_observations,
        "local_only_count": len(local_only),
        "local_only": local_only,
    }


def _to_csv_value(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("non-finite value cannot be written to csv")
    return value


def _display_path(path: Path) -> str:
    """Repo-relative display path; falls back to an OS relative path."""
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
                        help="integrator Fig. 11ab marker CSV "
                             "kind,method,exposure_ms,x_pt,y_pt,pt_per_decade")
    parser.add_argument("--detection-metrics", type=Path,
                        default=DEFAULT_DETECTION_METRICS,
                        help="first archived run (default: author-detection-"
                             "full-20261102/metrics.json)")
    parser.add_argument("--phase-metrics", type=Path,
                        default=DEFAULT_PHASE_METRICS,
                        help="phase archived run (default: author-phase-"
                             "detection-full-20261102/metrics.json)")
    parser.add_argument("--svg", type=Path, help="also verify points against v1 p. 8 SVG")
    args = parser.parse_args(argv)

    def resolve(path):
        return path if path.is_absolute() else ROOT / path

    out_path = resolve(args.output)
    reference_path = resolve(args.reference)
    detection_path = resolve(args.detection_metrics)
    phase_path = resolve(args.phase_metrics)
    outputs = {out_path.resolve(), out_path.with_name("comparison.csv").resolve()}
    if len(outputs) != 2 or outputs & {p.resolve() for p in (reference_path, detection_path, phase_path)}:
        parser.error("metrics and CSV outputs must be distinct from each other and from inputs")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    def sha256(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    detection = json.loads(detection_path.read_text(encoding="utf8"))
    phase = json.loads(phase_path.read_text(encoding="utf8"))
    detection_records = detection["records"]
    phase_records = phase["records"]
    reference = load_reference(reference_path)
    if args.svg:
        verify_svg(args.svg, reference)

    rows, summary = build(detection_records, phase_records, reference)
    detection_verify = verify_records(detection_records)
    phase_verify = verify_records(phase_records)
    review = sr_npr_review(detection_records, phase_records)

    payload = {
        "paper_reproduced": False,
        "paper": "https://arxiv.org/abs/2409.16856v1",
        "figure": "Fig. 11ab (p. 8 of the v1 PDF)",
        "paper_reference": ("integrator-provided marker read; every local point "
                            "placed at its recorded exposure_ms"),
        "scope": ("Archived local detection results versus the Fig. 11ab FP/FN "
                  "markers read from the PDF by the integrator. No simulation "
                  "is run here; both author runs and their sites are archived. "
                  "Method groups GNS/ROI/RL/SR/Wiener are compared with all 10 "
                  "archived variants kept separate (gn_paper, gn_camera, roi, "
                  "rl2, rl3, rl4, sr_npr, sr_phase, wiener10, and sr_npr_2nd "
                  "review duplicate). Exposures 50..80 ms lie outside the "
                  "figure and are reported local-only; no point is chosen to "
                  "build a lowest-value curve and no exposure is shifted to "
                  "match the paper."),
        "inputs": {
            "detection_metrics": _display_path(detection_path),
            "detection_metrics_sha256": sha256(detection_path),
            "phase_metrics": _display_path(phase_path),
            "phase_metrics_sha256": sha256(phase_path),
            "reference": _display_path(reference_path),
            "reference_sha256": sha256(reference_path),
        },
        "calibration": {
            "pt_per_ms": PT_PER_MS,
            "half_width_pt": HALF_WIDTH_PT,
            "point_radius_pt": POINT_RADIUS_PT,
            "point_radius_used_as_criterion": False,
            "paper_pe_per_s": PE_PER_S,
            "expected_sites_per_exposure": EXPECTED_SITES_PER_EXPOSURE,
            "exposure_placement": ("recorded exposure_ms of each archived run; "
                                   "2881 pe/s is stored only as the nominal "
                                   "paper calibration (nominal_dose_e_2881)"),
        },
        "verification": {
            "detection": detection_verify,
            "phase": phase_verify,
        },
        "sr_npr_review": review,
        "figure11": {
            "reference_marker_count": len(reference),
            "reference_kinds": sorted({r["kind"] for r in reference}),
            "reference_methods": sorted({r["method"] for r in reference}),
            "reference_exposures": sorted({r["exposure_ms"] for r in reference}),
            "hits": summary["hits"],
            "by_variant": summary["by_variant"],
            "zero_observations": summary["zero_observations"],
            "local_only": summary["local_only"],
            "local_only_count": summary["local_only_count"],
        },
        "selection": ("all archived exposures 5..80 ms for every variant; "
                      "in-figure (5..40 ms) rows compared with the reference "
                      "markers, outside-figure rows kept local-only; no "
                      "minimum-error selection and no variant merging"),
        "record_count": len(rows),
    }
    _assert_no_nonfinite(payload)
    out_path.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n",
                        encoding="utf8")

    fieldnames = [
        "kind", "method", "variant", "source", "exposure_ms", "in_paper",
        "local_rate", "paper_error", "rate_delta", "offset_pt",
        "within_half_width", "local_zero", "local_missing",
        "fp", "fn", "empty_sites", "occupied_sites",
        "nominal_dose_e_2881", "reference_x_pt", "reference_y_pt",
        "pt_per_decade",
    ]
    with out_path.with_name("comparison.csv").open("w", newline="",
                                                   encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames,
                                lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: _to_csv_value(row.get(key))
                             for key in fieldnames})

    print(json.dumps({
        "paper_reproduced": False,
        "record_count": len(rows),
        "reference_marker_count": len(reference),
        "sr_npr_review_identical": review["identical"],
        "detection_rate_consistent": detection_verify["rate_consistent"],
        "detection_sites_consistent": detection_verify["sites_consistent"],
        "figure11_hits": summary["hits"],
        "zero_observations": summary["zero_observations"],
        "local_only_count": summary["local_only_count"],
        "output": str(out_path),
        "comparison_csv": str(out_path.with_name("comparison.csv")),
    }, indent=2, allow_nan=False), flush=True)


if __name__ == "__main__":
    main()
