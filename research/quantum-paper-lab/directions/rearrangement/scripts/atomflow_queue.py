"""AtomFlow Fig. 8 queue replay and public Table I output recalculation.

Python 3.11 standard library only. No notebook execution or network access.
"""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import fmean, pstdev

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "results/atomflow-timeline-20261215/inputs.json"
MODELS = {"slow": (800.0, 0.054), "fast": (120.0, 0.55)}
EPS = 1e-10
TOTALS = [25.9, 25.1, 25.4, 25.4, 25.4]
FIRST = [4.1, 4.0, 4.0, 4.0, 4.0]


def validate(source):
    moves = source["moves"]
    if len(moves) != 22:
        raise ValueError("Expected all 22 cleaned moves")
    if any(
        not all(math.isfinite(x) for x in m)
        or len(m) != 3
        or m[0] <= 0
        or m[1] < 0
        or m[2] not in (0, 1)
        for m in moves
    ):
        raise ValueError("Invalid move")
    if any(a[0] >= b[0] for a, b in zip(moves, moves[1:])):
        raise ValueError("Arrivals must strictly increase")
    chart = source["chart"]
    ticks = chart["ticks"]
    if len(ticks) != 8 or ticks[-1] <= ticks[0]:
        raise ValueError("Invalid calibration")
    scale = (ticks[-1] - ticks[0]) / 35
    if any(abs(x - ticks[0] - 5 * i * scale) > 1 for i, x in enumerate(ticks)):
        raise ValueError("Tick calibration mismatch")
    for name in ("generation", "slow", "fast"):
        bars = chart[name]
        if len(bars) != 22 or any(len(b) != 3 or b[0] >= b[1] for b in bars):
            raise ValueError("Invalid chart bars")
    return moves, chart, scale


def fifo(arrivals, durations):
    """Direct FIFO recursion; idle excludes time before the first arrival."""
    if not arrivals or len(arrivals) != len(durations):
        raise ValueError("Nonempty paired arrays required")
    end = arrivals[0]
    starts, finishes, gaps = [], [], []
    for a, d in zip(arrivals, durations):
        if d <= 0 or not math.isfinite(a + d):
            raise ValueError("Finite positive duration required")
        start = max(a, end)
        gaps.append(start - end)
        end = start + d
        starts.append(start)
        finishes.append(end)
    return starts, finishes, gaps


def prefix_queue(arrivals, durations):
    """Independent closed form: F_i=P_(i+1)+max_(j<=i)(a_j-P_j)."""
    prefix, peak = 0.0, -math.inf
    starts, finishes = [], []
    for a, d in zip(arrivals, durations):
        peak = max(peak, a - prefix)
        starts.append(prefix + peak)
        prefix += d
        finishes.append(prefix + peak)
    return starts, finishes, peak - arrivals[0]


def threshold(arrivals, durations):
    """Largest interval multiplier r yielding zero post-first idle."""
    elapsed = [a - arrivals[0] for a in arrivals[1:]]
    budgets = [math.fsum(durations[:i]) for i in range(1, len(arrivals))]
    ratios = [p / t for p, t in zip(budgets, elapsed)]
    r = min(ratios)
    i = ratios.index(r) + 1
    return dict(
        interval_multiplier=r,
        rate_multiplier=1 / r,
        required_acceleration=max(1.0, 1 / r),
        limiting_move_index=i,
        limiting_move_number=i + 1,
        available_execution_ms=budgets[i - 1],
        arrival_offset_ms=elapsed[i - 1],
    )


def scaled(arrivals, r):
    return [arrivals[0] + r * (a - arrivals[0]) for a in arrivals]


