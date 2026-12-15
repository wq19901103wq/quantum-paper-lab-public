"""Compare TCd3 inference with the two S1 series and the three entries of Table 1."""
import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/"results/graphqec-color-20261216"
METHODS = ("GraphQEC", "BPOSD", "ConcatMatching")


def rate(q):
    if not 0 <= q < .5:
        raise ValueError(q)
    return (1-(1-2*q)**(1/3))/2


def estimate(row):
    n = row["shots"]
    q = row["errors"]/n
    return rate(q), math.sqrt(q*(1-q)/(n-1)) / (3*(1-2*q)**(2/3))


def compare(data=DATA):
    raw = json.loads((data/"counts.json").read_text())
    exact = {r["p"]: r for r in json.loads((data/"exact.json").read_text())}
    with (data/"s1.csv").open() as f:
        marks = list(csv.DictReader(f))
    markers = {(m["method"], round(float(m["p"]), 4)): m for m in marks}
    with (ROOT/"references/graphqec-table1.csv").open() as f:
        tab = {x["decoder"]: x for x in csv.DictReader(f) if x["profile"] == "[[7,1,3]]"}
    keys = [(method, i/2000) for method in METHODS for i in range(2, 16)]
    if ([(r["method"], r["p"]) for r in raw["rows"]] != keys or len(exact) != 14
            or len(markers) != 28 or len(marks) != 28):
        raise ValueError("incomplete grid or duplicate point")
    rows = []
    for raw_row in raw["rows"]:
        m, p = raw_row["method"], raw_row["p"]
        ref, v2 = raw_row["original"], raw_row["v2"]
        if raw_row["shots"] != ref["shots"] or raw_row["checked"] != 1000:
            raise ValueError("budget or direct check")
        x, sx = estimate(raw_row)
        y, sy = estimate(ref)
        limit = 3*math.hypot(sx, sy)
        delta = x-y
        status = "within" if abs(delta) < limit else "outside" if abs(delta) > limit else "tie"
        center = float(tab[m]["mean"]) if p == .005 else None
        if center is not None and (int(tab[m]["errors"]), int(tab[m]["shots"])) != (ref["errors"], ref["shots"]):
            raise ValueError("Table 1 reference changed")
        r = dict(method=m, p=p, shots=ref["shots"], author_errors=ref["errors"],
                 errors=raw_row["errors"], reference=y, local=x, delta=delta,
                 tolerance=limit, z=delta*3/limit, status=status,
                 table1=center, table1_delta=x-center if center else None,
                 v2_shots=v2["shots"] if v2 else None,
                 v2_parity=estimate(v2)[0] if v2 else None)
        if m != "BPOSD":
            marker = markers[m, p]
            dx = math.log10(p/float(marker["p"]))*float(marker["x_pt_per_decade"])
            dy = math.log10(y/float(marker["per_round"]))*float(marker["y_pt_per_decade"])
            if not max(abs(dx), abs(dy)) < .02:
                raise ValueError(("wrong S1 source", m, p, dx, dy))
            r.update(s1=float(marker["per_round"]), dx_pt=dx, dy_pt=dy)
        else:
            e = exact[p]
            if (e["replay_sha256"] != raw_row["predictions_sha256"] or
                    abs(e["normalization"]-1) >= 1e-11 or e["mechanisms"] != e["distinct_masks"]):
                raise ValueError("full lookup check failed")
            t = rate(e["probability"])
            r.update(exact=t, z_local=(x-t)/sx, z_original=(y-t)/sy,
                     z_v2=(estimate(v2)[0]-t)/estimate(v2)[1] if v2 else None)
        rows.append(r)
    targets = {r["method"]: r for r in rows if r["table1"]}
    rank = lambda k: sorted(targets, key=lambda m: targets[m][k])
    bp = [r for r in rows if r["method"] == "BPOSD"]
    s1 = [r for r in rows if "s1" in r]
    summary = dict(shots=sum(r["shots"] for r in rows),
                   distinct_nn_decodes=sum(r["new"] for r in raw["rows"] if r["method"] == "GraphQEC"),
                   within=Counter(r["method"] for r in rows if r["status"] == "within"),
                   s1_within=sum(r["status"] == "within" for r in s1),
                   s1_max_pt=max(max(abs(r["dx_pt"]), abs(r["dy_pt"])) for r in s1),
                   table1_order_matches=rank("table1") == rank("local"),
                   table1_pass=rank("table1") == rank("local") and
                   all(r["status"] == "within" for r in targets.values()))
    for k in ("local", "original", "v2"):
        z = [r["z_"+k] for r in bp if r["z_"+k] is not None]
        summary[k+"_vs_exact"] = dict(points=len(z), within=sum(abs(x) < 3 for x in z),
                                        max_abs_z=max(map(abs, z)))
    alt = json.loads((data/"basis.json").read_text())
    zx = next(x for x in raw["rows"] if x["method"] == "ConcatMatching" and x["p"] == .005)
    if (alt["check_basis"] != "ZX" or alt["p"] != .005 or alt["shots"] != zx["shots"]
            or alt["input_sha256"] != zx["input_sha256"] or alt["dem_sha256"] != zx["dem_sha256"]):
        raise ValueError("unpaired basis comparison")
    ref = targets["BPOSD"]["reference"]
    val, err = estimate(alt)
    source = next(x for x in raw["rows"] if x["method"] == "BPOSD" and x["p"] == .005)
    summary["basis_diagnostic"] = dict(zx=val, delta=val-ref,
                                       z=(val-ref)/math.hypot(err, estimate(source["original"])[1]))
    return dict(paper_reproduced=False, scope="TCd3, d=3 only, released weights",
                summary=summary, rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--data", type=Path, default=DATA)
    args = parser.parse_args()
    result = compare(args.data)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        fields = dict.fromkeys(k for r in result["rows"] for k in r)
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(result["rows"])
    print(result["summary"])


if __name__ == "__main__":
    main()
