"""Compare arXiv:1209.2426v1 Table I, Fig. 3 and Appendix B to simulation."""
import argparse
from collections import Counter
import csv
from decimal import Decimal
from hashlib import sha256
import json
import math
from pathlib import Path
import platform
import re
import tarfile

import matplotlib
from matplotlib.figure import Figure
import numpy as np

from bravyi_haah import optimize, protocols

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "results/bravyi-haah-20261214"
SOURCE = "https://arxiv.org/src/1209.2426v1"
DELTAS = list(range(3, 31))


def extract(source):
    """Keep trailing zeros to recover each individual printing tolerance."""
    with tarfile.open(source) as archive:
        tex = archive.extractfile("magic.tex").read().decode()
        eps = archive.extractfile("cost-delta.eps").read().decode("latin1")
    matrix = re.findall(r"^([01]{49}) ", tex, re.M)
    section = tex.split(r"\begin{tabular}")[1].split(r"\end{tabular}")[0]
    rows = re.findall(r"^ *(\d+) & (.+?) & ([\d.]+) & ([\d.]+) & ([\d.]+)", section, re.M)
    table = [[int(d), path.removeprefix(r"\text{").rstrip("}"), q, cost, base]
             for d, path, q, cost, base in rows]
    points = re.findall(r"^([\d.]+) ([\d.]+) m 0 0 rL s", eps, re.M)
    if len(matrix) != 13 or [r[0] for r in table] != DELTAS or len(points) != 56:
        raise ValueError("Expected v1 matrix, Table I and 56 point markers")
    return dict(source=SOURCE, sha256=sha256(source.read_bytes()).hexdigest(),
                matrix49=matrix, table=table, mek=points[:28], full=points[28:])


def channel_checks(channels, spectra):
    single = []
    for label, ch in channels.items():
        ps, q = ch.step(.01)
        single.append(dict(label=label, n=ch.n, k=ch.k, distance=ch.distance,
                           q_leading=ch.wrong[ch.distance], ps_linear=ch.accepted[1]-ch.n,
                           success=ps, error=q, cost=ch.n/(ps*ch.k)))
    for k in range(2, 41, 2):
        ch = channels[str(k)]
        # Some exponents coincide at k=2.
        even = Counter([0, 8] + [4+2*k]*6)
        extended = even + Counter([7, 7] + [3+2*k]*6)
        assert spectra[str(k)] == (even, extended)
        assert ch.distance == 2 and ch.wrong[2] == 3*k+1 and ch.accepted[:2] == [1, 0]
    code = channels["49"]
    assert spectra["49"][0] == {0: 1, 8: 32, 16: 442, 24: 6696, 32: 1021}
    assert code.distance == 5 and code.wrong[5] == 1411
    return single


def compare(ref):
    channels, spectra = protocols(ref["matrix49"])
    single = channel_checks(channels, spectra)
    base = {name: channels[name] for name in ("5", "15")}
    mek, mek_count = optimize(base)
    full, full_count = optimize(channels)
    table, points = [], []
    for i, (delta, paper_path, e, c, b) in enumerate(ref["table"]):
        cost, q, path = full[delta]
        row = dict(delta=delta, paper_path=paper_path, path=path, mek_path=mek[delta][2],
                   q=q, mek_q=mek[delta][1], saving=1-cost/mek[delta][0])
        ok = path == paper_path
        for name, printed, value in (("exponent", e, -math.log10(q)), ("cost", c, cost),
                                     ("mek", b, mek[delta][0])):
            tol = .5 * 10**Decimal(printed).as_tuple().exponent
            diff = value - float(printed)
            row.update({"paper_"+name: printed, name: value,
                        "diff_"+name: diff, "tol_"+name: tol})
            ok = ok and abs(diff) <= tol
        row["passed"] = bool(ok)
        table.append(row)
        for name, result in (("mek", mek), ("full", full)):
            px, py = map(float, ref[name][i])
            x = 50.940 + (206.107-50.940)*delta/30
            y = 111.847 - (111.847-30.622)*math.log10(result[delta][0])/3
            points.append(dict(series=name, delta=delta, paper_x=px, paper_y=py, x=x, y=y,
                               dx=x-px, dy=y-py, paper_cost=10**((111.847-py)/27.075),
                               cost=result[delta][0], passed=abs(x-px)<=.001 and abs(y-py)<=.0015))
    code = channels["49"]
    threshold = code.threshold()
    summary = dict(source=SOURCE, input_error=.01, max_rounds=5, targets=DELTAS,
                   sequences=dict(mek=mek_count, full=full_count),
                   table_rows_passed=sum(r["passed"] for r in table),
                   figure_points_passed=sum(r["passed"] for r in points),
                   max_abs_dx=max(abs(r["dx"]) for r in points),
                   max_abs_dy=max(abs(r["dy"]) for r in points),
                   tied=[r["delta"] for r in table if r["cost"] == r["mek"]],
                   ratio_at_delta12=mek[12][0]/full[12][0],
                   g_matrices=20, code49=dict(weights=dict(sorted(spectra["49"][0].items())),
                       distance=code.distance, leading=code.wrong[5], threshold=threshold,
                       threshold_diff=threshold-.1366,
                       selected=[d for d in full if "49" in full[d][2].split("-")]))
    summary["passed"] = (summary["sequences"] == dict(mek=62, full=6728903)
                         and summary["table_rows_passed"] == 28
                         and summary["figure_points_passed"] == 56
                         and abs(threshold-.1366) <= .00005 and not summary["code49"]["selected"])
    return summary, {"table.csv": table, "figure.csv": points, "single.csv": single}


