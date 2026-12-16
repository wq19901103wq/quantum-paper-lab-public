"""Independent standard-library sin^2 Rabi fits for Zhou et al. Fig. 3a."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUT_REL = "references/zhou-readout/fig3a.csv"
EXPECTED_TIMES = (0.0, 7.0, 14.0, 21.0, 28.0, 35.0, 42.0, 49.0)
PAPER_FREQUENCY_KHZ = 25.1
PAPER_AMPLITUDE = 0.87
FREQ_TOLERANCE_KHZ = 0.05
AMP_TOLERANCE = 0.005
PARAMETER_META = (
    ("frequency_kHz", "kHz"),
    ("amplitude_a", "1"),
    ("nu_per_us", "cycles/us"),
    ("period_us", "us"),
    ("phi_rad", "rad"),
    ("offset", "1"),
)
CSV_FIELDS = (
    "exposure",
    "method",
    "window_us",
    "weighting",
    "parameter",
    "unit",
    "refit",
    "author_table",
    "delta_table",
    "paper_printed",
    "delta_printed",
    "printed_check_applicable",
    "within_printed_tolerance",
)


def normalize_phase(phase):
    """Map a sin^2 phase (period pi) into (-pi/2, pi/2]."""
    value = phase % math.pi
    if value > math.pi / 2:
        value -= math.pi
    return 0.0 if value == 0 else value


def _solve_linear(matrix, rhs):
    n = len(rhs)
    scales = []
    for i in range(n):
        if matrix[i][i] <= 0:
            raise ValueError("singular design")
        scales.append(math.sqrt(matrix[i][i]))
    augmented = [
        [matrix[i][j] / (scales[i] * scales[j]) for j in range(n)]
        + [rhs[i] / scales[i]]
        for i in range(n)
    ]
    for col in range(n):
        pivot = max(range(col, n), key=lambda i: abs(augmented[i][col]))
        augmented[col], augmented[pivot] = augmented[pivot], augmented[col]
        if abs(augmented[col][col]) < 1e-12:
            raise ValueError("singular design")
        divisor = augmented[col][col]
        for j in range(col, n + 1):
            augmented[col][j] /= divisor
        for i in range(n):
            if i == col:
                continue
            factor = augmented[i][col]
            if factor:
                for j in range(col, n + 1):
                    augmented[i][j] -= factor * augmented[col][j]
    return [augmented[i][n] / scales[i] for i in range(n)]


def project(points, frequency, weighted=False):
    """Eliminate offset/cos/sin analytically at fixed population frequency."""
    if len(points) < 2:
        raise ValueError("need at least two points")
    dt = points[1][0] - points[0][0]
    nyquist = 0.5 / dt if dt > 0 else None
    prepared = []
    for t, y, std in points:
        if weighted:
            if std is None or std <= 0:
                raise ValueError("weighted fit needs positive std for every point")
            weight = 1.0 / (std * std)
        else:
            weight = 1.0
        prepared.append((t, y, weight))

    if abs(frequency) <= 1e-12:
        total_w = sum(w for _, _, w in prepared)
        mean = sum(w * y for _, y, w in prepared) / total_w
        loss = sum(w * (y - mean) ** 2 for _, y, w in prepared)
        return loss, (mean, 0.0, 0.0)

    if nyquist is not None and abs(frequency - nyquist) <= 1e-10 * max(
        1.0, abs(nyquist)
    ):
        s00 = sum(w for _, _, w in prepared)
        s01 = sum(w * math.cos(math.tau * frequency * t) for t, _, w in prepared)
        s11 = sum(w * math.cos(math.tau * frequency * t) ** 2 for t, _, w in prepared)
        b0 = sum(w * y for _, y, w in prepared)
        b1 = sum(w * y * math.cos(math.tau * frequency * t) for t, y, w in prepared)
        c0, u = _solve_linear([[s00, s01], [s01, s11]], [b0, b1])
        loss = 0.0
        for t, y, w in prepared:
            prediction = c0 + u * math.cos(math.tau * frequency * t)
            loss += w * (y - prediction) ** 2
        return loss, (c0, u, 0.0)

    matrix = [[0.0] * 3 for _ in range(3)]
    rhs = [0.0] * 3
    for t, y, weight in prepared:
        row = (
            1.0,
            math.cos(math.tau * frequency * t),
            math.sin(math.tau * frequency * t),
        )
        for i in range(3):
            rhs[i] += weight * row[i] * y
            for j in range(3):
                matrix[i][j] += weight * row[i] * row[j]
    coefs = _solve_linear(matrix, rhs)
    loss = 0.0
    for t, y, weight in prepared:
        prediction = (
            coefs[0]
            + coefs[1] * math.cos(math.tau * frequency * t)
            + coefs[2] * math.sin(math.tau * frequency * t)
        )
        loss += weight * (y - prediction) ** 2
    return loss, tuple(coefs)


def _parameters_from_coefficients(frequency, coefs, nyquist):
    c0, u, v = coefs
    amplitude = 2.0 * math.hypot(u, v)
    offset = c0 - amplitude / 2.0
    if amplitude <= 1e-15 or abs(frequency) <= 1e-12:
        phase = 0.0
    elif nyquist is not None and abs(frequency - nyquist) <= 1e-10 * max(
        1.0, abs(nyquist)
    ):
        phase = 0.0 if u <= 0 else normalize_phase(math.pi / 2.0)
    else:
        phase = normalize_phase(0.5 * math.atan2(v, -u))
    return {
        "frequency_kHz": frequency * 1000.0,
        "amplitude_a": amplitude,
        "nu_per_us": frequency / 2.0,
        "period_us": 1.0 / frequency if frequency > 0 else None,
        "phi_rad": phase,
        "offset": offset,
    }


def _refine(points, seed_frequency, seed_loss, step, nyquist, weighted):
    frequency = seed_frequency
    loss = seed_loss
    for _ in range(200):
        best_loss = loss
        best_frequency = frequency
        for direction in (-1.0, 1.0):
            candidate = frequency + direction * step
            if 0.0 <= candidate <= nyquist:
                value, _ = project(points, candidate, weighted)
                if value < best_loss:
                    best_loss = value
                    best_frequency = candidate
        if best_loss < loss:
            loss = best_loss
            frequency = best_frequency
        else:
            step *= 0.5
        if step < 1e-12:
            break
    return loss, frequency


def fit(points, weighted=False):
    """Fit one exposure/method group on its uniform time grid."""
    if len(points) < 6:
        raise ValueError("need at least six points")
    if weighted and any(std is None or std <= 0 for _, _, std in points):
        raise ValueError("weighted fit needs positive std for every point")
    dt = points[1][0] - points[0][0]
    if dt <= 0 or any(
        abs((later[0] - earlier[0]) - dt) > 1e-8
        for earlier, later in zip(points, points[1:])
    ):
        raise ValueError("alias protocol requires a uniform time grid")
    nyquist = 0.5 / dt
    span = points[-1][0] - points[0][0]
    intervals = max(1, int(math.ceil(nyquist * span * 16 - 1e-9)))
    df = nyquist / intervals
    grid = [i * df for i in range(intervals + 1)]
    grid_losses = [project(points, f, weighted)[0] for f in grid]

    seeds = set()
    for i, loss in enumerate(grid_losses):
        left = grid_losses[i - 1] if i > 0 else math.inf
        right = grid_losses[i + 1] if i < intervals else math.inf
        if loss <= left and loss <= right and (i == 0 or loss < left):
            seeds.add(i)
    seeds.add(min(range(intervals + 1), key=lambda i: grid_losses[i]))

    refined = [
        _refine(points, grid[i], grid_losses[i], df, nyquist, weighted)
        for i in sorted(seeds)
    ]
    refined.sort(key=lambda item: (item[0], item[1]))
    unique = []
    for loss, frequency in refined:
        if all(abs(frequency - prior_freq) > 1e-8 for _, prior_freq in unique):
            unique.append((loss, frequency))

    loss, frequency = unique[0]
    loss, coefs = project(points, frequency, weighted)
    parameters = _parameters_from_coefficients(frequency, coefs, nyquist)
    squared = 0.0
    for t, y, _ in points:
        prediction = (
            coefs[0]
            + coefs[1] * math.cos(math.tau * frequency * t)
            + coefs[2] * math.sin(math.tau * frequency * t)
        )
        squared += (y - prediction) ** 2

    alias_frequency = 1.0 / dt - frequency
    alias_loss, _ = project(points, alias_frequency, weighted)
    half_frequency = frequency / 2.0
    half_loss, _ = project(points, half_frequency, weighted)
    double_frequency = 2.0 * frequency
    if double_frequency <= nyquist + 1e-12:
        double_frequency = min(double_frequency, nyquist)
        double_loss, _ = project(points, double_frequency, weighted)
        double_difference = double_loss - loss
    else:
        double_frequency = None
        double_difference = None

    return {
        "weighting": "inverse_variance" if weighted else "equal",
        "objective_kind": (
            "inverse_variance_weighted_sse" if weighted else "unweighted_sse"
        ),
        "objective": loss,
        "unweighted_rmse": math.sqrt(squared / len(points)),
        "n_points": len(points),
        "time_window_us": [points[0][0], points[-1][0]],
        "parameters": parameters,
        "phase_identifiable": bool(
            parameters["amplitude_a"] > 1e-15
            and 0.0 < frequency < nyquist * (1.0 - 1e-10)
        ),
        "phase_period_rad": math.pi,
        "search": {
            "frequency_band_kHz": [0.0, nyquist * 1000.0],
            "coarse_intervals": intervals,
            "coarse_points": intervals + 1,
            "refined_minima": len(unique),
            "other_local_minima": [
                {
                    "frequency_kHz": other_frequency * 1000.0,
                    "objective": other_loss,
                    "objective_difference": other_loss - loss,
                }
                for other_loss, other_frequency in unique[1:4]
            ],
        },
        "alias": {
            "frequency_kHz": alias_frequency * 1000.0,
            "nu_per_us": alias_frequency / 2.0,
            "objective_difference": alias_loss - loss,
        },
        "harmonics": {
            "half_frequency_kHz": half_frequency * 1000.0,
            "half_objective_difference": half_loss - loss,
            "double_frequency_kHz": (
                double_frequency * 1000.0 if double_frequency is not None else None
            ),
            "double_objective_difference": double_difference,
        },
    }


def read_data_points(path):
    """Read only data_point rows, grouped in first-seen order."""
    grouped = {}
    order = []
    with Path(path).open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            if row["section"].strip() != "data_point":
                continue
            key = (row["tau"].strip(), row["method"].strip())
            if key not in grouped:
                grouped[key] = []
                order.append(key)
            std_text = row["std"].strip()
            grouped[key].append(
                (
                    float(row["t(us)"]),
                    float(row["occupation_l"]),
                    float(std_text) if std_text else None,
                )
            )
    return [
        {
            "tau": tau,
            "method": method,
            "points": sorted(grouped[(tau, method)], key=lambda p: p[0]),
        }
        for tau, method in order
    ]


def read_author_parameters(path):
    """Read fit_parameter rows; call only after independent fits finish."""
    wanted = {"a", "nu_per_us", "period_us", "phi_rad", "offset"}
    result = {}
    with Path(path).open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            if row["section"].strip() != "fit_parameter":
                continue
            parameter = row["parameter"].strip()
            if parameter in wanted:
                key = (row["tau"].strip(), row["method"].strip())
                result.setdefault(key, {})[parameter] = float(row["value"])
    return result


def _comparison_rows(
    rows, exposure, method, window, weighting, fit_result, author, formal_baseline
):
    parameters = fit_result["parameters"]
    author_frequency = 1000.0 / author["period_us"]
    author_values = {
        "frequency_kHz": author_frequency,
        "amplitude_a": author["a"],
        "nu_per_us": author["nu_per_us"],
        "period_us": author["period_us"],
        "phi_rad": author["phi_rad"],
        "offset": author["offset"],
    }
    printed_values = {
        "frequency_kHz": PAPER_FREQUENCY_KHZ,
        "amplitude_a": PAPER_AMPLITUDE,
    }
    for parameter, unit in PARAMETER_META:
        value = parameters[parameter]
        reference = author_values[parameter]
        if parameter == "phi_rad":
            delta_table = normalize_phase(value - reference)
        else:
            delta_table = value - reference
        printed = printed_values.get(parameter, "")
        delta_printed = value - printed if printed != "" else ""
        applicable = bool(formal_baseline and parameter in printed_values)
        within = (
            abs(delta_printed)
            <= (FREQ_TOLERANCE_KHZ if parameter == "frequency_kHz" else AMP_TOLERANCE)
            if applicable
            else ""
        )
        rows.append(
            {
                "exposure": exposure,
                "method": method,
                "window_us": window,
                "weighting": weighting,
                "parameter": parameter,
                "unit": unit,
                "refit": value,
                "author_table": reference,
                "delta_table": delta_table,
                "paper_printed": printed,
                "delta_printed": delta_printed,
                "printed_check_applicable": applicable,
                "within_printed_tolerance": within,
            }
        )


def run(input_dir=None):
    folder = Path(input_dir) if input_dir else ROOT / "references/zhou-readout"
    path = folder / "fig3a.csv"
    input_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    groups = read_data_points(path)
    if len(groups) != 4:
        raise ValueError("expected four exposure/method groups")

    result = {
        "status_scope": "execution",
        "paper_reproduced": False,
        "identity": "offline_refit_fig3a",
        "input": {
            "path": INPUT_REL,
            "sha256": input_hash,
            "data_point_rows": 0,
            "groups": len(groups),
        },
        "model": {
            "equation": "occupation_l = offset + a * sin^2(2*pi*nu_per_us*t_us + phi_rad)",
            "linear_elimination": "c0 + u*cos(2*pi*f*t) + v*sin(2*pi*f*t)",
            "frequency_mapping": "frequency_kHz = 2 * nu_per_us * 1000 = 1000 / period_us",
            "phase_period_rad": math.pi,
        },
        "protocol": {
            "primary": "equal-weight all 0-49 us data_point rows",
            "supplements": [
                "inverse-variance weighting for groups with positive std",
                "equal-weight 0-42 us window",
            ],
            "frequency_grid_oversampling": 16,
            "refinement_max_steps": 200,
            "refinement_frequency_tolerance_cycles_per_us": 1e-12,
            "paper_benchmark_frequency_kHz": PAPER_FREQUENCY_KHZ,
            "paper_benchmark_amplitude_a": PAPER_AMPLITUDE,
            "frequency_tolerance_kHz": FREQ_TOLERANCE_KHZ,
            "amplitude_tolerance": AMP_TOLERANCE,
        },
        "groups": {},
    }
    rows = []
    required_author = {"a", "nu_per_us", "period_us", "phi_rad", "offset"}

    for group in groups:
        tau, method, points = group["tau"], group["method"], group["points"]
        times = [point[0] for point in points]
        if len(times) != len(EXPECTED_TIMES) or any(
            abs(actual - expected) > 1e-8
            for actual, expected in zip(times, EXPECTED_TIMES)
        ):
            raise ValueError(f"unexpected time points for {tau}/{method}")
        to42 = [point for point in points if point[0] <= 42.0 + 1e-9]
        if len(to42) != 7:
            raise ValueError(f"missing 0-42 us points for {tau}/{method}")

        # Fit every requested mode before consulting fit_parameter rows.
        fits = {"full_equal": fit(points, weighted=False)}
        if all(point[2] is not None and point[2] > 0 for point in points):
            fits["full_inverse_variance"] = fit(points, weighted=True)
        else:
            fits["full_inverse_variance"] = None
        fits["to42_equal"] = fit(to42, weighted=False)

        key = f"{tau}|{method}"
        result["groups"][key] = {
            "tau": tau,
            "method": method,
            "n_points_full": len(points),
            "n_points_to42": len(to42),
            "fits": fits,
        }
        result["input"]["data_point_rows"] += len(points)

    # Only now read the author table for after-the-fact comparison.
    author_table = read_author_parameters(path)
    for key, group in result["groups"].items():
        table_key = (group["tau"], group["method"])
        if table_key not in author_table or not required_author.issubset(
            author_table[table_key]
        ):
            raise ValueError(f"incomplete author fit_parameter for {table_key}")
        author = author_table[table_key]
        group["author_table"] = author
        author_frequency = 1000.0 / author["period_us"]

        for fit_key, fit_result in group["fits"].items():
            if fit_result is None:
                continue
            parameters = fit_result["parameters"]
            fit_result["differences_from_table"] = {
                "frequency_kHz": parameters["frequency_kHz"] - author_frequency,
                "amplitude_a": parameters["amplitude_a"] - author["a"],
                "nu_per_us": parameters["nu_per_us"] - author["nu_per_us"],
                "period_us": parameters["period_us"] - author["period_us"],
                "phi_rad": normalize_phase(parameters["phi_rad"] - author["phi_rad"]),
                "offset": parameters["offset"] - author["offset"],
            }
            formal_baseline = (
                fit_key == "full_equal"
                and group["tau"] == "200ms"
                and group["method"] == "Threshold"
            )
            frequency_delta = parameters["frequency_kHz"] - PAPER_FREQUENCY_KHZ
            amplitude_delta = parameters["amplitude_a"] - PAPER_AMPLITUDE
            fit_result["paper_benchmark"] = {
                "frequency_kHz": PAPER_FREQUENCY_KHZ,
                "amplitude_a": PAPER_AMPLITUDE,
                "frequency_delta": frequency_delta,
                "amplitude_delta": amplitude_delta,
                "frequency_within_tolerance": abs(frequency_delta)
                <= FREQ_TOLERANCE_KHZ,
                "amplitude_within_tolerance": abs(amplitude_delta) <= AMP_TOLERANCE,
                "frequency_tolerance_kHz": FREQ_TOLERANCE_KHZ,
                "amplitude_tolerance": AMP_TOLERANCE,
                "formal_check": formal_baseline,
            }

            if fit_key == "full_equal":
                window, weighting = "0-49", "equal"
            elif fit_key == "full_inverse_variance":
                window, weighting = "0-49", "inverse_variance"
            else:
                window, weighting = "0-42", "equal"
            _comparison_rows(
                rows,
                group["tau"],
                group["method"],
                window,
                weighting,
                fit_result,
                author,
                formal_baseline,
            )

    return result, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result, rows = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with (args.output.parent / "comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(CSV_FIELDS), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
