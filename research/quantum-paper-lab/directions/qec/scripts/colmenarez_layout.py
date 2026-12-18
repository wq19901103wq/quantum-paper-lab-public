"""Paired rotated/unrotated layout differences for fixed Colmenarez |+> counts."""

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXACT = ROOT / "results/colmenarez-exact-20261217/comparison.csv"
S4 = ROOT / "results/colmenarez-mirror-20261215/s4.csv"
PLUS = ROOT / "results/colmenarez-plus-20261215/comparison.csv"
CALIBRATION_REL = 0.002
FIELDS = [
    "version",
    "scheme",
    "d",
    "index",
    "p",
    "paper_rotated",
    "paper_unrotated",
    "paper_difference_rotated_minus_unrotated",
    "local_rotated",
    "local_unrotated",
    "local_difference_rotated_minus_unrotated",
    "paper_order",
    "local_order",
    "comparison",
    "confirmed_reversal",
    "rotated_shots",
    "rotated_errors",
    "unrotated_shots",
    "unrotated_errors",
    "rotated_old_tolerance",
    "unrotated_old_tolerance",
    "rotated_calibration_allowance",
    "unrotated_calibration_allowance",
    "conservative_gap_allowance",
    "gap_residual",
    "original_gap_allowance",
    "outside_original",
]


