"""Compare MEK Table 1, curves and circuits in QIC 13, 195–209."""
import argparse
import copy
import csv
import hashlib
import io
import json
import re
import subprocess
import tarfile
from pathlib import Path

import numpy as np

import mek_compare as mek
import mek_identities as gates
from mek_switches import error_bin, overlap

DATA = mek.DATA.parent / "mek-journal-20261219"
JOURNAL = "6fa7af00a4ec8f64f24812febb7c86e17c3f928ae95f839ed7db46a52d84f0aa"


def extract(pdf, source, reference):
    """Match decoded drawing operators, including Fig. 6 inside two wrappers."""
    from PyPDF2 import PdfReader
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != JOURNAL:
        raise ValueError("Unexpected journal PDF")
    if hashlib.sha256(source.read_bytes()).hexdigest() != reference["source_sha256"]:
        raise ValueError("Unexpected preprint source")
    if mek.extract(source) != reference:
        raise ValueError("Plot vertices differ from the archived input")
    pages = PdfReader(pdf).pages

    def drawing(page, *names):
        obj = pages[page-195]
        for name in names:
            obj = obj["/Resources"]["/XObject"][name]
        return obj.get_data()

    streams = {"BothThresholds": drawing(205, "/Im2"),
               "regionplot": drawing(206, "/Fm2", "/Im3", "/Im2"),
               "DistPlot": drawing(207, "/Im4")}
    with tarfile.open(source) as archive:
        for name, stream in streams.items():
            original = PdfReader(io.BytesIO(archive.extractfile(name+".pdf").read()))
            if original.pages[0].get_contents().get_data() != stream:
                raise ValueError(f"{name}: changed drawing")
    text = subprocess.check_output(
        ["pdftotext", "-layout", "-f", "14", "-l", "14", str(pdf), "-"], text=True)
    table = re.findall(r"^ +([AB]+) +([\d.]+) +(\d) × 10−(\d+) +([\d.]+) *$", text, re.M)
    rows = {s: [float(c), float(f"{m}e-{d}"), float(f)] for s, c, m, d, f in table}
    if len(table) != 10 or list(rows.items()) != [(s, list(t)) for s, t in mek.TABLE.items()]:
        raise ValueError("Journal Table 1 differs or could not be read")

    # Lower row of A.1b. Only CZs have a dot at both ends in the same column.
    appendix = drawing(209, "/Fm3", "/Im5")
    dots = re.findall(rb"/F32 8\.9664 Tf ([\d.]+) ([\d.]+) Td \[\(\\017\)\]TJ", appendix)
    columns = {}
    for x, y in sorted((float(x), float(y)) for x, y in dots):
        if y <= 531:
            columns.setdefault(x, []).append(y)
    return dict(journal_sha256=JOURNAL, v1_sha256=reference["source_sha256"],
                drawings_sha256={k: hashlib.sha256(v).hexdigest() for k, v in streams.items()},
                table=rows, cz_columns=[[x, *sorted(ys, reverse=True)]
                                       for x, ys in columns.items() if len(ys) == 2])


def check_circuits(columns):
    circuits = copy.deepcopy(gates.B)
    # Five wires spaced by 19.94 pt, top dot baseline y=530.063.
    if len(columns) != 5 or not columns[1][0] < 400 < columns[2][0]:
        raise ValueError("Expected two and three CZs")
    for i, (x, top, bottom) in enumerate(columns):
        wire = [(530.063-y)/19.94 for y in (top, bottom)]
        if any(abs(z-round(z)) > .001 for z in wire):
            raise ValueError("Dot outside wire")
        a, b = map(round, wire)
        circuit = circuits[2 if x < 400 else 3]
        index = (2, 3, 2, 3, 6)[i]
        circuit[index] = [("Z", b, a)]
    u = [gates.circuit(5, seq) for seq in circuits]

    def delta(a, b):
        return gates.compare(a, b)["max_error"]
    return {f"{i}-{i+1}": [delta(a, b), *[delta(gates.kraus(a, sign), gates.kraus(b, sign))
                                           for sign in (1, -1)]]
            for i, (a, b) in enumerate(zip(u, u[1:]), 1)}


