"""Fern et al., VI.A.1: compare b_n >= x_c to the converged circle boundary."""

import argparse
import csv
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_css as css


def f1(b, xc):
    return 1 / 3 - b**4 / 7 - 4 * xc / (21 * b**3)


def threshold(n, xc):
    def above(theta):
        a, b = math.sin(theta), math.cos(theta)
        for _ in range(n):
            a, b = css.step(a, b)
        return b >= xc

    return css.bisect_predicate(above, 0.0, math.pi / 4)


def comparisons():
    xc = css.fixed_root()
    reference = css.boundary_critical(120)
    for n in range(1, 5):
        theta = threshold(n, xc)
        for metric, value, paper, target, tol in (
            ("theta_rad", theta, 0.383572, reference[0], css.TOL_THETA),
            ("b", math.cos(theta), 0.927334, reference[1], css.TOL_BC),
        ):
            yield dict(n=n, metric=metric, paper_limit=paper, estimate=value,
                       delta_paper=value - paper, tolerance=tol,
                       within_print_precision=abs(value - paper) <= tol,
                       endpoint_120=target, delta_120=value - target)


class RegionTests(unittest.TestCase):
    def test_equivalent_residuals(self):
        xc = css.fixed_root()
        for i in range(80, 101):
            b = i / 100
            for j in range(11):
                a = math.sqrt(1 - b * b) * j / 10
                derived = 21 * b**3 / 4 * (f1(b, xc) - a**4)
                self.assertAlmostEqual(css.step(a, b)[1] - xc, derived, delta=1e-12)

    def test_first_level_boundary(self):
        xc = css.fixed_root()
        theta = css.bisect_predicate(
            lambda t: math.sin(t)**4 <= f1(math.cos(t), xc), 0.0, math.pi / 4
        )
        self.assertAlmostEqual(theta, threshold(1, xc), delta=1e-12)

    def test_approach_to_boundary(self):
        pairs = list(comparisons())
        for rows in (pairs[::2], pairs[1::2]):
            errors = [abs(row["delta_120"]) for row in rows]
            for a, b in zip(errors, errors[1:]):
                self.assertLessEqual(b, a + 1e-15)
            self.assertLessEqual(errors[-1], 1e-12)

    def test_first_level_can_include_a_point_outside_the_basin(self):
        a, b = math.sin(0.3837), math.cos(0.3837)
        a1, b1 = css.step(a, b)
        self.assertGreater(b1, css.fixed_root())
        self.assertLess(css.step(a1, b1)[1], css.fixed_root())
        self.assertEqual(css.outcome(a, b, 120), ("[0,0]", 19))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    path = parser.parse_args().output
    path.parent.mkdir(exist_ok=True, parents=True)
    rows = list(comparisons())
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
