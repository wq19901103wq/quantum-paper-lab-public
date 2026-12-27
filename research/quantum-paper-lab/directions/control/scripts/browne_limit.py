"""Full-support vacuum fidelity for Browne et al.'s two-copy projection."""
import argparse
import json
import math
from pathlib import Path


def critical_input():
    """Solve -log(1-x) = 2x for the nonzero root."""
    lo, hi = 0.5, 0.99
    for _ in range(52):
        x = (lo + hi) / 2
        if -math.log1p(-x) < 2 * x:
            lo = x
        else:
            hi = x
    x = (lo + hi) / 2
    return x, 1 / (2 * x * (1 - x))


def log_amplitudes(a, copies):
    """Yield log of vacuum-relative amplitudes at photon numbers 2j."""
    value = 0.0
    yield value
    for j in range(copies):
        # c[2j+2] / c[2j], with the common (j+1) factor cancelled.
        value += math.log(a * (2 * j + 1) * (copies - j) / copies**2)
        yield value


def log_norm_squared(logs, cutoff):
    kept = logs[:cutoff // 2 + 1]
    peak = max(kept)
    return 2 * peak + math.log(math.fsum(math.exp(2 * (v - peak)) for v in kept))


def sample(a, rounds):
    copies = 2**rounds
    logs = list(log_amplitudes(a, copies))
    return {
        "rounds": rounds,
        "copies": copies,
        "c22_over_c00": a / copies,
        "log10_vacuum_fidelity": {
            label: -log_norm_squared(logs, cutoff) / math.log(10)
            for label, cutoff in (("cut40", 40), ("cutN", copies), ("full", 2 * copies))
        },
    }


def calculate(detailed=False):
    x, critical = critical_input()
    cases = {}
    for label, multiplier in (("below", 0.95), ("critical", 1.0), ("above", 1.05)):
        a = multiplier * critical
        rows = [sample(a, rounds) for rounds in range(3, 16, 2)]
        cases[label] = {
            "a": a,
            "rows": rows if detailed else [rows[i] for i in (2, 4, 5, 6)],
        }
    return {"critical_fraction": x, "critical_amplitude": critical, "cases": cases}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--detailed", action="store_true", help="include every sampled round")
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(calculate(args.detailed), indent=2) + "\n")


if __name__ == "__main__":
    main()
