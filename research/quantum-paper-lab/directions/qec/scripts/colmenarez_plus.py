"""X-state (logical |+>) Fig. 5-plus comparison for Colmenarez et al. arXiv 2601.05113.

Reuses the verified Zenodo 18014961 v1 package and the sampling/decoding method
from colmenarez_fig5.py, but reads the 450 /X/ circuits instead of /Z/ and checks
the encoding stabilizer measurement in the Z basis.  In the X-state files the MX
count includes the final X-basis readout of every scheme, so it is NOT the ME
check count; the encoding check count used here is `checks_z` (targets of the
Z-basis readouts M/MR/MZ/MRZ).

Two modes:
  --sample   independently sample the 450 points (seed 20261215000 + sorted
             index, 7 workers, 100k batches, 5M shots for index<=7 else 1M,
             original non-decomposed MWPM), write sampled.json next to the
             requested metrics.json, then recompute metrics.json and
             comparison.csv against reference.csv.
  default    read {directory}/sampled.json and {directory}/reference.csv and
             recompute metrics.json / comparison.csv.  Pure standard library.

Only --sample imports Stim / PyMatching / NumPy / colmenarez_fig5.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "results" / "colmenarez-plus-20261215"
ARCHIVE = ROOT / ".upstream" / "zenodo-18014961" / "surface_code_encodings.zip"
SHA = "c9f3d465ee495d51e403725b28a0dcfb68d2a085a57734a0dfd2b657c5a7bd25"
SEED_BASE = 20_261_215_000
BATCH = 100_000
SCHEMES = {
    "measurement_encoding": "ME",
    "unitary_encoding_with_ancilla": "UEA",
    "unitary_encoding_without_ancilla": "UE",
}
LAYOUTS = ("rotated", "unrotated")
SCHEME_KEYS = ("ME", "UE", "UEA")
DISTANCES = (3, 5, 7, 9, 11)
INDICES = tuple(range(15))
GRID = {
    (l, s, d, j)
    for l in LAYOUTS
    for s in SCHEME_KEYS
    for d in DISTANCES
    for j in INDICES
}
# Z-basis single-qubit measurement gates in Stim; MX/MY are the X/Y equivalents.
Z_MEASUREMENTS = frozenset(("M", "MR", "MZ", "MRZ"))
CSV_FIELDS = (
    "layout",
    "scheme",
    "d",
    "index",
    "p",
    "shots",
    "errors",
    "pL",
    "lower95",
    "upper95",
    "figure",
    "half_bar",
    "delta",
    "limit",
    "outside",
)
REFERENCE_HEADER = ["layout", "scheme", "d", "index", "figure", "half_bar"]


# --------------------------------------------------------------------------
# Pure standard library helpers (importable without scientific dependencies)
# --------------------------------------------------------------------------
def keyof(row):
    return row["layout"], row["scheme"], int(row["d"]), int(row["index"])


def expected_shots(index):
    return 5_000_000 if index <= 7 else 1_000_000


def expected_p(index):
    """Physical error rate 10^(-3 + index/7) used by the published circuits."""
    return 10.0 ** (-3 + index / 7)


def validate_point(row):
    layout, scheme, d, index = (
        row["layout"],
        row["scheme"],
        int(row["d"]),
        int(row["index"]),
    )
    if layout not in LAYOUTS:
        raise ValueError(f"bad layout {row!r}")
    if scheme not in SCHEME_KEYS:
        raise ValueError(f"bad scheme {row!r}")
    if d not in DISTANCES:
        raise ValueError(f"bad distance {row!r}")
    if index not in INDICES:
        raise ValueError(f"bad index {row!r}")
    shots, errors = row["shots"], row["errors"]
    if not isinstance(shots, int) or shots != expected_shots(index):
        raise ValueError(f"unexpected shots budget {row!r}")
    if not isinstance(errors, int) or not 0 <= errors <= shots:
        raise ValueError(f"invalid errors count {row!r}")
    pL = row["pL"]
    if (
        not isinstance(pL, (int, float))
        or not math.isfinite(pL)
        or not 0.0 <= pL <= 1.0
    ):
        raise ValueError(f"pL out of physical range {row!r}")
    if not math.isclose(float(pL), errors / shots, rel_tol=5e-7, abs_tol=1e-15):
        raise ValueError(f"pL != errors/shots {row!r}")
    if "p" in row and row["p"] is not None:
        if not math.isclose(float(row["p"]), expected_p(index), rel_tol=5e-6):
            raise ValueError(f"p does not match index {row!r}")
    wilson = row.get("wilson95")
    if wilson is not None:
        lo, hi = wilson
        if not (
            isinstance(lo, (int, float))
            and isinstance(hi, (int, float))
            and math.isfinite(lo)
            and math.isfinite(hi)
        ):
            raise ValueError(f"bad wilson95 {row!r}")
        if not (0.0 <= lo <= pL <= hi <= 1.0 + 1e-12):
            raise ValueError(f"wilson95 not containing pL {row!r}")


def load_sampled(path):
    """Load sampled.json, verify the full 450-point grid, duplicates and ranges."""
    if not path.is_file():
        raise ValueError(f"missing sampled.json: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    points = data.get("points")
    if not isinstance(points, list) or not points:
        raise ValueError("sampled.json needs a nonempty points list")
    seen = {}
    for row in points:
        key = keyof(row)
        if key in seen:
            raise ValueError(f"duplicate sampled point {key}")
        validate_point(row)
        seen[key] = row
    missing = GRID - seen.keys()
    extra = seen.keys() - GRID
    if missing or extra:
        raise ValueError(
            f"grid mismatch: missing={sorted(missing)} extra={sorted(extra)}"
        )
    ordered = [seen[key] for key in sorted(seen)]
    return data, ordered


def load_reference(path):
    """Load reference.csv (header layout,scheme,d,index,figure,half_bar)."""
    if not path.is_file():
        raise ValueError(f"missing reference.csv: {path}")
    refs = {}
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != REFERENCE_HEADER:
            raise ValueError(f"unexpected reference.csv header: {reader.fieldnames}")
        for row in reader:
            layout, scheme = row["layout"], row["scheme"]
            d, index = int(row["d"]), int(row["index"])
            q, h = float(row["figure"]), float(row["half_bar"])
            key = (layout, scheme, d, index)
            if key in refs:
                raise ValueError(f"duplicate reference point {key}")
            if key not in GRID:
                raise ValueError(f"reference point outside grid {key}")
            if not (math.isfinite(q) and 0.0 <= q <= 1.0):
                raise ValueError(f"figure out of range {key}: {q}")
            if not (math.isfinite(h) and h >= 0.0):
                raise ValueError(f"bad half_bar {key}: {h}")
            refs[key] = (q, h)
    return refs


def tolerance(q, h, N):
    """Agreed deviation scale: 3*sqrt(h^2 + q(1-q)/N) + 0.002*q."""
    return 3.0 * math.sqrt(h * h + q * (1.0 - q) / N) + 0.002 * q


def pair(points, refs):
    """Pair every sampled point with the same (layout,scheme,d,index) reference value."""
    rows = []
    for row in points:
        out = dict(row)
        if out.get("wilson95"):
            out["lower95"], out["upper95"] = out["wilson95"]
        key = keyof(out)
        if key in refs:
            q, h = refs[key]
            limit = tolerance(q, h, out["shots"])
            delta = out["pL"] - q
            out.update(
                figure=q,
                half_bar=h,
                delta=delta,
                limit=limit,
                outside=int(abs(delta) > limit),
            )
        rows.append(out)
    consumed = {keyof(r) for r in rows if "figure" in r}
    missing_refs = set(refs) - consumed
    if missing_refs:
        raise ValueError(
            f"reference points missing from samples: {sorted(missing_refs)}"
        )
    return rows


def table1(layout, scheme, d):
    """Paper Table 1 formulas (same CX counts and depths for the plus-state circuits)."""
    t = (d - 1) // 2
    coeff = (
        (5 * t + 3, 3 * t + 1, 2 * d)
        if layout == "rotated"
        else (5 * d - 2, 3 * d - 2, 4 * d - 2)
    )
    index = ("UEA", "UE", "ME").index(scheme)
    return coeff[index] * (d - 1), (5 * (d - 1), 3 * (d - 1), 4)[index], scheme == "ME"


def verify_designs(rows):
    """Check every design's CX count, entangling depth and encoding measurement against Table 1."""
    designs, seen = [], set()
    for row in sorted(rows, key=lambda r: (r["layout"], r["scheme"], r["d"])):
        design = (row["layout"], row["scheme"], row["d"])
        cx, depth, measured = table1(*design)
        actual = (row["cx"], row["depth"], bool(row["checks"]))
        if actual != (cx, depth, measured):
            raise ValueError(
                f"Table 1 mismatch {design}: got {actual}, expected {(cx, depth, measured)}"
            )
        if design in seen:
            continue
        seen.add(design)
        designs.append(
            dict(
                layout=design[0],
                scheme=design[1],
                d=design[2],
                paper_cx=cx,
                local_cx=row["cx"],
                delta_cx=row["cx"] - cx,
                paper_depth=depth,
                local_depth=row["depth"],
                delta_depth=row["depth"] - depth,
                paper_measurement=measured,
                local_measurement=actual[2],
                checks_mx=row["checks_mx"],
                checks_z=row["checks_mz"],
            )
        )
    return designs


