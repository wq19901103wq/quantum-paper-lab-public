"""Recompute Rahn, Doherty and Mabuchi v1 figures 3--6 exactly.

The input is the complete set of integer MATLAB EPS vertices extracted in
references/rahn-v1/curves.csv.  Only plotting needs Matplotlib. There is no
fitting, sampling, translation, point removal, or tolerance adjustment occurs.
"""

import argparse
import csv
from dataclasses import dataclass
import hashlib
import json
import math
from numbers import Real
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REFERENCE = ROOT / "references" / "rahn-v1" / "curves.csv"
SOURCE_URL = "https://arxiv.org/pdf/quant-ph/0206061v1#page=7"
CURVES = {
    3: ("bare", "xy", "z"),
    4: ("bare", "x", "y", "z"),
    5: ("bare", "z1", "z2", "z3", "z4"),
    6: ("identity", "R"),
}
POINT_COUNTS = {3: 1201, 4: 1201, 5: 1201, 6: 1001}
CSV_FIELDS = (
    "figure",
    "curve",
    "index",
    "input_name",
    "input",
    "raw_x",
    "raw_y",
    "paper",
    "calculated",
    "delta",
    "tolerance",
    "tolerance_units",
    "passed",
)


@dataclass(frozen=True)
class ReferencePoint:
    figure: int
    curve: str
    index: int
    x: int
    y: int


def _eigenvalue(value):
    """Return a finite Pauli eigenvalue in its physical interval [-1, 1]."""
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError("channel eigenvalues must be real numbers")
    value = float(value)
    if not math.isfinite(value) or not -1.0 <= value <= 1.0:
        raise ValueError("channel eigenvalues must be finite and in [-1, 1]")
    return value


def _channel(values):
    try:
        values = tuple(values)
    except TypeError as exc:
        raise ValueError("channel must be a three-element iterable") from exc
    if len(values) != 3:
        raise ValueError("channel must contain exactly x, y and z")
    return tuple(_eigenvalue(value) for value in values)


def bit_flip(values):
    """Equation (38): the three-bit bit-flip code map bf([x,y,z])."""
    x, y, z = _channel(values)
    return (
        x**3,
        1.5 * x**2 * y - 0.5 * y**3,
        1.5 * z - 0.5 * z**3,
    )


def phase_flip(values):
    """Equation (39): the three-bit phase-flip code map pf([x,y,z])."""
    x, y, z = _channel(values)
    return (
        1.5 * x - 0.5 * x**3,
        1.5 * z**2 * y - 0.5 * y**3,
        z**3,
    )


def shor(values):
    """Equations (40)--(41): Shor encoding is pf after bf."""
    return phase_flip(bit_flip(values))


def z_map(z):
    """The symmetric Shor Z-axis map R(z) = (1.5*z - 0.5*z**3)**3."""
    z = _eigenvalue(z)
    return (1.5 * z - 0.5 * z**3) ** 3


def height(figure):
    return 4226 if figure == 6 else 4025


def tolerance_units(figure, curve):
    """The protocol's original half-line-width tolerance, in EPS units."""
    if curve == "bare" or (figure == 6 and curve == "R"):
        return 12
    return 3


def calculated_value(figure, curve, index):
    """Evaluate one named curve at its original, untranslated grid index."""
    if type(figure) is not int or figure not in CURVES:
        raise ValueError("figure must be one of 3, 4, 5 and 6")
    if curve not in CURVES[figure]:
        raise ValueError("unknown curve for figure")
    if type(index) is not int or not 0 <= index < POINT_COUNTS[figure]:
        raise ValueError("index is outside the original curve grid")

    if figure == 6:
        z = index / 1000.0
        return z if curve == "identity" else z_map(z)

    bare = math.exp(-index / 1000.0)
    if curve == "bare":
        return bare
    if figure == 3:
        mapped = bit_flip((bare, bare, bare))
        # x=y algebraically; their two floating-point evaluation orders can
        # differ by one ulp, so use the direct shared expression for xy.
        return bare**3 if curve == "xy" else mapped[2]
    if figure == 4:
        return dict(zip(("x", "y", "z"), shor((bare, bare, bare))))[curve]

    value = bare
    for _ in range(int(curve[1:])):
        value = z_map(value)
    return value


