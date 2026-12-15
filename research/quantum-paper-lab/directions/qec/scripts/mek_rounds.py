"""Table I free-prefix one-round consistency; Python 3 standard library only."""
import argparse
import csv
import hashlib
import json
import math
from decimal import Decimal
from fractions import Fraction as F
from pathlib import Path

import mek_switches as figures

DATA = Path(__file__).resolve().parents[1] / "results/mek-20261214"
A_ACCEPT = (1, -10, 58, -192, 400, -544, 480, -256, 64)
A_WRONG = (0, 0, 9, -56, 160, -256, 240, -128, 32)
A_EITHER = (0, 0, 13, -80, 228, -368, 352, -192, 48)
TOL = F("0.05")


def poly(coeffs, p):
    v = F(0)
    for c in reversed(coeffs):
        v = v*p + c
    return v


def step(letter, p):
    """Exact (single-output conditional error, acceptance)."""
    if letter == "A":
        a = poly(A_ACCEPT, p)
        return poly(A_WRONG, p)/a, a
    if letter != "B":
        raise ValueError(letter)
    z = 1-2*p
    a = (1+15*z**8)/16
    return (1-15*z**7+15*z**8-z**15)/(32*a), a


def advance(letter, state):
    q, c = state
    e, a = step(letter, q)
    return e, c*(5 if letter == "A" else 15)/a


def schedule(seq, state=(F("0.01"), F(1))):
    for letter in seq:
        state = advance(letter, state)
    return state


def error_bin(text):
    d = Decimal(text)
    unit = F(Decimal(1).scaleb(d.adjusted()))
    e = F(d)
    return (e*F("0.95") if e == unit else e-unit/2, e+unit/2)


def factor_bin(text):
    d = Decimal(text)
    half = F(Decimal("0.5").scaleb(d.as_tuple().exponent))
    return F(d)-half, F(d)+half


def overlap(a, b):
    return max(a[0], b[0]) <= min(a[1], b[1])


def inside(x, bounds):
    return bounds[0] <= x <= bounds[1]


def image(letter, error, cost):
    """Endpoint image on [0, 1/2]; monotonicity established in report."""
    lo, hi = (step(letter, p) for p in error)
    n = 5 if letter == "A" else 15
    return (lo[0], hi[0]), (n*cost[0]/lo[1], n*cost[1]/hi[1])