def panel_trends(rows):
    """Compare schemes at the same d and p, sharing ME across panels."""
    by_key = {keyof(r): r for r in rows if "figure" in r}
    panels = []
    for other in ("UEA", "UE"):
        for layout in LAYOUTS:
            pairs = [(r, by_key[(l, other, d, j)])
                     for (l, scheme, d, j), r in by_key.items()
                     if l == layout and scheme == "ME" and (l, other, d, j) in by_key]
            def sign(a, b):
                return (a > b) - (a < b)
            changes = [(sign(m["figure"], u["figure"]), sign(m["pL"], u["pL"]))
                       for m, u in pairs]
            panels.append(dict(layout=layout, other=other, paired=len(pairs),
                               paper_me_lower=sum(a < 0 for a, b in changes),
                               local_me_lower=sum(b < 0 for a, b in changes),
                               same_direction=sum(a*b > 0 for a, b in changes),
                               opposite=sum(a*b < 0 for a, b in changes),
                               tied=sum(a*b == 0 for a, b in changes)))
    return panels


def build_metrics(sampled, rows, refs, designs):
    """Metrics dict; no absolute paths and no wall-clock timestamps."""
    return {
        "paper_reproduced": False,
        "panels": panel_trends(rows),
        "archive_sha256": sampled.get("archive_sha256"),
        "batch": sampled.get("batch"),
        "seed_base": sampled.get("seed_base"),
        "workers": sampled.get("workers"),
        "shots": sum(r["shots"] for r in rows),
        "sampled_points": len(rows),
        "reference_points": len(refs),
        "readable_points": sum("figure" in r for r in rows),
        "unreadable_points": sum("figure" not in r for r in rows),
        "in_tolerance": sum(r.get("outside", -1) == 0 for r in rows),
        "outside_tolerance": sum(r.get("outside", -1) == 1 for r in rows),
        "tolerance_formula": "3*sqrt(h*h+q*(1-q)/N)+0.002*q",
        "designs": designs,
        "points": rows,
    }


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k) for k in CSV_FIELDS})


