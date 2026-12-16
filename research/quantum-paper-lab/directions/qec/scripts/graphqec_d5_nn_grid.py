"""Run the 14-point Fig. S1 grid for the [[19,1,5]] GraphQEC network.

This is a fixed-weight CPU inference comparison, not a retraining run.  The
module keeps the standard-library comparison helpers importable without the
simulation environment; NumPy, PyTorch, Stim and the author checkout are loaded
only when the full simulation can actually start.
"""

import argparse
import csv
import hashlib
import importlib.metadata
import importlib.util
import io
import json
import math
import os
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

COMMIT = "51c40743d9cb83a468c4512e34752ea807f1ce21"
INITIAL_SHA = "b1cab7acaafb7eb2b128b566cd14d606c5185910c4380b2f17e97974e40028b5"
UPDATED_SHA = "a6868e63985e56ca97005e77799d8d8005ed8c8b7a2ae07ca65bcbdb21790d0b"
MODEL_SHA = "ffb268bd14b9c5c16ab182b5342ed5ea0ba6c2f5ac8573d6d663948e77e49b9f"
PARAMETERS = 11080821
D = 5
RMAX = 4
ROUNDS = 5
SEED = 424242
BATCH = 50
DEFAULT_SHOTS = 20000
FALLBACK_SHOTS = 10000
SPEED_LIMIT = 80.0
SPEED_PROBE_P = 0.0075
DIRECT_CHECK = 1000
TABLE1_PRINT = 0.0143
DETECTORS = 90
GRID = [i / 2000 for i in range(2, 16)]
GRID_KEYS = [round(p, 4) for p in GRID]

QEC_DIR = Path(__file__).resolve().parents[1]
ROOT = QEC_DIR.parents[3]
DEFAULT_UPSTREAM = ROOT / "tmp/research-all/graphqec-paper"
DEFAULT_FOLDER = ROOT / "tmp/recover-1214/v48/TCd5"
DEFAULT_INITIAL = ROOT / "tmp/research-all/graphqec-benchmark/full_acc_results.csv"
DEFAULT_PARTIAL = QEC_DIR / "results/graphqec-d5-20261216/threshold-inputs.csv"
DEFAULT_OUTPUT = QEC_DIR / "results/graphqec-d5-nn-grid-20261217"
DEFAULT_UPDATED_CANDIDATES = [
    ROOT / "tmp/research-all/graphqec-benchmark/v2/full_acc_results.csv",
    ROOT / "tmp/research-all/graphqec-benchmark/full_acc_results_v2.csv",
    ROOT / "tmp/research-all/graphqec-benchmark/v2_full_acc_results.csv",
]

FIELDS = [
    "d",
    "p",
    "method",
    "status",
    "initial_source",
    "shots",
    "local_errors",
    "local_per_round",
    "local_se",
    "initial_line",
    "initial_shots",
    "initial_errors",
    "initial_per_round",
    "initial_se",
    "delta_vs_initial",
    "z_vs_initial",
    "limit_3se_initial",
    "within_initial",
    "v2_line",
    "v2_shots",
    "v2_errors",
    "v2_per_round",
    "v2_se",
    "delta_vs_v2",
    "z_vs_v2",
    "limit_3se_v2",
    "within_v2",
    "figure_p",
    "figure_per_round",
    "figure_x_pt_per_decade",
    "figure_y_pt_per_decade",
    "figure_dx_pt",
    "figure_dy_pt",
    "delta_vs_figure",
    "table1_printed",
    "delta_vs_print",
    "reference_notes",
]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def utc_stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def display_path(path):
    if path is None:
        return None
    path = Path(path)
    try:
        if path.resolve().is_relative_to(ROOT):
            return str(path.resolve().relative_to(ROOT))
    except (OSError, ValueError):
        pass
    try:
        if path.is_relative_to(ROOT):
            return str(path.relative_to(ROOT))
    except (OSError, ValueError):
        pass
    return str(path)


def estimate(errors, shots, rounds=ROUNDS):
    """Per-round logical error rate and its propagated standard error (Eq. S11)."""
    if (
        shots < 2
        or rounds < 1
        or errors < 0
        or errors > shots
        or errors / shots >= 0.5
    ):
        raise ValueError("expected 0 <= errors/shots < 1/2 and shots >= 2")
    q = errors / shots
    per_round = (1.0 - (1.0 - 2.0 * q) ** (1.0 / rounds)) / 2.0
    se = math.sqrt(q * (1.0 - q) / (shots - 1)) * (
        (1.0 - 2.0 * q) ** (1.0 / rounds - 1.0)
    ) / rounds
    return per_round, se


def choose_shots(
    elapsed_seconds,
    limit=SPEED_LIMIT,
    default_shots=DEFAULT_SHOTS,
    fallback_shots=FALLBACK_SHOTS,
):
    if elapsed_seconds < 0 or limit <= 0 or default_shots <= 0 or fallback_shots <= 0:
        raise ValueError("invalid speed-test inputs")
    reduced = elapsed_seconds > limit
    shots = fallback_shots if reduced else default_shots
    if reduced:
        reason = (
            f"speed probe {elapsed_seconds:.3f}s exceeds {limit:.1f}s; "
            f"reduce to {shots} shots per point and keep the first {shots} shots"
        )
    else:
        reason = (
            f"speed probe {elapsed_seconds:.3f}s does not exceed {limit:.1f}s; "
            f"keep {shots} shots per point"
        )
    return {
        "probe_seconds": float(elapsed_seconds),
        "limit_seconds": float(limit),
        "shots_per_point": int(shots),
        "reduced": bool(reduced),
        "reason": reason,
    }


def verdict(local_errors, local_shots, ref_errors, ref_shots, rounds=ROUNDS):
    """Compare local and reference rates with the 3x combined standard error."""
    local, local_se = estimate(local_errors, local_shots, rounds)
    reference, reference_se = estimate(ref_errors, ref_shots, rounds)
    delta = local - reference
    se = math.hypot(local_se, reference_se)
    limit = 3.0 * se
    if se > 0:
        z = delta / se
    elif delta == 0:
        z = 0.0
    else:
        z = None
    if abs(delta) < limit:
        status, within = "within", True
    elif abs(delta) > limit:
        status, within = "outside", False
    else:
        status, within = "tie", None
    return {
        "local": local,
        "local_se": local_se,
        "reference": reference,
        "reference_se": reference_se,
        "delta": delta,
        "z": z,
        "limit": limit,
        "within": within,
        "status": status,
    }


