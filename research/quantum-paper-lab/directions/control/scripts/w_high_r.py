"""Hadamard global bound and explicit mixed witnesses for Lougovski Fig. 11."""

import argparse
import csv
import hashlib
import importlib.util
import json
import math
from pathlib import Path

CONTROL = Path(__file__).resolve().parents[1]
Q, TOL = 0.1, 0.02
SOURCE = CONTROL / "results/w-state-20261214/loss.csv"
WITNESS = CONTROL / "results/w-cohorts-20261216/metrics.json"
PRODUCT_WITNESS = CONTROL / "results/w-product-points-20261218/metrics.json"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, CONTROL / "scripts" / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


wo = load("w_output_high_r", "w_output.py")


def hadamard_mixed_bound(R):
    # Pair the six real Hadamard coherences by XOR displacement. Cauchy on
    # each pair and then on the mixture bounds the centered collision term.
    if not 0 <= R <= 1:
        raise ValueError("R must lie in [0,1]")
    return 0.75 * (1.0 - R)


def observe(components, matrix):
    clicks = [0.0] * 4
    p = q = r = mass = 0.0
    for c in components:
        weight = c["weight"]
        local = [tuple(a / math.hypot(*pair) for a in pair) for pair in c["local"]]
        if weight < 0 or len(local) != 4:
            raise ValueError("invalid product component")
        mass += weight
        p += weight * math.prod(a[0] ** 2 for a in local)
        amps = [
            local[j][1] * math.prod(local[k][0] for k in range(4) if k != j)
            for j in range(4)
        ]
        q += weight * sum(a * a for a in amps)
        r += weight * (
            1.0 - sum(a * a for a in amps) - math.prod(a[0] ** 2 for a in local)
        )
        for i, row in enumerate(matrix):
            clicks[i] += weight * sum(row[j] * amps[j] for j in range(4)) ** 2
    F = [x / q for x in clicks]
    R = 8 * p * r / (3 * q * q)
    return {
        "mixture_weight": mass,
        "p": p,
        "q": q,
        "r": r,
        "R": R,
        "F": F,
        "delta": 1 - sum(x * x for x in F),
    }


def sharp(R, matrix):
    """Construct a product mixture saturating the supporting inequality."""
    p = (1 - Q + math.sqrt((1 - Q) ** 2 - 1.5 * R * Q * Q)) / 2
    r = 3 * R * Q * Q / (8 * p)
    lo, hi = 0.0, 1.0
    for _ in range(80):
        x = (lo + hi) / 2
        if x * x * (6 + 4 * x + x * x) < r / p:
            lo = x
        else:
            hi = x
    x = (lo + hi) / 2
    slope = 12 * x + 12 * x * x + 4 * x**3
    # Split the proof at u=.06. Both comparisons must hold on each row.
    cutoff = 0.06
    margin = min(6 * cutoff - slope, slope / 4 - 6 * cutoff**2 - 2 * cutoff**3)
    m = p * (1 + x) ** 4
    if min(m, 1 - m, margin) <= 0:
        raise ValueError("outside the certified range")
    components = [
        dict(weight=m, local=[[1, math.sqrt(x)]] * 4),
        dict(weight=1 - m, local=[[0, 1]] + [[1, 0]] * 3),
    ]
    witness = observe(components, matrix)
    lower = 0.75 - 12 * (p * x / Q) ** 2
    residual = max(
        abs(witness[k] - target)
        for k, target in dict(mixture_weight=1, p=p, r=r, q=Q, R=R, delta=lower).items()
    )
    if residual > 1e-12 or lower < hadamard_mixed_bound(R) - 1e-12:
        raise ArithmeticError("mixture does not saturate its lower bound")
    return dict(
        x=x,
        slope=slope,
        support_margin=margin,
        components=components,
        witness=witness,
        minimum=lower,
        residual=residual,
    )


