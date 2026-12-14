"""BBPSSW Fig. 1: distinguish zero yield from the log-frame cutoff.

Use the Bell recursion on the grid inferred from interior abscissae.
Clip finite chords to the frame. A nonpositive rate has no log ordinate,
so start D0 at the model crossing of 10^-3. Report a second reconstruction
using only the spacing from E, without the other curves' interior samples.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from bbpssw_grid import (DATA, H, ROUND, WIDTH, METHODS, entropy, f_at,
                         infer_step, intersect, load, match, ordinate, simulate,
                         within, x_at)

EDGES = ("left", "bottom", "right", "top")


def d0_threshold(target=0.):
    """Solve 1 - S(Werner F) = target on the increasing branch."""
    lo, hi = .5, 1.
    for _ in range(60):
        mid = (lo+hi)/2
        p = (mid,) + ((1-mid)/3,)*3
        if 1-entropy(p) > target:
            hi = mid
        else:
            lo = mid
    return (lo+hi)/2


def uniform_grid(method, spacing, parts=256):
    """Subdivide every fully visible coarse interval, keeping clipped chords."""
    coarse = sorted(1-j*float(spacing) for j in range(25))
    visible = [0 <= x_at(f) <= 1 and simulate(f, method)[0] >= .001 for f in coarse]
    fs = list(coarse)
    for i, (a, b) in enumerate(zip(coarse, coarse[1:])):
        if visible[i] and visible[i+1]:
            fs.extend(a+(b-a)*j/parts for j in range(1, parts))
    return sorted(fs)


def full_grids(points, spacing):
    """Inferred full grid per curve: coarse lattice + that curve's interiors."""
    grids = {}
    for method in METHODS:
        fs = {1 - j*float(spacing) for j in range(25)}
        matched = []
        for r in points:
            if r["method"] != method or not (0 < float(r["x"]) < 1
                                             and 0 < float(r["y"]) < H-ROUND):
                continue
            f, level, j = match(float(r["x"]), spacing)
            if f is None:
                matched.append(None)  # kept as a missing grid point
            else:
                fs.add(f)
                matched.append((f, level, j))
        grids[method] = (sorted(f for f in fs if .5 < f <= 1), matched)
    return grids


def polyline_nodes(method, fs, d0f):
    """Unified node list.  D0 starts at the log-frame cutoff."""
    poly = [(x_at(f), ordinate(simulate(f, method)[0])) for f in fs]
    if method == "D0":
        return [(x_at(d0f), 0.0)] + [(x, y) for x, y in poly if y is not None and y > 0]
    return [(x, y) for x, y in poly if y is not None]


def frame_segments(nodes):
    clipped = []
    for a, b in zip(nodes, nodes[1:]):
        part = intersect(a, b, ((0, 1), (0, H)))
        if part:
            clipped.append(part)
    return clipped


def curve_y(segments, x):
    for a, b in segments:
        if a[0]-1e-14 <= x <= b[0]+1e-14 and b[0] != a[0]:
            return a[1] + (x-a[0])*(b[1]-a[1])/(b[0]-a[0])
    return None


def border_roots(segments):
    eps = 1e-9
    roots = {edge: [] for edge in EDGES}
    for a, b in segments:
        for p in (a, b):
            if abs(p[0]) < eps:
                roots["left"].append(p[1])
            if abs(p[1]) < eps:
                roots["bottom"].append(p[0])
            if abs(p[0]-1) < eps:
                roots["right"].append(p[1])
            if abs(p[1]-H) < eps:
                roots["top"].append(p[0])
    return {edge: sorted(set(v)) for edge, v in roots.items()}


