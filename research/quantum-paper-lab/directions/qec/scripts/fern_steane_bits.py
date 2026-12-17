"""Single-axis binary adaptive Steane calculation for Fern Table IV."""
import argparse
import csv
import itertools
import json
import math
import os
import shlex
import sys
import subprocess
import tempfile
from contextlib import contextmanager
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

PAPER = {0: 11.00278644, 1: 10.94286393, 2: 10.95683308, 3: 10.9600}
LOW_TOL = 5e-9
HIGH_TOL = 0.0005
COLUMNS = tuple(range(1, 8))
FANO_PERMS = tuple(
    tuple((lambda x: ((x >> 2 & 1) * a ^ (x >> 1 & 1) * b ^ (x & 1) * c))(i)
          for i in COLUMNS)
    for a, b, c in itertools.product(range(1, 8), repeat=3)
    if len({a, b, c}) == 3 and a ^ b != c
)


def entropy(q):
    return -math.fsum(x * math.log2(x) for x in (q, 1.0 - q) if x > 0.0)


def canonical(q):
    return min(q, 1.0 - q)


@lru_cache(None)
def patterns():
    # Partition 128 binary strings by syndrome and total parity.
    rows = [[[], []] for _ in range(8)]
    for bits in itertools.product(range(2), repeat=7):
        syndrome = 0
        for bit, col in zip(bits, COLUMNS):
            if bit:
                syndrome ^= col
        rows[syndrome][sum(bits) % 2].append(bits)
    return rows


