"""Standard-library LR index/alignment diagnostic for Fujii & Nakajima Table I."""

import argparse
import csv
import json
import math
from pathlib import Path

TASKS = (
    ("N2", 2, 17, 1.7e-5),
    ("N5", 5, 18, 3e-3),
    ("N10", 10, 18, 2.6e-3),
    ("N15", 15, 18, 2.7e-3),
    ("N20", 20, 18, 2.3e-3),
)
TOTAL = 5000
ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "results" / "fujii-narma-20261215" / "comparison.csv"


def signal(k):
    w = 2.0 * math.pi / 100.0
    return 0.1 * (
        1.0 + math.sin(w * 2.11 * k) * math.sin(w * 3.73 * k) * math.sin(w * 4.11 * k)
    )


def targets(samples, order, equation):
    """y[q+1] corresponds to physical time origin + q."""
    y = [0.0] * (len(samples) + 2)
    for q in range(len(samples) + 1):
        # q is an internal transition counter; the predecessor sample for q=0
        # is the defined zero-history value. samples[0] first enters q=1.
        s_prev = samples[q - 1] if q else 0.0
        if equation == 17:
            y_prev = y[q - 1] if q else 0.0
            y[q + 1] = 0.4 * y[q] + 0.4 * y[q] * y_prev + 0.6 * s_prev**3 + 0.1
        else:
            s_delayed = samples[q - order] if q - order >= 0 else 0.0
            history = math.fsum(y[q - j] for j in range(order) if q - j >= 0)
            y[q + 1] = (
                0.3 * y[q] + 0.05 * y[q] * history + 1.5 * s_delayed * s_prev + 0.1
            )
    return y


def ols_nmse(x, y, lo=1000, hi=4000):
    train_x, train_y = x[lo:hi], y[lo:hi]
    if len(train_x) != 3000 or len(y[4000:5000]) != 1000:
        raise ValueError("unexpected train/test split")
    mx, my = math.fsum(train_x) / 3000, math.fsum(train_y) / 3000
    sxx = math.fsum((v - mx) ** 2 for v in train_x)
    slope = math.fsum((a - mx) * (b - my) for a, b in zip(train_x, train_y)) / sxx
    intercept = my - slope * mx
    test_y = y[4000:5000]
    pred = (intercept + slope * v for v in x[4000:5000])
    return math.fsum((a - b) ** 2 for a, b in zip(pred, test_y)) / math.fsum(
        v * v for v in test_y
    )


def tolerance(paper):
    return 0.5 * 10.0 ** (math.floor(math.log10(paper)) - 1)


def run():
    variants = []
    for origin in (1, 0):
        # Array element i represents physical input s_(origin+i).
        samples = [signal(origin + i) for i in range(TOTAL)]
        for alignment, offset in (("同步 y_k", 0), ("预测 y_(k+1)", 1)):
            cells = []
            for name, order, equation, paper in TASKS:
                yy = targets(samples, order, equation)
                score = ols_nmse(samples, yy[1 + offset : TOTAL + 1 + offset])
                tol = tolerance(paper)
                cells.append(
                    dict(
                        task=name,
                        paper_nmse=paper,
                        nmse=score,
                        delta=score - paper,
                        tolerance=tol,
                        within_tolerance=abs(score - paper) <= tol,
                    )
                )
            variants.append(
                dict(
                    signal_origin_k=origin,
                    alignment=alignment,
                    common_pass_count=sum(c["within_tolerance"] for c in cells),
                    cells=cells,
                )
            )
    return dict(
        paper="Fujii & Nakajima arXiv:1602.08159v2 Appendix A2 Table I",
        scope="five LR entries; no quantum simulation rerun",
        array_index="samples[i] = s_(origin+i); target-array slices are stated explicitly",
        split=dict(total=5000, washout=1000, train=3000, test=1000),
        baseline="single current input, closed-form least squares with intercept",
        nmse="test residual sum of squares / test target sum of squares",
        variants=variants,
    )


def write(result, output):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    csv_path = output.with_name("comparison.csv")
    fields = [
        "signal_origin_k",
        "alignment",
        "task",
        "paper_nmse",
        "nmse",
        "delta",
        "tolerance",
        "within_tolerance",
        "common_pass_count",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for variant in result["variants"]:
            for cell in variant["cells"]:
                writer.writerow(
                    dict(
                        signal_origin_k=variant["signal_origin_k"],
                        alignment=variant["alignment"],
                        **cell,
                        common_pass_count=variant["common_pass_count"],
                    )
                )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = run()
    write(result, args.output)
    for v in result["variants"]:
        print(
            "k=%d %s: %d/5"
            % (v["signal_origin_k"], v["alignment"], v["common_pass_count"])
        )
    print("wrote", args.output, "and", Path(args.output).with_name("comparison.csv"))


if __name__ == "__main__":
    main()