def load_reference(path=DEFAULT_REFERENCE):
    """Read and validate every expected EPS vertex without dropping duplicates."""
    path = Path(path)
    groups = {
        (figure, curve): []
        for figure, names in CURVES.items()
        for curve in names
    }
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["figure", "curve", "index", "x", "y"]:
            raise ValueError("reference must have figure,curve,index,x,y columns")
        for line_number, row in enumerate(reader, 2):
            try:
                figure = int(row["figure"])
                curve = row["curve"]
                index = int(row["index"])
                x = int(row["x"])
                y = int(row["y"])
                key = (figure, curve)
                if key not in groups:
                    raise ValueError("unexpected figure/curve")
                expected_index = len(groups[key])
                if index != expected_index:
                    raise ValueError("indices must be contiguous and in source order")
                nominal_x = 899.0 + 5360.0 * index / (POINT_COUNTS[figure] - 1)
                if abs(x - nominal_x) > 1.0:
                    raise ValueError("raw x differs from the original grid by over one unit")
                minimum_y = 389 if figure == 6 else 590
                if not minimum_y <= y <= 4615:
                    raise ValueError("raw y is outside the original plotting range")
                groups[key].append(ReferencePoint(figure, curve, index, x, y))
            except (TypeError, ValueError) as exc:
                raise ValueError("invalid reference row %d: %s" % (line_number, exc)) from exc

    for (figure, curve), points in groups.items():
        if len(points) != POINT_COUNTS[figure]:
            raise ValueError(
                "figure %d %s has %d points, expected %d"
                % (figure, curve, len(points), POINT_COUNTS[figure])
            )
    return [point for key in groups for point in groups[key]]


def compare(reference_path=DEFAULT_REFERENCE):
    """Return compact metrics and all full-precision per-point comparisons."""
    reference_path = Path(reference_path)
    points = load_reference(reference_path)
    rows = []
    grouped = {
        (figure, curve): []
        for figure, names in CURVES.items()
        for curve in names
    }
    for point in points:
        paper = (4615 - point.y) / height(point.figure)
        calculated = calculated_value(point.figure, point.curve, point.index)
        delta = calculated - paper
        units = tolerance_units(point.figure, point.curve)
        tolerance = units / height(point.figure)
        row = {
            "figure": point.figure,
            "curve": point.curve,
            "index": point.index,
            "input_name": "z" if point.figure == 6 else "gamma_t",
            "input": point.index / 1000.0,
            "raw_x": point.x,
            "raw_y": point.y,
            "paper": paper,
            "calculated": calculated,
            "delta": delta,
            "tolerance": tolerance,
            "tolerance_units": units,
            "passed": abs(delta) <= tolerance,
        }
        rows.append(row)
        grouped[(point.figure, point.curve)].append(row)

    curve_metrics = []
    for (figure, curve), comparisons in grouped.items():
        worst = max(comparisons, key=lambda row: abs(row["delta"]))
        curve_metrics.append(
            {
                "figure": figure,
                "curve": curve,
                "points": len(comparisons),
                "passed_points": sum(row["passed"] for row in comparisons),
                "failed_points": sum(not row["passed"] for row in comparisons),
                "tolerance_units": worst["tolerance_units"],
                "tolerance": worst["tolerance"],
                "max_abs_delta": abs(worst["delta"]),
                "max_abs_delta_units": abs(worst["delta"]) * height(figure),
                "worst": {
                    key: worst[key]
                    for key in (
                        "index",
                        "input_name",
                        "input",
                        "raw_x",
                        "raw_y",
                        "paper",
                        "calculated",
                        "delta",
                    )
                },
            }
        )

    failed = sum(not row["passed"] for row in rows)
    metrics = {
        "source_url": SOURCE_URL,
        "scope": "figures 3-6 only; table I and previous implementation unchanged",
        "model": "symmetric depolarizing x=y=z=exp(-gamma*t); exact equations (38)-(41)",
        "algorithm": "direct evaluation at every extracted MATLAB EPS vertex",
        "reference": str(reference_path.relative_to(ROOT)) if reference_path.is_relative_to(ROOT) else str(reference_path),
        "reference_sha256": hashlib.sha256(reference_path.read_bytes()).hexdigest(),
        "training_steps": 0,
        "random_samples": 0,
        "fitted_parameters": 0,
        "removed_points": 0,
        "grid": {
            "figures_3_to_5": {
                "points_per_curve": 1201,
                "gamma_t": "index/1000, index=0..1200",
                "paper": "(4615-raw_y)/4025",
                "raw_x_grid": "899+5360*index/1200 (within one source unit)",
            },
            "figure_6": {
                "points_per_curve": 1001,
                "z": "index/1000, index=0..1000",
                "paper": "(4615-raw_y)/4226",
                "raw_x_grid": "899+5360*index/1000 (within one source unit)",
            },
        },
        "tolerance_rule": "12 source y units for bare and figure-6 R; 3 for all other curves",
        "point_count": len(rows),
        "passed_points": len(rows) - failed,
        "failed_points": failed,
        "figures_reproduced": failed == 0,
        "curves": curve_metrics,
    }
    return metrics, rows