def parse_reference(file, updated=False, expected_sha=None):
    """Read the 14 [[19,1,5]] GraphQEC rows from an accuracy CSV."""
    file = Path(file)
    data = file.read_bytes()
    expected = expected_sha
    if expected is None:
        expected = UPDATED_SHA if updated else INITIAL_SHA
    if expected is not None and digest(data) != expected:
        raise ValueError("unexpected accuracy table hash")
    rows = list(csv.DictReader(io.StringIO(data.decode("utf-8"))))
    pcol, ncol, kcol = (
        ("physical_error_rate", "total_sampled_shots", "failed_logical_qubits")
        if updated
        else ("p", "sampled shots", "failed qubits")
    )
    result = {}
    for line, row in enumerate(rows, 2):
        if row.get("profile") != "[[19,1,5]]" or row.get("decoder") != "GraphQEC":
            continue
        if row.get("code") not in (None, "ColorCode"):
            continue
        try:
            rmax = int(float(row["rmax"]))
        except (KeyError, TypeError, ValueError):
            continue
        if rmax != 4:
            continue
        if any(col not in row for col in (pcol, ncol, kcol)):
            raise ValueError("missing reference columns")
        raw_p = float(row[pcol])
        i = round(raw_p * 2000)
        if abs(raw_p - i / 2000) > 1e-7:
            raise ValueError(f"reference p off grid: {raw_p}")
        key = round(i / 2000, 4)
        # The later benchmark extends the original figure by two points.
        if updated and key in (0.008, 0.0085):
            continue
        if key not in GRID_KEYS:
            raise ValueError(f"reference p off grid: {raw_p}")
        if key in result:
            raise ValueError(f"duplicate reference row at p={key}")
        shots = int(row[ncol])
        errors = int(row[kcol])
        if shots < 1 or errors < 0 or errors > shots:
            raise ValueError(f"invalid reference count at p={key}")
        result[key] = {"line": line, "shots": shots, "errors": errors}
    if sorted(result) != GRID_KEYS:
        raise ValueError(
            f"expected 14 GraphQEC [[19,1,5]] rows, got {len(result)}"
        )
    return result


def parse_archived_initial(file=DEFAULT_PARTIAL):
    """Read the explicitly partial archived first-release inputs, if present."""
    file = Path(file)
    if not file.is_file():
        return {}
    rows = list(csv.DictReader(io.StringIO(file.read_text())))
    result = {}
    for row in rows:
        if row.get("series") != "ColorCode/GraphQEC":
            continue
        if (
            int(row.get("n", 0)) != 19
            or int(row.get("k", 0)) != 1
            or int(row.get("rounds", 0)) != 5
        ):
            continue
        key = round(float(row["p"]), 4)
        if key not in GRID_KEYS:
            raise ValueError(f"unexpected archived partial p={key}")
        if key in result:
            raise ValueError(f"duplicate archived partial p={key}")
        shots, errors = int(row["shots"]), int(row["errors"])
        if shots < 1 or errors < 0 or errors > shots:
            raise ValueError(f"invalid archived partial count at p={key}")
        result[key] = {
            "line": int(row["line"]),
            "shots": shots,
            "errors": errors,
            "source": "threshold-inputs.csv",
        }
    return result


def parse_figure(file):
    """Read optional GraphQEC d=5 Fig. S1 marker readings from CSV.

    Concat-Matching marker files deliberately lack the method/distance columns
    required here and are rejected instead of being reused as network points.
    """
    file = Path(file)
    rows = list(csv.DictReader(io.StringIO(file.read_text())))
    result = {}
    for line, row in enumerate(rows, 2):
        if row.get("method") != "GraphQEC":
            continue
        if "distance" not in row or int(float(row["distance"])) != 5:
            continue
        raw_p = float(row["p"])
        key = min(GRID_KEYS, key=lambda k: abs(k - raw_p))
        if abs(key - raw_p) > 1e-4:
            raise ValueError(f"figure p off grid: {raw_p}")
        if key in result:
            raise ValueError(f"duplicate figure row at p={key}")
        per_round = float(row["per_round"])
        x_pt = float(row["x_pt_per_decade"])
        y_pt = float(row["y_pt_per_decade"])
        if per_round <= 0 or x_pt <= 0 or y_pt <= 0:
            raise ValueError(f"invalid figure reading at p={key}")
        result[key] = {
            "p": raw_p,
            "per_round": per_round,
            "x_pt_per_decade": x_pt,
            "y_pt_per_decade": y_pt,
            "line": line,
        }
    if sorted(result) != GRID_KEYS:
        raise ValueError(
            "figure CSV needs 14 method=GraphQEC distance=5 marker rows"
        )
    return result


def verify_partial_against_initial(partial, initial):
    for key, row in partial.items():
        if key not in initial:
            continue
        ref = initial[key]
        if (row["line"], row["shots"], row["errors"]) != (
            ref["line"],
            ref["shots"],
            ref["errors"],
        ):
            raise ValueError(f"archived partial differs from full table at p={key}")


def make_row(p, local, initial, v2, figure, initial_source, table1_printed=TABLE1_PRINT):
    row = {name: None for name in FIELDS}
    row.update(
        d=D,
        p=p,
        method="GraphQEC",
        status="not_run",
        initial_source=initial_source,
    )
    notes = []
    if local is not None:
        x, sx = estimate(local["errors"], local["shots"])
        row.update(
            shots=local["shots"],
            local_errors=local["errors"],
            local_per_round=x,
            local_se=sx,
        )
    if initial is not None:
        y, sy = estimate(initial["errors"], initial["shots"])
        row.update(
            initial_line=initial.get("line"),
            initial_shots=initial["shots"],
            initial_errors=initial["errors"],
            initial_per_round=y,
            initial_se=sy,
        )
    if local is not None and initial is not None:
        v = verdict(
            local["errors"], local["shots"], initial["errors"], initial["shots"]
        )
        row.update(
            delta_vs_initial=v["delta"],
            z_vs_initial=v["z"],
            limit_3se_initial=v["limit"],
            within_initial=v["within"],
            status=v["status"],
        )
    elif local is not None:
        row["status"] = "no_initial_reference"
    if v2 is not None:
        v2_rate, v2_se = estimate(v2["errors"], v2["shots"])
        row.update(
            v2_line=v2.get("line"),
            v2_shots=v2["shots"],
            v2_errors=v2["errors"],
            v2_per_round=v2_rate,
            v2_se=v2_se,
        )
        if local is not None:
            w = verdict(
                local["errors"], local["shots"], v2["errors"], v2["shots"]
            )
            row.update(
                delta_vs_v2=w["delta"],
                z_vs_v2=w["z"],
                limit_3se_v2=w["limit"],
                within_v2=w["within"],
            )
    if figure is not None:
        fp = figure["p"]
        fr = figure["per_round"]
        xpt = figure["x_pt_per_decade"]
        ypt = figure["y_pt_per_decade"]
        row.update(
            figure_p=fp,
            figure_per_round=fr,
            figure_x_pt_per_decade=xpt,
            figure_y_pt_per_decade=ypt,
        )
        if fp > 0 and p > 0:
            row["figure_dx_pt"] = math.log10(fp / p) * xpt
        local_rate = row["local_per_round"]
        initial_rate = row["initial_per_round"]
        if local_rate is not None and local_rate > 0 and fr > 0:
            row["figure_dy_pt"] = math.log10(fr / local_rate) * ypt
            row["delta_vs_figure"] = local_rate - fr
        elif initial_rate is not None and initial_rate > 0 and fr > 0:
            row["figure_dy_pt"] = math.log10(fr / initial_rate) * ypt
        notes.append("figure=markers")
    else:
        notes.append("figure=missing")
    notes.append(f"initial={initial_source}" if initial_source else "initial=missing")
    notes.append("v2=full_acc_results" if v2 is not None else "v2=missing")
    if local is None:
        notes.append("local=not_run")
    if abs(p - 0.005) < 1e-12:
        row["table1_printed"] = table1_printed
        if row["local_per_round"] is not None:
            row["delta_vs_print"] = row["local_per_round"] - table1_printed
    row["reference_notes"] = "; ".join(notes)
    return row


