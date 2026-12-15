"""Single matrix-element attenuation: feasible witnesses, never minima."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import w_loss_bounds as w

CONTROL = w.CONTROL


def network(fig, output, input_, mode):
    # Zero-loss matrix; output attenuation cancels exactly here.
    m = w.network(fig, "output", 0, "eq30")
    m[output][input_] *= math.sqrt(0.6)
    if mode == "eq30":
        m = [[v / math.sqrt(w.dot(row, row)) for v in row] for row in m]
    return m


def physical(fig, output, input_):
    m = network(fig, output, input_, "click")
    g = w.mm([list(c) for c in zip(*m)], m)
    other = next(i for i in range(4) if i != input_)
    # The other column has unit norm; the off-diagonal overlap is nonzero.
    minor = (1 - g[input_][input_]) * (1 - g[other][other]) - g[input_][other] ** 2
    return dict(
        unit_column=other + 1,
        column_overlap=g[input_][other],
        defect_principal_minor=minor,
        passive_unscaled=False,
        contraction_scale=1 / math.sqrt(sum(v * v for row in m for v in row)),
    )


def solve(row, output, input_, mode, candidates):
    fig, R, cut = int(row["figure"]), float(row["R"]), row["cut"]
    m = network(fig, output, input_, mode)
    if cut == "separable":

        def objective(z):
            norm = math.sqrt(sum(abs(v) ** 2 for v in z))
            return w.observe([v / norm for v in z], m, mode)[0]

        z = list(min(candidates[R], key=objective))
        step = 0.3
        for _ in range(16):
            for j in range(1, 4):
                opts = [z]
                for sign in (-1, 1):
                    trial = list(z)
                    trial[j] *= w.cmath.exp(1j * sign * step)
                    opts.append(trial)
                z = min(opts, key=objective)
            step *= 0.7
        blocks = [[i] for i in range(4)]
    else:
        z, blocks = w.block_search(R, int(cut[0]), m, mode, 3)
    result = w.describe(z, blocks, m, mode, R)
    diff = result["delta"] - float(row["paper"])
    result.update(
        figure=fig,
        output=output + 1,
        input=input_ + 1,
        mode=mode,
        cut=cut,
        R=R,
        paper=float(row["paper"]),
        difference=diff,
        lower_margin=diff + 0.02,
        condition=(
            "below_lower_feasible"
            if diff < -0.02
            else "above_upper_unresolved"
            if diff > 0.02
            else "inside_band_not_certificate"
        ),
    )
    return result


def source_rows():
    path = CONTROL / "results/w-state-20261214/loss.csv"
    with path.open(encoding="utf-8", newline="") as f:
        rows = [
            r
            for r in csv.DictReader(f)
            if r["stage"] == "input" and r["arm"] == "1" and r["mode"] == "eq30"
        ]
    if len(rows) != 37:
        raise ValueError("Expected 37 original coordinates across both figures")
    return path, sorted(
        rows,
        key=lambda r: (
            r["cut"] == "separable",
            r["cut"],
            int(r["figure"]),
            float(r["R"]),
        ),
    )


def run(output):
    source, rows = source_rows()
    candidates = {
        float(r["R"]): w.products(float(r["R"]), 8)
        for r in rows
        if r["cut"] == "separable"
    }
    records, groups = [], []
    for out in range(4):
        for inp in range(4):
            for mode in ("eq30", "click"):
                current = [solve(row, out, inp, mode, candidates) for row in rows]
                records.extend(current)
                conflict = [r for r in current if r["difference"] < -0.02]
                unresolved = [r for r in current if r["difference"] >= -0.02]
                above = [r for r in current if r["difference"] > 0.02]

                def coordinate(r):
                    return {
                        k: r[k]
                        for k in (
                            "figure",
                            "cut",
                            "R",
                            "paper",
                            "delta",
                            "difference",
                            "lower_margin",
                            "condition",
                        )
                    }

                groups.append(
                    dict(
                        output=out + 1,
                        input=inp + 1,
                        mode=mode,
                        points=len(current),
                        below=len(conflict),
                        unresolved=len(unresolved),
                        inside=sum(abs(r["difference"]) <= 0.02 for r in current),
                        above=len(above),
                        strongest_block_conflict=coordinate(
                            min(
                                (r for r in conflict if r["cut"] != "separable"),
                                key=lambda r: r["difference"],
                            )
                        )
                        if any(r["cut"] != "separable" for r in conflict)
                        else None,
                        strongest_conflict=coordinate(
                            min(conflict, key=lambda r: r["difference"])
                        )
                        if conflict
                        else None,
                        strongest_unresolved=coordinate(
                            max(unresolved, key=lambda r: r["difference"])
                        )
                        if unresolved
                        else None,
                    )
                )
    metrics = dict(
        scope="feasible upper bounds only; fixed position across figures",
        q=0.1,
        tolerance=0.02,
        block_steps=3,
        product_directions=8,
        source="results/w-state-20261214/loss.csv",
        source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        rows=len(records),
        groups=groups,
        physical=[
            dict(figure=fig, output=o + 1, input=i + 1, **physical(fig, o, i))
            for fig in (11, 12)
            for o in range(4)
            for i in range(4)
        ],
        max_constraint_error=max(r["constraint_error"] for r in records),
        records=records,
    )
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        for r in records:
            writer.writerow(
                {k: json.dumps(v) if isinstance(v, list) else v for k, v in r.items()}
            )
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run(args.output)
    print(
        json.dumps(
            {k: v for k, v in result.items() if k not in ("records", "physical")},
            ensure_ascii=False,
            indent=2,
        )
    )
