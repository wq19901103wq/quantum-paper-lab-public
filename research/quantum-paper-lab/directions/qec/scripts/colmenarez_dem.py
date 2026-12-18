"""Replay S4 rotated ME, crossing graph edge order and weights on identical shots."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from hashlib import sha256
import json
from pathlib import Path
import colmenarez_plus as plus

ROOT = plus.ROOT / "results"
DATA = ROOT / "colmenarez-dem-20261218"
PRIOR = ROOT / "colmenarez-s4-repeat-20261217/comparison.csv"
JOURNAL = ROOT / "colmenarez-mirror-20261215/s4.csv"
MODES = ("author", "order_only", "weights_only", "decomposed")
JOBS = [
    (i, base + 60 + i, 50) for i in (5, 6, 7) for base in (20261215000, 20261217000)
] + [(5, 20261216000 + j, 250) for j in range(2)]


def cross(order, values):
    import pymatching

    out = pymatching.Matching()
    for a, b in order:
        attr = values[a, b]
        kwargs = {k: attr[k] for k in ("fault_ids", "weight", "error_probability")}
        if b is None:
            out.add_boundary_edge(a, **kwargs)
        else:
            out.add_edge(a, b, **kwargs)
    return out


def graphs(c):
    import pymatching

    raw, split = [
        pymatching.Matching.from_detector_error_model(
            c.detector_error_model(decompose_errors=d)
        )
        for d in (False, True)
    ]
    a, b = [{(i, j): e for i, j, e in m.edges()} for m in (raw, split)]
    if a.keys() != b.keys() or any(a[k]["fault_ids"] != b[k]["fault_ids"] for k in a):
        raise ValueError("different endpoints or logical observables")
    diffs = [abs(a[k]["weight"] - b[k]["weight"]) for k in a]
    return [raw, cross(b, a), cross(a, b), split], dict(
        edges=len(a),
        changed_weights=sum(x > 1e-12 for x in diffs),
        max_weight_change=max(diffs),
        order_changed=list(a) != list(b),
    )


def tally(events, flips, models):
    import numpy as np

    flags = np.zeros(len(events), dtype=np.uint8)
    for bit, m in enumerate(models):
        pred = m.decode_batch(events)
        if pred.shape != flips.shape or flips.shape[1] != 1:
            raise ValueError("need one observable")
        flags |= (pred[:, 0] != flips[:, 0]).astype(np.uint8) << bit
    return np.bincount(flags, minlength=16)


def sample(job):
    import stim, numpy as np

    i, seed, batches, text = job
    c = stim.Circuit(text)
    models, meta = graphs(c)
    sampler = c.compile_detector_sampler(seed=seed)
    counts = np.zeros(16, dtype=np.int64)
    for _ in range(batches):
        events, flips = sampler.sample(plus.BATCH, separate_observables=True)
        counts += tally(events, flips, models)
    return dict(
        index=i,
        seed=seed,
        batches=batches,
        graph=meta,
        circuit_sha256=sha256(text.encode()).hexdigest(),
        hist=counts.tolist(),
    )


def simulate(archive, workers, path):
    import numpy, pymatching, stim

    circuits = plus.load_circuits(archive, "X")
    jobs = [(i, s, b, circuits["rotated", "ME", 11, i]) for i, s, b in JOBS]
    if path.exists():
        raise FileExistsError(path)
    with ProcessPoolExecutor(workers) as pool:
        streams = list(pool.map(sample, jobs))
    obj = dict(
        archive_sha256=plus.SHA,
        batch=plus.BATCH,
        versions=[numpy.__version__, stim.__version__, pymatching.__version__],
        streams=streams,
    )
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def selected(path):
    with path.open() as f:
        return [
            r
            for r in csv.DictReader(f)
            if plus.keyof(r)[:3] == ("rotated", "ME", 11)
            and int(r["index"]) in (5, 6, 7)
        ]


def summarize(obj):
    streams = obj["streams"]
    if (
        obj["archive_sha256"] != plus.SHA
        or obj["batch"] != plus.BATCH
        or sorted((r["index"], r["seed"], r["batches"]) for r in streams)
        != sorted(JOBS)
    ):
        raise ValueError("wrong batch or streams")
    prior = {int(r["index"]): r for r in selected(PRIOR) if r["sample"] == "pooled"}
    paper = selected(JOURNAL)
    rows = []
    for i in (5, 6, 7):
        group = [r for r in streams if r["index"] == i]
        for r in group:
            h = r["hist"]
            if (
                len(h) != 16
                or not all(type(t) == int and t >= 0 for t in h)
                or sum(h) != r["batches"] * plus.BATCH
                or any(r[k] != group[0][k] for k in ("graph", "circuit_sha256"))
            ):
                raise ValueError("inconsistent replay")
        hist = [sum(x) for x in zip(*(r["hist"] for r in group), strict=True)]
        n = sum(hist)
        ref = prior[i]
        q = float(ref["paper"])
        limit = plus.tolerance(q, float(ref["half_bar"]), n)
        author = sum(hist[1::2])
        if (n, author) != (int(ref["shots"]), int(ref["errors"])):
            raise ValueError("original results not reproduced")
        for j, mode in enumerate(MODES):
            better = sum(x for k, x in enumerate(hist) if k & 1 and not k & (1 << j))
            worse = sum(x for k, x in enumerate(hist) if not k & 1 and k & (1 << j))
            errors = author + worse - better
            rate = errors / n
            target = max(
                (float(r["journal"]) for r in paper if int(r["index"]) == i),
                key=lambda x: abs(x - rate),
            )
            rows.append(
                dict(
                    index=i,
                    mode=mode,
                    shots=n,
                    errors=errors,
                    paper=q,
                    rate=rate,
                    delta=rate - q,
                    limit=limit,
                    within=abs(rate - q) <= limit,
                    journal=target,
                    journal_delta=rate - target,
                    journal_within=abs(rate - target) <= limit,
                    corrected=better,
                    added=worse,
                )
            )
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sample", action="store_true")
    p.add_argument("--archive", type=Path, default=plus.ARCHIVE)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    a.output.parent.mkdir(exist_ok=True, parents=True)
    path = (a.output.parent if a.sample else DATA) / "paired.json"
    if a.sample:
        simulate(a.archive, a.workers, path)
    obj = json.loads(path.read_text())
    rows = summarize(obj)
    result = dict(
        modes=MODES,
        paired_shots=sum(r["shots"] for r in rows if r["mode"] == "author"),
        fresh_shots=0,
        graphs={r["index"]: r["graph"] for r in obj["streams"]},
        comparisons=rows,
    )
    a.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    with a.output.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