def summary(arrivals, durations):
    starts, finishes, gaps = fifo(arrivals, durations)
    ps, pf, idle = prefix_queue(arrivals, durations)
    error = max(
        [abs(x - y) for x, y in zip(starts, ps)]
        + [abs(x - y) for x, y in zip(finishes, pf)]
        + [abs(math.fsum(gaps) - idle)]
    )
    if error > EPS:
        raise AssertionError("FIFO/prefix mismatch")
    slack = [
        arrivals[0] + math.fsum(durations[:i]) - arrivals[i]
        for i in range(1, len(arrivals))
    ]
    return dict(
        finish_ms=finishes[-1],
        idle_ms=math.fsum(gaps),
        idle_count=sum(g > EPS for g in gaps),
        min_no_idle_slack_ms=min(slack),
        min_no_idle_slack_move_index=slack.index(min(slack)) + 1,
        crosscheck_max_error_ms=error,
    ), (starts, finishes, gaps)


def public_table():
    """Notebook cell 31, five cleaned runs; never includes cell 29."""
    reconstruction = [2.4] * 5
    rearrangement = [t - r for t, r in zip(TOTALS, reconstruction)]
    conditional = [t - 0.6 for t in rearrangement]
    per_count = [t / 22 for t in conditional]
    adjacent = [(t - a) / 21 for t, a in zip(TOTALS, FIRST)]
    # Published Table I values refer to ten runs, not this public subset.
    items = [
        ("image_ms", reconstruction, 2.4, 0.0),
        ("image_subtracted_residual_ms", rearrangement, 22.3 + 0.6, 0.2),
        ("conditional_rearrangement_assuming_interface_0p6_ms", conditional, 22.3, 0.2),
        ("conditional_per_move_divide_22_ms", per_count, 1.01, None),
        ("total_divide_22_ms", [t / 22 for t in TOTALS], None, None),
        ("residual_divide_22_ms", [t / 22 for t in rearrangement], None, None),
        ("total_ms", TOTALS, 25.3, 0.2),
        ("first_ms", FIRST, 4.0, None),
        ("adjacent_21_ms", adjacent, None, None),
    ]
    result, rows = {}, []
    for key, values, paper, paper_sd in items:
        mean, sd = fmean(values), pstdev(values)
        result[key] = dict(
            mean=mean,
            population_std=sd,
            paper_mean=paper,
            paper_std=paper_sd,
            delta_mean=None if paper is None else mean - paper,
            delta_std=None if paper_sd is None else sd - paper_sd,
        )
        rows.append(
            dict(
                section="public_five",
                metric=key,
                move_index="",
                paper=paper,
                replay=mean,
                delta=None if paper is None else mean - paper,
                unit="ms",
            )
        )
        if paper_sd is not None:
            rows.append(
                dict(
                    section="public_five",
                    metric=key + "_population_std",
                    move_index="",
                    paper=paper_sd,
                    replay=sd,
                    delta=sd - paper_sd,
                    unit="ms",
                )
            )
    result["interface_ms"] = dict(
        paper_mean=0.6,
        measured=None,
        delta_mean=None,
        reason="No independently measured interface samples",
    )
    result["first_sequence_adjacent_mean_ms"] = adjacent[0]
    result["conditional_note"] = (
        "Subtracting Table I interface 0.6 ms is an assumption, not a measured interface or isolated rearrangement time"
    )
    result["first_sequence_total_divide_22_ms"] = TOTALS[0] / 22
    result["first_sequence_printed_per_move_ms"] = 1.04
    result["first_sequence_delta_to_printed_ms"] = adjacent[0] - 1.04
    result["runs"] = 5
    result["paper_runs"] = 10
    result["cleaned_moves"] = 22
    result["before_cleaning_moves"] = 29
    result["raw"] = dict(total_ms=TOTALS, first_ms=FIRST, image_ms=reconstruction)
    rows.append(
        dict(
            section="public_five",
            metric="interface_ms",
            move_index="",
            paper=0.6,
            replay=None,
            delta=None,
            unit="ms",
        )
    )
    return result, rows


