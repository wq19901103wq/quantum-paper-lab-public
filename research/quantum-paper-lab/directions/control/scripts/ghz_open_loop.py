"""Exact Born nonselective GHZ4 diagnostic; Python standard library only."""

import argparse
import csv
import json
import math
from pathlib import Path

DT, GAMMA = 0.2, 0.3


def validate(v):
    if len(v) != 4 or any(not math.isfinite(x) or abs(x) > 5 for x in v):
        raise ValueError("four finite coefficients in [-5,5] required")


def initial():
    return [[complex(i == j == 0) for j in range(16)] for i in range(16)]


def rotate(rho, beta):
    validate(beta)
    out = [r[:] for r in rho]
    for q, b in enumerate(beta):
        c, s = math.cos(DT * b), math.sin(DT * b)
        g = ((c, -s), (s, c))
        bit = 1 << q
        out = [
            [
                sum(g[bool(i & bit)][a] * out[(i & ~bit) | (a << q)][j] for a in range(2))
                for j in range(16)
            ]
            for i in range(16)
        ]
        out = [
            [
                sum(out[i][(j & ~bit) | (a << q)] * g[bool(j & bit)][a] for a in range(2))
                for j in range(16)
            ]
            for i in range(16)
        ]
    return out


def measure(rho, alpha):
    validate(alpha)
    c = [sum(a * (1 if not j & (1 << q) else -1) for q, a in enumerate(alpha)) for j in range(16)]
    return [
        [rho[i][j] * math.exp(-GAMMA * DT * (c[i] - c[j]) ** 2) for j in range(16)]
        for i in range(16)
    ]


def score(rho):
    return dict(
        fidelity=((rho[0][0] + rho[15][15]) / 2 + rho[0][15]).real,
        coherence=rho[0][15].real,
        energy=-sum(
            rho[j][j].real
            * sum(
                (1 if not j & (1 << q) else -1) * (1 if not j & (1 << (q + 1)) else -1)
                for q in range(3)
            )
            for j in range(16)
        )
        - sum(rho[j][15 - j].real for j in range(16)),
        trace=sum(rho[i][i].real for i in range(16)),
        hermiticity_error=max(
            abs(rho[i][j] - rho[j][i].conjugate()) for i in range(16) for j in range(16)
        ),
    )


def simulate(schedule):
    if len(schedule) != 10:
        raise ValueError("ten steps required")
    rho, history = initial(), []
    for t, (beta, alpha) in enumerate(schedule):
        validate(alpha)
        rho = rotate(rho, beta)
        if t < 9:
            rho = measure(rho, alpha)
        history.append(score(rho))
    return rho, history


def schedules():
    zero = (0,) * 4
    cases = {}
    for name, alpha, b in [
        ("equal", (1,) * 4, 0.5),
        ("balanced", (1, 1, -1, -1), 0.5),
        ("no_rotation", (1,) * 4, 0),
        ("no_measurement", zero, 0.5),
    ]:
        cases[name] = [((b,) * 4 if t == 0 else zero, alpha) for t in range(10)]
    cases["alternating_boundary"] = [
        (
            tuple(5 * (-1) ** (q + t) for q in range(4)),
            tuple(5 * (-1) ** (q * (t + 1)) for q in range(4)),
        )
        for t in range(10)
    ]
    cases["varying"] = [
        (
            tuple(2 * math.sin((t + 1) * (q + 1)) for q in range(4)),
            tuple(3 * math.cos((t + 2) * (q + 1)) for q in range(4)),
        )
        for t in range(10)
    ]
    return cases


def run():
    from ghz_conditional import calc

    archive = Path(__file__).resolve().parents[1] / "results/ghz-conditional-20261215/metrics.json"
    saved = json.loads(archive.read_text(encoding="utf-8"))
    cases = {}
    for name, schedule in schedules().items():
        _, history = simulate(schedule)
        row = dict(
            history[-1],
            delta_pp=100 * (history[-1]["fidelity"] - 0.9979),
            history=history,
            schedule=[dict(beta=list(b), alpha=list(a)) for b, a in schedule],
        )
        if name in saved["cases"]:
            old = saved["cases"][name]
            integral = calc(old["alpha"], old["theta"], N=8192)
            for label, ref in [("integral", integral), ("archive", old)]:
                row[label + "_error"] = max(
                    abs(row[k] - ref[k]) for k in ("fidelity", "energy", "coherence")
                )
                if row[label + "_error"] > 1e-9:
                    raise ArithmeticError("conditional mismatch")
        if any(
            abs(h["trace"] - 1) > 1e-9
            or h["hermiticity_error"] > 1e-9
            or not -1e-9 <= h["fidelity"] <= 0.5 + 1e-9
            for h in history
        ):
            raise ArithmeticError("density matrix invariant failed")
        cases[name] = row
    return dict(
        paper_reproduced=False,
        paper_fidelity=0.9979,
        tight_upper_bound=0.5,
        bound_minus_paper_pp=-49.79,
        gamma=GAMMA,
        dt=DT,
        gamma_T=0.6,
        steps=10,
        measurements=9,
        training_updates=0,
        parameter_search=0,
        tolerance=1e-9,
        rule="nonselective S3 exact Born; predetermined local Y",
        cases=cases,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    dest = parser.parse_args().output
    data = run()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(
        json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    with dest.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["case", "paper_fidelity", "fidelity", "delta_pp", "energy"])
        for name, row in data["cases"].items():
            w.writerow([name, 0.9979, row["fidelity"], row["delta_pp"], row["energy"]])


if __name__ == "__main__":
    main()
