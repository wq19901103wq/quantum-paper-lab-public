"""Offline paired Z/X comparison; standard library only, no new sampling."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUTS = {
    "z": "colmenarez-fig5-20261213/comparison.csv",
    "x": "colmenarez-slice-20261215/full/comparison.csv",
    "bridge": "colmenarez-bridge-20261215/comparison.csv",
}


def key(row):
    return row["layout"], row["scheme"], int(row["d"]), int(row["index"])


def number(row, field):
    value = row.get(field, "")
    return None if value == "" else float(value)


def difference(a, b):
    return None if a is None or b is None else a - b


def indexed(rows):
    result = {}
    for row in rows:
        k = key(row)
        if k in result:
            raise ValueError("duplicate condition: " + str(k))
        result[k] = row
    return result


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def validate(row):
    n, e = int(row["shots"]), int(row["errors"])
    if n <= 0 or not 0 <= e <= n:
        raise ValueError("invalid counts")
    if not math.isclose(float(row["pL"]), e / n, abs_tol=1e-15):
        raise ValueError("count/probability mismatch")
    q, h, t = (number(row, f) for f in ("figure", "half_bar", "limit"))
    if q is None:
        if t is not None:
            raise ValueError("missing figure with tolerance")
        return
    expected = 3 * math.sqrt(h*h + q*(1-q)/n) + .002*q
    if not math.isclose(t, expected, rel_tol=1e-10, abs_tol=1e-15):
        raise ValueError("changed original tolerance")
    delta = float(row["pL"]) - q
    if not math.isclose(float(row["delta"]), delta, abs_tol=1e-15):
        raise ValueError("changed residual")
    if int(row["outside"]) != int(abs(delta) > t):
        raise ValueError("changed classification")


def analyze(directory=ROOT / "results"):
    paths = {name: directory / path for name, path in INPUTS.items()}
    z = indexed(read(paths["z"]))
    x_all = read(paths["x"])
    x = indexed([r for r in x_all if r["sample"] == "combined"])
    if set(z) != set(x) or len(z) != 450:
        raise ValueError("expected complete paired 450-condition grid")
    bridge = {}
    for r in read(paths["bridge"]):
        k = ("rotated", "UEA", int(r["d"]), int(r["index"]))
        if k in bridge:
            raise ValueError("duplicate bridge condition")
        bridge[k] = r
    expected_bridge = {k for k in z if k[:2] == ("rotated", "UEA")}
    if set(bridge) != expected_bridge:
        raise ValueError("expected all 75 bridge conditions")
    rows = []
    for k in sorted(z):
        a, b = z[k], x[k]
        validate(a)
        validate(b)
        if float(a["p"]) != float(b["p"]):
            raise ValueError("different physical error axes")
        out = dict(zip(("layout", "scheme", "d", "index"), k))
        out["p"] = float(a["p"])
        for basis, source in (("z", a), ("x", b)):
            for field in ("shots", "errors"):
                out[basis + "_" + field] = int(source[field])
            for field in ("pL", "figure", "half_bar", "limit", "delta", "lower95", "upper95"):
                out[basis + "_" + field] = number(source, field)
            out[basis + "_outside"] = (None if not source["outside"] else int(source["outside"]))
        out["z_journal"] = number(a, "journal")
        out["figure_x_minus_z"] = difference(out["x_figure"], out["z_figure"])
        out["recomputed_x_minus_z"] = out["x_pL"] - out["z_pL"]
        out["difference_residual"] = difference(out["recomputed_x_minus_z"], out["figure_x_minus_z"])
        out["bridge_extra_x"] = None
        out["bridge_delta_z"] = None
        out["bridge_limit_z"] = None
        out["bridge_outside_z"] = None
        out["bridge_extra_x_shots"] = None
        out["bridge_extra_x_errors"] = None
        if k in bridge:
            c = bridge[k]
            for target, source in (("original", "pL"), ("figure", "figure"), ("limit", "limit")):
                if number(c, target) != number(a, source):
                    raise ValueError("bridge/Z mismatch")
            if float(c["p"]) != out["p"]:
                raise ValueError("bridge physical error mismatch")
            out["bridge_extra_x"] = float(c["extra_x"])
            out["bridge_extra_x_shots"] = int(c["extra_x_shots"])
            out["bridge_extra_x_errors"] = int(c["extra_x_errors"])
            if out["bridge_extra_x"] != out["bridge_extra_x_errors"] / out["bridge_extra_x_shots"]:
                raise ValueError("bridge count mismatch")
            out["bridge_delta_z"] = difference(out["bridge_extra_x"], out["z_figure"])
            out["bridge_limit_z"] = out["z_limit"]
            out["bridge_outside_z"] = (None if out["z_figure"] is None else
                                       int(abs(out["bridge_delta_z"]) > out["z_limit"]))
        rows.append(out)
    rankings = []
    by_key = {key(r): r for r in rows}
    layouts = sorted({k[0] for k in by_key})
    for layout in layouts:
        for d in (3, 5, 7, 9, 11):
            for i in range(15):
                for low, high in (("UE", "ME"), ("ME", "UEA")):
                    left, right = (by_key[(layout, s, d, i)] for s in (low, high))
                    rank = dict(layout=layout, d=d, index=i, p=left["p"], low=low, high=high)
                    for basis in ("z", "x"):
                        rank[basis + "_figure_gap"] = difference(right[basis+"_figure"], left[basis+"_figure"])
                        rank[basis + "_recomputed_gap"] = right[basis+"_pL"] - left[basis+"_pL"]
                    rankings.append(rank)
    batch_rankings = {}
    for sample in ("old", "new", "combined"):
        batch = indexed([r for r in x_all if r["sample"] == sample])
        exceptions = []
        readable = same = 0
        for r in rankings:
            k0 = (r["layout"], r["low"], r["d"], r["index"])
            k1 = (r["layout"], r["high"], r["d"], r["index"])
            a, b = batch[k0], batch[k1]
            figure_gap = difference(number(b, "figure"), number(a, "figure"))
            gap = float(b["pL"]) - float(a["pL"])
            if figure_gap is not None:
                readable += 1
                same += int(gap * figure_gap > 0)
                if gap * figure_gap <= 0:
                    exceptions.append(dict(layout=r["layout"], d=r["d"], index=r["index"],
                                           p=r["p"], low=r["low"], high=r["high"],
                                           figure_gap=figure_gap, recomputed_gap=gap,
                                           low_errors=int(a["errors"]), high_errors=int(b["errors"])))
        batch_rankings[sample] = dict(readable=readable, same=same, exceptions=exceptions)
    summary = {}
    for basis in ("z", "x"):
        summary[basis] = dict(readable=sum(r[basis+"_figure"] is not None for r in rows),
                              outside=sum(r[basis+"_outside"] == 1 for r in rows),
                              missing=sum(r[basis+"_figure"] is None for r in rows))
    both = [r for r in rows if r["figure_x_minus_z"] is not None]
    diagnostic = [r for r in rows if r["bridge_delta_z"] is not None]
    metrics = dict(schema=1, new_shots=0, paired_conditions=len(rows),
                   sources={name: dict(path=INPUTS[name], sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                            for name, path in paths.items()},
                   summary=summary, paired_readable=len(both),
                   figure_x_minus_z_signs={s: sum((r["figure_x_minus_z"] > 0) - (r["figure_x_minus_z"] < 0) == v
                                                  for r in both) for s, v in (("positive", 1), ("zero", 0), ("negative", -1))},
                   bridge=dict(conditions=len(bridge), readable=len(diagnostic),
                               outside_z=sum(r["bridge_outside_z"] == 1 for r in diagnostic),
                               x_extra_noise_sampled=False),
                   rankings=rankings, x_batch_rankings=batch_rankings,
                   outside_points={basis: [r for r in rows if r[basis+"_outside"] == 1] for basis in ("z", "x")})
    return metrics, rows


def write(output, metrics, rows):
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    with (output.parent / "comparison.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    metrics, rows = analyze()
    write(args.output, metrics, rows)
    print(json.dumps({k: metrics[k] for k in ("paired_conditions", "paired_readable", "summary", "bridge")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
