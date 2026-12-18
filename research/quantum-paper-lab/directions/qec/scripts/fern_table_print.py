"""Preserve all printed digits in Jesse Fern Tables III and IV."""

import argparse
import csv
from decimal import Decimal as D
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "results"
PRINT = ROOT / "fern-table-print-20261218/printed.csv"
FINITE = ROOT / "fern-table-joint-20261218/comparison.csv"
BASE = ROOT / "fern-unoptimized-20261217/comparison.csv"
BRACKETS = ROOT / "fern-steane-bits-20261217/metrics.json"


def read(path):
    with path.open(newline="", encoding="utf8") as f:
        return list(csv.DictReader(f))


def overlap(lo, hi, center, truncate):
    if truncate:
        return hi >= center and lo < center + D("0.0001")
    return hi >= center - D("0.00005") and lo <= center + D("0.00005")


def calculate():
    old = {(r["table"], r["level"], r["code"]): r for r in read(FINITE)}
    for r in read(BASE):
        code = "five-qubit" if r["code"] == "five" else r["code"]
        old[r["table"], "Unoptimized", code] = dict(
            printed=r["paper"],
            estimate_pct=r["calculated"],
            tolerance_pp=r["tolerance"],
            primary_pass=r["passed"],
        )
    brackets = json.loads(BRACKETS.read_text(), parse_float=D)["comparisons"]
    root = next(r for r in brackets if r["level"] == 3)
    rows = []
    for line in read(PRINT):
        for code in ("five-qubit", "steane"):
            table, level, printed = line["table"], line["level"], line[code]
            r = dict(table=table, level=level, code=code, printed=printed)
            rows.append(r)
            if level == "infinity":
                r.update(method="unresolved")
                continue
            k = table, level, code
            source = old.pop(k)
            prefix, _, suffix = printed.partition("(")
            ref = D(prefix)
            point = D(source["estimate_pct"])
            tol = D("0.0005" if suffix else "0.000000005")
            se = D(source.get("se_pp") or "0")
            delta = point - ref
            ok = abs(delta) <= tol and 3 * se <= tol
            if tol != D(source["tolerance_pp"]) or ok != (
                source["primary_pass"] == "True"
            ):
                raise ValueError(f"primary comparison changed at {k}")
            r.update(
                method="sampling"
                if se
                else "iteration"
                if level == "Unoptimized"
                else "deterministic",
                archived_label=source["printed"],
                estimate_pct=point,
                delta_pp=delta,
                tolerance_pp=tol,
                se_pp=se or None,
                budget=source.get("budget"),
                primary_pass=ok,
            )
            if not suffix:
                continue
            center = D(prefix + suffix.removesuffix(")"))
            if se:
                lo, hi = D(source["bonferroni_lo_pct"]), D(source["bonferroni_hi_pct"])
            elif k == ("IV", "3", "steane"):
                lo, hi = root["root_interval_percent"]
            else:
                raise ValueError(k)
            if not lo <= point <= hi:
                raise ValueError("point outside its interval")
            r.update(
                joined_pct=center,
                interval_low_pct=lo,
                interval_high_pct=hi,
                rounded_overlap=overlap(lo, hi, center, False),
                truncated_overlap=overlap(lo, hi, center, True),
            )
    if old or len(rows) != 40:
        raise ValueError("incomplete table")
    return rows


def summarize(rows):
    checked = [r for r in rows if "primary_pass" in r]
    digits = [r for r in checked if "joined_pct" in r]

    def stats(rs):
        return dict(count=len(rs), passed=sum(r["primary_pass"] for r in rs))

    return dict(
        paper_id="arxiv:quant-ph/0703258",
        paper_reproduced=False,
        printed_cells=len(rows),
        unresolved_limits=len(rows) - len(checked),
        all_compared=stats(checked),
        finite=stats([r for r in checked if r["level"].isdigit()]),
        unoptimized=stats([r for r in checked if r["level"] == "Unoptimized"]),
        sampled=stats([r for r in checked if r["method"] == "sampling"]),
        finite_parentheses=stats(digits),
        rounded_intersections=sum(r["rounded_overlap"] for r in digits),
        truncated_intersections=sum(r["truncated_overlap"] for r in digits),
        corrections=[
            {k: r[k] for k in ("table", "level", "code", "archived_label", "printed")}
            for r in checked
            if r["archived_label"] != r["printed"]
        ],
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True, type=Path)
    out = p.parse_args().output
    rows = calculate()
    out.parent.mkdir(exist_ok=True, parents=True)
    out.write_text(json.dumps(summarize(rows), indent=2) + "\n")
    with out.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=list(dict.fromkeys(k for r in rows for k in r)),
            lineterminator="\n",
        )
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