# --------------------------------------------------------------------------
# Sampling path (only imported when --sample runs)
# --------------------------------------------------------------------------
def load_circuits(archive, side="X"):
    """SHA-verified archive → the 450 noisy circuits of one target state."""
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA:
        raise ValueError("Expected Zenodo 18014961 v1")
    items = {}
    with ZipFile(archive) as z:
        for name in z.namelist():
            if (
                "/noisy_circuits/" not in name
                or f"/{side}/" not in name
                or not name.endswith(".stim")
            ):
                continue
            _, _, code, scheme, _, distance, file = name.split("/")
            layout = code.removesuffix("_surface_code")
            index = int(file.split("_noisy_p")[1].split("_")[0])
            key = (layout, SCHEMES[scheme], int(distance[1:]), index)
            if key in items:
                raise ValueError(key)
            items[key] = z.read(name).decode()
    if set(items) != GRID:
        raise ValueError(f"Incomplete {side} grid")
    return items


def measurement_targets(ops):
    """ops: iterable of (gate_name, target_count). Returns (mx, z) target counts.

    For the plus states, MX appears in the final X-basis readout of every scheme;
    the encoding (ME only) stabilizer readout is Z-basis (M/MR/...).
    """
    mx = z = 0
    for name, count in ops:
        if name == "MX":
            mx += int(count)
        elif name in Z_MEASUREMENTS:
            z += int(count)
    return mx, z