def write_results(output, metrics, rows):
    """Write compact JSON and a separate complete, round-trippable CSV."""
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    key: format(row[key], ".17g")
                    if key in ("input", "paper", "calculated", "delta", "tolerance")
                    else str(row[key]).lower()
                    if key == "passed"
                    else row[key]
                    for key in CSV_FIELDS
                }
            )


def plot_results(path, rows):
    """Plot each calculation and a legible subset of the original vertices."""
    from matplotlib.figure import Figure

    fig = Figure(figsize=(11, 7.8), layout="constrained")
    titles = ("Bit-flip code", "Shor code", "Concatenated Shor code", "Shor Z map")
    colors = ("#64748b", "#007e83", "#c24a20", "#3745a1", "#9f3673")
    fig.suptitle("Rahn et al.   /   Lines show the calculation, circles show every 50th paper vertex",
                 fontsize=13, color="#18263c")
    for number, ax, title in zip(CURVES, fig.subplots(2, 2).flat, titles):
        for label, color in zip(CURVES[number], colors):
            points = [r for r in rows if r["figure"] == number and r["curve"] == label]
            x = [r["input"] for r in points]
            ax.plot(x, [r["calculated"] for r in points], color=color, lw=1.8,
                    label={"xy": "x = y", "bare": "uncoded"}.get(label, label))
            ax.plot(x[::50], [r["paper"] for r in points[::50]], "o", color=color,
                    ms=4.2, mfc="white", mew=1.1)
        ax.set(title=f"Fig. {number}    {title}", xlabel="z" if number == 6 else r"$\gamma t$",
               ylabel="Output" if number == 6 else "Channel eigenvalue",
               xlim=(-.01, x[-1] + .01), ylim=(-.025, 1.025))
        ax.grid(color="#e5eaf0")
        ax.set_axisbelow(True)
        ax.spines[["right", "top"]].set_visible(False)
        ax.legend(loc="upper left" if number == 6 else "upper right",
                  frameon=False, fontsize=9)
    fig.savefig(path, dpi=155)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--reference", default=DEFAULT_REFERENCE, type=Path)
    parser.add_argument("--plot", action="store_true", help="write comparison.png with Matplotlib")
    args = parser.parse_args()
    metrics, rows = compare(args.reference)
    write_results(args.output, metrics, rows)
    if args.plot:
        plot_results(args.output.with_name("comparison.png"), rows)
    print(
        json.dumps(
            {
                "points": metrics["point_count"],
                "passed": metrics["passed_points"],
                "failed": metrics["failed_points"],
                "curves": len(metrics["curves"]),
                "figures_reproduced": metrics["figures_reproduced"],
                "metrics": str(args.output),
                "comparison": str(args.output.with_name("comparison.csv")),
            },
            separators=(",", ":"),
        )
    )


if __name__ == "__main__":
    main()
