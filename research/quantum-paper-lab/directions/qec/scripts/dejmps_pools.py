"""Ten-round retention for all integer pools and a closed Werner interval; standard library only."""

import argparse
import csv
import json
import math
from pathlib import Path
from dejmps_finite import protocol_data, all_success_log, log_distribution, figure_check

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "results/dejmps-finite-20261216/metrics.json"
STARTS = (0.5, 0.501, 0.51, 0.525, 0.55)
C = 800.0


# For a retained pair to survive thinning in round t, all 2**(9-t)
# successful ancestors in that round must survive. No independence between
# different final pairs is required for this expectation bound.
UNIT = 1 << 72


def ceil_div(n, d):
    return (n + d - 1) // d


def round_bounds(lo, hi, denominator, twirl):
    """Integer enclosures for each p_t, in units of 2^-72.

    Unnormalized Bell weights have one shared scale for both endpoints.
    The update has nonnegative coefficients, including after twirling.
    """
    lower = (3 * lo,) + (denominator - hi,) * 3
    upper = (3 * hi,) + (denominator - lo,) * 3

    def advance(w):
        a, b, c, d = w
        good = a * a + b * b
        if twirl:
            return (3 * good,) + ((c + d) ** 2 + 2 * a * b,) * 3
        return (good, 2 * c * d, c * c + d * d, 2 * a * b)

    for _ in range(10):
        # p = (1 + ((u-v)/(u+v))**2)/2, u=A+B, v=C+D.
        u0, v0 = sum(lower[:2]), sum(lower[2:])
        u1, v1 = sum(upper[:2]), sum(upper[2:])
        left = UNIT * (u0 - v1) // (u0 + v1)
        right = ceil_div(UNIT * (u1 - v0), u1 + v0)
        minimum = max(0, left, -right)
        maximum = max(abs(left), abs(right))
        yield (
            (UNIT**2 + minimum**2) // (2 * UNIT),
            ceil_div(UNIT**2 + maximum**2, 2 * UNIT),
        )
        lower, upper = advance(lower), advance(upper)
        shift = max(0, max(upper).bit_length() - 72)
        lower = tuple(x >> shift for x in lower)
        upper = tuple(ceil_div(x, 1 << shift) for x in upper)


def interval_cap(lo, hi, denominator):
    direct = round_bounds(lo, hi, denominator, False)
    baseline = round_bounds(lo, hi, denominator, True)
    bound = UNIT
    for t, ((_, p), (q, _)) in enumerate(zip(direct, baseline)):
        if t and p > q:  # The initial Werner probabilities are exactly equal.
            factor = ceil_div(UNIT * p, q)
            for _ in range(9 - t):
                factor = ceil_div(factor**2, UNIT)
            bound = ceil_div(bound * factor, UNIT)
    return bound


def continuous():
    # 0.50=10/20 and 0.55=11/20. Adjacent closed cells share endpoints.
    top = 20
    scale = 20 << top
    todo = [(10 << top, 11 << top, 0)]
    count, covered, deepest, largest = 0, 0, 0, 0
    unresolved = []
    while todo:
        lo, hi, depth = todo.pop()
        cap = interval_cap(lo, hi, scale)
        if cap <= int(C) * UNIT:
            covered += hi - lo
            count += 1
            deepest = max(deepest, depth)
            largest = max(largest, cap)
        elif depth < top:
            mid = (lo + hi) // 2
            todo.extend([(lo, mid, depth + 1), (mid, hi, depth + 1)])
        else:
            unresolved.append([lo, hi])
    if covered + sum(b - a for a, b in unresolved) != 1 << top:
        raise ArithmeticError("interval coverage error")
    return dict(
        A=[0.5, 0.55],
        cells=count,
        max_depth=deepest,
        unresolved_numerators=unresolved,
        denominator=scale,
        largest_cap_numerator=largest,
        unit=UNIT,
        upper_milli=ceil_div(1000 * largest, UNIT) if not unresolved else None,
    )


def bin_expect(values, n, p):
    """Nonnegative sum, normalized mode-centered weights; no subtraction."""
    if p == 1:
        return values[n]
    if p == 0:
        return values[0]
    mode = min(n, int((n + 1) * p))
    terms, weights = [values[mode]], [1.0]
    w = 1.0
    for j in range(mode, 0, -1):
        w *= j * (1 - p) / ((n - j + 1) * p)
        weights.append(w)
        terms.append(w * values[j - 1])
    w = 1.0
    for j in range(mode, n):
        w *= (n - j) * p / ((j + 1) * (1 - p))
        weights.append(w)
        terms.append(w * values[j + 1])
    return math.fsum(terms) / math.fsum(weights)


