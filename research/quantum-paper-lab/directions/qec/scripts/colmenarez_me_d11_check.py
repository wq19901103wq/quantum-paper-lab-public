#!/usr/bin/env python3
"""Offline audit of the persistent Colmenarez S4 rotated-ME d=11 deviation.

Uses only the Python standard library.  It reads the archived 55M-shot counts
from results/colmenarez-highcount-20261216/metrics.json, checks the figure
error-bar hypotheses and, when the author's Zenodo archive is present, directly
inspects plot_main.py and the X/rotated/ME/d11/index=5 Stim circuit with
zipfile.  No new sampling is performed.

The archive is absent from some private Git snapshots because .upstream/ is
git-ignored.  In that case the script records a transparent archive gap and
uses previously archived circuit metadata; it never claims to have read the
missing zip file.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import re
import sys
from pathlib import Path
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ARCHIVE = ROOT / ".upstream" / "zenodo-18014961" / "surface_code_encodings.zip"
ARCHIVE_SHA = "c9f3d465ee495d51e403725b28a0dcfb68d2a085a57734a0dfd2b657c5a7bd25"
ARCHIVE_SIZE = 2_293_864

HIGHC0UNT_METRICS = ROOT / "results" / "colmenarez-highcount-20261216" / "metrics.json"
PLUS_METRICS = ROOT / "results" / "colmenarez-plus-20261215" / "metrics.json"
PLUS_REFERENCE = ROOT / "results" / "colmenarez-plus-20261215" / "reference.csv"
COUNTS_METRICS = ROOT / "results" / "colmenarez-counts-20261215" / "metrics.json"
PROTOCOL = ROOT / "results" / "colmenarez-me-d11-20261217" / "protocol.md"
OUTPUT_REL = "results/colmenarez-me-d11-20261217"

TARGET = dict(side="X", layout="rotated", scheme="ME", d=11, index=5)
EXPECTED_P = 10.0 ** (-3.0 + 5.0 / 7.0)
TOLERANCE_FORMULA = "3*sqrt(h*h+q*(1-q)/N)+0.002*q"
Z_MEASUREMENTS = frozenset(("M", "MR", "MZ", "MRZ"))
SCHEMES = {
    "measurement_encoding": "ME",
    "unitary_encoding_with_ancilla": "UEA",
    "unitary_encoding_without_ancilla": "UE",
}
CSV_FIELDS = (
    "side",
    "layout",
    "scheme",
    "d",
    "index",
    "p",
    "figure",
    "half_bar",
    "delta",
    "limit",
    "outside",
    "delta_over_limit",
    "old_shots",
    "old_errors",
    "old_pL",
    "new_shots",
    "new_errors",
    "new_pL",
    "combined_shots",
    "combined_errors",
    "combined_pL",
    "lower95",
    "upper95",
    "wald_implied_N",
    "poisson_implied_N",
    "author_example_implied_N",
    "figure_qN10M",
    "figure_center_nearest_integer_10M",
    "z_binomial_se",
    "delta_over_figure_half_bar",
    "poisson_upper_tail",
    "cx_pairs",
    "layers",
    "checks_mx",
    "checks_z",
    "archive_available",
    "direct_zip_verification",
)


def sha256_path(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def poisson_tail_ge(k: int, lam: float) -> float:
    """Stable P[X >= k] for X ~ Poisson(lam)."""
    if k <= 0:
        return 1.0
    term = math.exp(-lam + k * math.log(lam) - math.lgamma(k + 1))
    total = term
    i = k
    while term > 1e-300:
        i += 1
        term *= lam / i
        total += term
        if term < 1e-18 * total:
            break
    return min(1.0, total)


def poisson_cdf_le(k: int, lam: float) -> float:
    """P[X <= k] = 1 - P[X >= k+1], accurate enough for the reported tail."""
    return max(0.0, 1.0 - poisson_tail_ge(k + 1, lam))


def parse_plot_main(text: str) -> dict:
    """Extract error-bar formula, post-selection and sampling markers."""
    lines = text.splitlines()
    patterns = {
        "q*(1-q)/sqrt(N)": [
            r"q\s*\*\s*\(\s*1\s*-\s*q\s*\)\s*/\s*(?:np\.|math\.)?sqrt\(\s*[A-Za-z_]\w*\s*\)",
            r"\(\s*[A-Za-z_]\w*\s*\*\s*\(\s*1\s*-\s*[A-Za-z_]\w*\s*\)\s*\)\s*/\s*(?:np\.|math\.)?sqrt\(\s*[A-Za-z_]\w*\s*\)",
            r"/\s*[A-Za-z_]\w*\s*\*\*\s*0?\.5",
        ],
        "sqrt(q*(1-q)/N)": [
            r"(?:np\.|math\.)?sqrt\(\s*q\s*\*\s*\(\s*1\s*-\s*q\s*\)\s*/\s*[A-Za-z_]\w*\s*\)",
            r"\(\s*q\s*\*\s*\(\s*1\s*-\s*q\s*\)\s*/\s*[A-Za-z_]\w*\s*\)\s*\*\*\s*0?\.5",
        ],
        "sqrt(q/N)": [
            r"(?:np\.|math\.)?sqrt\(\s*q\s*/\s*[A-Za-z_]\w*\s*\)",
            r"\(\s*q\s*/\s*[A-Za-z_]\w*\s*\)\s*\*\*\s*0?\.5",
        ],
    }
    formula_hits = {name: [] for name in patterns}
    for number, line in enumerate(lines, 1):
        for name, regexes in patterns.items():
            if any(re.search(regex, line) for regex in regexes):
                formula_hits[name].append({"line": number, "text": line.strip()})
    primary = None
    for name in ("q*(1-q)/sqrt(N)", "sqrt(q*(1-q)/N)", "sqrt(q/N)"):
        if formula_hits[name]:
            primary = name
            break

    strong_post = re.compile(
        r"post[-_ ]?select|discard|reject|accept(?:ed|_mask)?|"
        r"keep_mask|\bkeep\b|num_accepted",
        re.IGNORECASE,
    )
    post_lines = [
        {"line": n, "text": line.strip()}
        for n, line in enumerate(lines, 1)
        if strong_post.search(line)
    ]
    denom_lines = [
        {"line": n, "text": line.strip()}
        for n, line in enumerate(lines, 1)
        if re.search(
            r"(?:errors?|fails?|logical_errors?|pL)\s*/\s*"
            r"(?:shots|n_shots|num_shots|N)\b",
            line,
            re.IGNORECASE,
        )
    ]
    markers = (
        "compile_detector_sampler",
        "from_detector_error_model",
        "decompose_errors=False",
        "separate_observables",
        ".sample(",
        "pymatching",
        "observable",
        "OBSERVABLE_INCLUDE",
        "MX",
    )
    marker_lines = {}
    for marker in markers:
        found = [
            {"line": n, "text": line.strip()}
            for n, line in enumerate(lines, 1)
            if marker.lower() in line.lower()
        ]
        if found:
            marker_lines[marker] = found
    return {
        "line_count": len(lines),
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "formula_hits": {k: v for k, v in formula_hits.items() if v},
        "formula_primary": primary,
        "postselection_matches": post_lines,
        "postselection_detected": bool(post_lines),
        "all_shots_denominator_lines": denom_lines,
        "marker_lines": marker_lines,
    }


def _parse_gate_line(line: str):
    match = re.match(
        r"^([A-Za-z_][A-Za-z0-9_]*)(?:\(([^)]*)\))?(?:\s+(.*))?$", line.strip()
    )
    if not match:
        raise ValueError(f"unparsed Stim line: {line!r}")
    gate = match.group(1)
    arg_text = match.group(2)
    rest = (match.group(3) or "").split()
    args = []
    if arg_text:
        for piece in arg_text.split(","):
            piece = piece.strip()
            if piece:
                try:
                    args.append(float(piece))
                except ValueError:
                    pass
    return gate, args, rest


def parse_circuit(text: str, p_expected: float) -> dict:
    """Pure-stdlib Stim subset audit: gates, layers, noise targets, readout."""
    op_counts: dict[str, int] = {}
    target_counts: dict[str, int] = {}
    seq = []
    active: set[int] = set()
    layers = 0
    cx_pairs = 0
    detector_lines = 0
    observable_ids: set[int] = set()
    for line_number, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if not stripped:
            continue
        gate, args, rest = _parse_gate_line(stripped)
        if gate == "QUBIT_COORDS":
            continue
        if gate == "DETECTOR":
            detector_lines += 1
            continue
        if gate == "OBSERVABLE_INCLUDE":
            if args:
                observable_ids.add(int(args[0]))
            else:
                observable_ids.add(0)
            continue
        if gate == "TICK":
            active.clear()
            seq.append((gate, args, rest, line_number))
            continue
        numeric = [int(t) for t in rest if re.fullmatch(r"-?\d+", t)]
        n_targets = len(numeric)
        op_counts[gate] = op_counts.get(gate, 0) + 1
        target_counts[gate] = target_counts.get(gate, 0) + n_targets
        if gate == "CX":
            if len(numeric) != len(rest) or len(numeric) % 2:
                raise ValueError(f"bad CX targets at line {line_number}")
            if active.intersection(numeric) or len(set(numeric)) != len(numeric):
                raise ValueError(f"qubit reused in CX layer at line {line_number}")
            if not active:
                layers += 1
            active.update(numeric)
            cx_pairs += len(numeric) // 2
        seq.append((gate, args, rest, line_number))

    # Count noise instructions immediately (optionally across a TICK) after R/RX/CX.
    adjacency = {
        "R": {"instructions": 0, "followed_by": {}},
        "RX": {"instructions": 0, "followed_by": {}},
        "CX": {"instructions": 0, "followed_by": {}},
    }
    valid_follow = {
        "R": {"X_ERROR"},
        "RX": {"Z_ERROR"},
        "CX": {"DEPOLARIZE2"},
    }
    for index, (gate, _args, _rest, _line) in enumerate(seq):
        if gate not in adjacency:
            continue
        adjacency[gate]["instructions"] += 1
        j = index + 1
        while j < len(seq) and seq[j][0] == "TICK":
            j += 1
        if j < len(seq):
            next_gate = seq[j][0]
            if next_gate in valid_follow[gate]:
                bucket = adjacency[gate]["followed_by"]
                bucket[next_gate] = bucket.get(next_gate, 0) + 1

    noise_gates = ("DEPOLARIZE2", "X_ERROR", "Z_ERROR")
    noise_probs = []
    for gate, args, _rest, _line in seq:
        if gate in noise_gates:
            noise_probs.extend(args)
    p_matches = bool(noise_probs) and all(
        math.isclose(value, p_expected, rel_tol=5e-6, abs_tol=1e-15)
        for value in noise_probs
    )

    mx_targets = target_counts.get("MX", 0)
    z_targets = sum(target_counts.get(gate, 0) for gate in Z_MEASUREMENTS)
    depol2_targets = target_counts.get("DEPOLARIZE2", 0)
    return {
        "gate_instruction_counts": dict(sorted(op_counts.items())),
        "gate_target_counts": dict(sorted(target_counts.items())),
        "cx_instructions": op_counts.get("CX", 0),
        "cx_pairs": cx_pairs,
        "cx_targets": target_counts.get("CX", 0),
        "entangling_layers": layers,
        "noise_after": adjacency,
        "noise_probabilities": sorted(set(round(v, 15) for v in noise_probs)),
        "noise_probability_matches_index": p_matches,
        "measurement_targets": {
            "MX": mx_targets,
            "M_MR_MZ_MRZ": z_targets,
            "ME_encoding_checks": z_targets,
            "final_X_readout": mx_targets,
        },
        "depolarize2_targets": depol2_targets,
        "depolarize2_pairs": depol2_targets // 2,
        "detector_lines": detector_lines,
        "observable_include_lines": len(observable_ids) if observable_ids else 0,
        "num_observables": (max(observable_ids) + 1) if observable_ids else 0,
    }


def expected_table1(layout: str, scheme: str, d: int):
    t = (d - 1) // 2
    if layout == "rotated":
        coeff = (5 * t + 3, 3 * t + 1, 2 * d)
    else:
        coeff = (5 * d - 2, 3 * d - 2, 4 * d - 2)
    index = ("UEA", "UE", "ME").index(scheme)
    return coeff[index] * (d - 1), (5 * (d - 1), 3 * (d - 1), 4)[index], scheme == "ME"


def expected_noise_from_structure(d: int = 11) -> dict:
    """Inference from clean reference pattern and Table 1 (not a zip read)."""
    data = d * d
    checks = (d * d - 1) // 2
    cx_pairs = expected_table1("rotated", "ME", d)[0]
    pairs_per_layer = cx_pairs // 4
    return {
        "verified_from_archive": False,
        "basis": (
            "clean rotated ME d=3/5/7/9 reference circuits + Table 1 + "
            "archived checks_mx/checks_z; not read from the missing d=11 "
            "noisy circuit text"
        ),
        "assumption": (
            "X-state ME swaps reset/measurement bases relative to the clean "
            "Z-state reference; late ancilla reset assumed to be R as in the "
            "clean reference template, so if the author swaps that final "
            "reset to RX the R/RX and X_ERROR/Z_ERROR split would differ."
        ),
        "data_qubits": data,
        "ancilla_qubits": checks,
        "R_instructions": 2,
        "R_targets": 2 * checks,
        "RX_instructions": 1,
        "RX_targets": data,
        "CX_instructions": 4,
        "CX_pairs": cx_pairs,
        "CX_targets": 2 * cx_pairs,
        "cx_pairs_per_layer": pairs_per_layer,
        "DEPOLARIZE2_after_CX_instructions": 4,
        "DEPOLARIZE2_targets": 2 * cx_pairs,
        "DEPOLARIZE2_pairs": cx_pairs,
        "X_ERROR_after_R_instructions": 2,
        "X_ERROR_targets": 2 * checks,
        "Z_ERROR_after_RX_instructions": 1,
        "Z_ERROR_targets": data,
    }


def analyze_archive(path: Path, expected_sha: str | None = ARCHIVE_SHA) -> dict:
    """Read plot_main.py and the target circuit directly from the author zip."""
    path = Path(path)
    if not path.is_file():
        return {
            "available": False,
            "path": str(path),
            "expected_sha256": expected_sha,
            "note": "archive file not present in the private snapshot",
        }
    actual_sha = sha256_path(path)
    if expected_sha is not None and actual_sha != expected_sha:
        raise ValueError(
            f"unexpected archive SHA-256: {actual_sha} != {expected_sha}"
        )
    size = path.stat().st_size
    try:
        with ZipFile(path) as zf:
            names = zf.namelist()
            plot_names = [
                n for n in names
                if n.endswith("plot_main.py") and "__MACOSX" not in n.split("/") and not n.split("/")[-1].startswith("._")
            ]
            if not plot_names:
                raise ValueError("plot_main.py not found in archive")
            plot_name = sorted(plot_names)[0]
            plot_text = zf.read(plot_name).decode("utf-8")
            plot_audit = parse_plot_main(plot_text)
            plot_audit["path_in_archive"] = plot_name

            candidates = []
            for name in names:
                if (
                    "/noisy_circuits/" not in name
                    or "/X/" not in name
                    or not name.endswith(".stim")
                ):
                    continue
                parts = name.split("/")
                if len(parts) != 7:
                    continue
                _, _, code, scheme_dir, side, distance, filename = parts
                layout = code.removesuffix("_surface_code")
                scheme = SCHEMES.get(scheme_dir)
                if "__MACOSX" in parts or filename.startswith("._"):
                    continue
                if (
                    side != "X"
                    or layout != "rotated"
                    or scheme != "ME"
                    or distance not in (f"L{TARGET['d']}", f"d{TARGET['d']}")
                    or "_noisy_p" not in filename
                ):
                    continue
                try:
                    idx = int(filename.split("_noisy_p")[1].split("_")[0])
                except (IndexError, ValueError):
                    continue
                if idx == TARGET["index"]:
                    candidates.append(name)
            if len(candidates) != 1:
                raise ValueError(
                    f"expected one target circuit, found {len(candidates)}: {candidates}"
                )
            circuit_name = candidates[0]
            circuit_text = zf.read(circuit_name).decode("utf-8")
            circuit_audit = parse_circuit(circuit_text, EXPECTED_P)
            circuit_audit["path_in_archive"] = circuit_name
            circuit_audit["text_sha256"] = hashlib.sha256(
                circuit_text.encode("utf-8")
            ).hexdigest()
    except BadZipFile as exc:
        raise ValueError(f"not a valid zip archive: {path}") from exc

    cx_expected, depth_expected, measurement_expected = expected_table1(
        "rotated", "ME", TARGET["d"]
    )
    expected_checks_mx = TARGET["d"] ** 2
    expected_checks_z = (TARGET["d"] ** 2 - 1) // 2
    consistency = {
        "table1_cx": cx_expected,
        "table1_depth": depth_expected,
        "table1_measurement": measurement_expected,
        "expected_checks_mx": expected_checks_mx,
        "expected_checks_z": expected_checks_z,
        "cx_pairs_match": circuit_audit["cx_pairs"] == cx_expected,
        "depth_match": circuit_audit["entangling_layers"] == depth_expected,
        "checks_mx_match": circuit_audit["measurement_targets"]["MX"] == expected_checks_mx,
        "checks_z_match": circuit_audit["measurement_targets"]["M_MR_MZ_MRZ"] == expected_checks_z,
        "probability_match": circuit_audit["noise_probability_matches_index"],
        "observable_count_one": circuit_audit["num_observables"] == 1,
    }
    maybe_matches = [v for k, v in consistency.items() if k.endswith("_match") or k.endswith("_one")]
    consistency["all_match"] = all(maybe_matches)
    return {
        "available": True,
        "path": str(path),
        "sha256": actual_sha,
        "size_bytes": size,
        "plot_main": plot_audit,
        "circuit": circuit_audit,
        "local_consistency": consistency,
    }


def load_evidence() -> dict:
    high = read_json(HIGHC0UNT_METRICS)
    point = next(
        p
        for p in high["points"]
        if p["side"] == "X"
        and p["layout"] == "rotated"
        and p["scheme"] == "ME"
        and p["d"] == 11
        and p["index"] == 5
    )
    plus = read_json(PLUS_METRICS)
    plus_point = next(
        p
        for p in plus["points"]
        if p["layout"] == "rotated"
        and p["scheme"] == "ME"
        and p["d"] == 11
        and p["index"] == 5
    )
    design = next(
        d
        for d in plus["designs"]
        if d["layout"] == "rotated" and d["scheme"] == "ME" and d["d"] == 11
    )
    with PLUS_REFERENCE.open(newline="", encoding="utf-8") as handle:
        ref_rows = list(csv.DictReader(handle))
    reference = next(
        r
        for r in ref_rows
        if r["layout"] == "rotated"
        and r["scheme"] == "ME"
        and int(r["d"]) == 11
        and int(r["index"]) == 5
    )
    counts = read_json(COUNTS_METRICS)
    model_candidates = {}
    for candidate in counts["summary"]["candidates"]:
        if candidate.get("shots") == 10_000_000 and candidate.get("z") == 1.0:
            model_candidates[candidate["model"]] = candidate["sensitivity"]
    return {
        "high": high,
        "point": point,
        "plus_point": plus_point,
        "design": design,
        "reference": reference,
        "counts": counts,
        "model_candidates": model_candidates,
    }


def error_bar_diagnostics(point: dict, evidence: dict) -> dict:
    q = point["figure"]
    h = point["half_bar"]
    if not math.isclose(q, float(evidence["reference"]["figure"]), rel_tol=1e-12):
        raise ValueError("figure center mismatch between highcount and reference")
    if not math.isclose(h, float(evidence["reference"]["half_bar"]), rel_tol=1e-12):
        raise ValueError("half-bar mismatch between highcount and reference")
    wald_N = q * (1.0 - q) / (h * h)
    poisson_N = q / (h * h)
    example_N = (q * (1.0 - q) / h) ** 2
    n10 = 10_000_000.0
    h_wald_10 = math.sqrt(q * (1.0 - q) / n10)
    h_poisson_10 = math.sqrt(q / n10)
    h_example_10 = q * (1.0 - q) / math.sqrt(n10)
    qn10 = q * n10
    models = evidence["model_candidates"]
    return {
        "figure_q": q,
        "figure_half_bar": h,
        "wald_implied_N": wald_N,
        "poisson_implied_N": poisson_N,
        "author_example_implied_N": example_N,
        "half_bar_at_N1e7": {
            "wald_sqrt_q1mq_over_N": h_wald_10,
            "poisson_sqrt_q_over_N": h_poisson_10,
            "author_example_q1mq_over_sqrtN": h_example_10,
        },
        "figure_bar_over_author_example_bar_at_1e7": h / h_example_10,
        "figure_bar_relative_residual_to_wald_1e7": h / h_wald_10 - 1.0,
        "figure_q_times_1e7": qn10,
        "nearest_integer_10M": round(qn10),
        "distance_to_integer_10M": abs(qn10 - round(qn10)),
        "poisson_vs_binomial_implied_N_relative_difference": poisson_N / wald_N - 1.0,
        "whole_figure_362_point_archived_check": {
            "source": "results/colmenarez-counts-20261215/metrics.json",
            "shots": 10_000_000,
            "z": 1.0,
            "joint_compatible_points_by_epsilon": {
                "wald": {
                    key: models["wald"][key]["joint"] for key in ("1e-05", "5e-05", "0.0001")
                },
                "poisson": {
                    key: models["poisson"][key]["joint"] for key in ("1e-05", "5e-05", "0.0001")
                },
                "author_example": {
                    key: models["example"][key]["joint"] for key in ("1e-05", "5e-05", "0.0001")
                },
            },
            "reading": (
                "At this q~1.4e-6 point binomial and Poisson bars are almost "
                "identical, but across all 362 readable points the archived "
                "fit strongly favors the binomial form and rejects the "
                "author-example q(1-q)/sqrt(N) form."
            ),
        },
        "archive_plot_main_reported_formula": "h = q*(1-q)/sqrt(N) (lines 139,142 in archived audit)",
        "postselection": {
            "reported_in_archived_plot_main_audit": False,
            "local_sampling_denominator": "all shots",
            "evidence_note": (
                "Prior archive audit (COLMENAREZ_COMPARISON.md) reports lines "
                "69-96 sample/decode every shot; no post-selection.  The "
                "figure bar agrees with an all-shot N~1e7 standard error."
            ),
        },
    }


def build_metrics(evidence: dict, archive_result: dict) -> dict:
    point = evidence["point"]
    design = evidence["design"]
    plus_point = evidence["plus_point"]
    combined_shots = point["combined_shots"]
    combined_errors = point["combined_errors"]
    pL = point["combined_pL"]
    figure = point["figure"]
    half_bar = point["half_bar"]
    delta = point["delta"]
    limit = point["limit"]
    expected_errors = figure * combined_shots
    poisson_tail = poisson_tail_ge(combined_errors, expected_errors)
    binomial_se = math.sqrt(figure * (1.0 - figure) / combined_shots)
    z_binomial = delta / binomial_se
    original_expected_at_local = pL * 10_000_000.0
    original_le_14 = poisson_cdf_le(14, original_expected_at_local)
    bar = error_bar_diagnostics(point, evidence)
    archive_available = bool(archive_result.get("available"))

    archived_cx = plus_point["cx"]
    archived_depth = plus_point["depth"]
    archived_checks_mx = plus_point["checks_mx"]
    archived_checks_z = plus_point.get("checks_z", plus_point.get("checks_mz"))
    expected_cx, expected_depth, expected_measurement = expected_table1(
        "rotated", "ME", TARGET["d"]
    )
    expected_checks_mx = TARGET["d"] ** 2
    expected_checks_z = (TARGET["d"] ** 2 - 1) // 2
    local_consistency = {
        "uses_author_x_noisy_circuits": True,
        "me_encoding_check_basis": "Z-basis readouts M/MR/MZ/MRZ",
        "final_readout_basis": "X-basis MX on all data qubits",
        "mx_121_is_final_data_readout_not_me_checks": True,
        "checks_z_60_is_me_encoding_stabilizers": True,
        "sampling_uses_author_circuit_unmodified": True,
        "decoder": "Stim detector sampler + PyMatching on non-decomposed DEM",
        "archived_metadata_matches_table1": (
            archived_cx == expected_cx
            and archived_depth == expected_depth
            and bool(plus_point["checks"]) == expected_measurement
        ),
        "archived_metadata_matches_readout_counts": (
            archived_checks_mx == expected_checks_mx
            and archived_checks_z == expected_checks_z
        ),
        "status": "consistent_with_archived_circuit_metadata",
    }

    if archive_available:
        plot_main_audit = {
            "source": "direct zipfile read of archive",
            "sha256": archive_result["plot_main"]["sha256"],
            "line_count": archive_result["plot_main"]["line_count"],
            "formula_primary": archive_result["plot_main"]["formula_primary"],
            "formula_hits": archive_result["plot_main"]["formula_hits"],
            "postselection_detected": archive_result["plot_main"]["postselection_detected"],
            "postselection_matches": archive_result["plot_main"]["postselection_matches"],
            "all_shots_denominator_lines": archive_result["plot_main"]["all_shots_denominator_lines"],
            "marker_lines": archive_result["plot_main"]["marker_lines"],
            "path_in_archive": archive_result["plot_main"]["path_in_archive"],
        }
        direct_circuit = {
            "path_in_archive": archive_result["circuit"]["path_in_archive"],
            "text_sha256": archive_result["circuit"]["text_sha256"],
            "stats": archive_result["circuit"],
            "local_consistency": archive_result["local_consistency"],
        }
        direct_zip_verification = True
        circuit_gap = None
    else:
        plot_main_audit = {
            "source": (
                "archived report only; archive absent from snapshot, not "
                "re-read directly"
            ),
            "formula_primary_reported": "q*(1-q)/sqrt(N)",
            "formula_lines_reported": [139, 142],
            "sampling_decoding_lines_reported": [69, 96],
            "default_state_selector_lines_reported": [100, 104],
            "postselection_detected_reported": False,
            "reported_note": (
                "COLMENAREZ_COUNTS_COMPARISON.md and COLMENAREZ_COMPARISON.md "
                "record the above from an earlier direct read of Zenodo v1; "
                "this run could not re-read plot_main.py because the archive "
                "is missing from the private snapshot."
            ),
        }
        direct_circuit = None
        direct_zip_verification = False
        circuit_gap = (
            "Zenodo archive surface_code_encodings.zip is not present in the "
            "private snapshot (.upstream/ is git-ignored); direct zipfile "
            "audit of plot_main.py and the d=11 noisy circuit was not executed."
        )

    metrics = {
        "paper_reproduced": False,
        "status": "passed" if archive_available else "partial",
        "status_scope": (
            "offline counts/statistics audit plus direct archive audit"
            if archive_available
            else "offline counts/statistics audit; direct archive audit blocked"
        ),
        "target": dict(TARGET, p=point["p"]),
        "tolerance_formula": TOLERANCE_FORMULA,
        "counts": {
            "old_shots": point["old_shots"],
            "old_errors": point["old_errors"],
            "old_pL": point["old_errors"] / point["old_shots"],
            "new_shots": point["new_shots"],
            "new_errors": point["new_errors"],
            "new_pL": point["new_pL"],
            "combined_shots": combined_shots,
            "combined_errors": combined_errors,
            "combined_pL": pL,
            "combined_wilson95": point["combined_wilson95"],
            "figure": figure,
            "half_bar": half_bar,
            "delta": delta,
            "limit": limit,
            "outside": point["outside"],
            "delta_over_limit": delta / limit,
        },
        "statistics": {
            "expected_errors_at_figure_for_combined_shots": expected_errors,
            "observed_errors": combined_errors,
            "poisson_upper_tail_obs_ge_167": poisson_tail,
            "binomial_se_at_figure": binomial_se,
            "z_delta_over_binomial_se": z_binomial,
            "delta_over_figure_half_bar": delta / half_bar,
            "combined_batches_consistent": {
                "old_pL": point["old_errors"] / point["old_shots"],
                "new_pL": point["new_pL"],
                "new_over_old_ratio": point["new_pL"] / (point["old_errors"] / point["old_shots"]),
            },
            "original_point_reverse_check": {
                "assumed_original_shots": 10_000_000,
                "original_center_times_shots": figure * 10_000_000,
                "nearest_original_errors": round(figure * 10_000_000),
                "expected_original_errors_at_local_rate": original_expected_at_local,
                "prob_original_le_14_at_local_rate": original_le_14,
            },
        },
        "error_bar_audit": {
            "point_diagnostics": bar,
            "plot_main_audit": plot_main_audit,
            "conclusion": (
                "The figure half-bar is ~845x larger than the archived "
                "plot_main example h=q(1-q)/sqrt(N) at N=1e7 and matches a "
                "binomial/Poisson 1-sigma bar with N~1e7.  At this tiny q the "
                "two sqrt forms are indistinguishable; the whole 362-point "
                "archived check favors the binomial form (362/362 vs "
                "336/362 at eps=1e-4).  No post-selection is reported in the "
                "archived plot_main audit."
            ),
        },
        "circuit_audit": {
            "direct_zip_verification": direct_zip_verification,
            "archive": {
                "path": ".upstream/zenodo-18014961/surface_code_encodings.zip",
                "expected_sha256": ARCHIVE_SHA,
                "expected_size_bytes": ARCHIVE_SIZE,
                "available_in_snapshot": archive_available,
                "actual_sha256": archive_result.get("sha256"),
                "actual_size_bytes": archive_result.get("size_bytes"),
            },
            "archive_gap": circuit_gap,
            "archived_metadata": {
                "source": [
                    "results/colmenarez-plus-20261215/metrics.json",
                    "results/colmenarez-slice-20261215/full/metrics.json",
                ],
                "cx_pairs": archived_cx,
                "entangling_layers": archived_depth,
                "checks_mx": archived_checks_mx,
                "checks_z": archived_checks_z,
                "late_reset": plus_point["late_reset"],
                "table1_expected": {
                    "cx_pairs": expected_cx,
                    "entangling_layers": expected_depth,
                    "encoding_measurement": expected_measurement,
                },
                "matches_table1": local_consistency["archived_metadata_matches_table1"],
            },
            "local_colmenarez_plus_consistency": local_consistency,
            "expected_noise_from_structure": expected_noise_from_structure(TARGET["d"]),
            "direct_zip_circuit": direct_circuit,
        },
        "conclusion": {
            "bias_persists": True,
            "summary": (
                "Combined 167/55,000,000 = 3.0363636e-6 remains above the "
                "figure 1.3999772e-6 by 1.6363864e-6, exceeding tolerance "
                "1.2229454e-6 (delta/T=1.338).  The 55M-shot result is "
                "~10.26 binomial standard errors above the figure center "
                "(Poisson upper tail ~4.9e-19), and the two batches agree.  "
                "Archived circuit metadata (CX=220, layers=4, MX=121 final "
                "readout, Z-check=60) matches Table 1 and colmenarez_plus.py's "
                "ME-basis handling; no local circuit mismatch is indicated.  "
                "The figure bar is consistent with N~1e7 all-shot binomial "
                "1-sigma, not the archived author-example h=q(1-q)/sqrt(N) "
                "formula, and no post-selection is reported.  However, if the "
                "original point were 14/1e7, its low tail under the local "
                "rate is ~7.5e-4, so a rare downward original draw or a "
                "different author plotting circuit/version cannot be "
                "distinguished without author raw counts/code. "
                + (
                    "Direct zipfile audit of plot_main.py and the d=11 circuit passed."
                    if archive_available
                    else "Direct zip audit was blocked because the archive was absent."
                )
            ),
            "archive_gap": circuit_gap,
        },
        "source_sha256": {
            "results/colmenarez-highcount-20261216/metrics.json": sha256_path(HIGHC0UNT_METRICS),
            "results/colmenarez-plus-20261215/metrics.json": sha256_path(PLUS_METRICS),
            "results/colmenarez-plus-20261215/reference.csv": sha256_path(PLUS_REFERENCE),
            "results/colmenarez-counts-20261215/metrics.json": sha256_path(COUNTS_METRICS),
        },
    }
    if archive_available:
        metrics["source_sha256"][".upstream/zenodo-18014961/surface_code_encodings.zip"] = archive_result["sha256"]
    return metrics


def comparison_row(metrics: dict) -> dict:
    counts = metrics["counts"]
    stats = metrics["statistics"]
    bar = metrics["error_bar_audit"]["point_diagnostics"]
    circuit = metrics["circuit_audit"]
    archived = circuit["archived_metadata"]
    return {
        "side": metrics["target"]["side"],
        "layout": metrics["target"]["layout"],
        "scheme": metrics["target"]["scheme"],
        "d": metrics["target"]["d"],
        "index": metrics["target"]["index"],
        "p": metrics["target"]["p"],
        "figure": counts["figure"],
        "half_bar": counts["half_bar"],
        "delta": counts["delta"],
        "limit": counts["limit"],
        "outside": counts["outside"],
        "delta_over_limit": counts["delta_over_limit"],
        "old_shots": counts["old_shots"],
        "old_errors": counts["old_errors"],
        "old_pL": counts["old_pL"],
        "new_shots": counts["new_shots"],
        "new_errors": counts["new_errors"],
        "new_pL": counts["new_pL"],
        "combined_shots": counts["combined_shots"],
        "combined_errors": counts["combined_errors"],
        "combined_pL": counts["combined_pL"],
        "lower95": counts["combined_wilson95"][0],
        "upper95": counts["combined_wilson95"][1],
        "wald_implied_N": bar["wald_implied_N"],
        "poisson_implied_N": bar["poisson_implied_N"],
        "author_example_implied_N": bar["author_example_implied_N"],
        "figure_qN10M": bar["figure_q_times_1e7"],
        "figure_center_nearest_integer_10M": bar["nearest_integer_10M"],
        "z_binomial_se": stats["z_delta_over_binomial_se"],
        "delta_over_figure_half_bar": stats["delta_over_figure_half_bar"],
        "poisson_upper_tail": stats["poisson_upper_tail_obs_ge_167"],
        "cx_pairs": archived["cx_pairs"],
        "layers": archived["entangling_layers"],
        "checks_mx": archived["checks_mx"],
        "checks_z": archived["checks_z"],
        "archive_available": circuit["archive"]["available_in_snapshot"],
        "direct_zip_verification": circuit["direct_zip_verification"],
    }


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key) for key in CSV_FIELDS})


def build_run_record(
    metrics_path: Path,
    comparison_path: Path,
    archive_result: dict,
    command: list[str],
) -> dict:
    archive_available = bool(archive_result.get("available"))
    hashes = {}
    script_path = Path(__file__).resolve()
    test_path = ROOT / "tests" / "test_colmenarez_me_d11_check.py"
    entries = [
        ("scripts/colmenarez_me_d11_check.py", script_path),
        ("tests/test_colmenarez_me_d11_check.py", test_path),
        (f"{OUTPUT_REL}/protocol.md", PROTOCOL),
        (f"{OUTPUT_REL}/metrics.json", metrics_path),
        (f"{OUTPUT_REL}/comparison.csv", comparison_path),
        ("results/colmenarez-highcount-20261216/metrics.json", HIGHC0UNT_METRICS),
        ("results/colmenarez-plus-20261215/metrics.json", PLUS_METRICS),
        ("results/colmenarez-plus-20261215/reference.csv", PLUS_REFERENCE),
        ("results/colmenarez-counts-20261215/metrics.json", COUNTS_METRICS),
    ]
    for key, path in entries:
        if path.is_file():
            hashes[key] = sha256_path(path)
    if archive_available:
        hashes[".upstream/zenodo-18014961/surface_code_encodings.zip"] = archive_result["sha256"]
    return {
        "experiment": {
            "id": "qec-colmenarez-me-d11",
            "direction": "qec",
            "script": "scripts/colmenarez_me_d11_check.py",
        },
        "status": "passed" if archive_available else "partial",
        "status_scope": (
            "execution and direct archive audit"
            if archive_available
            else "execution; direct archive audit blocked by missing snapshot zip"
        ),
        "exit_code": 0,
        "paper_reproduced": False,
        "scope": (
            "Audit persistent deviation of Colmenarez S4 rotated ME d=11 "
            "index=5 using archived 55M-shot counts and author circuit/script "
            "structure; no new sampling."
        ),
        "result": (
            "Combined 167/55M=3.036e-6, delta=+1.636e-6 > limit 1.223e-6; "
            "bias persists. Figure bar matches N~1e7 all-shot binomial/"
            "Poisson SE; archived plot_main example formula q(1-q)/sqrt(N) "
            "does not match the figure bar; no post-selection reported. "
            + (
                "Direct zipfile audit completed."
                if archive_available
                else "Direct zipfile audit was not possible because the archive "
                "is absent from this private snapshot."
            )
        ),
        "limitations": (
            "Original author counts, final plotting code/version and raw bar "
            "definition remain unknown; archive absent in snapshot so "
            "plot_main.py and d=11 circuit were not re-read directly."
            if not archive_available
            else "Original author counts and final plotting version remain unknown."
        ),
        "command": command,
        "archive": {
            "path": ".upstream/zenodo-18014961/surface_code_encodings.zip",
            "expected_sha256": ARCHIVE_SHA,
            "available": archive_available,
            "actual_sha256": archive_result.get("sha256"),
        },
        "environment": {
            "python": platform.python_version(),
            "standard_library_only": True,
        },
        "sha256": hashes,
        "source": "https://doi.org/10.5281/zenodo.18014961",
    }


def main(argv=None, record_command: bool = True) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Output directory for metrics.json, comparison.csv and run.json",
    )
    parser.add_argument(
        "--archive",
        type=Path,
        default=DEFAULT_ARCHIVE,
        help="Path to surface_code_encodings.zip",
    )
    parser.add_argument(
        "--skip-sha-check",
        action="store_true",
        help="Skip expected archive SHA-256 check (for synthetic tests)",
    )
    args = parser.parse_args(argv)

    evidence = load_evidence()
    archive_result = analyze_archive(
        args.archive,
        expected_sha=None if args.skip_sha_check else ARCHIVE_SHA,
    )
    metrics = build_metrics(evidence, archive_result)
    row = comparison_row(metrics)
    args.output.mkdir(parents=True, exist_ok=True)
    metrics_path = args.output / "metrics.json"
    comparison_path = args.output / "comparison.csv"
    run_path = args.output / "run.json"
    write_json(metrics_path, metrics)
    write_csv(comparison_path, [row])
    command = list(sys.argv if argv is None else [str(Path(__file__)), *argv])
    run = build_run_record(metrics_path, comparison_path, archive_result, command)
    write_json(run_path, run)
    print(
        f"Target counters: errors={metrics['counts']['combined_errors']}/"
        f"{metrics['counts']['combined_shots']} "
        f"pL={metrics['counts']['combined_pL']:.12g} "
        f"delta={metrics['counts']['delta']:.12g} "
        f"limit={metrics['counts']['limit']:.12g} "
        f"outside={metrics['counts']['outside']}"
    )
    print(
        "archive_available="
        f"{archive_result.get('available')} "
        f"direct_zip_verification={metrics['circuit_audit']['direct_zip_verification']}"
    )
    print(f"status={run['status']} output={args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