def sample_plus(job):
    """Reuse colmenarez_fig5.sample, then correct the check basis for X states."""
    import stim
    from colmenarez_fig5 import sample as fig5_sample

    key, text, seed = job
    row = fig5_sample((key, text, seed))
    mx = int(row.pop("checks"))
    circuit = stim.Circuit(text)
    _, z = measurement_targets((op.name, len(op.targets_copy())) for op in circuit)
    row.update(checks_mx=mx, checks_mz=z, checks=z)
    return row


def run_sampling(archive, workers):
    """Full preflight inspection of all 450 circuits, then parallel sampling."""
    from concurrent.futures import ProcessPoolExecutor

    import stim
    from colmenarez_fig5 import inspect

    items = load_circuits(archive)
    jobs = [(key, items[key], SEED_BASE + n) for n, key in enumerate(sorted(items))]
    for key, text, _ in jobs:  # start-up full check, before any worker runs
        inspect(stim.Circuit(text), key[-1])
    jobs.sort(key=lambda j: (j[0][2], j[0][3]), reverse=True)
    rows = []
    with ProcessPoolExecutor(workers) as pool:
        for row in pool.map(sample_plus, jobs):
            rows.append(row)
    return dict(
        archive_sha256=SHA,
        batch=BATCH,
        seed_base=SEED_BASE,
        workers=workers,
        shots=sum(r["shots"] for r in rows),
        points=rows,
    )


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "directory",
        type=Path,
        nargs="?",
        default=DEFAULT_SOURCE,
        help="Directory with sampled.json and reference.csv "
        "(default: results/colmenarez-plus-20261215)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Where to write metrics.json; comparison.csv goes alongside",
    )
    parser.add_argument(
        "--sample",
        action="store_true",
        help="First sample the 450 X-state points into sampled.json",
    )
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--workers", type=int, default=7)
    args = parser.parse_args(argv)

    if args.sample:
        sampled_path = args.output.parent / "sampled.json"
        if sampled_path.exists():
            raise FileExistsError(sampled_path)
        data = run_sampling(args.archive, args.workers)
        write_json(sampled_path, data)
    else:
        sampled_path = args.directory / "sampled.json"

    sampled, points = load_sampled(sampled_path)
    refs = load_reference(args.directory / "reference.csv")
    rows = pair(points, refs)
    designs = verify_designs(rows)
    metrics = build_metrics(sampled, rows, refs, designs)
    write_json(args.output, metrics)
    write_csv(args.output.with_name("comparison.csv"), rows)
    print(
        f"Main run: {len(rows)} points, {len(refs)} readable, "
        f"{metrics['outside_tolerance']} outside tolerance"
    )


if __name__ == "__main__":
    main()