def audit():
    points, archived = load("vertices.csv"), load("figure1.csv")
    spacing = infer_step(points)
    threshold = d0_threshold()
    d0f = d0_threshold(.001)
    uniform = {m: frame_segments(polyline_nodes(m, uniform_grid(m, spacing), d0f))
               for m in METHODS}
    grids = full_grids(points, spacing)
    segments = {m: frame_segments(polyline_nodes(m, grids[m][0], d0f))
                for m in METHODS}
    roots = {m: border_roots(segments[m]) for m in METHODS}
    assert len(points) == len(archived) == 114
    rows = []
    for i, (r, old) in enumerate(zip(points, archived)):
        m, x, y = r["method"], float(r["x"]), float(r["y"])
        assert (m, x, y) == (old["method"], float(old["x"]), float(old["y"]))
        val, rounds = simulate(f_at(x), m)
        f, level, j = match(x, spacing) if 0 < x < 1 and 0 < y < H-ROUND \
            else (None, None, None)
        py = curve_y(segments[m], x)
        paper = 10**(3*y/H-3)
        rows.append(dict(vertex=i, method=m, x=x, y=y, paper=paper,
                         bell_direct=val, direct_delta=val-paper,
                         matrix_archive=float(old["simulation"]),
                         bell_matrix_delta=val-float(old["simulation"]),
                         rounds=rounds, archive_rounds=old["rounds"],
                         grid_F=f, grid_level=level, grid_index=j,
                         poly_y=py,
                         poly_y_delta=None if py is None else py-y,
                         poly_yield=None if py is None else 10**(3*py/H-3),
                         rounded=within(x, y, segments[m], ROUND, True),
                         uniform_visual=within(x, y, uniform[m], WIDTH),
                         visual=within(x, y, segments[m], WIDTH)))
    # Whole-segment intermediate shapes: midpoint of consecutive vertices.
    mid = {}
    for m in METHODS:
        mv = [r for r in rows if r["method"] == m]
        checked = vis = 0
        fails = []
        for a, b in zip(mv, mv[1:]):
            mx, my = (a["x"]+b["x"])/2, (a["y"]+b["y"])/2
            ok = within(mx, my, segments[m], WIDTH)
            checked += 1
            vis += ok
            if not ok:
                fails.append((round(mx, 6), round(my, 6)))
        mid[m] = dict(segments=checked, visual=vis, failures=fails)
    fail_rounded = [dict(vertex=r["vertex"], method=r["method"],
                         x=r["x"], y=r["y"]) for r in rows if not r["rounded"]]
    fail_visual = [dict(vertex=r["vertex"], method=r["method"],
                        x=r["x"], y=r["y"]) for r in rows if not r["visual"]]
    d0x = x_at(d0f)
    dm_left = next(r for r in rows if r["method"] == "DM" and r["x"] == 0.0)
    d0_bottom = next(r for r in rows if r["method"] == "D0" and r["x"] == 0.704381)
    metrics = dict(
        scope=__doc__,
        step=str(spacing),
        points=len(rows),
        inference="E interior joint rounding intervals; simplest anchored "
                  "rational <=10000; coarse lattice + coarsest dyadic "
                  "interior refinements per curve",
        rule="one segment rule on the inferred full grid: D0 log-frame "
             "border root from 1-S(F)=0.001, every chord "
             "clipped to the log frame [0,1]x[0,H]; no per-point threshold "
             "or selection",
        tolerances=dict(half_last_digit=ROUND, half_line_width=WIDTH),
        uniform_spacing_only=dict(parts=256, visual=sum(r["uniform_visual"] for r in rows),
                                 missed=[r["vertex"] for r in rows if not r["uniform_visual"]]),
        d0_threshold=dict(F=threshold, x=x_at(threshold)),
        d0_bottom=dict(F=d0f, x=d0x,
                          paper_x_at_printed_threshold=x_at(.8107),
                          vertex_x=0.704381,
                          residual=d0x-0.704381),
        border_roots=roots,
        curves={m: dict(points=sum(r["method"] == m for r in rows),
                        rounded=sum(r["rounded"] for r in rows
                                    if r["method"] == m),
                        visual=sum(r["visual"] for r in rows
                                   if r["method"] == m),
                        clipped_ends=[segments[m][0], segments[m][-1]])
                for m in METHODS},
        midpoint_shapes=mid,
        failures_rounded=fail_rounded,
        failures_visual=fail_visual,
        legacy=dict(
            continuous=dict(method="DM", x=0.0, y=0.06601,
                            unified_rounded=bool(dm_left["rounded"]),
                            unified_visual=bool(dm_left["visual"])),
            grid=dict(method="D0", x=0.704381, y=0.0,
                      unified_rounded=bool(d0_bottom["rounded"]),
                      unified_visual=bool(d0_bottom["visual"]),
                      residual_x=d0x-0.704381)),
        max_bell_matrix_delta=max(abs(r["bell_matrix_delta"]) for r in rows),
        round_mismatches=[r["vertex"] for r in rows if r["archive_rounds"]
                          and r["rounds"] != int(r["archive_rounds"])],
        sources={n: hashlib.sha256((DATA/n).read_bytes()).hexdigest()
                 for n in ("vertices.csv", "figure1.csv", "protocol.md")})
    return metrics, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    metrics, rows = audit()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, indent=2, ensure_ascii=False,
                                      allow_nan=False)+"\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as fp:
        writer = csv.DictWriter(fp, lineterminator="\n",
                                fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(metrics["d0_bottom"], metrics["uniform_spacing_only"])


if __name__ == "__main__":
    main()