def backward(ps, maximum):
    """Return V_0(0..maximum); recursive support shrinks by two."""
    if not ps:
        return list(map(float, range(maximum + 1)))
    nxt = backward(ps[1:], maximum // 2)
    paired = [bin_expect(nxt, n, ps[0]) for n in range(maximum // 2 + 1)]
    return [paired[m // 2] for m in range(maximum + 1)]


def linear_bound(ps):
    y, loss = 1.0, 0.0
    for p in ps:
        y *= p / 2
        loss = p / 2 * (loss + 1)
    return y, loss


def certify(a):
    d, b = [list(map(float, item[0])) for item in protocol_data(a)]
    # Round zero is exactly the same Werner operation in the two protocols.
    assert all(x <= y for x, y in zip(d[:3], b[:3]))
    yd, _ = linear_bound(d[3:])
    yb, lb = linear_bound(b[3:])
    assert C * yb > yd
    threshold = math.ceil(C * lb / (C * yb - yd)) + 1
    assert threshold <= 10000
    vd, vb = (backward(ps[3:], threshold - 1) for ps in (d, b))
    assert all(x == 0 for x in vd[:128] + vb[:128])
    ratios = [vd[m] / vb[m] for m in range(128, threshold)]
    peak = max(ratios)
    arg = 128 + ratios.index(peak)
    tail = threshold * yd / (threshold * yb - lb)
    assert peak * (1 + 1e-8) < C and tail < C
    return dict(
        A=a,
        k=3,
        zero_below=128,
        finite_last=threshold - 1,
        checked=len(ratios),
        max_suffix_ratio=peak,
        argmax=arg,
        suffix_limit=yd / yb,
        tail_start=threshold,
        tail_upper=tail,
        all_N_upper=C,
        gap_to_1000=C - 1000,
        prefix_p_D=d[:3],
        prefix_p_B=b[:3],
        suffix_y_D=yd,
        suffix_y_B=yb,
        suffix_loss_B=lb,
        classification="numerical_bound_not_directed_interval",
    )


def regression():
    old = json.loads(ARCHIVE.read_text())
    error = 0.0
    # Independent closed all-success path, compared with old log-space DP.
    for n, a, led, leb, *_ in old["log_rows"]:
        if n == 1024:
            for (ps, _), ref in zip(protocol_data(a), (led, leb)):
                error = max(error, abs(all_success_log(n, ps) - ref))
    assert error < 1e-6  # old archive stores only ten significant digits
    live_error = max(
        abs(all_success_log(1024, ps) - log_distribution(1024, ps)[0])
        for a in STARTS
        for ps, _ in protocol_data(a)
    )
    assert live_error < 1e-9
    retained = []
    for row in old["rows"]:
        if row[0] == 2048 and row[1] in (0.65, 0.7, 0.75, 0.8):
            a = row[1]
            logs = [log_distribution(2048, ps)[0] for ps, _ in protocol_data(a)]
            ratio = math.exp(logs[0] - logs[1])
            assert math.isclose(ratio, row[7], rel_tol=1e-8)
            retained.append(
                dict(
                    A=a,
                    N=2048,
                    ratio=ratio,
                    status="above" if ratio > 1100 else "below",
                )
            )
    assert len(retained) == 4
    return dict(
        live_log_max_abs_diff=live_error,
        live_log_tolerance=1e-9,
        old_log_max_abs_diff=error,
        old_log_rounding_tolerance=1e-6,
        far_boundary=retained,
    )


def run(output):
    records = [certify(a) for a in STARTS]
    fig = figure_check({})
    fig.pop("grid")
    full = continuous()
    out = dict(
        rounds=10,
        window=[900, 1100],
        N_domain="all integers N>=1024",
        A_domain=list(STARTS),
        continuous_A_covered=not full["unresolved_numerators"],
        continuous=full,
        bounds=records,
        regression=regression(),
        figure2=fig,
        paper_reproduced=False,
        status="five numerical comparisons plus separate interval bound",
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    with output.with_name("comparison.csv").open("w", newline="") as stream:
        fields = [
            "A",
            "checked",
            "finite_last",
            "max_suffix_ratio",
            "argmax",
            "tail_start",
            "tail_upper",
            "all_N_upper",
            "gap_to_1000",
        ]
        writer = csv.DictWriter(
            stream, fieldnames=fields, extrasaction="ignore", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(records)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
