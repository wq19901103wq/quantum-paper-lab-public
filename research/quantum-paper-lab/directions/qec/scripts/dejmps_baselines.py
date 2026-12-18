"""Compare the three Bennett rotation rules with Deutsch, using archived PS readings."""
import argparse
import csv
from fractions import Fraction
from itertools import combinations_with_replacement, permutations
import json
from math import fsum
from pathlib import Path

import bbpssw_grid
from dejmps_breeding import STARTS, read_csv, step, werner

DATA = Path(__file__).resolve().parents[1] / "results/dejmps-20261214"
RULES = ("four", "corrected", "Bx")
TOL = 1e-12


def raw(state, rule):
    """Unnormalized populations in singlet, Phi+, Phi-, Psi+ order."""
    a, b, c, d = state
    good = a*a + d*d
    x, y, z = 2*b*c, b*b+c*c, 2*a*d
    if rule == "Bx":
        return good, z, y, x
    total = x+y+z
    if rule == "four":
        return (good,) + tuple((total+t)/4 for t in (x, y, z))
    if rule == "corrected":
        return (good,) + (total/3,)*3
    raise ValueError(rule)


def conjugacies(rule):
    # A homogeneous quadratic is determined by e_i and e_i+e_j (i < j).
    probes = [tuple(Fraction((i, j).count(k)) for k in range(4))
              for i, j in combinations_with_replacement(range(4), 2)]

    def agrees(order, state):
        a, b, c, d = (state[i] for i in order)
        expected = (a*a+b*b, 2*c*d, c*c+d*d, 2*a*b)
        out = raw(state, rule)
        return tuple(out[i] for i in order) == expected

    return [(0, *p) for p in permutations((1, 2, 3))
            if all(agrees((0, *p), state) for state in probes)]


def basin():
    hits, falls, drift, escaped = [], 0, 0., 0
    for i in range(50, 101):
        for j in range(101-i):
            for k in range(101-i-j):
                s = tuple(v/100 for v in (i, j, k, 100-i-j-k))
                fell = False
                for n in range(101):
                    if i == 50:
                        drift = max(drift, abs(s[0]-.5))
                    elif s[0] <= .5:
                        escaped += 1
                        break
                    elif 1-s[0] <= TOL:
                        hits.append(n)
                        break
                    if n == 100:
                        break
                    p, nxt = step(s, "DE")
                    if i == 50:
                        distance = (2*s[0]-1)*(1-2*s[1])/p
                        nxt = ((1+distance)/2, *nxt[1:])
                    fell |= nxt[0] < s[0]-TOL
                    s = nxt
                falls += fell
    return dict(hits=len(hits), latest=max(hits), decreased=falls,
                escaped=escaped, boundary_max_error=drift)


def block(f, k):
    """k independent Werner sources and one target; keep all sources on even parity."""
    if k < 1 or not isinstance(k, int) or not 0 <= f <= 1:
        raise ValueError("invalid block")
    q = (1-f)/3
    t = f-q
    p = (1+t**(k+1))/2
    fidelity = (f*f+f*q+2*q*q+f*t**k)/(2*p)
    return p, k*p/(k+1), fidelity


def near_boundary():
    """Outward bounds for ten rounds on 1/2 <= A <= 11/20, no final-quality cut."""
    archive = DATA.parent / "dejmps-stopping-20261215/metrics.json"
    ratio = Fraction(json.loads(archive.read_text())["fixed_ten"]["upper_rounded_up"])
    f = Fraction(11, 20)
    corrected = Fraction(1)
    for _ in range(10):
        _, keep, f = block(f, 1)
        corrected *= keep
    # A single k>=2 retains at least 1/3. All k=1 retains at least (5/18)^10.
    multi_floor = min(Fraction(1, 3)/4**9, Fraction(5, 18)**10)
    pair_floor = Fraction(5, 18)/4**9

    def upper(floor):
        return -(-ratio*corrected*10**6 // floor)/10**6

    return dict(interval=[.5, .55], corrected_yield_max=float(corrected),
                corrected_ratio_bound=float(ratio), variable_upper=upper(multi_floor),
                pair_upper=upper(pair_floor))


def run(output):
    refs = {}
    for fig, count in ((1, 121), (2, 11)):
        table = read_csv(DATA/f"figure{fig}.csv")
        refs.update({(fig, float(r["initial"]), int(r["round"])): r for r in table})
        if len(table) != count:
            raise ValueError("Incomplete figure")
    rows, gate_error, grid_error = [], 0., 0.
    for f in STARTS:
        de = werner(f)
        states = dict.fromkeys(RULES, de)
        retained = dict.fromkeys(("DE", *RULES), 1.)
        for n in range(11):
            if n:
                p, de = step(de, "DE")
                retained["DE"] *= p/2
                for rule in RULES:
                    prev = states[rule]
                    weights = raw(prev, rule)
                    prob = fsum(weights)
                    states[rule] = tuple(v/prob for v in weights)
                    retained[rule] *= prob/2
                    if rule == "corrected":
                        corrected_p = prob
                    if rule != "four":
                        # bbpssw_grid uses singlet, Psi+, Phi-, Phi+.
                        q, v = bbpssw_grid.step((prev[0], *prev[:0:-1]), rule == "Bx")
                        grid_error = max(grid_error, abs(q-prob), abs(v[0]-states[rule][0]),
                                         *(abs(x-y) for x, y in zip(v[1:], states[rule][:0:-1])))
            row = dict(initial=f, round=n, A=de[0], B=de[1], C=de[2], D=de[3],
                       retained=retained["DE"])
            for rule, state in states.items():
                row.update(zip((rule+"_"+k for k in ("singlet", "PhiP", "PhiM", "PsiP")), state))
                row[rule+"_retained"] = retained[rule]
                row[rule+"_ratio"] = retained["DE"]/retained[rule]
            if f >= .55 or f == .5:
                ref = refs[1, f, n]
                values = dict(zip(("simulation", "B", "C", "D"), de))
                values["bennett_fidelity"] = states["corrected"][0]
                if n:
                    values.update(acceptance=p, bennett_acceptance=corrected_p)
                gate_error = max(gate_error, *(abs(v-float(ref[k])) for k, v in values.items()))
                for fig, value in ((1, de[0]), (2, retained["DE"]*1024)):
                    if (fig, f, n) in refs:
                        paper = float(refs[fig, f, n]["paper"])
                        row[f"fig{fig}_paper"] = paper
                        row[f"fig{fig}_value"] = value
                        row[f"fig{fig}_delta"] = value-paper
            rows.append(row)

    metrics = dict(gate_error=gate_error, grid_error=grid_error, basin=basin(),
                   near_boundary=near_boundary(),
                   permutations={rule: conjugacies(rule) for rule in RULES},
                   paper_reproduced=False)
    for fig, tol in ((1, .015), (2, 1/147)):
        key = f"fig{fig}_delta"
        errors = [abs(r[key]) for r in rows if key in r]
        metrics[f"figure{fig}"] = dict(points=len(errors), tolerance=tol,
                                      matched=sum(x <= tol for x in errors), max_abs=max(errors))
    metrics["ten_round_max_sampled"] = {
        rule: max(r[rule+"_ratio"] for r in rows if r["round"] == 10) for rule in RULES}
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, dict.fromkeys(k for r in rows for k in r), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    output.write_text(json.dumps(metrics, indent=2)+"\n")
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
