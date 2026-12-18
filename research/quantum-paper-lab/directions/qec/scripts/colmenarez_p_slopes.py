import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = {
    "preprint": ROOT / "results/colmenarez-plus-20261215/comparison.csv",
    "journal": ROOT / "results/colmenarez-mirror-20261215/s4.csv",
}
LOCAL = ROOT / "results/colmenarez-exact-20261217/comparison.csv"
FIELDS = "version,layout,scheme,d,index0,index1,p0,p1,rate0,rate1,local_shots0,local_errors0,local_rate0,local_shots1,local_errors1,local_rate1,slope,power_reference,paired_delta,difference,abs_deviation,direction,low_noise_pair,local_slope,local_difference,local_abs_deviation".split(
    ","
)


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def key(r):
    return r["layout"], r["scheme"], int(r["d"]), int(r["index"])


def val(row, field):
    try:
        x = float(row[field])
        return x if math.isfinite(x) else None
    except (KeyError, TypeError, ValueError):
        return None


def analyse(version, paper, local, pgrid):
    pmap, lmap = {}, {key(r): r for r in local}
    rf = "figure" if version == "preprint" else "journal"
    for r in paper:
        k = key(r)
        if k in pmap and val(pmap[k], rf) != val(r, rf):
            raise ValueError("Conflicting repeated marker")
        pmap[k] = r
    if len(lmap) != len(local):
        raise ValueError("Duplicate local grid point")
    rows, groups = [], {}
    for layout in ("rotated", "unrotated"):
        for scheme in ("ME", "UE", "UEA"):
            for d in (3, 5, 7, 9, 11):
                start = len(rows)
                for i in range(14):
                    a, b = (layout, scheme, d, i), (layout, scheme, d, i + 1)
                    x, y, lx, ly = pmap.get(a), pmap.get(b), lmap.get(a), lmap.get(b)
                    p0, p1 = pgrid.get(a), pgrid.get(b)

                    r0, r1 = val(x, rf), val(y, rf)
                    slope = (
                        math.log(r1 / r0) / math.log(p1 / p0)
                        if all(z is not None and z > 0 for z in (p0, p1, r0, r1))
                        and p0 != p1
                        else None
                    )
                    n0, e0 = val(lx, "local_grid_shots"), val(lx, "local_grid_errors")
                    n1, e1 = val(ly, "local_grid_shots"), val(ly, "local_grid_errors")
                    q0 = e0 / n0 if n0 and e0 is not None else None
                    q1 = e1 / n1 if n1 and e1 is not None else None
                    local_slope = (
                        math.log(q1 / q0) / math.log(p1 / p0)
                        if all(z is not None and z > 0 for z in (p0, p1, q0, q1))
                        and p0 != p1
                        else None
                    )
                    ref = (d + 1) / 2
                    rows.append(
                        dict(
                            version=version,
                            layout=layout,
                            scheme=scheme,
                            d=d,
                            index0=i,
                            index1=i + 1,
                            p0=p0,
                            p1=p1,
                            rate0=r0,
                            rate1=r1,
                            local_shots0=n0,
                            local_errors0=e0,
                            local_rate0=q0,
                            local_shots1=n1,
                            local_errors1=e1,
                            local_rate1=q1,
                            slope=slope,
                            power_reference=ref,
                            paired_delta=local_slope - slope
                            if local_slope is not None and slope is not None
                            else None,
                            difference=slope - ref if slope is not None else None,
                            abs_deviation=abs(slope - ref)
                            if slope is not None
                            else None,
                            direction="up"
                            if slope and slope > 0
                            else "down"
                            if slope is not None and slope < 0
                            else "flat"
                            if slope is not None
                            else "unavailable",
                            low_noise_pair=False,
                            local_slope=local_slope,
                            local_difference=local_slope - ref
                            if local_slope is not None
                            else None,
                            local_abs_deviation=abs(local_slope - ref)
                            if local_slope is not None
                            else None,
                        )
                    )
                group = rows[start:]
                valid = [r for r in group if r["slope"] is not None]
                if valid:
                    low = min(valid, key=lambda r: r["p0"])
                    low["low_noise_pair"] = True
                worst = max(valid, key=lambda r: r["abs_deviation"]) if valid else None
                local_valid = [r for r in group if r["local_slope"] is not None]
                local_worst = (
                    max(local_valid, key=lambda r: r["local_abs_deviation"])
                    if local_valid
                    else None
                )
                groups[f"{layout}/{scheme}/d{d}"] = {
                    "complete_pairs": len(valid),
                    "possible_pairs": 14,
                    "direction": {
                        v: sum(r["direction"] == v for r in group)
                        for v in ("up", "down", "flat", "unavailable")
                    },
                    "low_noise_pair": (
                        {
                            "indices": [low["index0"], low["index1"]],
                            "p": [low["p0"], low["p1"]],
                            "slope": low["slope"],
                        }
                        if valid
                        else None
                    ),
                    "maximum_absolute_deviation": (
                        {
                            k: worst[k]
                            for k in (
                                "abs_deviation",
                                "slope",
                                "power_reference",
                                "index0",
                                "index1",
                                "p0",
                                "p1",
                            )
                        }
                        if worst
                        else None
                    ),
                    "local_complete_pairs": len(local_valid),
                    "local_maximum_absolute_deviation": (
                        {
                            k: local_worst[k]
                            for k in (
                                "local_abs_deviation",
                                "local_slope",
                                "power_reference",
                                "index0",
                                "index1",
                                "p0",
                                "p1",
                            )
                        }
                        if local_worst
                        else None
                    ),
                }
    return rows, groups


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    out = Path(ap.parse_args().output)
    local = read(LOCAL)
    allrows = []
    versions = {}
    pmap = {key(r): val(r, "p") for r in read(FILES["preprint"])}
    if len(pmap) != 450 or len(local) != 362:
        raise ValueError("expected 450 settings and 362 matched measurements")
    for name, path in FILES.items():
        rows, groups = analyse(name, read(path), local, pmap)
        allrows.extend(rows)
        valid = [r for r in rows if r["slope"] is not None]
        if any((r["slope"] is None) != (r["local_slope"] is None) for r in rows):
            raise ValueError("unexpected unmatched local slope")
        versions[name] = {
            "possible_pairs": len(rows),
            "worst_difference": max(valid, key=lambda r: abs(r["paired_delta"])),
            "mean_absolute_difference": sum(abs(r["paired_delta"]) for r in valid)
            / len(valid),
            "complete_pairs": len(valid),
            "groups": groups,
            "direction": {
                v: sum(r["direction"] == v for r in rows)
                for v in ("up", "down", "flat", "unavailable")
            },
            "maximum_absolute_deviation": max(
                (r["abs_deviation"] for r in valid), default=None
            ),
            "local_complete_pairs": sum(r["local_slope"] is not None for r in rows),
            "local_maximum_absolute_deviation": max(
                (
                    r["local_abs_deviation"]
                    for r in rows
                    if r["local_slope"] is not None
                ),
                default=None,
            ),
        }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(
            {
                "metric": "adjacent-index log(pL) versus log(p) slope",
                "reference": "local diagnostic (d+1)/2",
                "versions": versions,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )
    with out.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(allrows)


if __name__ == "__main__":
    main()
