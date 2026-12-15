"""Fig.12 1+3 bounds and explicit 16-amplitude feasible states (stdlib)."""
import argparse
import csv
import hashlib
import importlib.util
import json
import math
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "w_singleton", Path(__file__).with_name("w_singleton.py"))
ws = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ws)
wo = ws.wo
GUARD = 1e-10


def cap(t, a):
    """Concave nondecreasing envelope, including either singleton mass root."""
    if not 0 <= t <= .5 or not 0 < a <= .5:
        raise ValueError("requires 0<=t<=1/2 and 0<a<=1/2")
    b = math.sqrt(a*(1-a))
    if t >= b:
        return 1.
    return .5 + (.5-a)*math.sqrt(max(0., 1-4*t*t)) + 2*b*t


def lower(R, matrix):
    if R < 0:
        raise ValueError("negative R")
    a = min(abs(z)**2 for row in matrix for z in row)
    x = cap(min(.5, math.sqrt(3*R/8)), a)
    if x < .5:
        raise ValueError("two-bin variance bound requires cap>=1/2")
    return max(0., 2*x*(1-x)-GUARD), x


def candidate(R, cut, target, matrix):
    """Singleton small root; triple parallel to the actual target row."""
    if not 0 <= R <= 2/3:
        raise ValueError("construction requires 0<=R<=2/3")
    u = wo.root(R)
    row = matrix[target]
    norm = math.sqrt(sum(row[j]**2 for j in range(4) if j != cut))
    a = [math.copysign(math.sqrt(u), row[j]) if j == cut
         else math.sqrt(1-u)*row[j]/norm for j in range(4)]
    p, q, _ = ws.populations(R)
    scale = math.sqrt(q/p)
    return ws.block_ket(cut, scale*a[cut],
                        [scale*a[j] for j in range(4) if j != cut])


def run(outdir):
    source = wo.CONTROL / "results/w-separable-20261215/comparison.csv"
    with source.open() as f:
        old = [r for r in csv.DictReader(f)
               if r["figure"] == "12" and r["cut"] == "1+3"]
    if sorted(float(r["R"]) for r in old) != [.1, .2, .3]:
        raise ValueError("expected three archived points")
    records, witnesses = [], []
    error = orth = arm_error = 0.
    for row in old:
        R, paper = float(row["R"]), float(row["paper"])
        m = wo.output_matrix(12, 0)
        lb, x = lower(R, m)
        best = None
        for arm in range(4):
            matrix = wo.output_matrix(12, arm)
            orth = max(orth, wo.orthogonality_error(matrix))
            arm_error = max(arm_error, max(abs(matrix[i][j]-m[i][j])
                                          for i in range(4) for j in range(4)))
            for cut in range(4):
                for target in range(4):
                    psi = candidate(R, cut, target, matrix)
                    obs = ws.observe([(1., psi)], matrix)
                    error = max(error, abs(obs["q"]-.1), abs(obs["R"]-R),
                                abs(sum(obs["F"])-1))
                    if obs["delta"] < lb-GUARD:
                        raise AssertionError("construction violates lower bound")
                    if best is None or obs["delta"] < best["delta"]:
                        best = dict(obs, arm=arm, singleton=cut, target=target,
                                    ket=[float(complex(z).real) for z in psi])
        upper = best["delta"]
        if lb > paper+.02+GUARD:
            verdict = "excluded"
        elif paper-.02-GUARD <= upper <= paper+.02+GUARD:
            verdict = "reachable_within_tolerance"
        else:
            verdict = "unresolved"
        records.append(dict(R=R, paper=paper, mixed_lower=lb,
                            feasible_upper=upper, gap=upper-lb,
                            lower_difference=lb-paper, upper_difference=upper-paper,
                            old_mixed_lower=float(row["new_mixed_lower"]),
                            old_pure_lower=float(row["new_pure_lower"]),
                            old_upper=float(row["new_upper"]), cap=x,
                            verdict=verdict))
        witnesses.append(dict(R_target=R, **best))
    if max(error, orth, arm_error) > GUARD:
        raise AssertionError("network or construction failed")
    result = dict(paper_reproduced=False,
                  scope="0903.0851v1 Fig12 1+3 only; output loss .60; eq30; eta=.55; q=.1",
                  conclusion="Three points reachable within ±0.02; mixed minima not determined.",
                  tolerance=.02, guard=GUARD, construction_cases=192,
                  max_constraint_error=error, max_orthogonality_error=orth,
                  max_arm_difference=arm_error,
                  source=str(source.relative_to(wo.CONTROL)),
                  source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                  results=records, witnesses=witnesses,
                  limitations=["Loss location unspecified in paper",
                               "No directed floating-point rounding",
                               "Upper bounds are feasible states, not proven minima"])
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir/"metrics.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    with (outdir/"comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir", required=True, type=Path)
    print(json.dumps(run(parser.parse_args().outdir), indent=2, allow_nan=False))