def integer_lift(pairs):
    """All entries share a denominator. Merge only equal exact odds."""
    merged = {}
    for children in itertools.product(pairs, repeat=7):
        for row in patterns():
            a, b = (sum(math.prod(pair[i] for pair, i in zip(children, bits))
                        for bits in group) for group in row)
            if a+b:
                q = Fraction(min(a, b), a+b)
                merged[q] = merged.get(q, 0) + a+b
    return [(mass*(q.denominator-q.numerator)//q.denominator,
             mass*q.numerator//q.denominator) for q, mass in merged.items()]


def channels(p, level):
    n, d = p.as_integer_ratio()
    pairs = [(d-n, n)]
    for _ in range(level):
        pairs = integer_lift(pairs)
    total = sum(a+b for a, b in pairs)
    if total != d**(7**level):
        raise ArithmeticError("mass lost in concatenation")
    return tuple(((a+b)/total, b/(a+b)) for a, b in pairs)


def base_channel(p):
    return channels(p, 1)


def branch(classes, child_indices):
    """Syndrome/logical joint distribution for seven binary child channels."""
    dp = {(0, 0): 1.0}
    for col, index in zip(COLUMNS, child_indices):
        weight, q = classes[index]
        nxt = {}
        for (s, l), mass in dp.items():
            for bit, prob in ((0, 1-q), (1, q)):
                key = (s ^ (col if bit else 0), l ^ bit)
                nxt[key] = nxt.get(key, 0.0) + mass * weight * prob
        dp = nxt
    return tuple((dp.get((s, 0), 0.0), dp.get((s, 1), 0.0)) for s in range(8))


def level_entropy(p, level):
    if level not in range(3):
        raise ValueError("use the compiled kernel for level three")
    classes = channels(p, level)
    return math.fsum(w*entropy(q) for w, q in classes)


def root(level):
    lo, hi = 0.0, 0.25
    f = lambda p: level_entropy(p, level) - 0.5
    flo, fhi = f(lo), f(hi)
    if not flo < 0 < fhi:
        raise ArithmeticError(f"root not bracketed for level {level}: {flo}, {fhi}")
    for _ in range(55):
        mid = (lo+hi)/2
        if mid == lo or mid == hi:
            break
        fm = f(mid)
        if fm < 0:
            lo = mid
        else:
            hi = mid
    return (lo+hi)*50, (hi-lo)*100


@contextmanager
def kernel():
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "steane"
        flags = shlex.split(os.environ.get("CXXFLAGS", ""))
        if sys.platform == "darwin" and not flags:
            sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
            flags.extend(["-isystem", sdk+"/usr/include/c++/v1"])
        subprocess.run([os.environ.get("CXX", "c++"),
                        *flags,
                        "-std=c++17", "-O3", str(Path(__file__).with_suffix(".cpp")),
                        "-o", str(exe)], check=True,
                       env=dict(os.environ, TMPDIR=tmp, CLANG_MODULE_CACHE_PATH=tmp))
        yield exe


def orbit_sum(exe, classes):
    data = "".join(f"{w} {q}\n" for w, q in classes)
    h, mass, count, tuples = subprocess.check_output(
        [exe], input=data, text=True).split()
    if int(tuples) != len(classes)**7 or not abs(float(mass)-1) < 1e-10:
        raise ArithmeticError("incomplete orbit sum")
    return dict(entropy_bits=float(h), mass=float(mass), orbits=int(count),
                ordered_tuples=int(tuples), classes=len(classes))


def third():
    points = []
    guard = 1e-9
    with kernel() as exe:
        def evaluate(x):
            point = orbit_sum(exe, channels(Fraction(str(x))/100, 2))
            points.append(dict(p_percent=x, **point))
            return point["entropy_bits"]-0.5

        lo, hi = 10.9595, 10.9605
        left, right = evaluate(lo), evaluate(hi)
        for _ in range(5):
            if left < -guard and right > guard:
                break
            lo, hi = lo-(hi-lo), hi+(hi-lo)
            left, right = evaluate(lo), evaluate(hi)
        else:
            raise ArithmeticError("level three not bracketed")
        estimate = lo-left*(hi-lo)/(right-left)
        a, b = round(estimate-1e-6, 10), round(estimate+1e-6, 10)
        if lo < a < b < hi:
            if evaluate(a) < -guard:
                lo = a
            if evaluate(b) > guard:
                hi = b
    value = (lo+hi)/2
    return dict(level=3, paper_percent=PAPER[3], calculated_percent=value,
                delta_percentage_points=value-PAPER[3],
                root_bracket_width_percentage_points=hi-lo,
                root_interval_percent=[lo, hi], error_bound_percentage_points=(hi-lo)/2,
                tolerance_percentage_points=HIGH_TOL, entropy_guard_bits=guard,
                passed=(lo >= 10.9595 and hi <= 10.9605 and (hi-lo)/2 <= HIGH_TOL),
                status="orbit_bracket", evaluations=points)


def calculate():
    rows = []
    for level in range(3):
        value, width = root(level)
        delta = value-PAPER[level]
        rows.append(dict(level=level, paper_percent=PAPER[level],
                         calculated_percent=value, delta_percentage_points=delta,
                         root_bracket_width_percentage_points=width,
                         tolerance_percentage_points=LOW_TOL,
                         passed=abs(delta) <= LOW_TOL, status="computed_exact"))
    rows.append(third())
    return dict(paper="Jesse Fern, arXiv:quant-ph/0703258v3, Table IV p.4",
                stable_source_id="arxiv:quant-ph/0703258", axis_model="independent binary X or Z axis",
                metric="single-axis syndrome-conditioned logical binary entropy threshold H=0.5 bit",
                decoder="syndrome XOR of columns 1..7; logical parity; known logical-bit flip canonicalization",
                exact_low_level_enumeration=True, fano_automorphism_count=len(FANO_PERMS),
                single_thread=True, sampling="none", comparisons=rows)


def write_results(path, result):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    fields = ["level", "paper_percent", "calculated_percent", "delta_percentage_points",
              "root_bracket_width_percentage_points", "tolerance_percentage_points", "passed", "status"]
    with path.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in result["comparisons"]:
            writer.writerow({k: row.get(k) for k in fields})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    write_results(args.output, calculate())


if __name__ == "__main__":
    main()