def run(output):
    with SOURCE.open(encoding="utf-8", newline="") as f:
        paper = {
            (float(x["R"])): float(x["paper"])
            for x in csv.DictReader(f)
            if (x["figure"], x["stage"], x["mode"], x["cut"], x["arm"])
            == ("11", "output", "eq30", "separable", "1")
        }
    if any(r not in paper for r in (0.2, 0.7, 0.8, 0.9)):
        raise ValueError("required digitised Fig. 11 points missing")
    saved = json.loads(WITNESS.read_text(encoding="utf-8"))
    product_saved = json.loads(PRODUCT_WITNESS.read_text(encoding="utf-8"))
    witnesses = {float(x["R"]): x["components"] for x in saved["witnesses"]}
    witnesses.update(
        {float(x["R"]): x["components"] for x in product_saved["witnesses"]}
    )
    matrix = wo.output_matrix(11, 0)
    if wo.orthogonality_error(matrix) > 1e-12 or any(
        abs(abs(x) - 0.5) > 1e-12 for row in matrix for x in row
    ):
        raise ArithmeticError("Fig. 11 output matrix is not orthogonal")
    records = []
    for j in range(1, 10):
        R = j / 10
        exact = sharp(R, matrix)
        old = observe(witnesses[R], matrix) if R in witnesses else None
        if old and (
            abs(old["R"] - R) > 2e-10
            or abs(old["q"] - Q) > 2e-10
            or old["delta"] < exact["minimum"] - 1e-10
        ):
            raise ArithmeticError("previous witness disagrees with constraints")
        delta = exact["minimum"] - paper[R]
        records.append(
            dict(
                figure=11,
                R=R,
                paper_delta=paper[R],
                simple_bound=hadamard_mixed_bound(R),
                minimum=exact["minimum"],
                upper=exact["witness"]["delta"],
                delta=delta,
                tolerance=TOL,
                within=abs(delta) <= TOL,
                old_upper=old["delta"] if old else None,
                exact=exact,
            )
        )
    metrics = {
        "task": "Lougovski Fig. 11 fully separable mixed-state nine points",
        "paper_reproduced": False,
        "q": Q,
        "tolerance_absolute": TOL,
        "model": {
            "arxiv": "0903.0851v1",
            "equation": "30, per-projector normalization",
            "reflectivity": 0.5,
            "loss": "output arm power transmission 0.60",
            "R": "8pr/(3q^2), large-vacuum root in archived witness constructions",
        },
        "bound": "Delta >= 3/4(1-R), all fully separable mixtures; balanced real Hadamard",
        "inputs": {
            "paper_points": "results/w-state-20261214/loss.csv",
            "witnesses": [
                "results/w-cohorts-20261216/metrics.json",
                "results/w-product-points-20261218/metrics.json",
            ],
            "network": "scripts/w_output.py (which loads scripts/w_loss_bounds.py)",
        },
        "sha256": {
            "paper_points": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            "witnesses": hashlib.sha256(WITNESS.read_bytes()).hexdigest(),
            "product_witnesses": hashlib.sha256(
                PRODUCT_WITNESS.read_bytes()
            ).hexdigest(),
        },
        "limitations": [
            "Double precision, not directed-rounding formal certification.",
            "Original figure values are digitised centers; ±0.02 is the pre-existing criterion.",
            "Conclusion applies only to the archived output-stage loss placement; paper does not uniquely specify loss location.",
            "Archived witnesses were finite searches. Equal-odds mixtures saturate the analytic lower bound on the nine tested rows.",
        ],
        "records": records,
    }
    out = Path(output)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="\n") as f:
        f.write(
            json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        )
    fields = [k for k in records[0] if k != "exact"]
    with out.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for row in records:
            w.writerow({k: row[k] for k in fields})
    return metrics


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True, type=Path)
    print(
        json.dumps(
            {k: v for k, v in run(p.parse_args().output).items() if k != "records"},
            ensure_ascii=False,
        )
    )