def calculate(source):
    moves, chart, scale = validate(source)
    arrivals = [m[0] for m in moves]
    rows, series = [], {}
    for name in ("generation", "slow", "fast"):
        if name == "generation":
            bounds = [(None, a) for a in arrivals]
        else:
            overhead, speed = MODELS[name]
            durations = [(overhead + d / speed) / 1000 for _, d, _ in moves]
            info, (starts, finishes, gaps) = summary(arrivals, durations)
            crit = threshold(arrivals, durations)
            at, _ = summary(scaled(arrivals, crit["interval_multiplier"]), durations)
            below, _ = summary(
                scaled(arrivals, crit["interval_multiplier"] * (1 - 1e-6)), durations
            )
            above, _ = summary(
                scaled(arrivals, crit["interval_multiplier"] * (1 + 1e-6)), durations
            )
            # Common mean-rate estimate uses mean of all 22 service times.
            avg_r = fmean(durations) / ((arrivals[-1] - arrivals[0]) / 21)
            avg_info, _ = summary(scaled(arrivals, avg_r), durations)
            info.update(
                duration_mean_ms=fmean(durations),
                execution_sum_ms=math.fsum(durations),
                critical=crit,
                critical_idle_ms=at["idle_ms"],
                below_critical_idle_ms=below["idle_ms"],
                above_critical_idle_ms=above["idle_ms"],
                average_estimate=dict(
                    interval_multiplier=avg_r,
                    rate_multiplier=1 / avg_r,
                    rate_underestimate_fraction=1
                    - (1 / avg_r) / crit["rate_multiplier"],
                    actual_idle_ms_at_estimated_boundary=avg_info["idle_ms"],
                    actual_idle_count_at_estimated_boundary=avg_info["idle_count"],
                ),
            )
            series[name] = info
            bounds = list(zip(starts, finishes))
        errors = []
        for i, ((start, end), (left, right, discard)) in enumerate(
            zip(bounds, chart[name])
        ):
            if discard != moves[i][2]:
                raise AssertionError("Discard classification mismatch")
            for edge, pixel, value in (("start", left, start), ("end", right, end)):
                if value is None:
                    continue
                paper = (pixel - chart["ticks"][0]) / scale
                error = (value - paper) * scale
                errors.append(abs(error))
                rows.append(
                    dict(
                        section=name,
                        metric=edge,
                        move_index=i,
                        paper=paper,
                        replay=value,
                        delta=value - paper,
                        unit="ms",
                    )
                )
        series.setdefault(name, {}).update(
            boundaries=len(errors),
            passed_1px=sum(e <= 1 for e in errors),
            max_error_px=max(errors),
            figure_finish_ms=(chart[name][-1][1] - chart["ticks"][0]) / scale,
        )
        if name != "generation":
            observed = [b[0] - a[1] > 0 for a, b in zip(chart[name], chart[name][1:])]
            series[name]["figure_idle_pattern_matches"] = observed == [
                g > EPS for g in gaps[1:]
            ]
    public, table_rows = public_table()
    rows.extend(table_rows)
    return dict(
        paper_reproduced=False,
        scope="Fig8 given-input queue simulation; TableI public-five offline recalculation; local threshold extension",
        input_count=22,
        distance_um=sum(m[1] for m in moves),
        pixels_per_ms=scale,
        tolerance_px=1,
        arithmetic_tolerance_ms=EPS,
        generation_mean_interval_ms=(arrivals[-1] - arrivals[0]) / 21,
        generation_total_divide_22_ms=arrivals[-1] / 22,
        series=series,
        public_table=public,
    ), rows


def serialize(metrics, rows):
    text = json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    import io

    stream = io.StringIO(newline="")
    writer = csv.DictWriter(
        stream,
        fieldnames=[
            "section",
            "metric",
            "move_index",
            "paper",
            "replay",
            "delta",
            "unit",
        ],
        lineterminator="\n",
    )
    writer.writeheader()
    writer.writerows(
        {k: round(v, 8) if isinstance(v, float) else v for k, v in row.items()}
        for row in rows
    )
    return text, stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = INPUT.read_bytes()
    metrics, rows = calculate(json.loads(raw))
    metrics["input_sha256"] = hashlib.sha256(raw).hexdigest()
    text, csv_text = serialize(metrics, rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(text, encoding="utf-8")
    args.output.with_name("comparison.csv").write_text(csv_text, encoding="utf-8")


if __name__ == "__main__":
    main()
