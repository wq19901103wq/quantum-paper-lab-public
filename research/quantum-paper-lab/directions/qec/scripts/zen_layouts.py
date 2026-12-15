#!/usr/bin/env python3
"""Recompute 20 archived and two printed seven-qubit Steane |0> layout candidates against PRX Fig. 10.

Stdlib-only. Reuses the Clifford/scoring core in zen_shor.py (parse_circuit,
Pauli, State, evaluate_axis).  The Steane generators come from
references/zen-table1.json; the 20 candidate circuits and physical placements
come from references/zen-layouts.json (fixed GitHub commit 849341f5, MIT).

Usage: python3.11 -B scripts/zen_layouts.py --output DIR/metrics.json
writes comparison.csv (LF) into DIR."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import zen_shor as z

REFERENCE = Path(__file__).resolve().parents[1] / "references/zen-layouts.json"
TABLE1 = Path(__file__).resolve().parents[1] / "references/zen-table1.json"
N = 7

# Fig. 10a. The archive covers only the first three exact placements.
# Grid (row major) from the author's connectivity.png and Appendix P.
GRID = (4, 3, 2, 9, 8, 7, 16, 15, 14)
GRID_TARGETS = {"8-14": (11, 1), "9-14": (12, 1), "15-16": (13, 1),
                "P4": (14, 1), "P5": (14, 1)}
# Active and unused sites (zero-based row-major index) in the printed panels.
GRID_GEOMETRY = {"8-14": (4, 8), "9-14": (3, 8), "15-16": (7, 6),
                 "P4": (3, 5), "P5": (8, 1)}
# Page 32, left column. Reconstruct the last two from the printed gate diagrams.
APPENDIX = {
    "P4": ([0,2,8,6,4,1,7,5,3], "H 0 2 5\nCX 2 6 5 4 6 3 0 5 4 6 5 1 0 8 6 2 6 4 4 5 6 4 5 4 4 8 3 8"),
    "P5": ([2,5,0,4,3,6,7,1,8], "H 1 4 5\nCX 1 0 4 3 5 6 3 1 4 2 1 3 4 5 6 3 5 4 6 8 3 6 5 6 6 8 1 8"),
}

# Figure 10b (Guadalupe), keyed by the unique physical qubit tuple.
IBM_TARGETS = {
    (0, 1, 2, 3, 4, 6, 7, 10, 12): (22, 2),       # dirs 2 and 5, same layout
    (5, 8, 9, 10, 11, 12, 13, 14, 15): (27, 2),   # dir 3
    (0, 1, 2, 4, 6, 7, 10, 12, 13, 15): (28, 3),  # dir 4, three flags
}
IBM_MAX_QUBIT = 15  # 16-qubit Guadalupe labels 0..15, the range used by dirs 2-5

# Qiskit's FakeGuadalupe coupling_map has both directions of each edge.
GUADALUPE = {(0,1),(1,2),(1,4),(2,3),(3,5),(4,7),(5,8),(6,7),
             (7,10),(8,9),(8,11),(10,12),(11,14),(12,13),(12,15),(13,14)}
IBM_FLAGS = dict(zip(IBM_TARGETS, [(1,7), (8,12), (1,7,12)]))


def adjacent(a, b):
    return sum(abs(i-j) for i, j in zip(divmod(a, 3), divmod(b, 3))) == 1


def layout_dir(path):
    return path.rsplit("/", 2)[1]


def parse_place(item):
    return [int(x) for x in item["text"].split(",")]


def load_inputs():
    raw = REFERENCE.read_bytes()
    inputs = json.loads(raw)
    table1 = json.loads(TABLE1.read_bytes())
    places = {}
    stims = []
    for f in inputs["files"]:
        payload = f["text"].encode()
        if hashlib.sha1(b"blob %d\0" % len(payload) + payload).hexdigest() != f["git_blob"]:
            raise ValueError("upstream blob mismatch: " + f["path"])
        if f["path"].endswith("qubit_place.txt"):
            places[layout_dir(f["path"])] = parse_place(f)
        else:
            stims.append(f)
    return raw, inputs, table1, places, stims


def resources(ops):
    twoq = sum(1 for g, _ in ops if g in ("CX", "CZ"))
    flags = sorted({q for _, ts in ops for q in ts if q >= N})
    return twoq, flags


def process_file(f, table1, places):
    ops = z.parse_circuit(f["text"])
    twoq, flags = resources(ops)
    ev = z.evaluate_axis(ops, table1["code_generators"]["Steane"], "Z", N, css=True)
    d = layout_dir(f["path"])
    place = places[d]
    group = "grid" if "/2d-grid/" in f["path"] else "ibm"
    edges = [tuple(sorted(place[i] for i in sites)) for g, sites in ops if g in ("CX", "CZ")]
    row = dict(
        path=f["path"], layout_dir=d, group=group,
        file=f["path"].rsplit("/", 1)[1].removesuffix(".stim"),
        two_qubit_gates=twoq, active_flags=len(flags),
        flag_indices=";".join(map(str, flags)),
        flag_physical=";".join(str(place[q]) for q in flags),
        phys_ok=all(0 <= p <= IBM_MAX_QUBIT for p in place) if group == "ibm" else True,
        ideal_ok=(ev["target_expectations"].count(1) == len(ev["target_expectations"])
                  and all(map(abs, ev["flag_z_expectations"]))),
        accepted_z=ev["accepted"], silent_harmful_z=ev["silent_harmful"],
        faults=ev["faults"], flagged=ev["flagged"], edge_3x3_ok=None,
        origin="appendix" if d in APPENDIX else "repository")
    active = tuple(sorted(place[q] for q in flags))
    if group == "grid":
        cells = tuple(GRID.index(q) for q in place)
        row["edges_ok"] = row["edge_3x3_ok"] = all(
            adjacent(GRID.index(a), GRID.index(b)) for a,b in edges)
        row["fig_geom_ok"] = (len(flags) == 1 and
            (cells[flags[0]], cells[next(q for q in (7, 8) if q not in flags)]) == GRID_GEOMETRY.get(d))
    else:
        row["edges_ok"] = all(edge in GUADALUPE for edge in edges)
        row["fig_geom_ok"] = (tuple(sorted(place)) in IBM_TARGETS and
                              active == tuple(sorted(place[N:])) and active == IBM_FLAGS[tuple(sorted(place))])
    return row


def layout_key(row, place):
    if row["group"] == "grid":
        return row["layout_dir"]
    return str(tuple(sorted(set(place))))


def build():
    raw, inputs, table1, places, stims = load_inputs()
    repo_count = len(stims)
    for key, (cells, text) in APPENDIX.items():
        places[key] = [GRID[i] for i in cells]
        stims.append(dict(path=f"PRX-P/2d-grid/{key}/printed.stim", text=text))
    files = [process_file(f, table1, places) for f in stims]
    if repo_count != 20 or len({r["path"] for r in files}) != 22:
        raise ValueError("Incomplete archive")
    layout_map = {}
    for row, f in zip(files, stims):
        d = row["layout_dir"]
        key = layout_key(row, places[d])
        if (row["group"], key) not in layout_map:
            target = GRID_TARGETS.get(key) if row["group"] == "grid" \
                else IBM_TARGETS.get(tuple(sorted(set(places[d]))))
            layout_map[(row["group"], key)] = dict(
                group=row["group"], key=key, dirs=sorted({r["layout_dir"] for r in files
                                                          if layout_key(r, places[r["layout_dir"]]) == key}),
                target=list(target) if target else None,
                min_res=[99, 99], members=[])
        layout_map[(row["group"], key)]["members"].append(row)
        res = (row["two_qubit_gates"], row["active_flags"])
        if res < tuple(layout_map[(row["group"], key)]["min_res"]):
            layout_map[(row["group"], key)]["min_res"] = list(res)
    layouts = []
    for meta in layout_map.values():
        meta["delta"] = None if meta["target"] is None else \
            [meta["min_res"][0] - meta["target"][0], meta["min_res"][1] - meta["target"][1]]
        layouts.append(meta)
    for meta in layouts:
        meta["matched"] = meta["delta"] == [0, 0] and any(
            r["accepted_z"] and r["fig_geom_ok"] and r["edges_ok"] and r["phys_ok"]
            and [r["two_qubit_gates"], r["active_flags"]] == meta["target"]
            for r in meta["members"])
    for row in files:
        d = row["layout_dir"]
        key = layout_key(row, places[d])
        meta = layout_map[(row["group"], key)]
        row["layout_min"] = f"{meta['min_res'][0]},{meta['min_res'][1]}"
        row["layout_target"] = ("-" if meta["target"] is None
                                else f"{meta['target'][0]},{meta['target'][1]}")
        row["layout_delta"] = ("-" if meta["delta"] is None
                               else f"{meta['delta'][0]},{meta['delta'][1]}")
    totals = dict(files=len(files), repository=repo_count, grid=sum(1 for r in files if r["group"] == "grid"),
                  ibm=sum(1 for r in files if r["group"] == "ibm"),
                  accepted_z=sum(1 for r in files if r["accepted_z"]),
                  silent_harmful_z=sum(1 for r in files if r["silent_harmful_z"] == 0),
                  grid_layouts=sum(1 for l in layouts if l["group"] == "grid"),
                  ibm_layouts=sum(1 for l in layouts if l["group"] == "ibm"),
                  matched=sum(l["matched"] for l in layouts),
                  grid_edges_ok=sum(1 for r in files if r["group"] == "grid" and r["edge_3x3_ok"]),
                  grid_geom_ok=sum(1 for r in files if r["group"] == "grid" and r["fig_geom_ok"] is True))
    metrics = dict(reference_sha256=hashlib.sha256(raw).hexdigest(),
                   table1_reference_sha256=hashlib.sha256(TABLE1.read_bytes()).hexdigest(),
                   code="Steane", n_data=N, axis="Z", css=True,
                   figure10a=GRID_TARGETS,
                   figure10b={",".join(map(str, k)): v for k, v in IBM_TARGETS.items()},
                   files=files, layouts=layouts, totals=totals)
    return metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    metrics = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, indent=2) + "\n")
    with (args.output.parent / "comparison.csv").open("w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["path", "layout_dir", "group", "file", "two_qubit_gates",
                    "active_flags", "flag_indices", "flag_physical", "phys_ok",
                    "ideal_ok", "accepted_z", "silent_harmful_z", "edge_3x3_ok",
                    "edges_ok", "fig_geom_ok", "layout_min", "layout_target", "layout_delta"])
        for r in metrics["files"]:
            w.writerow([r["path"], r["layout_dir"], r["group"], r["file"],
                        r["two_qubit_gates"], r["active_flags"], r["flag_indices"],
                        r["flag_physical"], r["phys_ok"], r["ideal_ok"],
                        r["accepted_z"], r["silent_harmful_z"], r["edge_3x3_ok"],
                        r["edges_ok"], r["fig_geom_ok"], r["layout_min"], r["layout_target"],
                        r["layout_delta"]])
    print(f"wrote {args.output} (matched={metrics['totals']['matched']})")


if __name__ == "__main__":
    main()
