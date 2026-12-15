"""Cross-basis reset-noise test for the rotated UEA circuits."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import json
import math
from pathlib import Path

import colmenarez_plus as plus
from colmenarez_bridge import interval, intersect

RESULTS = plus.ROOT / "results"
HERE = RESULTS / "colmenarez-mirror-20261215"
KEYS = sorted(k for k in plus.GRID if k[:2] == ("rotated", "UEA"))
SEED = 20261219000


def variants(circuit, d):
    """Check source timing and qubit identity before inserting an independent flip."""
    import stim

    def ids(op):
        return [t.value for t in op.targets_copy()]

    bridges = {q for op in circuit if op.name == "CX" for q in ids(op) if q >= d*d}
    prefix = list(circuit)[:next(i for i, op in enumerate(circuit) if op.name == "CX")]
    touches = [(i, op) for i, op in enumerate(prefix) if bridges.intersection(ids(op))]
    if not bridges or [op.name for _, op in touches] != ["RX", "Z_ERROR"]:
        raise ValueError("Unexpected bridge reset sequence")
    (_, reset), (i, noise) = touches
    targets = ids(noise)
    if (len(targets) != len(bridges) or set(targets) != bridges or
            any(ids(reset).count(q) != 1 for q in bridges)):
        raise ValueError("Expected one isolated Z flip per active bridge")
    p, = noise.gate_args_copy()

    def insert(axis, rate, replace=False):
        out = circuit[:i if replace else i+1]
        out.append(axis, targets, rate)
        return out + circuit[i+1:]

    same = insert("X_ERROR", p)
    conjugate = insert("Z_ERROR", p)
    effective = insert("Z_ERROR", 2*p*(1-p), replace=True)
    for left, right in ((same, circuit), (conjugate, effective)):
        if not left.detector_error_model().approx_equals(right.detector_error_model(), atol=1e-12):
            raise ValueError("Detector or logical distribution changed unexpectedly")
    return same, conjugate, sorted(bridges)


def sample(archive, workers):
    import stim
    from colmenarez_fig5 import inspect

    circuits = plus.load_circuits(archive)
    jobs, bridges = [], {}
    for i, key in enumerate(KEYS):
        c = stim.Circuit(circuits[key])
        inspect(c, key[-1])
        _, altered, bridges[key] = variants(c, key[2])
        jobs.append((key, str(altered), SEED+i))
    jobs.sort(key=lambda job: job[0][2:], reverse=True)
    with ProcessPoolExecutor(workers) as pool:
        points = sorted(pool.map(plus.sample_plus, jobs), key=plus.keyof)
    for point in points:
        point.update(bridges=bridges[plus.keyof(point)], x_unchanged=True, z_parity=True)
    return dict(archive_sha256=plus.SHA, batch=plus.BATCH, points=points)


def analyze(data):
    points = data["points"]
    if (data["archive_sha256"] != plus.SHA or data["batch"] != plus.BATCH or
            [plus.keyof(r) for r in points] != KEYS):
        raise ValueError("Invalid archive, batch or grid")
    old = {plus.keyof(x): x for x in plus.load_sampled(plus.DEFAULT_SOURCE/"sampled.json")[1]}
    refs = {k: v for k, v in plus.load_reference(plus.DEFAULT_SOURCE/"reference.csv").items()
            if k in KEYS}
    with (RESULTS/"colmenarez-bridge-20261215/comparison.csv").open(newline="") as f:
        z_rows = list(csv.DictReader(f))
    if [(int(r["d"]), int(r["index"])) for r in z_rows] != [k[2:] for k in KEYS]:
        raise ValueError("Unpaired Z data")
    rows, x_bands, z_bands = [], [], []
    for n, (r, z) in enumerate(zip(plus.pair(points, refs), z_rows)):
        plus.validate_point(r)
        base = old[KEYS[n]]
        if (r["seed"] != SEED+n or not r["x_unchanged"] or not r["z_parity"] or
                r["p"] != float(z["p"]) or any(r[k] != base[k] for k in
                ("p", "cx", "depth", "shots", "checks_mx", "checks_mz"))):
            raise ValueError("Inconsistent sampling conditions")
        key = z["key"]
        if z["figure"]:
            z_bands.append(dict(key="Z:"+key, readable=True,
                                intervals=interval(*[float(z[v]) for v in
                                                   ("original", "extra_x", "figure", "limit")])))
        r.pop("wilson95")
        r["bridges"] = len(r["bridges"])
        r.update(original_errors=base["errors"], original=base["pL"],
                 extra_z_minus_original=r["pL"]-base["pL"])
        if "figure" in r:
            delta = base["pL"]-r["figure"]
            bands = interval(base["pL"], r["pL"], r["figure"], r["limit"])
            x_bands.append(dict(key="X:"+key, readable=True, intervals=bands))
            r.update(original_delta=delta, original_outside=int(abs(delta)>r["limit"]),
                     intervals=json.dumps(bands))
        rows.append(r)
    ok = [b for b in x_bands if b["intervals"] and b["intervals"][0][0] == 0]
    metrics = dict(paper_reproduced=False, scope="rotated UEA, X basis, local reset diagnostic",
                   archive_sha256=plus.SHA, shots=sum(r["shots"] for r in rows),
                   dem_checks_per_variant=len(rows), readable=len(x_bands),
                   original_pass=len(ok), extra_z_pass=sum(r.get("outside")==0 for r in rows),
                   x_all=intersect(x_bands), x_original_pass=intersect(ok), z_all=intersect(z_bands),
                   joint=intersect(z_bands+x_bands), joint_original_pass=intersect(z_bands+ok))
    return metrics, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=plus.ARCHIVE)
    parser.add_argument("--sample", action="store_true")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.sample:
        data = sample(args.archive, args.workers)
        plus.write_json(args.output.with_name("sampled.json"), data)
    else:
        data = json.loads((HERE/"sampled.json").read_text())
    metrics, rows = analyze(data)
    plus.write_json(args.output, metrics)
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rows for k in r)),
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
