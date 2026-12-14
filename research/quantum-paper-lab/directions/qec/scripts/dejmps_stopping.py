"""Bound the ten-round DEJMPS/BBPSSW yield ratio and partition first hits."""
import argparse
import csv
import json
from decimal import Decimal as D, Rounded, localcontext
from pathlib import Path

REFERENCE = Path(__file__).resolve().parents[1] / "results/dejmps-20261214/figure2.csv"
STARTS = [501, 505, 510, 525, *range(550, 1000, 50)]


def coefficients(rounds):
    """Positive integer coefficients of the two yield-ratio polynomials.

    Evaluate at a power of ten and unpack. Each coefficient is bounded by
    the sum at t=1, below 36**degree. Trap even a loss of trailing zeros.
    """
    if not 1 <= rounds <= 10:
        raise ValueError("rounds must be between 1 and 10")
    degree = 2 ** (rounds + 1) - 2
    width = len(str(36 ** degree))
    size = (degree + 1) * width
    with localcontext() as ctx:
        ctx.prec = ctx.Emax = size + 1
        ctx.traps[Rounded] = True
        a = u = 3 + 6 * D(10) ** width
        b = c = d = v = D(1)
        prod_d = prod_b = D(1)
        for j in range(1, rounds + 1):
            a, b, c, d = 3*(a*a+b*b), 6*c*d, 3*(c*c+d*d), 6*a*b
            u, v = 3*(u*u+v*v), 2*u*v+4*v*v
            sd, sb = a+b+c+d, u+3*v
            if j < rounds:
                prod_d *= sd
                prod_b *= sb

        def unpack(value):
            digits = format(value, "f").zfill(size)
            if len(digits) != size:
                raise ArithmeticError("unexpected polynomial degree")
            return [int(digits[i-width:i]) for i in range(size, 0, -width)]

        return unpack(sd * prod_b), unpack(sb * prod_d)


def upper_bound(rounds=10):
    num, den = coefficients(rounds)
    if min(num + den) <= 0:
        raise ArithmeticError("nonpositive coefficient")
    # Integer ceiling, so a floating-point quotient cannot round the bound down.
    micro = max((n * 10**6 + d - 1) // d for n, d in zip(num, den))
    return {"degree": len(num)-1, "upper_rounded_up": format(D(micro)/10**6, ".6f")}


def trajectory(initial, deutsch, limit, stop_error=None):
    """Store infidelity directly, including values much smaller than the precision of 1-F."""
    a = initial
    b = c = d = (1-a)/3
    retained = 1
    for step in range(1, limit+1):
        good, x, y, z = a*a+b*b, 2*c*d, c*c+d*d, 2*a*b
        bad = x+y+z
        p = good+bad
        retained *= p/2
        error = bad/p
        yield error, step, retained
        if stop_error is not None and error <= stop_error:
            return
        a = good/p
        if deutsch:
            b, c, d = x/p, y/p, z/p
        else:
            b = c = d = error/3
    if stop_error is not None:
        raise ArithmeticError("Bennett round budget exhausted")


def intervals(initial):
    """Return [lo, hi) target infidelities with constant first-hit rounds."""
    dt = list(trajectory(initial, True, 10))
    floor = min(row[0] for row in dt)
    bt = list(trajectory(initial, False, 1024, floor))
    high = 1-initial
    i = j = 0
    while high > floor:
        while dt[i][0] >= high:
            i += 1
        while bt[j][0] >= high:
            j += 1
        ed, rd, yd = dt[i]
        eb, rb, yb = bt[j]
        low = max(ed, eb)
        ratio = yd/yb
        yield dict(initial=initial, error_lo=low, error_hi=high,
                   deutsch_rounds=rd, bennett_rounds=rb, deutsch_yield=yd,
                   bennett_yield=yb, ratio=ratio, near_1000=900 <= ratio <= 1100)
        high = low


def partition(precision):
    with localcontext() as ctx:
        ctx.prec = precision
        return [{k: format(v, ".19e") if isinstance(v, D) else v for k, v in row.items()}
                for start in STARTS for row in intervals(D(start)/1000)]


def compare_fixed():
    with REFERENCE.open() as f:
        rows = list(csv.DictReader(f))
    if [D(r["initial"]) for r in rows] != [D(i)/20 for i in range(10, 21)]:
        raise ValueError("unexpected input grid")
    ratios, diffs = {}, []
    for row in rows:
        a = D(row["initial"])
        ed, _, yd = list(trajectory(a, True, 10))[-1]
        eb, _, yb = list(trajectory(a, False, 10))[-1]
        values = dict(fidelity=1-ed, fraction=yd, bennett_fidelity=1-eb,
                      bennett_fraction=yb, ratio=yd/yb)
        diffs.extend(abs(v-D(row[k])) for k, v in values.items())
        ratios[str(a)] = float(yd/yb)
    if max(diffs) >= D("1e-12"):
        raise ArithmeticError("gate comparison failed")
    return {"ratios": ratios, "max_abs_diff": float(max(diffs)), **upper_bound()}


def run(output):
    fixed = compare_fixed()
    rows = partition(90)
    if rows != partition(50):
        raise ArithmeticError("first-hit results depend on working precision")
    hits = [row for row in rows if row["near_1000"]]
    metrics = dict(fixed_ten=fixed, first_hits=dict(
        interval="target error 1-F in [error_lo,error_hi), endpoints shown to 20 significant digits",
        starts_thousandths=STARTS, precisions=[50, 90], bins=len(rows),
        diagnostic_window=[900, 1100], matching_bins=hits),
        paper_reproduced=False, limitation="Paper gives no exact start or stopping rule for ~1000x.")
    output.parent.mkdir(exist_ok=True, parents=True)
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")
    with output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
