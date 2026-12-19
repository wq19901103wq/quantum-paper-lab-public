"""Infer compatible plotting intervals in Sivak Fig. 5c, not the optimizer budget."""
import argparse
import csv
from pathlib import Path

QEC = Path(__file__).resolve().parents[1]
SOURCE = QEC / "results/rl-qec-scaling-20261213/fig5c.csv"
TOL = 1e-4


def last_pair(x, h):
    """Scaled negative derivatives of the quadratic through t = -10, 0, h."""
    a, b, c = x[-3:]
    left = 10 * (a - b)
    right = 100 * (b - c) / h
    middle = (h * left + 10 * right) / (10 + h)
    return middle, 2 * right - middle


def inspect_trace(rows):
    """Test a ten-epoch grid up to the penultimate marker, varying only the last gap."""
    if [int(r["index"]) for r in rows] != list(range(len(rows))):
        raise ValueError("Missing or reordered Fig. 5c marker")
    x = [float(r["x"]) for r in rows]
    y = [float(r["y"]) for r in rows]
    initial = 50 * (3*x[0] - 4*x[1] + x[2]) / y[0]
    prefix = [5 * (3*x[0] - 4*x[1] + x[2])]
    prefix.extend(5 * (x[i-1] - x[i+1]) for i in range(1, len(x)-2))
    prefix_error = max(abs(v-w) for v, w in zip(prefix, y))
    if prefix_error > TOL:
        raise ValueError("Recheck preceding intervals before interpreting the last pair")
    def error(h):
        return max(abs(v-w) for v, w in zip(last_pair(x, h), y[-2:]))
    allowed = [h for h in range(1, 501) if error(h) <= TOL]
    if not allowed:
        raise ValueError("No compatible integer gap between 1 and 500")
    span = 10*(len(x)-2)
    return dict(P=int(rows[0]["P"]), d=int(rows[0]["d"]), markers=len(x),
                first_object=rows[0]["object"], last_object=rows[-1]["object"],
                x0=x[0], x1=x[1], x2=x[2], implied_initial_step=round(initial, 6),
                prefix_max_error=round(prefix_error, 10),
                last_pair_error_h10=round(error(10), 10),
                last_pair_error_h200=round(error(200), 10),
                compatible_steps=" ".join(map(str, allowed)),
                min_span=span+min(allowed), max_span=span+max(allowed))


def tables():
    with SOURCE.open() as f:
        raw = list(csv.DictReader(f))
    schedule, ratios = [], []
    for d in range(3, 16, 2):
        pair = [inspect_trace([r for r in raw if int(r["P"]) == p and int(r["d"]) == d])
                for p in (1, 10)]
        schedule.extend(pair)
        ratios.append(dict(d=d, **{f"ratio_{i}": round(pair[1][f"x{i}"]/pair[0][f"x{i}"], 6)
                                   for i in range(3)}))
    return {"schedule.csv": schedule, "ratios.csv": ratios}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for name, arr in tables().items():
        with (args.output/name).open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(arr[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(arr)