def build_comparison(
    rows_by_key, initial, partial, updated, figure, initial_source=None
):
    if initial_source is None:
        if initial:
            initial_source = "full_acc_results"
        elif partial:
            initial_source = "archived_threshold_inputs_partial"
        else:
            initial_source = None
    ref = initial if initial else partial
    return [
        make_row(
            p,
            rows_by_key.get(key),
            ref.get(key),
            updated.get(key),
            figure.get(key),
            initial_source,
        )
        for p, key in zip(GRID, GRID_KEYS)
    ]


def summarize_statuses(comparison):
    counts = {
        "within": 0,
        "outside": 0,
        "tie": 0,
        "not_run": 0,
        "no_initial_reference": 0,
    }
    for row in comparison:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    return counts


def version_or_none(name):
    try:
        return importlib.metadata.version(name)
    except Exception:
        return None


def environment_versions():
    env = {
        "python": platform.python_version(),
        "executable": sys.executable,
        "platform": platform.platform(),
        "OMP_NUM_THREADS": os.environ.get("OMP_NUM_THREADS"),
    }
    for name in (
        "torch",
        "numpy",
        "stim",
        "scipy",
        "einops",
        "safetensors",
        "ldpc",
        "pymatching",
    ):
        env[name] = version_or_none(name)
    return env


def require_packages():
    missing = []
    for name in ("numpy", "torch", "stim", "safetensors"):
        if importlib.util.find_spec(name) is None:
            missing.append(
                {
                    "name": "runtime_package",
                    "path": name,
                    "reason": "python import not found",
                }
            )
    return missing


def resolve_updated(args):
    if args.updated is not None:
        return Path(args.updated)
    for candidate in DEFAULT_UPDATED_CANDIDATES:
        if candidate.is_file():
            return candidate
    return DEFAULT_UPDATED_CANDIDATES[0]


def checkpoint_paths(folder):
    folder = Path(folder)
    config = folder / "pretrain.json"
    candidates = [
        folder / "pretrain_latest/model.safetensors",
        folder / "model.safetensors",
    ]
    weights = next((p for p in candidates if p.is_file()), candidates[0])
    return config, weights


def inspect_inputs(args):
    updated = resolve_updated(args)
    required = []
    optional = []
    cfg, weights = checkpoint_paths(args.folder)
    recover = Path(args.recover) if args.recover is not None else None
    recover_ok = recover is not None and recover.is_file()

    upstream_ok = args.upstream.is_dir() and (args.upstream / "graphqec").is_dir()
    if not args.upstream.exists():
        required.append(
            {
                "name": "upstream",
                "path": display_path(args.upstream),
                "reason": "missing author source checkout",
            }
        )
    elif not upstream_ok:
        required.append(
            {
                "name": "upstream",
                "path": display_path(args.upstream),
                "reason": "missing author graphqec package",
            }
        )

    checkpoint_info = {
        "folder": display_path(args.folder),
        "config_path": display_path(cfg),
        "weights_path": display_path(weights),
        "config_exists": cfg.is_file(),
        "weights_exists": weights.is_file(),
        "recover_requested": display_path(recover),
        "recover_exists": recover_ok,
    }
    if args.recover is not None and not recover_ok:
        required.append(
            {
                "name": "recover_archive",
                "path": display_path(recover),
                "reason": "requested recovery archive is missing",
            }
        )
    if not cfg.is_file() and not recover_ok:
        required.append(
            {
                "name": "checkpoint_config",
                "path": display_path(cfg),
                "reason": "missing TCd5 pretrain.json",
            }
        )
    if not weights.is_file() and not recover_ok:
        required.append(
            {
                "name": "checkpoint_weights",
                "path": display_path(weights),
                "reason": "missing TCd5 model.safetensors",
            }
        )

    initial_info = {
        "path": display_path(args.initial),
        "exists": args.initial.is_file(),
        "expected_sha256": INITIAL_SHA,
    }
    if not args.initial.is_file():
        required.append(
            {
                "name": "initial_reference",
                "path": display_path(args.initial),
                "reason": "missing first-release full_acc_results.csv",
            }
        )

    updated_info = {
        "path": display_path(updated),
        "exists": updated.is_file(),
        "expected_sha256": UPDATED_SHA,
        "explicit": args.updated is not None,
    }
    if not updated.is_file():
        entry = {
            "name": "updated_reference",
            "path": display_path(updated),
            "reason": "missing v2 full_acc_results.csv",
        }
        if args.updated is not None:
            required.append(entry)
        else:
            optional.append(entry)

    figure_info = {"path": display_path(args.figure), "exists": False}
    if args.figure is not None:
        figure_info["exists"] = args.figure.is_file()
        if not args.figure.is_file():
            required.append(
                {
                    "name": "figure_markers",
                    "path": display_path(args.figure),
                    "reason": "requested figure marker CSV is missing",
                }
            )
    else:
        optional.append(
            {
                "name": "figure_markers",
                "path": None,
                "reason": (
                    "no archived GraphQEC d=5 Fig. S1 marker CSV was supplied; "
                    "Concat-Matching marker readings are not reused"
                ),
            }
        )

    required.extend(require_packages())

    return {
        "upstream": {
            "path": display_path(args.upstream),
            "exists": args.upstream.is_dir(),
            "has_graphqec": upstream_ok,
        },
        "checkpoint": checkpoint_info,
        "initial": initial_info,
        "updated": updated_info,
        "figure": figure_info,
        "archived_partial": {
            "path": display_path(DEFAULT_PARTIAL),
            "exists": DEFAULT_PARTIAL.is_file(),
        },
        "resolved_updated": updated,
        "missing_required": required,
        "missing_optional": optional,
    }


