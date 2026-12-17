"""Adjacent-distance suppression comparison for Colmenarez logical |+> data."""

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXACT = ROOT / "results/colmenarez-exact-20261217/comparison.csv"
S4 = ROOT / "results/colmenarez-mirror-20261215/s4.csv"
PLUS = ROOT / "results/colmenarez-plus-20261215/comparison.csv"
FIELDS = [
    "version",
    "layout",
    "scheme",
    "index",
    "p",
    "d_small",
    "d_large",
    "paper_small",
    "paper_large",
    "paper_ratio",
    "local_small_errors",
    "local_small_shots",
    "local_large_errors",
    "local_large_shots",
    "local_small",
    "local_large",
    "local_ratio",
    "paper_log_ratio",
    "local_log_ratio",
    "log_difference",
    "direction",
]


def read(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def key(row):
    return row["layout"], row["scheme"], int(row["d"]), int(row["index"])


def unique_readings(rows):
    result = {}
    for r in rows:
        k = key(r)
        pair = (float(r["preprint"]), float(r["journal"]))
        if result.setdefault(k, pair) != pair:
            raise ValueError("conflicting duplicated marker")
    return result


def close_pairs():
    exact = {key(r): r for r in read(EXACT)}
    s4 = unique_readings(read(S4))
    if s4.keys() != exact.keys() or len(exact) != 362:
        raise ValueError("version key mismatch")
    for k, r in exact.items():
        if float(r["paper_rate"]) != s4[k][0] or float(r["local_grid_rate"]) != int(
            r["local_grid_errors"]
        ) / int(r["local_grid_shots"]):
            raise ValueError("inconsistent grid counts or preprint reading")
    plus = {key(r): r for r in read(PLUS)}
    out = []
    for (layout, scheme, d, index), a in sorted(exact.items()):
        if d not in (3, 5, 7, 9):
            continue
        k2 = layout, scheme, d + 2, index
        b, p1, p2, j1, j2 = (
            exact.get(k2),
            plus.get((layout, scheme, d, index)),
            plus.get(k2),
            s4.get((layout, scheme, d, index)),
            s4.get(k2),
        )
        if not all((b, p1, p2, j1, j2)):
            continue
        p = float(p1["p"])
        if float(p2["p"]) != p:
            raise ValueError(f"p mismatch for {(layout, scheme, d, index)}")
        for version, low_paper, high_paper in (
            ("preprint_fig5", j1[0], j2[0]),
            ("journal_s4", j1[1], j2[1]),
        ):
            local_lo, local_hi = (
                float(a["local_grid_rate"]),
                float(b["local_grid_rate"]),
            )
            ratio = low_paper / high_paper if high_paper else None
            local_ratio = local_lo / local_hi if local_hi else None
            lp = math.log(ratio) if ratio and ratio > 0 else None
            ll = math.log(local_ratio) if local_ratio and local_ratio > 0 else None
            direction = (
                "invalid"
                if lp is None or ll is None
                else "tie"
                if lp == 0 or ll == 0
                else "same"
                if (lp > 0) == (ll > 0)
                else "opposite"
            )
            out.append(
                dict(
                    version=version,
                    layout=layout,
                    scheme=scheme,
                    index=index,
                    p=p,
                    d_small=d,
                    d_large=d + 2,
                    paper_small=low_paper,
                    paper_large=high_paper,
                    paper_ratio=ratio,
                    local_small_errors=int(a["local_grid_errors"]),
                    local_small_shots=int(a["local_grid_shots"]),
                    local_large_errors=int(b["local_grid_errors"]),
                    local_large_shots=int(b["local_grid_shots"]),
                    local_small=local_lo,
                    local_large=local_hi,
                    local_ratio=local_ratio,
                    paper_log_ratio=lp,
                    local_log_ratio=ll,
                    log_difference=(ll - lp)
                    if ll is not None and lp is not None
                    else None,
                    direction=direction,
                )
            )
    return out


def summarize(rows):
    result = {}
    for version in ("preprint_fig5", "journal_s4"):
        rs = [r for r in rows if r["version"] == version]
        valid = [r for r in rs if r["log_difference"] is not None]
        maximum = max(valid, key=lambda r: abs(r["log_difference"])) if valid else None
        result[version] = {
            "pairs": len(rs),
            "valid_log_pairs": len(valid),
            "same_direction": sum(r["direction"] == "same" for r in rs),
            "tied": sum(r["direction"] == "tie" for r in rs),
            "opposite": sum(r["direction"] == "opposite" for r in rs),
            "invalid_log": sum(r["direction"] == "invalid" for r in rs),
            "maximum_absolute_log_difference": maximum,
        }
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    output = Path(ap.parse_args().output)
    rows = close_pairs()
    metrics = {
        "paper_id": "arxiv:2601.05113",
        "scope": "logical-plus adjacent d,d+2 distance effect; descriptive only",
        "inputs": [str(p.relative_to(ROOT)) for p in (EXACT, S4, PLUS)],
        "prior_context": {
            "pointwise": "360/362 on fixed grid, 361/362 only after selected follow-up",
            "unique_local_outlier": "rotated ME d=11 index=5; 27/10000000 in fixed grid; selected follow-up excluded",
        },
        "summaries": summarize(rows),
        "paper_reproduced": False,
        "ratio_tolerance": None,
        "rows_file": output.with_name("comparison.csv").name,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(
        f"wrote {output} and {output.with_name('comparison.csv')} ({len(rows)} version-pairs)"
    )


if __name__ == "__main__":
    main()
