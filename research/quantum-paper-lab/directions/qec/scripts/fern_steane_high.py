"""Fern Table IV, independent binary axes, levels 4 through 7."""
import argparse
import csv
import json
import os
import shlex
import statistics
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from fractions import Fraction
from pathlib import Path

if __package__:
    from . import fern_steane_bits as bits
else:
    import fern_steane_bits as bits

POINTS = (10.955, 10.961, 10.967)
PRINTED = {4: "10.961(5)", 5: "10.962(3)", 6: "10.962(7)", 7: "10.962(9)"}
REFERENCE = 10.9599601207
LEAF_BITS = {3: 17, 4: 15, 5: 12, 6: 10, 7: 10}
SEED = 20261217
BATCHES = 12
TOL = 0.0005


@contextmanager
def kernel():
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "high"
        flags = shlex.split(os.environ.get("CXXFLAGS", ""))
        if sys.platform == "darwin" and not flags:
            sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
            flags.extend(["-isystem", sdk+"/usr/include/c++/v1"])
        subprocess.run([os.environ.get("CXX", "c++"), *flags, "-std=c++17", "-O3",
                        str(Path(__file__).with_suffix(".cpp")), "-o", str(exe)],
                       check=True, env=dict(os.environ, TMPDIR=tmp, CLANG_MODULE_CACHE_PATH=tmp))
        yield exe


def sample(exe, classes, level, top_bits, count, seed):
    data = f"{level} {top_bits} {count} {seed}\n" + "".join(
        f"{w} {q}\n" for w, q in classes)
    values = list(map(float, subprocess.check_output([exe], input=data, text=True).split()))
    if len(values) != count or not all(0 <= x <= 1 for x in values):
        raise ArithmeticError("invalid entropy batch")
    return values


def root(h, split=False):
    i, j = (0, 2)
    if split:
        i, j = (0, 1) if h[1] >= 0.5 else (1, 2)
    if h[j] <= h[i]:
        raise ArithmeticError("nonpositive slope")
    return POINTS[i] + (0.5-h[i])*(POINTS[j]-POINTS[i])/(h[j]-h[i])


def summarize(level, batches, power=None):
    n = len(batches)
    h = list(map(statistics.fmean, zip(*batches)))
    estimate = root(h)
    leave = [root([(n*x-y)/(n-1) for x, y in zip(h, row)]) for row in batches]
    se = statistics.stdev(leave)*(n-1)/n**0.5
    shift = root(h, True)-estimate
    target = REFERENCE if level == 3 else float(PRINTED[level].split("(")[0])
    delta = estimate-target
    bracket = h[0] < 0.5 < h[2] and h[0] < h[1] < h[2]
    return dict(level=level, target_percent=target, calculated_percent=estimate,
                delta_percentage_points=delta, se_pp=se, three_se_pp=3*se,
                split_minus_full_pp=shift, bracketed=bracket,
                passed=bracket and max(abs(delta), 3*se, abs(shift)) <= TOL,
                mean_entropy_bits=h, entropy_batches=batches,
                seed_start=SEED+100*level,
                tuples_per_level3_node=2**(LEAF_BITS[level] if power is None else power))


def calculate():
    laws = [bits.channels(Fraction(str(p))/100, 2) for p in POINTS]
    if any(len(law) != 28 for law in laws):
        raise ArithmeticError("expected 28 exact classes")
    rows, pilot = [], []
    with kernel() as exe:
        for level, power in [(6, 9), (7, 7), *LEAF_BITS.items()]:
            columns = [sample(exe, law, level, power+level-3, BATCHES, SEED+100*level)
                       for law in laws]
            dest = rows if power == LEAF_BITS[level] else pilot
            dest.append(summarize(level, list(zip(*columns)), power))
    for row in rows[1:]:
        row["passed"] &= rows[0]["passed"]
    return dict(source="arXiv:quant-ph/0703258v3 p.4 Table IV [[7,1,3]]",
                printed_percent=PRINTED, metric="single-axis H=0.5 bit", points_percent=POINTS,
                tolerance_pp=TOL, batches=BATCHES, seed=SEED, single_thread=True,
                sampling="independent sibling laws, shifted Sobol, double tuples per lift",
                validation=rows[0], comparisons=rows[1:], pilot=pilot)


def write_results(path, result):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    fields = ["level", "target_percent", "calculated_percent", "delta_percentage_points",
              "se_pp", "three_se_pp", "split_minus_full_pp", "bracketed", "passed"]
    with path.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["comparisons"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    write_results(parser.parse_args().output, calculate())
