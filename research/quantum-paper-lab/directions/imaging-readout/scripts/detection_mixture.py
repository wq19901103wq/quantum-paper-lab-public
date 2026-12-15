"""Fixed-score joint FP/FN convex-hull diagnosis; Python 3.11 standard library."""
import argparse
import ast
import csv
import hashlib
import json
import math
import struct
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREVIOUS = ROOT / "results/detection-threshold-20261215"
REFERENCE = ROOT / "results/detection-fig11-20261215/reference.csv"
HALF = 0.19925


def npy(blob):
    """Read only fixed one-dimensional numeric NPY; never deserialize objects."""
    if blob[:6] != b"\x93NUMPY" or blob[6:8] not in (b"\x01\x00", b"\x02\x00"):
        raise ValueError("unsupported NPY")
    size = 2 if blob[6] == 1 else 4
    length = struct.unpack("<H" if size == 2 else "<I", blob[8:8+size])[0]
    start = 8 + size + length
    h = ast.literal_eval(blob[8+size:start].decode("latin1"))
    if set(h) != {"descr", "fortran_order", "shape"} or h["fortran_order"]:
        raise ValueError("invalid NPY header")
    shape = h["shape"]
    if not isinstance(shape, tuple) or len(shape) != 1 or type(shape[0]) is not int or shape[0] < 0:
        raise ValueError("invalid shape")
    formats = {"|u1": ("B", 1), "<i8": ("q", 8), "<f8": ("d", 8)}
    if h["descr"] not in formats:
        raise ValueError("unsupported dtype (objects forbidden)")
    fmt, width = formats[h["descr"]]
    payload = blob[start:]
    if len(payload) != shape[0] * width:
        raise ValueError("invalid payload length")
    if fmt == "B":
        return payload
    return tuple(v[0] for v in struct.iter_unpack("<" + fmt, payload))


def cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def append_chain(chain, p, sign):
    while len(chain) > 1 and sign * cross(chain[-2], chain[-1], p) <= 0:
        chain.pop()
    chain.append(p)


def hull(points):
    """Input lexicographically sorted by (-FP,FN); preserve cut indices."""
    lower, upper = [], []
    for p in points:
        append_chain(lower, p, 1)
        append_chain(upper, p, -1)
    return lower[:-1] + upper[:0:-1] if len(lower) > 1 else lower


def projection(polygon, box):
    """Separating-axis certificate, or None for intersecting closed polygons."""
    axes = [(1, 0), (0, 1)]
    for a, b in zip(polygon, polygon[1:]+polygon[:1]):
        dx, dy = b[0]-a[0], b[1]-a[1]
        if dx or dy:
            axes.append((-dy, dx))
    for nx, ny in axes:
        hp = [nx*p[0]+ny*p[1] for p in polygon]
        bp = [nx*x+ny*y for x in (box[0], box[1]) for y in (box[2], box[3])]
        if max(hp) < min(bp) or max(bp) < min(hp):
            return dict(normal=[nx, ny], hull=[min(hp), max(hp)],
                        rectangle=[min(bp), max(bp)],
                        gap=max(min(bp)-max(hp), min(hp)-max(bp)))
    return None


def intersection(polygon, box):
    """Clip carrying convex weights; return replayable mixture or separation."""
    separation = projection(polygon, box)
    if separation:
        return None, separation
    vertices = [(float(p[0]), float(p[1]), {i: 1.0}) for i, p in enumerate(polygon)]
    for axis, bound, sign in ((0, box[0], 1), (0, box[1], -1),
                              (1, box[2], 1), (1, box[3], -1)):
        out = []
        for a, b in zip(vertices, vertices[1:]+vertices[:1]):
            da, db = sign*(a[axis]-bound), sign*(b[axis]-bound)
            if da >= 0:
                out.append(a)
            if (da < 0 <= db) or (db < 0 <= da):
                t = da / (da-db)
                weights = {i: (1-t)*a[2].get(i, 0)+t*b[2].get(i, 0)
                           for i in a[2].keys() | b[2].keys()}
                out.append((a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1]), weights))
        vertices = out
        if not vertices:
            raise ArithmeticError("SAT/clip inconsistency")
    weights = vertices[0][2]
    mix = [dict(cut=polygon[i][2], fp=-polygon[i][0], fn=polygon[i][1], weight=w)
           for i, w in sorted(weights.items()) if w > 0]
    return mix, None


