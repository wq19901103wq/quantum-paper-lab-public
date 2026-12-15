"""Fig12: fully separable mixture lower bound retaining triple excitations."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import w_orthogonal as orth

CONTROL = Path(__file__).resolve().parents[1]
GUARD = 1e-10
TMAX = math.sqrt(3 / 8)
C = (1 / 16) ** (1 / 3) / (TMAX - .5)


def triple(t):
    """Convex minorant of e3**(1/3), as a function of sqrt(e2)."""
    return C * max(0., t - .5)


def sector(R, q=.1):
    if not math.isfinite(R) or not 0 <= R <= 1:
        raise ValueError("R must be finite and in [0,1]")
    r = .75 * R * q*q / (1-q + math.sqrt((1-q)**2-1.5*R*q*q))
    return 1-q-r, q, r


def cost(t, p, q):
    return q*q/p*t*t + q**3/p**2*triple(t)**3


def effective_t(R, steps=80):
    p, q, r = sector(R)
    lo, hi = 0., math.sqrt(3*R/8)
    for _ in range(steps):
        mid = (lo+hi)/2
        if cost(mid, p, q) <= r:
            lo = mid
        else:
            hi = mid
    # Upper bracket, including a guard, is conservative for the lower bound.
    return min(TMAX, hi+GUARD)


def lower(R, steps=80):
    return max(0., .75-orth.support(effective_t(R, steps), .1)**2-GUARD)


def run(output):
    names = ["w-output-20261215/comparison.csv",
             "w-direction-20261215/metrics.json", "w-dual-20261215/metrics.json"]
    paths = [CONTROL/"results"/n for n in names]
    with paths[0].open(newline="", encoding="utf-8") as f:
        paper = {float(x["R"]): float(x["paper"]) for x in csv.DictReader(f)
                 if x["figure"] == "12" and x["cut"] == "separable" and x["arm"] == "1"}
    direction, dual = [json.loads(p.read_text()) for p in paths[1:]]
    old = {x["R"]: x for x in direction["records"]}
    upper = {x["R"]: x["upper"] for x in dual["records"]}
    expected = [n/10 for n in range(1,10)]
    if any(sorted(x) != expected for x in (paper, old, upper)):
        raise ValueError("expected nine aligned points")
    rows = []
    for R in expected:
        new = max(old[R]["lower"], lower(R))
        u, y = upper[R], paper[R]
        if new > u+GUARD:
            raise ArithmeticError("lower exceeds archived feasible upper")
        status = ("excluded" if new > y+.02+GUARD or u < y-.02-GUARD else
                  "compatible" if new >= y-.02 and u <= y+.02 else "unknown")
        rows.append(dict(R=R, paper=y, previous_lower=old[R]["lower"],
                         envelope_lower=lower(R), lower=new, upper=u,
                         gain=new-old[R]["lower"], lower_difference=new-y,
                         upper_difference=u-y, effective_t=effective_t(R),
                         convergence_error=abs(lower(R,40)-lower(R,80)),
                         status=status))
    result = dict(paper_url="https://arxiv.org/pdf/0903.0851v1",
                  scope="Fig12 separable mixtures, large-vacuum root, output loss only",
                  q=.1, tolerance=.02, guard=GUARD, bisections=80,
                  input_sha256={n: hashlib.sha256(p.read_bytes()).hexdigest()
                                for n,p in zip(names,paths)},
                  records=rows, improved_points=sum(x["gain"] > GUARD for x in rows),
                  minimum_determined=all(x["status"] != "unknown" for x in rows),
                  limitations=["No directed rounding", "Loss placement in original figure unresolved",
                               "No new feasible upper search", "No author code available in reused search"])
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    with output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, help="DIR/metrics.json")
    args = parser.parse_args()
    result = run(args.output)
    print(json.dumps(dict(improved_points=result["improved_points"],
                          statuses=[x["status"] for x in result["records"]])))