def json_default(value):
    if isinstance(value, Path):
        return display_path(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def write_json(path, data):
    path = Path(path)
    temp = path.with_name(path.name + ".partial")
    temp.write_text(
        json.dumps(
            data,
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
            default=json_default,
        )
        + "\n"
    )
    temp.replace(path)


def write_outputs(output, metrics, comparison_rows, run_record):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "metrics.json", metrics)
    csv_path = output / "comparison.csv"
    temp_csv = csv_path.with_name(csv_path.name + ".partial")
    with temp_csv.open("w", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=FIELDS, extrasaction="ignore", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(comparison_rows)
    temp_csv.replace(csv_path)

    # Record digests after the metrics and comparison files are complete.
    sha = {}
    for label, path in run_record.pop("_digest_inputs", {}).items():
        if path is not None and Path(path).is_file():
            sha[label] = digest(Path(path).read_bytes())
    for label, path in (
        ("results/graphqec-d5-nn-grid-20261217/metrics.json", output / "metrics.json"),
        (
            "results/graphqec-d5-nn-grid-20261217/comparison.csv",
            output / "comparison.csv",
        ),
    ):
        if path.is_file():
            sha[label] = digest(path.read_bytes())
    run_record["sha256"] = sha
    write_json(output / "run.json", run_record)


def build_reference_state(args, info):
    initial = (
        parse_reference(args.initial, updated=False)
        if args.initial.is_file()
        else {}
    )
    updated_path = info["resolved_updated"]
    updated = (
        parse_reference(updated_path, updated=True)
        if updated_path.is_file()
        else {}
    )
    figure = (
        parse_figure(args.figure)
        if args.figure is not None and args.figure.is_file()
        else {}
    )
    partial = parse_archived_initial(DEFAULT_PARTIAL)
    if initial and partial:
        verify_partial_against_initial(partial, initial)
    initial_source = (
        "full_acc_results"
        if initial
        else ("archived_threshold_inputs_partial" if partial else None)
    )
    direct_paths = {
        "initial": args.initial if args.initial.is_file() else None,
        "updated": updated_path if updated_path.is_file() else None,
        "figure": args.figure
        if args.figure is not None and args.figure.is_file()
        else None,
        "archived_partial": DEFAULT_PARTIAL if DEFAULT_PARTIAL.is_file() else None,
    }
    hashes = {
        "initial": digest(args.initial.read_bytes()) if args.initial.is_file() else None,
        "updated": digest(updated_path.read_bytes())
        if updated_path.is_file()
        else None,
        "figure": digest(args.figure.read_bytes())
        if args.figure is not None and args.figure.is_file()
        else None,
        "archived_partial": digest(DEFAULT_PARTIAL.read_bytes())
        if DEFAULT_PARTIAL.is_file()
        else None,
    }
    references = {
        "initial": {
            "path": display_path(args.initial),
            "expected_sha256": INITIAL_SHA,
            "sha256": hashes["initial"],
            "present": bool(initial),
            "complete": bool(initial),
            "points": len(initial),
            "source": initial_source,
        },
        "archived_partial": {
            "path": display_path(DEFAULT_PARTIAL),
            "sha256": hashes["archived_partial"],
            "present": bool(partial),
            "complete": False,
            "points": len(partial),
            "rows": [
                {"p": p, **partial[p]} for p in sorted(partial)
            ],
            "note": (
                "explicitly partial archived first-release GraphQEC [[19,1,5]] "
                "counts; missing p=0.0060..0.0075"
                if partial
                else "not available"
            ),
        },
        "updated": {
            "path": display_path(updated_path),
            "expected_sha256": UPDATED_SHA,
            "sha256": hashes["updated"],
            "present": bool(updated),
            "complete": bool(updated),
            "points": len(updated),
        },
        "figure": {
            "path": display_path(args.figure),
            "sha256": hashes["figure"],
            "present": bool(figure),
            "points": len(figure),
            "note": (
                "GraphQEC d=5 Fig. S1 marker readings"
                if figure
                else (
                    "no GraphQEC d=5 marker CSV supplied; "
                    "Concat-Matching readings are not substituted"
                )
            ),
        },
        "table1_printed": TABLE1_PRINT,
    }
    return {
        "initial": initial,
        "updated": updated,
        "partial": partial,
        "figure": figure,
        "initial_source": initial_source,
        "references": references,
        "digest_paths": direct_paths,
    }


def run_provenance(args, info, refs, env, upstream=None, checkpoint=None, recovered=None):
    cfg, weights = checkpoint_paths(args.folder)
    checkpoint_info = {
        "folder": display_path(args.folder),
        "config_path": display_path(cfg),
        "config_sha256": digest(cfg.read_bytes()) if cfg.is_file() else None,
        "weights_path": display_path(weights),
        "weights_sha256": digest(weights.read_bytes()) if weights.is_file() else None,
        "expected_weights_sha256": MODEL_SHA,
        "parameters": None,
        "expected_parameters": PARAMETERS,
        "verified": False,
        "recovered_from": display_path(recovered) if recovered else None,
    }
    if checkpoint is not None:
        checkpoint_info.update(checkpoint)
    return {
        "upstream": {
            "path": display_path(args.upstream),
            "expected_commit": COMMIT,
            "head": upstream,
            "clean": True if upstream is not None else None,
        },
        "checkpoint": checkpoint_info,
        "cpu_backend": "scripts/graphqec_cpu.py",
        "cpu_backend_sha256": (
            digest((QEC_DIR / "scripts/graphqec_cpu.py").read_bytes())
            if (QEC_DIR / "scripts/graphqec_cpu.py").is_file()
            else None
        ),
        "script_sha256": digest(Path(__file__).read_bytes()),
        "environment": env,
        "paths": info,
        "missing_required": info["missing_required"],
        "missing_optional": info["missing_optional"],
    }


def make_metrics(
    args,
    refs,
    provenance,
    rows_by_key,
    status,
    summary,
    notes,
):
    comparison = build_comparison(
        rows_by_key,
        refs["initial"],
        refs["partial"],
        refs["updated"],
        refs["figure"],
        refs["initial_source"],
    )
    status_counts = summarize_statuses(comparison)
    local_rows = [
        rows_by_key[key] for key in GRID_KEYS if key in rows_by_key
    ]
    summary = dict(summary)
    summary.update(
        completed_points=len(local_rows),
        requested_points=len(GRID_KEYS),
        shots_added=sum(row["shots"] for row in local_rows),
        status_counts=status_counts,
        initial_reference_points=len(refs["initial"]) or len(refs["partial"]),
        v2_reference_points=len(refs["updated"]),
        figure_reference_points=len(refs["figure"]),
    )
    return {
        "paper_reproduced": False,
        "status": status,
        "scope": (
            "Fig. S1 GraphQEC network column for distance-5 [[19,1,5]] color code "
            "on the 14-point grid, plus the Table 1 p=0.005 same-point check"
        ),
        "protocol": {
            "d": D,
            "profile": "[[19,1,5]]",
            "basis": "ZX",
            "rmax": RMAX,
            "rounds": ROUNDS,
            "detectors": DETECTORS,
            "grid": GRID,
            "seed": args.seed,
            "batch_size": args.batch,
            "default_shots_per_point": args.shots,
            "fallback_shots_per_point": args.fallback_shots,
            "speed_probe_p": args.speed_probe_rate,
            "speed_limit_seconds": args.speed_limit,
            "time_limit_seconds": args.time_limit_seconds,
            "direct_check_first": args.direct_check,
            "formula": "[1-(1-2q)^(1/5)]/2",
            "standard_error": "sqrt(q*(1-q)/(N-1))*(1-2*q)^(1/5-1)/5",
            "combined_limit": "3*sqrt(SE_local^2+SE_ref^2)",
            "no_retraining": True,
            "source_commit": COMMIT,
            "cpu_backend": "scripts/graphqec_cpu.py",
            "OMP_NUM_THREADS": "1",
            "workers": 1,
        },
        "references": refs["references"],
        "provenance": provenance,
        "summary": summary,
        "rows": local_rows,
        "comparison": comparison,
        "notes": notes,
    }


def make_run_record(
    args,
    status,
    exit_code,
    result_text,
    limitations,
    env,
    info,
    refs,
    digest_inputs,
    point_times=None,
):
    point_times = point_times or []
    experiment = {
        "id": "qec-graphqec-d5-nn-grid",
        "direction": "qec",
        "script": "scripts/graphqec_d5_nn_grid.py",
        "environment": ".venv",
    }
    return {
        "experiment": experiment,
        "date": "2026-12-17",
        "status": status,
        "status_scope": "execution",
        "paper_reproduced": False,
        "exit_code": exit_code,
        "scope": (
            "Fixed-weight CPU inference of the GraphQEC [[19,1,5]] network on "
            "the 14-point Fig. S1 grid (ZX, rmax=4, batch=50)."
        ),
        "result": result_text,
        "limitations": limitations,
        "python": f"Python {platform.python_version()}",
        "dependencies": ", ".join(
            f"{name} {env[name]}"
            for name in ("numpy", "torch", "stim", "scipy", "einops", "safetensors")
            if env.get(name)
        )
        or "Python standard library only (simulation did not start)",
        "command": [str(x) for x in sys.argv],
        "rerun_command": (
            "directions/qec/.venv/bin/python -B "
            "directions/qec/scripts/graphqec_d5_nn_grid.py "
            "--upstream tmp/research-all/graphqec-paper "
            "--folder tmp/recover-1214/v48/TCd5 "
            "--initial tmp/research-all/graphqec-benchmark/full_acc_results.csv "
            "--updated tmp/research-all/graphqec-benchmark/v2/full_acc_results.csv "
            "--output directions/qec/results/graphqec-d5-nn-grid-20261217"
        ),
        "environment": env,
        "inputs": {
            "upstream": display_path(args.upstream),
            "folder": display_path(args.folder),
            "initial": display_path(args.initial),
            "updated": display_path(info["resolved_updated"]),
            "figure": display_path(args.figure),
            "archived_partial": display_path(DEFAULT_PARTIAL),
            "output": display_path(args.output),
        },
        "missing_required": info["missing_required"],
        "missing_optional": info["missing_optional"],
        "point_times": point_times,
        "outputs": {
            "metrics": "metrics.json",
            "comparison": "comparison.csv",
            "run": "run.json",
        },
        "_digest_inputs": digest_inputs,
    }


def report_blocked(args, info, started_at):
    env = environment_versions()
    refs = build_reference_state(args, info)
    comparison = build_comparison(
        {},
        refs["initial"],
        refs["partial"],
        refs["updated"],
        refs["figure"],
        refs["initial_source"],
    )
    missing_text = "; ".join(
        f"{m['name']}={m['path']} ({m['reason']})" for m in info["missing_required"]
    )
    summary = {
        "shots_per_point": args.shots,
        "speed_probe": None,
        "speed_reduced": False,
        "blocked_reason": missing_text,
    }
    notes = [
        "No local simulation point was executed; no local error counts were "
        "generated or extrapolated.",
        "The first-release reference is available only as the explicitly partial "
        "archived 10-point subset when the full first-release CSV is absent.",
        "The v2 reference and GraphQEC d=5 Fig. S1 marker readings are absent "
        "in this snapshot; Concat-Matching marker readings are not reused.",
    ]
    provenance = run_provenance(args, info, refs, env)
    metrics = make_metrics(
        args,
        refs,
        provenance,
        {},
        "blocked_missing_inputs",
        summary,
        notes,
    )
    digest_inputs = {
        "scripts/graphqec_d5_nn_grid.py": Path(__file__),
        "tests/test_graphqec_d5_nn_grid.py": QEC_DIR
        / "tests/test_graphqec_d5_nn_grid.py",
        "results/graphqec-d5-nn-grid-20261217/protocol.md": QEC_DIR
        / "results/graphqec-d5-nn-grid-20261217/protocol.md",
        "scripts/graphqec_cpu.py": QEC_DIR / "scripts/graphqec_cpu.py",
        "results/graphqec-d5-20261216/threshold-inputs.csv": DEFAULT_PARTIAL,
        "results/graphqec-d5-20261216/d5-GraphQEC.json": QEC_DIR
        / "results/graphqec-d5-20261216/d5-GraphQEC.json",
    }
    partial_n = len(refs["partial"])
    result_text = (
        f"未执行本地推理（0/14 点）：缺少 {len(info['missing_required'])} 项必需输入或依赖。"
        f"仅保留可得归档参照（首发部分 {partial_n}/14 点），未生成或推断任何本地错误计数。"
    )
    limitations = (
        "私有快照缺少作者源码、TCd5 权重/配置、首发与 v2 计数表或数值依赖，"
        "未重训、未伪造曲线；整篇论文仍为部分复现。"
    )
    run_record = make_run_record(
        args,
        "blocked_missing_inputs",
        2,
        result_text,
        limitations,
        env,
        info,
        refs,
        digest_inputs,
    )
    run_record["started_at"] = started_at
    run_record["finished_at"] = utc_stamp()
    write_outputs(args.output, metrics, comparison, run_record)
    return 2


def validate_upstream(root):
    git = ["git", "-C", str(root)]
    head = subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip()
    if head != COMMIT:
        raise ValueError(f"wrong author checkout: {head}")
    dirty = subprocess.check_output(
        git + ["status", "--porcelain", "--", "graphqec"], text=True
    )
    if dirty:
        raise ValueError("author graphqec checkout has modifications")
    return head


def materialize_checkpoint(folder, recover):
    cfg, weights = checkpoint_paths(folder)
    if cfg.is_file() and weights.is_file():
        return cfg, weights, None
    if recover is None or not Path(recover).is_file():
        raise FileNotFoundError("checkpoint files and recovery archive are missing")
    import zipfile

    with zipfile.ZipFile(recover) as archive:
        names = archive.namelist()
        config_names = [n for n in names if n.endswith("TCd5/pretrain.json")]
        if len(config_names) != 1:
            raise ValueError(
                f"expected one TCd5/pretrain.json in recovery archive, got {len(config_names)}"
            )
        config_name = config_names[0]
        base = config_name[: -len("pretrain.json")]
        weight_candidates = [
            base + "pretrain_latest/model.safetensors",
            base + "model.safetensors",
        ]
        weight_names = [n for n in weight_candidates if n in names]
        if not weight_names:
            raise ValueError("recovery archive lacks TCd5 weights")
        weight_name = weight_names[0]
        weight_bytes = archive.read(weight_name)
        if digest(weight_bytes) != MODEL_SHA:
            raise ValueError("recovery archive has wrong TCd5 weights")
        config_bytes = archive.read(config_name)
        cfg_spec = json.loads(config_bytes.decode("utf-8"))
        if cfg_spec.get("code") != {
            "code_type": "TriangleColorCode",
            "distance": D,
        }:
            raise ValueError("recovery archive has wrong code specification")
        target_cfg = Path(folder) / "pretrain.json"
        target_dir = Path(folder) / "pretrain_latest"
        target_cfg.parent.mkdir(parents=True, exist_ok=True)
        target_dir.mkdir(parents=True, exist_ok=True)
        target_cfg.write_bytes(config_bytes)
        target_weights = target_dir / "model.safetensors"
        target_weights.write_bytes(weight_bytes)
        return target_cfg, target_weights, str(recover)


def load_model(code, config_path, weights_path):
    from graphqec.decoder.nn import get_model
    from safetensors.torch import load_file
    import torch

    cfg_bytes = Path(config_path).read_bytes()
    if digest(Path(weights_path).read_bytes()) != MODEL_SHA:
        raise ValueError("wrong TCd5 weights")
    cfg = json.loads(cfg_bytes.decode("utf-8"))
    if cfg.get("code") != {"code_type": "TriangleColorCode", "distance": D}:
        raise ValueError("unexpected TCd5 code specification")
    if "model" not in cfg:
        raise ValueError("pretrain.json lacks model section")
    graph = code.get_tanner_graph().to(torch.device("cpu"))
    model = get_model(tanner_graph=graph, regional_compile=False, **cfg["model"])
    state = {
        k.removeprefix("_orig_mod."): v
        for k, v in load_file(str(weights_path)).items()
    }
    for name in ("data_to_check", "data_to_logical"):
        if name in state:
            torch.testing.assert_close(
                state.pop(name),
                torch.as_tensor(getattr(graph[...], name)),
                rtol=0,
                atol=0,
            )
    model.load_state_dict(state, strict=True)
    parameters = sum(p.numel() for p in model.parameters())
    if parameters != PARAMETERS:
        raise ValueError(f"unexpected TCd5 parameter count: {parameters}")
    return model.eval(), digest(cfg_bytes), int(parameters)


def build_dem(code, p):
    return code.get_syndrome_circuit(
        RMAX, physical_error_rate=p
    ).detector_error_model()


def run_point(
    model,
    code,
    p,
    shots,
    seed=SEED,
    batch=BATCH,
    direct_check=DIRECT_CHECK,
    prefix_shots=None,
    weights_sha=MODEL_SHA,
    config_sha=None,
    parameters=PARAMETERS,
):
    import numpy as np

    if shots < 2 or batch < 1:
        raise ValueError("invalid point budget or batch size")
    dem = build_dem(code, p)
    if dem.num_detectors != DETECTORS or dem.num_observables != 1:
        raise ValueError(
            f"unexpected DEM dimensions: {dem.num_detectors} detectors, "
            f"{dem.num_observables} observables"
        )
    dem_sha = digest(str(dem).encode())
    t0 = time.perf_counter()
    sampler = dem.compile_sampler(seed=seed)
    s, y = sampler.sample(shots)[:2]
    if s.shape != (shots, DETECTORS) or y.shape != (shots, 1):
        raise ValueError(f"unexpected sample dimensions: {s.shape}, {y.shape}")
    t_sample = time.perf_counter() - t0

    t1 = time.perf_counter()
    unique, inverse = np.unique(s, axis=0, return_inverse=True)
    parts = []
    for start in range(0, len(unique), batch):
        chunk = unique[start : start + batch]
        pred = np.asarray(model.decode(chunk, batch_size=batch))
        if pred.shape != (len(chunk), 1) or not np.isin(pred, [0, 1]).all():
            raise ValueError("invalid network predictions")
        parts.append(pred)
        if start % (batch * 100) == 0:
            print(
                f"p={p} unique {start}/{len(unique)} shots={shots}",
                flush=True,
            )
    if parts:
        unique_predictions = np.concatenate(parts)
    else:
        unique_predictions = np.empty((0, 1), dtype=np.int8)
    pred = unique_predictions[inverse]
    if pred.shape != (shots, 1):
        raise ValueError("unexpected restored prediction shape")
    t_decode = time.perf_counter() - t1

    t2 = time.perf_counter()
    check = min(direct_check, shots)
    direct = np.asarray(model.decode(s[:check], batch_size=batch))
    if direct.shape != (check, 1) or not np.isin(direct, [0, 1]).all():
        raise ValueError("invalid direct-check predictions")
    if not np.array_equal(pred[:check], direct):
        raise ValueError("direct and deduplicated decoding disagree")
    t_direct = time.perf_counter() - t2
    t_total = time.perf_counter() - t0
    timing = {
        "sample_seconds": t_sample,
        "decode_seconds": t_decode,
        "direct_check_seconds": t_direct,
        "total_seconds": t_total,
    }

    mismatch = pred != y
    if mismatch.shape != (shots, 1):
        raise ValueError("prediction/truth shape mismatch")
    errors_per_shot = mismatch.sum(axis=1)
    if errors_per_shot.size and int(errors_per_shot.max()) > 1:
        raise ValueError("single logical bit cannot have more than one mismatch")

    def summarize(n, distinct, timing_record):
        hs = np.bincount(errors_per_shot[:n], minlength=2).tolist()
        if len(hs) != 2 or sum(hs) != n:
            raise ValueError("invalid logical error histogram")
        errors = int(hs[1])
        if errors != int(mismatch[:n].sum()):
            raise ValueError("histogram/error count mismatch")
        blocks = [
            int(errors_per_shot[i : i + 1000].sum())
            for i in range(0, n, 1000)
        ]
        per_round, se = estimate(errors, n, ROUNDS)
        return {
            "d": D,
            "p": p,
            "method": "GraphQEC",
            "basis": "ZX",
            "rmax": RMAX,
            "rounds": ROUNDS,
            "seed": seed,
            "shots": n,
            "batch_size": batch,
            "errors": errors,
            "per_round": per_round,
            "se": se,
            "histogram": [int(hs[0]), int(hs[1])],
            "block_size": 1000,
            "block_errors": blocks,
            "distinct_inputs": int(distinct),
            "checked_direct": int(min(direct_check, n)),
            "detectors": DETECTORS,
            "input_sha256": digest(s[:n].tobytes() + y[:n].tobytes()),
            "dem_sha256": dem_sha,
            "predictions_sha256": digest(pred[:n].tobytes()),
            "parameters": int(parameters),
            "weights_sha256": weights_sha,
            "config_sha256": config_sha,
            "timings": dict(timing_record),
        }

    record = summarize(shots, len(unique), timing)
    prefix = None
    if prefix_shots is not None and 0 < prefix_shots < shots:
        prefix_distinct = int(len(np.unique(s[:prefix_shots], axis=0)))
        prefix = summarize(
            prefix_shots,
            prefix_distinct,
            dict(
                timing,
                prefix_of_shots=shots,
                speed_probe_full_seconds=t_total,
            ),
        )
        prefix["speed_probe_trimmed"] = True
        prefix["speed_probe_full_shots"] = shots
        prefix["speed_probe_full_seconds"] = t_total
    return record, prefix, dem


def load_existing(output, seed):
    path = Path(output) / "metrics.json"
    if not path.is_file():
        return None
    try:
        old = json.loads(path.read_text())
    except Exception:
        return None
    if old.get("status") == "blocked_missing_inputs":
        return None
    provenance = old.get("provenance", {})
    checkpoint = provenance.get("checkpoint", {})
    if checkpoint.get("weights_sha256") not in (None, MODEL_SHA):
        return None
    if old.get("protocol", {}).get("seed") != seed:
        return None
    rows = {}
    for row in old.get("rows", []):
        if (
            row.get("method") != "GraphQEC"
            or row.get("weights_sha256") != MODEL_SHA
            or row.get("seed") != seed
        ):
            continue
        key = round(float(row["p"]), 4)
        if key in rows or key not in GRID_KEYS:
            return None
        if row.get("shots") not in (DEFAULT_SHOTS, FALLBACK_SHOTS):
            return None
        rows[key] = row
    return old, rows


def run_full(args, info, started_at, run_start):
    os.environ["OMP_NUM_THREADS"] = "1"
    root = args.upstream.resolve()
    head = validate_upstream(root)
    scripts_dir = Path(__file__).resolve().parent
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from graphqec_cpu import install

    install()
    os.environ["OMP_NUM_THREADS"] = "1"
    import torch

    torch.set_num_threads(1)
    import numpy as np  # noqa: F401 - validates the runtime import early
    from graphqec.qecc import get_code

    env = environment_versions()
    env["OMP_NUM_THREADS"] = os.environ.get("OMP_NUM_THREADS")
    refs = build_reference_state(args, info)
    code = get_code(
        "TriangleColorCode", profile_name="[[19,1,5]]", check_basis="ZX"
    )
    config_path, weights_path, recovered = materialize_checkpoint(
        args.folder, args.recover
    )
    model, config_sha, parameters = load_model(code, config_path, weights_path)
    checkpoint = {
        "config_sha256": config_sha,
        "weights_sha256": digest(Path(weights_path).read_bytes()),
        "parameters": parameters,
        "verified": True,
    }
    provenance = run_provenance(
        args, info, refs, env, upstream=head, checkpoint=checkpoint, recovered=recovered
    )
    provenance["upstream"]["clean"] = True
    deadline = run_start + args.time_limit_seconds
    existing = load_existing(args.output, args.seed)
    rows_by_key = {}
    speed_probe = None
    if existing is not None:
        old_metrics, rows_by_key = existing
        speed_probe = old_metrics.get("summary", {}).get("speed_probe")
    point_times = []
    probe_key = round(args.speed_probe_rate, 4)
    probe_p = probe_key
    if speed_probe is not None and "shots_per_point" in speed_probe:
        shots_per_point = int(speed_probe["shots_per_point"])
    elif probe_key in rows_by_key:
        shots_per_point = int(rows_by_key[probe_key]["shots"])
        speed_probe = {
            "p": probe_p,
            "probe_shots": shots_per_point,
            "elapsed_seconds": rows_by_key[probe_key].get("timings", {}).get(
                "total_seconds"
            ),
            "limit_seconds": args.speed_limit,
            "shots_per_point": shots_per_point,
            "reduced": shots_per_point < args.shots,
            "reason": "reused completed probe point from an earlier run",
        }
    else:
        shots_per_point = args.shots
        if probe_key not in rows_by_key:
            t0 = time.perf_counter()
            full_row, prefix_row, _ = run_point(
                model,
                code,
                probe_p,
                args.shots,
                seed=args.seed,
                batch=args.batch,
                direct_check=args.direct_check,
                prefix_shots=args.fallback_shots,
                config_sha=config_sha,
                parameters=parameters,
            )
            elapsed = full_row["timings"]["total_seconds"]
            decision = choose_shots(
                elapsed, args.speed_limit, args.shots, args.fallback_shots
            )
            shots_per_point = decision["shots_per_point"]
            speed_probe = {
                "p": probe_p,
                "probe_shots": args.shots,
                "elapsed_seconds": elapsed,
                "limit_seconds": args.speed_limit,
                "shots_per_point": shots_per_point,
                "reduced": decision["reduced"],
                "reason": decision["reason"],
            }
            if decision["reduced"] and prefix_row is not None:
                row = prefix_row
                row["speed_probe"] = {
                    "probe_shots": args.shots,
                    "probe_seconds": elapsed,
                    "limit_seconds": args.speed_limit,
                    "kept_prefix_shots": prefix_row["shots"],
                    "reduced": True,
                }
            else:
                row = full_row
                row["speed_probe"] = {
                    "probe_shots": args.shots,
                    "probe_seconds": elapsed,
                    "limit_seconds": args.speed_limit,
                    "kept_prefix_shots": None,
                    "reduced": False,
                }
            rows_by_key[probe_key] = row
            point_times.append(
                {
                    "p": probe_p,
                    "shots": row["shots"],
                    "probe_seconds": elapsed,
                    "kept": True,
                }
            )
            comparison = build_comparison(
                rows_by_key,
                refs["initial"],
                refs["partial"],
                refs["updated"],
                refs["figure"],
                refs["initial_source"],
            )
            result_text = (
                f"速度测点 p={probe_p} 用时 {elapsed:.3f} 秒，"
                f"决定每点 {shots_per_point} 次；已完成 1/14 点。"
            )
            metrics = make_metrics(
                args,
                refs,
                provenance,
                rows_by_key,
                "partial",
                {
                    "shots_per_point": shots_per_point,
                    "speed_probe": speed_probe,
                    "speed_reduced": bool(speed_probe["reduced"]),
                    "blocked_reason": None,
                },
                [
                    "Speed probe completed before the remaining grid points.",
                    "All local counts come from the fixed released TCd5 weights; "
                    "the run is not a retraining reproduction.",
                ],
            )
            digest_inputs = {
                "scripts/graphqec_d5_nn_grid.py": Path(__file__),
                "tests/test_graphqec_d5_nn_grid.py": QEC_DIR
                / "tests/test_graphqec_d5_nn_grid.py",
                "results/graphqec-d5-nn-grid-20261217/protocol.md": QEC_DIR
                / "results/graphqec-d5-nn-grid-20261217/protocol.md",
                "scripts/graphqec_cpu.py": QEC_DIR / "scripts/graphqec_cpu.py",
                "results/graphqec-d5-20261216/threshold-inputs.csv": DEFAULT_PARTIAL,
            }
            run_record = make_run_record(
                args,
                "partial",
                0,
                result_text,
                "Interrupted or still in progress; only completed points are "
                "stored and missing points are never extrapolated.",
                env,
                info,
                refs,
                digest_inputs,
                point_times,
            )
            run_record["started_at"] = started_at
            run_record["updated_at"] = utc_stamp()
            write_outputs(args.output, metrics, comparison, run_record)

    # Run all remaining grid points in ascending p order.
    for p, key in zip(GRID, GRID_KEYS):
        if key in rows_by_key:
            continue
        if time.monotonic() >= deadline:
            break
        w0 = time.perf_counter()
        row, _, _ = run_point(
            model,
            code,
            p,
            shots_per_point,
            seed=args.seed,
            batch=args.batch,
            direct_check=args.direct_check,
            prefix_shots=None,
            config_sha=config_sha,
            parameters=parameters,
        )
        row["speed_probe"] = None
        rows_by_key[key] = row
        point_times.append(
            {
                "p": p,
                "shots": row["shots"],
                "wall_seconds": time.perf_counter() - w0,
                "kept": True,
            }
        )
        comparison = build_comparison(
            rows_by_key,
            refs["initial"],
            refs["partial"],
            refs["updated"],
            refs["figure"],
            refs["initial_source"],
        )
        completed = sum(1 for k in GRID_KEYS if k in rows_by_key)
        complete = completed == len(GRID_KEYS)
        status = "complete" if complete else "partial"
        status_counts = summarize_statuses(comparison)
        if complete:
            result_text = (
                f"完成 14/14 点，每点 {shots_per_point} 次，共 "
                f"{sum(rows_by_key[k]['shots'] for k in rows_by_key)} 次；"
                f"与首发计数比较：范围内 {status_counts.get('within', 0)}、"
                f"超差 {status_counts.get('outside', 0)}、"
                f"未定 {status_counts.get('tie', 0)}。"
            )
        else:
            result_text = (
                f"总时限内完成 {completed}/14 点，每点 {shots_per_point} 次；"
                f"未完成 {14 - completed} 点保留为空，不补造或外推。"
            )
        metrics = make_metrics(
            args,
            refs,
            provenance,
            rows_by_key,
            status,
            {
                "shots_per_point": shots_per_point,
                "speed_probe": speed_probe,
                "speed_reduced": bool(speed_probe and speed_probe.get("reduced")),
                "blocked_reason": None,
            },
            [
                "Only fixed released TCd5 weights were evaluated; no retraining.",
                "The final speed decision is recorded in summary.speed_probe.",
                "Unfinished points, if any, remain not_run and are never extrapolated.",
            ],
        )
        digest_inputs = {
            "scripts/graphqec_d5_nn_grid.py": Path(__file__),
            "tests/test_graphqec_d5_nn_grid.py": QEC_DIR
            / "tests/test_graphqec_d5_nn_grid.py",
            "results/graphqec-d5-nn-grid-20261217/protocol.md": QEC_DIR
            / "results/graphqec-d5-nn-grid-20261217/protocol.md",
            "scripts/graphqec_cpu.py": QEC_DIR / "scripts/graphqec_cpu.py",
            "results/graphqec-d5-20261216/threshold-inputs.csv": DEFAULT_PARTIAL,
            "tmp/research-all/graphqec-benchmark/full_acc_results.csv": args.initial,
            "tmp/research-all/graphqec-benchmark/v2/full_acc_results.csv": info[
                "resolved_updated"
            ],
        }
        run_record = make_run_record(
            args,
            status,
            0,
            result_text,
            (
                "Fixed released weights and fixed sample budget; no retraining, "
                "CUDA benchmark, or author distributed stopping rule."
            ),
            env,
            info,
            refs,
            digest_inputs,
            point_times,
        )
        run_record["started_at"] = started_at
        run_record["updated_at"] = utc_stamp()
        write_outputs(args.output, metrics, comparison, run_record)
        print(p, row["shots"], row["errors"], row["timings"]["total_seconds"], flush=True)

    # Final write even if the loop skipped everything (resume).
    completed = sum(1 for k in GRID_KEYS if k in rows_by_key)
    if completed:
        comparison = build_comparison(
            rows_by_key,
            refs["initial"],
            refs["partial"],
            refs["updated"],
            refs["figure"],
            refs["initial_source"],
        )
        status = "complete" if completed == len(GRID_KEYS) else "partial"
        status_counts = summarize_statuses(comparison)
        result_text = (
            (
                f"完成 14/14 点，每点 {shots_per_point} 次，共 "
                f"{sum(rows_by_key[k]['shots'] for k in rows_by_key)} 次；"
                f"与首发计数比较：范围内 {status_counts.get('within', 0)}、"
                f"超差 {status_counts.get('outside', 0)}、"
                f"未定 {status_counts.get('tie', 0)}。"
            )
            if status == "complete"
            else (
                f"总时限内完成 {completed}/14 点，每点 {shots_per_point} 次；"
                f"未完成 {14 - completed} 点保留为空，不补造或外推。"
            )
        )
        metrics = make_metrics(
            args,
            refs,
            provenance,
            rows_by_key,
            status,
            {
                "shots_per_point": shots_per_point,
                "speed_probe": speed_probe,
                "speed_reduced": bool(speed_probe and speed_probe.get("reduced")),
                "blocked_reason": None,
            },
            [
                "Only fixed released TCd5 weights were evaluated; no retraining.",
                "The final speed decision is recorded in summary.speed_probe.",
                "Unfinished points, if any, remain not_run and are never extrapolated.",
            ],
        )
        digest_inputs = {
            "scripts/graphqec_d5_nn_grid.py": Path(__file__),
            "tests/test_graphqec_d5_nn_grid.py": QEC_DIR
            / "tests/test_graphqec_d5_nn_grid.py",
            "results/graphqec-d5-nn-grid-20261217/protocol.md": QEC_DIR
            / "results/graphqec-d5-nn-grid-20261217/protocol.md",
            "scripts/graphqec_cpu.py": QEC_DIR / "scripts/graphqec_cpu.py",
            "results/graphqec-d5-20261216/threshold-inputs.csv": DEFAULT_PARTIAL,
            "tmp/research-all/graphqec-benchmark/full_acc_results.csv": args.initial,
            "tmp/research-all/graphqec-benchmark/v2/full_acc_results.csv": info[
                "resolved_updated"
            ],
        }
        run_record = make_run_record(
            args,
            status,
            0,
            result_text,
            (
                "Fixed released weights and fixed sample budget; no retraining, "
                "CUDA benchmark, or author distributed stopping rule."
            ),
            env,
            info,
            refs,
            digest_inputs,
            point_times,
        )
        run_record["started_at"] = started_at
        run_record["finished_at"] = utc_stamp()
        write_outputs(args.output, metrics, comparison, run_record)
    return 0


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, default=DEFAULT_UPSTREAM)
    parser.add_argument("--folder", type=Path, default=DEFAULT_FOLDER)
    parser.add_argument("--recover", type=Path, default=None)
    parser.add_argument("--initial", type=Path, default=DEFAULT_INITIAL)
    parser.add_argument("--updated", type=Path, default=None)
    parser.add_argument("--figure", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--shots", type=int, default=DEFAULT_SHOTS)
    parser.add_argument("--fallback-shots", type=int, default=FALLBACK_SHOTS)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--batch", type=int, default=BATCH)
    parser.add_argument("--speed-limit", type=float, default=SPEED_LIMIT)
    parser.add_argument("--speed-probe-rate", type=float, default=SPEED_PROBE_P)
    parser.add_argument("--time-limit-seconds", type=float, default=1140.0)
    parser.add_argument("--direct-check", type=int, default=DIRECT_CHECK)
    return parser


def main(argv=None):
    os.environ["OMP_NUM_THREADS"] = "1"
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.shots < 2 or args.fallback_shots < 1 or args.batch < 1:
        parser.error("shots/fallback-shots/batch must be positive")
    if args.fallback_shots > args.shots:
        parser.error("fallback shots cannot exceed default shots")
    if round(args.speed_probe_rate, 4) not in GRID_KEYS:
        parser.error("speed probe rate must be one of the 14 grid points")
    if args.time_limit_seconds <= 0 or args.speed_limit <= 0 or args.direct_check < 1:
        parser.error("invalid timeout, speed limit, or direct check count")
    started_at = utc_stamp()
    run_start = time.monotonic()
    info = inspect_inputs(args)
    if info["missing_required"]:
        return report_blocked(args, info, started_at)
    return run_full(args, info, started_at, run_start)


if __name__ == "__main__":
    sys.exit(main())