def read_csv(path):
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def analyse(z, old, refs):
    key = old["variant"] + "_" + old["exposure_ms"]
    bits = npy(z.read(key+".npy"))
    ties = npy(z.read(key+"_ties.npy"))
    cuts = npy(z.read(key+"_cuts.npy"))
    n0, n1 = int(old["empty"]), int(old["occupied"])
    n = n0+n1
    if n != 160000 or len(bits)*8 != n or sum(b.bit_count() for b in bits) != n1:
        raise ValueError("rank denominators differ")
    if any(type(t) is not int or not 0 < t < n for t in ties) or tuple(sorted(set(ties))) != ties:
        raise ValueError("invalid tie barriers")
    if len(cuts) != 10 or cuts[4] != int(old["old_cut"]):
        raise ValueError("stored cut differs")
    if not cuts[5] <= float(old["old_threshold"]) < cuts[6]:
        raise ValueError("stored score bounds differ")
    target, scales, intervals = [], [], []
    for kind, total in (("FP", n0), ("FN", n1)):
        ref = refs[old["method"], old["exposure_ms"], kind]
        scale = float(ref["pt_per_decade"])
        rate = 10**(-float(ref["y_pt"])/scale)
        if not math.isclose(rate, float(old["paper_"+kind.lower()]), rel_tol=1e-12):
            raise ValueError("reference changed")
        target.append(rate)
        scales.append(scale)
        intervals.append((total*rate*10**(-HALF/scale), total*rate*10**(HALF/scale)))
    forbidden = set(ties)
    lower, upper = [], []
    best = None
    deterministic = legal = 0
    fp, fn = n0, 0
    old_counts = None
    # Packed default np.packbits is big endian. No list of all 160001 points.
    for k in range(n+1):
        if k not in forbidden:
            legal += 1
            p = (-fp, fn, k)
            append_chain(lower, p, 1)
            append_chain(upper, p, -1)
            hit = all(lo <= count <= hi for count, (lo, hi) in zip((fp, fn), intervals))
            deterministic += hit
            # Evaluate logs only on legal cuts; match old minimax selection.
            d = max(abs(math.log10(c/(t*r)))*s if c else math.inf
                    for c, t, r, s in zip((fp, fn), (n0, n1), target, scales))
            if best is None or d < best[0]:
                best = (d, k, fp, fn)
            if k == int(old["old_cut"]):
                old_counts = fp, fn
        if k < n:
            y = (bits[k >> 3] >> (7-(k & 7))) & 1
            fn += y
            fp -= 1-y
    if old_counts is None or any(not math.isclose(c/t, float(old["old_"+kind]), abs_tol=1e-15)
                               for c, t, kind in zip(old_counts, (n0, n1), ("fp", "fn"))):
        raise ValueError("old counts differ")
    if legal != int(old["valid_cuts"]) or bool(deterministic) != bool(int(old["bound_joint"])):
        raise ValueError("deterministic replay differs")
    if not math.isclose(best[0], float(old["bound_max_pt"]), abs_tol=1e-10):
        raise ValueError("minimax replay differs")
    polygon = lower[:-1]+upper[:0:-1]
    box = (-intervals[0][1], -intervals[0][0], *intervals[1])
    mix, separation = intersection(polygon, box)
    if separation:
        # Publish the separating inequality in ordinary (FP,FN) coordinates.
        separation["normal"][0] *= -1
    if mix:
        mfp = sum(p["fp"]*p["weight"] for p in mix)
        mfn = sum(p["fn"]*p["weight"] for p in mix)
        if not math.isclose(sum(p["weight"] for p in mix), 1, abs_tol=1e-12):
            raise ArithmeticError("mixture weights")
        # Roundoff only for certificate auditing; pass comes from closed clipping.
        if not all(lo-1e-8 <= c <= hi+1e-8 for c, (lo, hi) in zip((mfp, mfn), intervals)):
            raise ArithmeticError("mixture outside rectangle")
    else:
        mfp = mfn = None
    row = {k: old[k] for k in ("method", "variant", "exposure_ms", "old_threshold", "old_cut")}
    row.update(empty=n0, occupied=n1, valid_cuts=legal, hull_vertices=len(polygon),
               deterministic_cuts=deterministic, old_joint=int(old["old_joint"]),
               deterministic_joint=int(bool(deterministic)), mixture_joint=int(mix is not None),
               deterministic_cut=best[1], deterministic_max_pt=best[0],
               mixture_gain=int(mix is not None)-int(bool(deterministic)))
    for i, (kind, total) in enumerate((("fp", n0), ("fn", n1))):
        row["paper_"+kind] = target[i]
        row[kind+"_count_lower"], row[kind+"_count_upper"] = intervals[i]
        for name, count in (("old", old_counts[i]), ("deterministic", best[i+2]),
                            ("mixture", (mfp, mfn)[i])):
            value = count/total if count is not None else None
            row[name+"_"+kind] = value
            row[name+"_"+kind+"_delta"] = value-target[i] if value is not None else None
    row["certificate"] = json.dumps(dict(mixture=mix, separation=separation),
                                     separators=(",", ":"), allow_nan=False)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    previous = read_csv(PREVIOUS/"comparison.csv")
    refs = {(r["method"], r["exposure_ms"], r["kind"]): r for r in read_csv(REFERENCE)}
    if len(previous) != 72 or len({(r["variant"], r["exposure_ms"]) for r in previous}) != 72:
        raise ValueError("expected 72 unique groups")
    with zipfile.ZipFile(PREVIOUS/"ranks.npz") as z:
        rows = [analyse(z, r, refs) for r in previous]
    summary = dict(paper_reproduced=False, paper="https://arxiv.org/pdf/2409.16856v1#page=8",
                   groups=len(rows), half_width_pt=HALF,
                   scope="fixed-score label-independent threshold distributions; post-hoc expected rates",
                   old_joint=sum(r["old_joint"] for r in rows),
                   deterministic_joint=sum(r["deterministic_joint"] for r in rows),
                   mixture_joint=sum(r["mixture_joint"] for r in rows),
                   legal_cuts=sum(r["valid_cuts"] for r in rows))
    if (summary["old_joint"], summary["deterministic_joint"], summary["legal_cuts"]) != (2, 16, 11520072):
        raise ValueError("previous report totals differ")
    summary["mixture_gain"] = summary["mixture_joint"]-summary["deterministic_joint"]
    summary["by_variant"] = {
        v: {name: sum(r[name] for r in rows if r["variant"] == v)
            for name in ("old_joint", "deterministic_joint", "mixture_joint")}
        for v in sorted({r["variant"] for r in rows})}
    summary["inputs"] = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in (PREVIOUS/"ranks.npz", PREVIOUS/"comparison.csv", REFERENCE)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.with_name("comparison.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    args.output.write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n", encoding="utf8")
    print(json.dumps(summary, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
