"""MEK IV/V: positional blocks, full binomial marginals, rational certificate."""
import argparse
import csv
import json
import math
from decimal import Decimal as D
from fractions import Fraction as F
from pathlib import Path

from mek_precision import (A_ACCEPT, A_WRONG, P0, SEQ_ORDER, a_step,
                           b_step, load_paper, evaluate)

A_EITHER = [0, 0, 13, -80, 228, -368, 352, -192, 48]


def multiply(a, b):
    return [sum(a[i]*b[k-i] for i in range(len(a))
                if 0 <= k-i < len(b)) for k in range(len(a)+len(b)-1)]


def certificate():
    # a^2(2e-e^2-either) = a(2w-u)-w^2.
    c = [x-y for x, y in zip(
        multiply(A_ACCEPT, [2*w-u for w, u in zip(A_WRONG, A_EITHER)]),
        multiply(A_WRONG, A_WRONG))]
    degree = len(c)-1
    # p=t/2, monomials -> Bernstein basis of fixed degree.
    b = [sum(F(c[j], 2**j)*F(math.comb(k, j), math.comb(degree, j))
             for j in range(k+1)) for k in range(degree+1)]
    # a=(1+2z^6+z^8)/4 >= 1/4 for z=1-2p in [0,1].
    assert all(x >= 0 for x in b)
    return dict(domain=["0", "1/2"], numerator=c,
                bernstein_degree=degree, bernstein=[str(x) for x in b],
                acceptance_lower_bound="1/4", nonnegative=True)


def binomial(n, a):
    """All n+1 probabilities, mode-centred ratios avoid tail underflow."""
    if n == 0 or a == 0:
        return [1.0]+[0.0]*n
    if a == 1:
        return [0.0]*n+[1.0]
    mode = min(n, int((n+1)*a))
    out = [0.0]*(n+1)
    out[mode] = 1.0
    for j in range(mode, 0, -1):
        out[j-1] = out[j]*j/(n-j+1)*(1-a)/a
    for j in range(mode, n):
        out[j+1] = out[j]*(n-j)/(j+1)*a/(1-a)
    total = math.fsum(out)
    return [v/total for v in out]


def marginal(previous, m, a):
    """Mixture over floor(K/m), retaining every supported count."""
    grouped = [0.0]*((len(previous)-1)//m+1)
    for k, mass in enumerate(previous):
        grouped[k//m] += mass
    result = [0.0]*len(grouped)
    for attempts, weight in enumerate(grouped):
        if weight:
            for j, probability in enumerate(binomial(attempts, a)):
                result[j] += weight*probability
    return result


def mean(distribution):
    return math.fsum(k*v for k, v in enumerate(distribution))


def finite(sequence, initial):
    if initial < 1:
        raise ValueError("initial budget must be positive")
    distribution = [0.0]*initial+[1.0]
    p, blocks, cost = P0, 1, D(1)
    rounds = []
    for letter in sequence:
        if letter not in "AB":
            raise ValueError(letter)
        m, n = (10, 2) if letter == "A" else (15, 1)
        wrong, acceptance = a_step(p) if letter == "A" else b_step(p)
        a = float(acceptance)
        old_mean = mean(distribution)
        attempts = math.fsum((k//m)*v for k, v in enumerate(distribution))
        distribution = marginal(distribution, m, a)
        blocks *= n
        p = wrong/acceptance
        cost *= D(m)/D(n)/acceptance
        expected = mean(distribution)
        total = blocks*expected
        rounds.append(dict(letter=letter, blocks=blocks, acceptance=a,
            error=float(p), mean_per_block=expected,
            expected_attempts_per_block=attempts,
            expectation_identity_residual=expected-a*attempts,
            lemma_lower_bound=a*(old_mean/m-1),
            lemma_slack=expected-a*(old_mean/m-1),
            total_expected=total, yield_per_input=total/initial,
            finite_cost=initial/total if total else None,
            asymptotic_cost=float(cost), probability_sum=math.fsum(distribution),
            marginal=distribution))
    return dict(sequence=sequence, initial=initial, rounds=rounds)


def build(budgets=(100, 1000, 10000)):
    paper = load_paper()
    table = [evaluate(s, paper[s]) for s in SEQ_ORDER]
    # Restore the printed trailing zero when testing the improvement factors.
    for r in table:
        tolerance = .5 if r["sequence"] in ("B", "BB") else .05
        r["factor_ok"] = abs(r["factor_delta"]) <= tolerance
        r["passed"] = r["err_ok"] and r["cost_ok"] and r["factor_ok"]
    by_sequence = {r["sequence"]: r for r in table}
    aa, bb = by_sequence["AA"], by_sequence["BB"]
    ratio = bb["cost"]/aa["cost"]
    target = dict(p=.01, target=1e-5, AA=aa["cost"], BB=bb["cost"],
        ratio=ratio, paper_AA=27.9, paper_BB=261.7, paper_ratio=9.4,
        AA_delta=aa["cost"]-27.9, BB_delta=bb["cost"]-261.7,
        ratio_delta=ratio-9.4,
        AA_meets=aa["error"] <= 1e-5, BB_meets=bb["error"] <= 1e-5)
    w, a = a_step(P0)
    u = sum(D(c)*P0**j for j, c in enumerate(A_EITHER))
    e, either = w/a, u/a
    joint = 2*e-either
    return dict(source="https://arxiv.org/pdf/1204.4221v1#page=6",
        model="independent Y inputs; ideal Clifford; positional child blocks",
        finite_scope="local supplement; initial / expected total, not expected reciprocal",
        arithmetic="100-digit Decimal channels; float full binomial mixture",
        certificate=certificate(),
        correlation_at_p01=dict(single=float(e), either=float(either),
            both=float(joint), covariance=float(joint-e*e)),
        table=table, table_passed=sum(r["passed"] for r in table),
        target=target,
        finite=[finite(s, k) for k in budgets for s in SEQ_ORDER])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()
    result = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2,
                                      allow_nan=False)+"\n", encoding="utf-8")
    rows = [dict(kind="table", **r) for r in result["table"]]
    for run in result["finite"]:
        last = run["rounds"][-1]
        rows.append(dict(kind="finite", sequence=run["sequence"],
            initial=run["initial"], total_expected=last["total_expected"],
            cost=last["finite_cost"], asymptotic_cost=last["asymptotic_cost"],
            error=last["error"], blocks=last["blocks"]))
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with (args.output.parent/"comparison.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
