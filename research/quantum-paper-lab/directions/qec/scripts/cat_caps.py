"""Fixed square-cap inverse diagnostic for DSS Fig. 8; Python standard library."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

from cat_capacity import BASE, ARCHIVE, read
from cat_strokes import anchors, SAMPLING_SHA
from cat_bezier import controls, coefficients, nearest

HALF_WIDTH = 2.0


def inverse(pair):
    """Hypothetical square-cap inverse; unresolved short strokes stay unchanged."""
    a, b = pair
    length = math.dist(a, b)
    if length < 2 * HALF_WIDTH:
        return pair, False
    u = tuple((y-x)/length for x, y in zip(a, b))
    return (tuple(x+HALF_WIDTH*v for x, v in zip(a, u)),
            tuple(y-HALF_WIDTH*v for y, v in zip(b, u))), True


def rectangle(pair):
    a, b = pair
    length = math.dist(a, b)
    if not length:
        raise ValueError("zero-length stroke")
    nx, ny = -(b[1]-a[1])/length*HALF_WIDTH, (b[0]-a[0])/length*HALF_WIDTH
    return [(a[0]+nx, a[1]+ny), (b[0]+nx, b[1]+ny),
            (b[0]-nx, b[1]-ny), (a[0]-nx, a[1]-ny)]


def overlaps(a, b):
    """Closed oriented rectangles intersect, including touching boundaries."""
    polygons = rectangle(a), rectangle(b)
    for polygon in polygons:
        for c, d in zip(polygon, polygon[1:]+polygon[:1]):
            axis = (c[1]-d[1], d[0]-c[0])
            lohi = []
            for poly in polygons:
                projections = [x*axis[0]+y*axis[1] for x, y in poly]
                lohi.append((min(projections), max(projections)))
            if lohi[0][1] < lohi[1][0]-1e-9 or lohi[1][1] < lohi[0][0]-1e-9:
                return False
    return True


def summary(rows, field):
    values = [r[field] for r in rows]
    return dict(count=len(rows), outside=sum(d > HALF_WIDTH for d in values),
                max_distance_ps=max(values))


def calculate():
    vertices = [r for r in csv.DictReader(read(BASE/"vertices.csv", ARCHIVE))
                if r["figure"] == "8"]
    previous = {(r["method"], float(r["x"]), float(r["y"])): float(r["curve_distance_ps"])
                for r in csv.DictReader(read(BASE/"sampling.csv", SAMPLING_SHA))}
    groups = {}
    for v in vertices:
        key = (int(v["method"].split("_")[1]), int(v["line"]))
        groups.setdefault(key, []).append((float(v["x"]), float(v["y"])))
    neighbors, overlap_pairs = {}, []
    for p in (2, 4, 6):
        ordered = sorted((line, pair) for (q, line), pair in groups.items() if q == p)
        for (la, a), (lb, b) in zip(ordered, ordered[1:]):
            if len(a) == len(b) == 2 and overlaps(a, b):
                overlap_pairs.append(dict(p=p, lines=[la, lb]))
                neighbors.setdefault((p, la), []).append(lb)
                neighbors.setdefault((p, lb), []).append(la)
    rows = []
    for p in range(1, 8):
        curves = [coefficients(c) for c in controls(anchors(p))]
        first_y = anchors(p, False)[1][1]
        for (q, line), pair in groups.items():
            if p != q:
                continue
            status = "solid_unchanged" if p % 2 else "unpaired_unchanged"
            corrected = pair
            if not p % 2 and len(pair) == 2:
                corrected, valid = inverse(pair)
                status = "square_cap_hypothesis" if valid else "short_unresolved"
            for index, (xy, new) in enumerate(zip(pair, corrected)):
                before, segment = nearest(xy, curves)
                after, new_segment = nearest(new, curves)
                # Conditional bound: each observed midpoint coordinate differs
                # by <= .5. At fraction h/L a convex combination moves by
                # <= R. Adjusting for the true length adds <= h*2R/L.
                uncertainty = math.sqrt(.5)
                if status == "square_cap_hypothesis":
                    uncertainty += 4*math.sqrt(.5)/math.dist(*pair)
                rows.append(dict(p=p, line=line, endpoint=index, x=xy[0], y=xy[1],
                                 skeleton_x=new[0], skeleton_y=new[1], status=status,
                                 style="solid" if p % 2 else "dashed",
                                 first=xy[1] >= first_y,
                                 overlap=bool(neighbors.get((p, line))),
                                 overlap_lines=";".join(map(str, neighbors.get((p, line), []))),
                                 continuous=previous[f"cat_{p}", *xy],
                                 before=before, after=after, delta=after-before,
                                 before_segment=segment, after_segment=new_segment,
                                 rounding_bound_ps=uncertainty,
                                 conditional_lower_ps=max(0., after-uncertainty),
                                 conditional_upper_ps=after+uncertainty))
    if len(rows) != 1259 or sum(r["first"] for r in rows) != 209:
        raise ValueError("point population changed")
    def group(rs):
        return {f: summary(rs, f) for f in ("continuous", "before", "after")}
    failed = [r for r in rows if r["before"] > HALF_WIDTH]
    inputs = [BASE/"vertices.csv", BASE/"sampling.csv",
              *[Path(__file__).with_name(n) for n in
                ("cat_caps.py", "cat_bezier.py", "cat_strokes.py",
                 "cat_capacity.py", "cat_interpolation.py")]]
    metrics = dict(paper="quant-ph/9706061v3", figure=8, diagnostic_only=True,
                   tolerance_ps=HALF_WIDTH, training_steps=0,
                   selection="fixed width-2 axial retraction; no fitting or offset selection",
                   cap_identifiable=False, rounding_inverse_unique=False,
                   rounding_note="conditional nearest-integer coordinate cells +/-0.5; no chosen inverse",
                   overall=group(rows),
                   by_style={s: group([r for r in rows if r["style"] == s])
                             for s in ("solid", "dashed")},
                   by_curve={str(p): group([r for r in rows if r["p"] == p])
                             for p in range(1, 8)},
                   by_region={s: group([r for r in rows if r["first"] == b])
                              for s, b in (("first", True), ("remaining", False))},
                   status_counts={s: sum(r["status"] == s for r in rows)
                                  for s in sorted({r["status"] for r in rows})},
                   overlap_pairs=overlap_pairs,
                   old_failures=dict(count=len(failed),
                                     on_overlap=sum(r["overlap"] for r in failed),
                                     repaired=sum(r["after"] <= HALF_WIDTH for r in failed),
                                     repaired_on_overlap=sum(r["overlap"] and r["after"] <= HALF_WIDTH
                                                             for r in failed),
                                     rows=failed),
                   newly_outside=sum(r["before"] <= HALF_WIDTH < r["after"] for r in rows),
                   conditional_rounding=dict(
                       definitely_outside=sum(r["conditional_lower_ps"] > HALF_WIDTH for r in rows),
                       definitely_inside=sum(r["conditional_upper_ps"] <= HALF_WIDTH for r in rows)),
                   inputs={str(p.relative_to(BASE.parents[1])):
                           hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs})
    return metrics, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    metrics, rows = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2,
                                      allow_nan=False)+"\n", encoding="utf-8")
    with args.output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