def section(points, p=.01):
    """Interpolate a log-log plot at the chosen input and bound the readout using the stroke width."""
    x = 94.65 + (-np.log10(p)-1.5)*(856.72-94.65)/4
    w = mek.WIDTH[6]
    xs, ys = np.transpose(points)
    if not (np.all(np.diff(xs) > 0) and xs[0] <= x-w and x+w <= xs[-1]):
        raise ValueError("Invalid path or extrapolation")
    y = np.interp(x, xs, ys)
    band = [np.interp(x-w, xs, ys), np.interp(x+w, xs, ys), *ys[(xs > x-w) & (xs < x+w)]]

    def q(t):
        return 10**((t-483.185)/15.6995)
    return q(y), [q(y-w), q(y+w)], [q(min(band)-w), q(max(band)+w)]


def best(paths, target, candidates):
    key = min((s for s in candidates if paths[s][0] <= target),
              key=lambda s: paths[s][1], default=None)
    if key is None:
        return None
    error, cost = paths[key]
    if cost >= 5**6:
        raise ValueError("Six-round lower bound insufficient")
    return dict(sequence=key, cost=float(cost), error=float(error))


def simulate(source, ref):
    if source["journal_sha256"] != JOURNAL or source["v1_sha256"] != ref["source_sha256"]:
        raise ValueError("Mismatched editions")
    channels, both = mek.channels()
    a = channels["A"]
    coeff = dict(accept=mek.powers(a.accepted), single=mek.powers(a.wrong),
                 either=mek.powers(both.wrong))
    paths = mek.schedules(channels, .01)
    menus = dict(pure=[s for s in paths if "A" not in s], listed=["", *mek.TABLE], all=list(paths))

    def solutions(q):
        return {k: best(paths, q, seq) for k, seq in menus.items()}

    def stats(values, fig):
        v = np.abs(values)
        return dict(n=len(v), passed=int(sum(v <= mek.WIDTH[fig])), max_pt=float(max(v)))
    figures = {str(f): stats([r["delta_pt"] for r in mek.vertices(channels, ref, f)], f)
               for f in (5, 6)}
    levels = list(mek.steps(paths, ref))
    for axis in ("dx_pt", "dy_pt"):
        figures["7_"+axis] = stats([r[axis] for r in levels if axis in r], 7)
    rows, decisions, failures = [], {}, {}
    for row in mek.table_rows(paths):
        label = row["sequence"]
        if tuple(source["table"][label]) != mek.TABLE[label]:
            raise ValueError("Unexpected Table 1 entry")
        target = row["paper_error"]
        center, y, xy = section(ref["regionplot"][label])
        interval = error_bin(target)
        decisions[label] = solutions(target)
        row.update(table_min=interval[0], table_max=interval[1], fig6=center,
                   fig6_minus_table=center-target, fig6_min=y[0], fig6_max=y[1],
                   overlap_y=overlap(y, interval), xy_min=xy[0], xy_max=xy[1],
                   overlap_xy=overlap(xy, interval), meets_printed_target=bool(row["error"] <= target))
        rows.append(row)
        missed = []
        if float(f"{row['error']:.0e}") != target:
            missed.append("error")
        missed.extend(k for k in ("cost", "factor") if abs(row[k+"_delta"]) > .05)
        if missed:
            failures[label] = missed
    metrics = dict(coefficients_match=coeff == mek.PAPER,
                   thresholds={k: v.threshold() for k, v in channels.items()},
                   figures=figures, sequences=len(paths),
                   cheaper_segments=[r["sequence"] for r in mek.optimal_steps(paths)
                                     if r["sequence"] != r["figure_menu"]],
                   table_failed=failures, table_rows_passed=sum(r["passed"] for r in rows),
                   table_cells_passed=30-sum(map(len, failures.values())),
                   fig6_disjoint=[r["sequence"] for r in rows if not r["overlap_y"]],
                   fig6_disjoint_xy=[r["sequence"] for r in rows if not r["overlap_xy"]],
                   example_1e_5=solutions(1e-5), printed_targets=decisions,
                   appendix_U_Kplus_Kminus=check_circuits(source["cz_columns"]))
    return metrics, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--journal", type=Path)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if bool(args.journal) != bool(args.source):
        parser.error("provide both --journal and --source or neither")
    ref = json.loads((mek.DATA/"reference.json").read_text())
    out = args.output.parent
    out.mkdir(exist_ok=True, parents=True)
    if args.journal:
        source = extract(args.journal, args.source, ref)
        (out/"source.json").write_text(json.dumps(source, indent=2)+"\n")
    else:
        source = json.loads((DATA/"source.json").read_text())
    metrics, rows = simulate(source, ref)
    args.output.write_text(json.dumps(metrics, indent=2)+"\n")
    with (out/"comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
