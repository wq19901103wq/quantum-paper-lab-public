"""Ideal recurrence plus asymptotic breeding; Python 3.11 standard library."""
import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STARTS = sorted([k/20 for k in range(10, 21)] + [.501, .505, .510, .525])


def werner(f):
    if not .5 <= f <= 1:
        raise ValueError("Use 1/2 <= F <= 1")
    return (f, *((1-f)/3,)*3)


def entropy(p):
    return -math.fsum(x*math.log2(x) for x in p if x > 0)


def step(p, method):
    """DM order: singlet, Phi+, Phi-, Psi+; DE order: Phi+, Psi-, Psi+, Phi-."""
    a, b, c, d = p
    if method == "DE":
        raw = (a*a+b*b, 2*c*d, c*c+d*d, 2*a*b)
    elif method in ("DR", "DM"):
        raw = (a*a+d*d, 2*a*d, b*b+c*c, 2*b*c)
    else:
        raise ValueError(method)
    accept = math.fsum(raw)
    out = tuple(x/accept for x in raw)
    if method == "DR":
        out = (out[0], *((1-out[0])/3,)*3)
    return accept, out


def relabel(p):
    """T conjugates the DM map into DE; local Bell frames differ."""
    a, b, c, d = p
    return a, d, c, b


def fixed(f, method, rounds=10):
    p, retained = werner(f), 1.
    for _ in range(rounds):
        accept, p = step(p, method)
        retained *= accept/2
    return dict(fidelity=p[0], retained=retained, figure2=retained*1024)


def optimal(f, method, budget=4096):
    p, retained = werner(f), 1.
    if f == .5:
        return dict(net=0., rounds=0, evaluated_through=0, tail_bound=None,
                    certificate="separable input; LOCC cannot yield entanglement")
    best, stop = 0., 0
    for n in range(budget+1):
        net = retained*max(0., 1-entropy(p))
        if net > best:
            best, stop = net, n
        bound = retained/2
        if bound <= best:
            return dict(net=best, rounds=stop, evaluated_through=n,
                        tail_bound=bound, certificate="remaining/2 <= best")
        if n < budget:
            accept, p = step(p, method)
            retained *= accept/2
    raise ArithmeticError("Optimal stopping not certified within budget")


def read_csv(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def run(outdir, output=None):
    reference = {float(r["initial"]): r for r in read_csv(
        ROOT/"results/dejmps-20261214/figure2.csv")}
    rows, max_archive, max_paper = [], 0., 0.
    for f in STARTS:
        de, dr = fixed(f, "DE"), fixed(f, "DR")
        opts = {m: optimal(f, m) for m in ("DE", "DR", "DM")}
        row = dict(initial=f, de_ten_retained=de["retained"],
                   dr_ten_retained=dr["retained"],
                   ten_retained_ratio=de["retained"]/dr["retained"],
                   de_ten_fidelity=de["fidelity"], dr_ten_fidelity=dr["fidelity"],
                   de_figure2=de["figure2"], paper_figure2="",
                   paper_difference="", archive_max_abs_difference="")
        if f in reference:
            ref = reference[f]
            pairs = [(de["figure2"], "simulation"), (de["retained"], "fraction"),
                     (dr["retained"], "bennett_fraction"), (de["fidelity"], "fidelity"),
                     (dr["fidelity"], "bennett_fidelity"),
                     (row["ten_retained_ratio"], "ratio")]
            delta = max(abs(v-float(ref[k])) for v, k in pairs)
            pd = de["figure2"]-float(ref["paper"])
            row.update(paper_figure2=float(ref["paper"]), paper_difference=pd,
                       archive_max_abs_difference=delta)
            max_archive, max_paper = max(max_archive, delta), max(max_paper, abs(pd))
        for m, opt in opts.items():
            for key, value in opt.items():
                row[m.lower()+"_"+key] = value
        row["pure_net_ratio"] = (opts["DE"]["net"]/opts["DR"]["net"]
                                 if opts["DR"]["net"] else None)
        row["de_minus_dm_net"] = opts["DE"]["net"]-opts["DM"]["net"]
        rows.append(row)
    cross = []
    for ref in read_csv(ROOT/"results/bbpssw-20261214/examples.csv"):
        if ref["method"] in ("DR", "DM"):
            opt = optimal(float(ref["F"]), ref["method"])
            cross.append(dict(initial=float(ref["F"]), method=ref["method"],
                              archived=float(ref["value"]), current=opt["net"],
                              difference=opt["net"]-float(ref["value"]),
                              rounds=opt["rounds"], archived_rounds=int(ref["rounds"])))
    passed = (len(reference) == 11 and len(cross) == 6 and
              max_archive <= 1e-12 and max_paper <= 1/147 and
              all(abs(r["difference"]) <= 1e-12 and r["rounds"] == r["archived_rounds"]
                  for r in cross) and
              all(abs(r["de_minus_dm_net"]) <= 1e-12 and
                  r["de_rounds"] == r["dm_rounds"] for r in rows))
    metrics = dict(scope="Ten-round retention and separately optimized pure-pair net rates",
                   archive_points=len(reference), max_archive_abs_difference=max_archive,
                   max_figure2_abs_difference=max_paper, bbpssw_cross_checks=cross,
                   passed=passed, rows=rows,
                   limitation="Added breeding is a local extension, not Deutsch Fig.2. "
                   "Finite-block costs and unrestricted optimal distillation are excluded.")
    outdir.mkdir(parents=True, exist_ok=True)
    (output or outdir/"metrics.json").write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")
    with (outdir/"comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    if not passed:
        raise ArithmeticError("Comparison criteria failed")
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    dest = parser.add_mutually_exclusive_group(required=True)
    dest.add_argument("--outdir", type=Path)
    dest.add_argument("--output", type=Path, help="Path to metrics.json")
    args = parser.parse_args()
    run(args.outdir or args.output.parent, args.output)
