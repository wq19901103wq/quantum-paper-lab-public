"""Reconcile two printed threshold tables and check the claimed gain."""

import argparse
import csv
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import re
import tarfile

import shor_smolin as model
import shor_tail as cert

RESULTS = Path(__file__).resolve().parents[1] / "results"
HERE = RESULTS / "shor-common-roots-20261218"
FILES = (
    ("ssd.tex", "sschart.eps"),
    ("sse.tex", "sschart.eps"),
    ("ss10.tex", "sschart.ps"),
)


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def source_info(archives):
    info = []
    for path, (tex, ps) in zip(archives, FILES, strict=True):
        with tarfile.open(path) as src:
            text = src.extractfile(tex).read()
            image = src.extractfile(ps).read()
        table = text.split(b"1&.8107", 1)[1].split(b"\\end{tabular}")[0]
        pairs = re.findall(rb"(\d+)&(\.\d+)", b"1&.8107" + table)
        if sorted(int(k) for k, _ in pairs) != list(range(1, 15)):
            raise ValueError("incomplete table")
        lines = image.splitlines(keepends=True)
        if lines[104].strip() != b"891 19087 M" or lines[4972].strip() != b"SM":
            raise ValueError("unexpected plot boundaries")
        info.append(
            dict(
                source=tex,
                tex_sha256=sha(text),
                figure_sha256=sha(image),
                lines_105_to_4973_sha256=sha(b"".join(lines[104:4973])),
                thresholds=[
                    "0" + v.decode()
                    for _, v in sorted(pairs, key=lambda pair: int(pair[0]))
                ],
            )
        )
    return info


def gaps(first, second):
    # Half a printed unit on each side. Operate on exact decimal inputs.
    return max(F(0), abs(first - second) - F(55, 10**6))


def rate_interval(k, f):
    low, high = cert._sign_interval(k, f)
    return dict(
        k=k,
        f=str(float(f)),
        lower_scaled=str((-high) // k),
        upper_scaled=str(-(low // k)),
        rate=model.yield_rate(k, float(f)),
        positive=high < 0 if low > 0 or high < 0 else None,
    )


def compare(info):
    v1, v2, later = [r["thresholds"] for r in info]
    if v1 != v2 or [float(t) for t in v2] != [t for _, t in model.TABLE_II]:
        raise ValueError("unexpected version")
    with (RESULTS / "cat-capacity-20261214/reference.csv").open() as fp:
        ref = {r["method"]: r["paper"] for r in csv.DictReader(fp)}
    radius = F(1, 10**12)
    rows = []
    for k, (p, q) in enumerate(zip(v2, later, strict=True), 1):
        if F(q) != F(ref[f"cat_{k}"]):
            raise ValueError("cat threshold transcription")
        root = F(str(model.threshold(k)))
        cert._strict_crossing(k, root, radius)
        a, b = root - F(p), root - F(q)
        if abs(abs(a) - F(1, 20000)) <= radius or abs(abs(b) - F(1, 200000)) <= radius:
            raise ArithmeticError("unresolved rounding")
        rows.append(
            dict(
                k=k,
                shor=p,
                later=q,
                root=float(root),
                delta_shor=float(a),
                delta_later=float(b),
                within_shor=abs(a) < F(1, 20000),
                within_later=abs(b) < F(1, 200000),
                minimum_gap=float(gaps(F(p), F(q))),
            )
        )
    base, best = rows[0]["root"], rows[4]["root"]
    diff = 100 * (base - best)
    if rows[4]["k"] != min(rows, key=lambda r: r["root"])["k"]:
        raise ArithmeticError("k=5 no longer optimum")
    return dict(
        rows=rows,
        root_radius=float(radius),
        best_k=min(rows, key=lambda r: r["root"])["k"],
        paper_gain=0.1,
        absolute_pp=diff,
        relative_pct=diff / base,
        absolute_delta_pp=diff - 0.1,
        relative_delta_pp=diff / base - 0.1,
        scale_digits=cert.SCALE_DIGITS,
        rates=[
            rate_interval(k, F(f))
            for f in ("0.8096", "0.8100", "0.8107")
            for k in (1, 5)
        ],
        same_plot_commands=len({r["lines_105_to_4973_sha256"] for r in info}) == 1,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, nargs=3)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    info = json.loads((HERE / "sources.json").read_text())
    if args.archives and source_info(args.archives) != info:
        raise ValueError("source does not match record")
    result = compare(info)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=result["rows"][0], lineterminator="\n")
        w.writeheader()
        w.writerows(result["rows"])
