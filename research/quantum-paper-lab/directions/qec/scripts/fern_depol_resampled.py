"""Independent, enlarged Monte Carlo sample for the 5 in 56 ten-level code."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import math
import statistics

HERE = Path(__file__).resolve().parents[1] / "results/fern-depol-resampled-20261218"
GROUPS = 18432
BASE = 5610241218000
STRIDE = 100000


def configured():
    # Isolate the original driver's globals so old runs retain their own seed range.
    spec = spec_from_file_location(
        "depol_large", Path(__file__).with_name("fern_depol_depth.py")
    )
    driver = module_from_spec(spec)
    spec.loader.exec_module(driver)
    driver.HERE, driver.STEP, driver.GROUPS, driver.BASE = HERE, 0.00020, GROUPS, BASE
    draw, validate = driver.draw, driver.validate

    def offset(k, g):
        if k not in (0, 1, 2) or not 0 <= g < GROUPS:
            raise ValueError("bad point or group")
        # The original sampler internally adds 10000*k to the index.
        return g + k * (STRIDE - 10000)

    driver.draw = lambda exe, k, g: draw(exe, k, offset(k, g))
    driver.validate = lambda row, k, g: validate(row, k, offset(k, g))
    original_stats = driver.stats

    def stats(rows):
        result = original_stats(rows)
        # Both root estimates use the outer points. Delete the same groups
        # for their difference instead of adding their variances.
        n = driver.GROUPS
        sums = [math.fsum(r[3] / r[2] for r in rows[k::3]) for k in range(3)]

        def outer(values):
            a, _, c = values
            return driver.STEP * (2 - a - c) / (c - a)

        shifts = []
        for g in range(n):
            values = [
                (total - rows[3 * g + k][3] / rows[3 * g + k][2]) / (n - 1)
                for k, total in enumerate(sums)
            ]
            shifts.append(driver.root(values) - outer(values))
        end_delta = outer([s / n for s in sums])
        result.update(
            outer_pct=driver.CENTER + end_delta,
            signed_shift_pp=result["delta_pp"] - end_delta,
            shift_se_pp=statistics.stdev(shifts) * (n - 1) / math.sqrt(n),
            combined_limit_pp=3 * math.hypot(result["se_pp"], driver.SE),
        )
        return result

    driver.stats = stats
    return driver


if __name__ == "__main__":
    configured().main()
