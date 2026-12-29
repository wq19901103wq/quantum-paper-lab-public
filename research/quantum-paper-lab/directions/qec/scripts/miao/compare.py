"""Join vector readings and independent samples. Preserve all denominators."""

import csv
import hashlib
import json
import math
import sys
from pathlib import Path
from sim import REF

EXTERNAL = {"MS", "MS-OSD", "BP2", "NBP2"}


def estimate(row):
    if row["method"].startswith("w"):
        exact, degenerate = row["types"][:2]
        if not exact + degenerate:
            return None
        return degenerate / (exact + degenerate)
    return row["failures"] / row["frames"]


def diagnostic(row, paper):
    """Pointwise diagnostic, not a claim-level statistical test."""
    value = estimate(row)
    if value is None:
        return "no_success"
    if row["method"].startswith("w"):
        n = sum(row["types"][:2])
        z = 1.96
        center = (value + z * z / (2 * n)) / (1 + z * z / n)
        half = (
            z
            * math.sqrt(value * (1 - value) / n + z * z / (4 * n * n))
            / (1 + z * z / n)
        )
        ok = abs(center - paper) <= half + 0.001
    else:
        if row["failures"] != 300:
            return "short"
        se = math.sqrt((2 - paper - value) / 300)
        ok = abs(math.log(value / paper)) <= 1.96 * se + 0.005
    return "within" if ok else "outside"


def compare(records, path):
    rows = {(r["code"], r["method"], r["x"]): r for r in records}
    assert len(rows) == len(records)
    with REF.open() as ref, path.open("w", newline="") as output:
        out = csv.writer(output, lineterminator="\n")
        out.writerow(
            [
                "fig",
                "code",
                "method",
                "x",
                "paper",
                "measured",
                "difference",
                "numerator",
                "denominator",
                "diagnostic",
            ]
        )
        for f, c, m, x, y in list(csv.reader(ref))[1:]:
            key = c, ("w" if f == "10" else "") + m, float(x)
            if m in EXTERNAL:
                out.writerow([f, c, m, x, y, "", "", "", "", "cited_only"])
                continue
            row = rows[key]
            val = estimate(row)
            num, den = (
                (row["types"][1], sum(row["types"][:2]))
                if f == "10"
                else (row["failures"], row["frames"])
            )
            out.writerow(
                [
                    f,
                    c,
                    m,
                    x,
                    y,
                    "" if val is None else f"{val:.10g}",
                    "" if val is None else f"{val - float(y):.10g}",
                    num,
                    den,
                    diagnostic(row, float(y)),
                ]
            )


def collect(work, out):
    out.mkdir(parents=True, exist_ok=True)
    records = [
        json.loads(p.read_text()) for p in sorted((work / "data").glob("*.json"))
    ]
    assert len(records) == 485
    repeats = [
        json.loads((work / f"repeat{i}/result.json").read_text()) for i in (1, 2)
    ]
    fits = []
    with (out / "training.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            ["code", "iterations", "seed", "batch", "lr", "loss", "mean_min_iter"]
        )
        for offset, folder in enumerate([work, work / "repeat1", work / "repeat2"]):
            for path in sorted((folder / "fits").glob("*.csv")):
                code, L = path.stem.split("-")
                seed = 290000 + 100 * int(code[1:]) + int(L) + offset
                with path.open() as log:
                    history = list(csv.reader(log))[1:]
                assert len(history) == (2000 if L == "25" else 200)
                fits.append(
                    dict(
                        code=code,
                        iterations=int(L),
                        seed=seed,
                        batches=len(history),
                        weights_sha256=hashlib.sha256(
                            path.with_suffix(".bin").read_bytes()
                        ).hexdigest(),
                    )
                )
                w.writerows([[code, L, seed, *r] for r in history])
    assert len(fits) == 11
    data = dict(paper_reproduced=False, fits=fits, records=records, repeats=repeats)
    (out / "metrics.json").write_text(json.dumps(data, indent=1) + "\n")
    compare(records, out / "comparison.csv")


if __name__ == "__main__":
    source, dest = map(Path, sys.argv[1:])
    if source.is_file():
        compare(json.loads(source.read_text())["records"], dest)
    else:
        collect(source, dest)