def read(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def key(r):
    return r["layout"], r["scheme"], int(r["d"]), int(r["index"])


def readings():
    return unique_readings(read(S4))


def unique_readings(rows):
    vals = {}
    for r in rows:
        k = key(r)
        pair = (float(r["preprint"]), float(r["journal"]))
        if k in vals and vals[k] != pair:
            raise ValueError(f"conflicting repeated source-figure reading: {k}")
        vals[k] = pair
    return vals


def tolerance(q, h, n):
    return 3 * math.sqrt(h * h + q * (1 - q) / n) + 0.002 * q


def ordering(delta):
    return "rotated_lower" if delta < 0 else "unrotated_lower" if delta > 0 else "tie"


def compare():
    exact_rows = {key(r): r for r in read(EXACT)}
    s4 = readings()
    p_rows = {key(r): r for r in read(PLUS)}
    if len(exact_rows) != 362 or len(s4) != 362:
        raise ValueError(
            "fixed grid and source readings must each contain 362 unique keys"
        )
    if exact_rows.keys() != s4.keys() or len(p_rows) != 450:
        raise ValueError("unaligned input grids")
    rows = []
    missing = {"rotated": 0, "unrotated": 0, "pair": 0}
    missing["conditions"] = []
    for layout, scheme, d, i in sorted(p_rows):
        if layout != "rotated":
            continue
        rk, uk = ("rotated", scheme, d, i), ("unrotated", scheme, d, i)
        a, b, pa, pb = (
            exact_rows.get(rk),
            exact_rows.get(uk),
            p_rows.get(rk),
            p_rows.get(uk),
        )
        if pa is None or pb is None or float(pa["p"]) != float(pb["p"]):
            raise ValueError(f"missing or inconsistent grid point {(scheme, d, i)}")
        if not a or not b:
            missing["conditions"].append(
                dict(
                    scheme=scheme,
                    d=d,
                    index=i,
                    p=float(pa["p"]),
                    missing=[k[0] for k in (rk, uk) if k not in exact_rows],
                )
            )
        if a is None:
            missing["rotated"] += 1
        if b is None:
            missing["unrotated"] += 1
        if not all((a, b, pa, pb)):
            missing["pair"] += 1
            continue
        p = float(pa["p"])
        for src, ref in ((a, pa), (b, pb)):
            if float(ref["figure"]) != s4[key(src)][0] or int(
                src["local_grid_shots"]
            ) != 2 * int(ref["shots"]):
                raise ValueError("source mismatch")
        for version, vi in (("preprint_fig5", 0), ("journal_s4", 1)):
            q1, q2 = s4[rk][vi], s4[uk][vi]
            n1, n2 = int(a["local_grid_shots"]), int(b["local_grid_shots"])
            x1, x2 = int(a["local_grid_errors"]), int(b["local_grid_errors"])
            l1, l2 = x1 / n1, x2 / n2
            h1, h2 = float(pa["half_bar"]), float(pb["half_bar"])
            t1, t2 = tolerance(q1, h1, n1), tolerance(q2, h2, n2)
            original = tolerance(s4[rk][0], h1, n1) + tolerance(s4[uk][0], h2, n2)
            c1, c2 = CALIBRATION_REL * q1, CALIBRATION_REL * q2
            allowance = t1 + t2 + c1 + c2
            paper_gap, local_gap = q1 - q2, l1 - l2
            residual = local_gap - paper_gap
            po, lo = ordering(paper_gap), ordering(local_gap)
            comp = (
                "tie"
                if po == "tie" or lo == "tie"
                else "same"
                if po == lo
                else "opposite"
            )
            rows.append(
                dict(
                    version=version,
                    scheme=scheme,
                    d=d,
                    index=i,
                    p=p,
                    paper_rotated=q1,
                    paper_unrotated=q2,
                    paper_difference_rotated_minus_unrotated=paper_gap,
                    local_rotated=l1,
                    local_unrotated=l2,
                    local_difference_rotated_minus_unrotated=local_gap,
                    paper_order=po,
                    local_order=lo,
                    comparison=comp,
                    confirmed_reversal=comp == "opposite" and abs(residual) > allowance,
                    rotated_shots=n1,
                    rotated_errors=x1,
                    unrotated_shots=n2,
                    unrotated_errors=x2,
                    rotated_old_tolerance=t1,
                    unrotated_old_tolerance=t2,
                    rotated_calibration_allowance=c1,
                    unrotated_calibration_allowance=c2,
                    conservative_gap_allowance=allowance,
                    gap_residual=residual,
                    original_gap_allowance=original,
                    outside_original=abs(residual) > original,
                )
            )
    return rows, missing


def summarize(rows):
    out = {}
    for version in ("preprint_fig5", "journal_s4"):
        group = [r for r in rows if r["version"] == version]
        reversals = [r for r in group if r["comparison"] == "opposite"]
        confirmed = [r for r in reversals if r["confirmed_reversal"]]
        worst = max(group, key=lambda r: abs(r["gap_residual"])) if group else None
        out[version] = {
            "paired_rows": len(group),
            "outside_original": sum(r["outside_original"] for r in group),
            "reversed_outside_original": sum(r["outside_original"] for r in reversals),
            "same_order": sum(r["comparison"] == "same" for r in group),
            "opposite_order": len(reversals),
            "ties": sum(r["comparison"] == "tie" for r in group),
            "reversals_confirmed_after_calibration_and_conservative_allowance": len(
                confirmed
            ),
            "worst_absolute_gap_residual": worst,
        }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    out = Path(ap.parse_args().output)
    rows, missing = compare()
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    metrics = {
        "paper_id": "arxiv:2601.05113",
        "scope": "same scheme, code distance and physical error rate; paired rotated/unrotated logical-plus layout differences",
        "inputs": [str(p.relative_to(ROOT)) for p in (EXACT, S4, PLUS)],
        "paired_groups": len(rows) // 2,
        "rows_by_version": len(rows),
        "missing": missing,
        "fixed_two_batch_only": True,
        "selected_followups_included": False,
        "calibration_relative_allowance": CALIBRATION_REL,
        "comparison_rule": "direction of (rotated rate - unrotated rate); robust reversal requires opposite directions and absolute local-minus-paper gap residual greater than the sum of both old pointwise tolerances and both 0.2% reading allowances",
        "summaries": summarize(rows),
        "rows_file": "comparison.csv",
        "paper_reproduced": False,
    }
    out.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"wrote {out} and {out.with_name('comparison.csv')} ({len(rows)} version-pairs)"
    )


if __name__ == "__main__":
    main()