def plot(points, path):
    fig = Figure(figsize=(9, 5.7), layout="constrained")
    main, residuals = fig.subplots(2, 1, height_ratios=(3, 1), sharex=True)
    for key, name, color, marker in (("mek", "15 and 5 only", "#a4531a", "o"),
                                     ("full", "All protocols", "#006884", "s")):
        rows = [r for r in points if r["series"] == key]
        x = [r["delta"] for r in rows]
        main.semilogy(x, [r["cost"] for r in rows], "-", label=name, color=color)
        main.scatter(x, [r["paper_cost"] for r in rows], marker=marker, s=33,
                     facecolors="none", edgecolors=color, zorder=3)
        residuals.scatter(x, [1e3*r["dy"] for r in rows], marker=marker,
                          facecolors="none", edgecolors=color)
    main.legend(frameon=False)
    main.set(ylabel="Mean input states per output", title="Bravyi & Haah, Fig. 3   /   "
             "Input error 1%   /   Lines: simulation   •   Markers: source EPS")
    for y in (-1.5, 1.5):
        residuals.axhline(y, color="0.4", linestyle="--", linewidth=.8)
    residuals.set(xlabel=r"Target exponent $\delta$  (error $\leq 10^{-\delta}$)",
                  ylabel=r"$10^3$ × EPS $\Delta y$", yticks=[-1.5, 0, 1.5],
                  ylim=(-1.8, 1.8), xticks=[3, 5, 10, 12, 15, 20, 25, 30])
    for ax in (main, residuals):
        ax.grid(alpha=.2)
        ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(path, dpi=165)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Optional v1 arXiv source tar")
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--output", type=Path, help="New metrics.json path")
    target.add_argument("--out", type=Path, help="New result directory")
    args = parser.parse_args()
    output = args.output or args.out / "metrics.json"
    folder = output.parent
    if output.name != "metrics.json":
        parser.error("--output must end in metrics.json")
    ref = extract(args.source) if args.source else json.loads((DATA / "reference.json").read_text())
    summary, files = compare(ref)
    folder.mkdir(parents=True, exist_ok=True)
    for name in (*files, "curves.png", "metrics.json", "run.json", "reference.json"):
        if (folder / name).exists():
            parser.error(f"Refusing to overwrite {name}")
    for name, rows in files.items():
        with (folder / name).open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot(files["figure.csv"], folder / "curves.png")
    run = dict(experiment=dict(id="qec-bravyi-haah", direction="qec",
                               script="scripts/bravyi_haah_compare.py"),
               status="passed" if summary["passed"] else "failed",
               exit_code=0 if summary["passed"] else 1,
               rerun_command=["python3", "scripts/bravyi_haah_compare.py", "--output", "rerun/metrics.json"],
               reference_origin=SOURCE if args.source else "reference.json",
               source_sha256=ref["sha256"],
               environment=dict(python=platform.python_version(), numpy=np.__version__,
                                matplotlib=matplotlib.__version__),
               adapter_sha256={name: sha256((HERE/name).read_bytes()).hexdigest()
                               for name in ("bravyi_haah.py", "bravyi_haah_compare.py", "bravyi_kitaev.py")})
    for name, data in (("reference", ref), ("metrics", summary), ("run", run)):
        (folder / f"{name}.json").write_text(json.dumps(data, indent=2, allow_nan=False)+"\n")
    print(json.dumps(summary))
    raise SystemExit(run["exit_code"])


if __name__ == "__main__":
    main()
