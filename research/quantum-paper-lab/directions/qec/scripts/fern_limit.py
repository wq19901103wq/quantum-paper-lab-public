"""Table III, finite repetition-code roots versus the infinite-length criterion."""

import argparse, csv, json, math
from fractions import Fraction as F
from pathlib import Path
import fern_whaley as fw

LN2 = math.log(2)
LENGTHS = (128, 1024, 65536, 10**6, 10**8, 20 * 10**9)
PRINTED = ("6.06394190", "10.69243112", "10.79171085")
HALF = F(5, 10**11)  # probability


def factors(p, c):
    """Return q, A and B squared using rational-safe channel probabilities."""
    x, y, z = fw.COLUMNS[c][1](p)
    if isinstance(p, F):
        x, y, z = map(F, (x, y, z))
    q = x + y
    a = (x - y) ** 2 / q + (1 - q - 2 * z) ** 2 / (1 - q)
    return q, a, 4 * q * (1 - q)


def certificate(c):
    """Bounds use only rational operations, including the test on exp(13.6)."""
    mid = F(PRINTED[c]) / 100
    lo, a, b = factors(mid - HALF, c)
    hi, h, j = factors(mid + HALF, c)
    # log(x) <= x-1 and log(x) >= 1-1/x
    left = (b / a**2 - 1) / 2
    right = (1 - h**2 / j) / 2
    if not (
        F(9, 100) < lo / (1 - lo) < hi / (1 - hi) < F(16, 100)
        and left < F(27, 10**11)
        and right > F(85, 10**11)
    ):
        raise ArithmeticError("endpoint bounds failed")
    n0, n1 = 16 * 10**9, 24 * 10**9
    exp_l = sum(F(136, 10) ** k / math.factorial(k) for k in range(24))
    if not (
        120000**2 < n0
        and n1 < 160000**2
        and n1 * F(27, 10**11) < 7
        and n0 * F(85, 10**11) == F(136, 10)
        and 13 * 3**7 * 2 < 120000
        and F(3, 10) * exp_l > 160000
    ):
        raise ArithmeticError("uniform separation failed")
    return dict(min_n=n0, max_n=n1, d_left_upper=str(left), d_right_lower=str(right))


def central(n):
    """Probability of floor(n/2) under fair flips."""
    m = n // 2
    if m < 1000:
        return math.comb(n, m) / 2**n
    # log binom(2m,m) - 2m log(2), first omitted term -1/(640m^5)
    v = math.exp(-0.5 * math.log(math.pi * m) - 1 / (8 * m) + 1 / (192 * m**3))
    return v if n % 2 == 0 else v * n / (n + 1)


def scaled_x(n, q):
    """X entropy divided by B**n. Pair complementary weights about n/2."""
    if not 0 < q < 0.5 or n < 1:
        raise ValueError("outside low-noise branch")
    step = math.log((1 - q) / q)
    weight = central(n)
    terms = []
    for k in range(n // 2, -1, -1):
        t = (n - 2 * k) * step / 2
        if t > 60:
            break
        if t == 0:
            terms.append(weight)
        else:
            u = math.exp(-2 * t)
            terms.append(
                weight * math.exp(-t) * ((1 + u) * math.log1p(u) / u + 2 * t) / LN2
            )
        weight *= k / (n - k + 1)
    return math.fsum(terms)


def scaled_z(n, p, c):
    """(1-Z entropy) divided by A**n. Sum any unit-bias atom separately."""
    x, y, z = fw.COLUMNS[c][1](p)
    q = x + y
    u, v = ((x - y) / q) ** 2, ((1 - q - 2 * z) / (1 - q)) ** 2
    base = q * u + (1 - q) * v
    floor = q if c == 2 else 0.0
    plateau = (floor / base) ** n
    terms = [plateau]
    for k in range(1, 4000):
        ratio = 1.0 if k == 1 else (q * u**k + (1 - q) * v**k) / base
        moment = ratio**n - plateau
        terms.append(moment / (LN2 * 2 * k * (2 * k - 1)))
        # All remaining series weights are positive and sum to less than one.
        if moment < 1e-16:
            return math.fsum(terms)
    raise ArithmeticError("entropy series did not converge")


def log_ratio(n, p, c):
    q, a, b = factors(p, c)
    return n * (0.5 * math.log(b) - math.log(a)) + math.log(
        scaled_x(n, q) / scaled_z(n, p, c)
    )


def root(n, c, printed_line=False):
    lo, hi = 0.04, 0.15

    def test(p):
        q, a, b = factors(p, c)
        if printed_line:
            x, y, z = fw.COLUMNS[c][1](p)
            return math.sqrt(b) - (x - y) ** 2 - (1 - q - 2 * z) ** 2
        return log_ratio(n, p, c) if n else math.sqrt(b) - a

    if not test(lo) < 0 < test(hi):
        raise ArithmeticError("no bracket")
    for _ in range(52):
        p = (lo + hi) / 2
        if test(p) > 0:
            hi = p
        else:
            lo = p
    return 50 * (lo + hi)


def compute():
    rows = []
    bounds = []
    for c, label in enumerate(PRINTED):
        paper = float(label)
        limit = root(0, c)
        bounds.append(
            dict(column=c, **certificate(c), literal_intermediate_pct=root(0, c, True))
        )
        for n in [0] + [m + i for m in LENGTHS for i in (0, 1)]:
            p = root(n, c) if n else limit
            row = dict(
                column=c,
                n=n or "infinity",
                paper_pct=paper,
                calculated_pct=p,
                delta_pp=p - paper,
                within_print=abs(p - paper) <= fw.TOLERANCE,
                delta_from_limit_pp=p - limit,
            )
            for side, offset in [("low", -0.0001), ("high", 0.0001)]:
                ref = limit / 100 + offset
                q, a, b = factors(ref, c)
                x = math.sqrt(b) * (scaled_x(n, q) ** (1 / n) if n else 1)
                z = a * (scaled_z(n, ref, c) ** (1 / n) if n else 1)
                row.update(
                    {
                        side + "_x_root": x,
                        side + "_z_info_root": z,
                        side + "_diff": x - z,
                    }
                )
            rows.append(row)
    return dict(endpoint_checks=bounds, rows=rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, required=True)
    f = ap.parse_args().output
    result = compute()
    f.parent.mkdir(exist_ok=True, parents=True)
    f.write_text(json.dumps(result, indent=2) + "\n")
    with f.with_name("comparison.csv").open("w", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=result["rows"][0], lineterminator="\n")
        w.writeheader()
        w.writerows(result["rows"])


if __name__ == "__main__":
    main()