def load():
    with (DATA/"table1.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    out = {}
    for r in rows:
        cost = F(r["paper_cost"])
        # Table I in C4DistillationX.tex prints 9.0 and 3.0. The numeric CSV drops trailing zeros.
        factor_text = {"BAA": "9.0", "BBA": "3.0"}.get(r["sequence"], r["paper_factor"])
        if F(factor_text) != F(r["paper_factor"]):
            raise ValueError("Table I factor changed")
        out[r["sequence"]] = dict(cost=(cost-TOL, cost+TOL),
            error=error_bin(r["paper_error"]), factor=factor_bin(factor_text),
            printed={k: F(r["paper_"+k]) for k in ("cost", "error", "factor")})
    return out


def baseline(state, pure):
    for label, (e, c) in pure.items():
        if e <= state[0]:
            return label, c/state[1]
    raise ValueError("three B rounds insufficient")


def record(kind, seq, axis, printed, value, bounds, **extra):
    return dict(kind=kind, sequence=seq, axis=axis, paper=printed,
                value=value, delta=value-printed, lower=bounds[0], upper=bounds[1],
                compatible=inside(value, bounds), **extra)


def witness(table, pure):
    # One rational seed, no fitting/rounding grid. Fix the last printed cost
    # at its centre; derive the preceding costs backwards with exact accepts.
    q = F("0.0009")
    accepts = []
    for _ in range(3):
        e, a = step("A", q)
        accepts.append(a)
        q = e
    c = F("696.6")
    for a in accepts:
        c *= a/5
    seed = (F("0.0009"), c)
    states = {s: schedule(s) for s in table if s.startswith("B")}
    states.update({"A"*i: schedule("A"*(i-1), seed) for i in range(1, 5)})
    rows = []
    for s, state in states.items():
        b, r = baseline(state, pure)
        for axis, value in zip(("error", "cost", "factor"), (*state, r)):
            rows.append(record("free_prefix_witness", s, axis,
                table[s]["printed"][axis], value, table[s][axis], baseline=b))
    return states, rows


def build():
    table = load()
    pure = {"B"*i: schedule("B"*i) for i in range(1, 4)}
    states, rows = witness(table, pure)
    edges = []
    for child in table:
        parent = child[:-1]
        if parent not in table:
            continue
        letter = child[-1]
        err, cost = image(letter, table[parent]["error"], table[parent]["cost"])
        b, _ = baseline(states[child], pure)
        factor = (pure[b][1]/cost[1], pure[b][1]/cost[0])
        ok = all(overlap(v, table[child][axis]) for axis, v in
                 (("error", err), ("cost", cost), ("factor", factor)))
        edges.append(dict(parent=parent, child=child, letter=letter,
            error_image=err, cost_image=cost, factor_image=factor,
            boxes_overlap=ok, baseline=b,
            witness_recurrence=advance(letter, states[parent]) == states[child],
            baseline_scope="fixed p=0.01 exact pure B; witness certifies selection"))
        for axis, bounds in (("error", err), ("cost", cost), ("factor", factor)):
            rows.append(dict(kind="one_round_image", sequence=child, parent=parent,
                axis=axis, paper=table[child]["printed"][axis],
                value=sum(bounds)/2, delta=sum(bounds)/2-table[child]["printed"][axis],
                lower=bounds[0], upper=bounds[1],
                compatible=overlap(bounds, table[child][axis])))
    fixed = {}
    for s in table:
        state = schedule(s)
        b, r = baseline(state, pure)
        fixed[s] = state
        for axis, value in zip(("error", "cost", "factor"), (*state, r)):
            rows.append(record("fixed_p", s, axis, table[s]["printed"][axis],
                               value, table[s][axis], baseline=b))
    # Reuse the archived-vector inversion, including calibration uncertainty.
    fig = [r for r in figures.collect() if r["variant"] == "exact"]
    fig_errors = {}
    minimal = []
    for r in fig:
        seq, axis = r["sequence"], r["axis"]
        if r["mode"] != "mixed" or seq not in table:
            continue
        bounds = tuple(F(str(r[k])) for k in ("calibrated_lo", "calibrated_hi"))
        if axis == "error":
            fig_errors[seq] = bounds
        rows.append(dict(kind="figure7", sequence=seq, axis=axis,
            paper=table[seq]["printed"][axis], value=r["figure"],
            delta=r["figure"]-float(table[seq]["printed"][axis]),
            lower=bounds[0], upper=bounds[1],
            compatible=overlap(bounds, table[seq][axis]),
            linewidth_compatible=r["table_linewidth_compatible"]))
        if axis == "error" and not overlap(bounds, table[seq]["error"]):
            minimal.append(dict(constraints=[f"table:{seq}:error", f"figure7:{seq}:error"],
                gap=bounds[0]-table[seq]["error"][1],
                deletion_checks=[True, True],
                reason="two nonempty disjoint intervals; dropping either leaves the other"))
    # Recurrence-containing minimal triples: each deletion has a witness.
    for edge in edges:
        parent, child, letter = edge["parent"], edge["child"], edge["letter"]
        if child not in fig_errors:
            continue
        predicted = edge["error_image"]
        observed = fig_errors[child]
        if overlap(predicted, observed):
            continue
        free_q = states[parent][0]
        fixed_q = fixed[parent][0]
        checks = [inside(step(letter, fixed_q)[0], observed),
                  inside(free_q, table[parent]["error"]) and
                  inside(sum(observed)/2, observed),
                  inside(free_q, table[parent]["error"])]
        # deletion order: table bound, recurrence, figure bound.
        minimal.append(dict(constraints=[f"table:{parent}:error",
            f"recurrence:{parent}->{child}", f"figure7:{child}:error"],
            predicted=predicted, observed=observed,
            gap=max(observed[0]-predicted[1], predicted[0]-observed[1]),
            deletion_checks=checks,
            deletion_witnesses=[dict(parent_error=fixed_q,
                child_error=step(letter, fixed_q)[0]),
                dict(parent_error=free_q, child_error=sum(observed)/2),
                dict(parent_error=free_q, child_error=step(letter, free_q)[0])]))
    # Fig.6 is a curve versus initial p, not a sequence of recursive vertices.
    reference = json.loads((DATA/"reference.json").read_text())
    f6_count, f6_pass, max_delta = 0, 0, 0.
    for seq, vertices in reference["regionplot"].items():
        for x, y in vertices:
            p = 10**(-1.5-4*(x-94.65)/(856.72-94.65))
            e = Decimal(str(p))
            for letter in seq:
                e = figures.model.error_map(letter, "exact", e)
            observed = 10**(-(483.185-y)/15.6995)
            delta = math.log10(float(e)/observed)*15.6995
            f6_count += 1
            f6_pass += abs(delta) <= .2
            max_delta = max(max_delta, abs(delta))
    e0, a0 = step("A", F("0.01"))
    either = poly(A_EITHER, F("0.01"))/a0
    summary = dict(
        source="https://arxiv.org/pdf/1204.4221v1",
        input_sha256={name: hashlib.sha256((DATA/name).read_bytes()).hexdigest()
                      for name in ("table1.csv", "reference.json")},
        arithmetic="Fraction exact for table and recurrence; floats for plot inversion",
        tolerance=dict(cost=.05, error="one significant digit half-up, closed hull",
                       factor="half last printed digit of Table I", figure6_pt=.2,
                       figure7_half_width_pt=2.6705),
        edges=edges, free_prefix_witness=states,
        free_prefix_all_metrics_pass=all(r["compatible"] for r in rows
                                       if r["kind"] == "free_prefix_witness"),
        table_only_contradiction=(False if all(r["compatible"] for r in rows
            if r["kind"] == "free_prefix_witness") and
            all(e["witness_recurrence"] for e in edges) else None),
        witness_factor_within_point05=all(abs(r["delta"]) <= TOL for r in rows
            if r["kind"] == "free_prefix_witness" and r["axis"] == "factor"),
        minimal_conflicts=minimal,
        pure_B={s: dict(error=st[0], cost=st[1]) for s, st in pure.items()},
        output_convention=dict(single_error=e0, either_error=either,
            pair_cost=10/a0, per_output_cost=5/a0,
            scope="two equal marginals; separate groups before next round"),
        figure6=dict(count=f6_count, passed=f6_pass, max_abs_pt=max_delta),
        figure7=dict(cost_count=sum(r["axis"] == "cost" for r in fig),
            error_count=sum(r["axis"] == "error" for r in fig),
            calibrated_passed=sum(r["calibrated_ok"] for r in fig),
            missing_errors=["BBB", "BAAA"],
            scope="calibration corner envelope reused; conditional, not confidence"),
        status="partial reproduction; free-prefix table feasible, fixed p and fine plot differ",
        comparisons=rows)
    return summary


def clean(value):
    if isinstance(value, F):
        return float(value)
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="DIR/metrics.json")
    args = parser.parse_args()
    result = clean(build())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+"\n")
    rows = result["comparisons"]
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with (args.output.parent/"comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
