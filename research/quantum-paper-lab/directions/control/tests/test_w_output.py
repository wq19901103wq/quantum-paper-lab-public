"""Independent checks for the output/eq30 lower bounds (no workspace writes)."""
import csv
import importlib.util
import math
import random
from pathlib import Path
import tempfile
import unittest

_CONTROL = Path(__file__).resolve().parents[1]
_SOURCE = _CONTROL / "scripts/w_output.py"
_SPEC = importlib.util.spec_from_file_location("w_output", _SOURCE)
wo = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(wo)

_WSPEC = importlib.util.spec_from_file_location(
    "w_loss_bounds", _CONTROL / "scripts/w_loss_bounds.py")
w = importlib.util.module_from_spec(_WSPEC)
_WSPEC.loader.exec_module(w)

rng = random.Random(20261215)
_TEMP = tempfile.TemporaryDirectory()
_TMP = _TEMP.name


def tearDownModule():
    _TEMP.cleanup()


def random_22_state():
    z = [complex(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(4)]
    return w.ket(z, [[0, 1], [2, 3]]), z


def moments(psi):
    p = abs(psi[0]) ** 2
    q = sum(abs(psi[1 << i]) ** 2 for i in range(4))
    r = 1.0 - p - q
    return p, q, r, (8 * p * r / (3 * q * q) if q > 1e-12 else None)


def run_records():
    out = Path(_TMP) / "last"
    if not (out / "comparison.csv").exists():
        wo.run(out / "metrics.json")
    with (out / "comparison.csv").open() as f:
        return list(csv.DictReader(f))


class CoreTests(unittest.TestCase):
    def test_max_sq_vertices_matches_greedy(self):
        for _ in range(500):
            caps = [rng.uniform(0.2, 1.0) for _ in range(4)]
            s = sorted(caps, reverse=True)
            total = 0.0
            sq = 0.0
            for cap in s:
                take = min(cap, max(0.0, 1.0 - total))
                total += take
                sq += take * take
                if total >= 1.0 - 1e-12:
                    break
            self.assertAlmostEqual(wo.max_sq_vertices(caps), sq, places=12)

    def test_max_sq_vertices_never_below_feasible_pmf(self):
        for _ in range(200):
            caps = [rng.uniform(0.2, 1.0) for _ in range(4)]
            qv = wo.max_sq_vertices(caps)
            f = [rng.random() for _ in range(3)]
            f.append(1.0 - sum(f))
            # normalise onto the simplex, keep only cap-feasible draws.
            if min(f) < -1e-12:
                continue
            f = [x / sum(f) for x in f]
            if all(x <= c + 1e-12 for x, c in zip(f, caps)):
                self.assertLessEqual(sum(x * x for x in f), qv + 1e-9)

    def test_cauchy_cap_bounds_every_row(self):
        m = wo.output_matrix(11, 0)
        for _ in range(300):
            psi, _ = random_22_state()
            q = sum(abs(psi[1 << i]) ** 2 for i in range(4))
            a = [psi[1 << i] / math.sqrt(q) for i in range(4)]
            u = abs(a[0]) ** 2 + abs(a[1]) ** 2
            caps = wo.caps_at(wo.row_weights(m, [0, 1]), u)
            F = [abs(w.dot(row, a)) ** 2 for row in m]
            for fi, cap in zip(F, caps):
                self.assertLessEqual(fi, cap + 1e-10)
            delta = sum(fi * (1 - fi) for fi in F)
            lb = 1.0 - wo.max_sq_vertices(caps)
            self.assertGreaterEqual(delta + 1e-10, lb)

    def test_output_eq30_orthogonal_and_arm_independent(self):
        for fig in (11, 12):
            m0 = wo.output_matrix(fig, 0)
            self.assertLessEqual(wo.orthogonality_error(m0), 1e-12)
            for arm in (1, 2, 3):
                m = wo.output_matrix(fig, arm)
                self.assertLessEqual(wo.orthogonality_error(m), 1e-12)
                diff = max(abs(m0[i][j] - m[i][j])
                           for i in range(4) for j in range(4))
                self.assertLessEqual(diff, 1e-12)
        # A normalized measurement row produces a deterministic outcome.
        m = wo.output_matrix(11, 0)
        a = [m[0][j] for j in range(4)]
        F = [abs(w.dot(row, a)) ** 2 for row in m]
        self.assertAlmostEqual(sum(F), 1.0, places=12)
        self.assertAlmostEqual(F[0], 1.0, places=12)
        self.assertAlmostEqual(sum(f * (1 - f) for f in F), 0.0, places=12)

    def test_2_plus_2_u_R_feasibility_inequality(self):
        # 2+2 product states obey u(1-u) <= 3R/8 at any q (algebra, verified).
        worst = 0.0
        for _ in range(5000):
            psi, _ = random_22_state()
            p, q, r, R = moments(psi)
            if q < 1e-9 or R is None:
                continue
            a = [psi[1 << i] / math.sqrt(q) for i in range(4)]
            u = abs(a[0]) ** 2 + abs(a[1]) ** 2
            worst = max(worst, u * (1 - u) - 3 * R / 8)
        self.assertLess(worst, 1e-9)


    def test_mixed_product_states_with_different_populations(self):
        randoms = random.Random(31)
        for fig in (11, 12):
            m = wo.output_matrix(fig, 3)
            for cut in ("2+2", "1+3"):
                for _ in range(200):
                    p = q = r = 0.
                    f = [0.] * 4
                    for left in wo.parts_for(cut):
                        right = sorted(set(range(4)) - set(left))
                        z = [complex(randoms.random(), randoms.random()) *
                             (.3 if j in left else .04) for j in range(4)]
                        psi = w.ket(z, [left, right])
                        weight = randoms.random()
                        pi, qi, ri, _ = moments(psi)
                        p, q, r = p+weight*pi, q+weight*qi, r+weight*ri
                        for i, row in enumerate(m):
                            amp = sum(row[j] * psi[1 << j] for j in range(4))
                            f[i] += weight * abs(amp)**2
                    self.assertAlmostEqual(sum(f), q)
                    delta = 1 - sum((fi / q)**2 for fi in f)
                    self.assertGreaterEqual(delta + 1e-12, wo.mixture_bound(m, cut, 8*p*r/(3*q*q)))

    def test_constructed_state_saturates_along_curve(self):
        for fig in (11, 12):
            m = wo.output_matrix(fig, 2)
            for k in range(61):
                R = k / 100
                state = wo.saturating_state(fig, R, m)
                self.assertLess(state["constraint_error"], 1e-12)
                self.assertAlmostEqual(state["delta"], wo.mixture_bound(m, "2+2", R), places=12)
                if fig == 11:
                    self.assertAlmostEqual(state["delta"], .5 - .75 * R, places=12)


class RunTests(unittest.TestCase):
    def test_1_plus_3_sandwich_not_certified(self):
        for r in run_records():
            if r["cut"] == "1+3":
                self.assertLessEqual(float(r["lower_bound"]),
                                     float(r["feasible_upper"]) + 1e-9)
                self.assertNotEqual(r["condition"], "certified_above")

    def test_2_plus_2_pinned_and_certified(self):
        recs = run_records()
        self.assertEqual(len([r for r in recs if r["cut"] == "2+2"
                              and r["pinned"] == "1"]), 48)
        certified = [r for r in recs if r["cut"] == "2+2"
                     and r["condition"] == "certified_above"]
        self.assertEqual(len(certified), 40)
        for r in certified:
            self.assertGreater(float(r["diff_lb"]), wo.TOL)
            self.assertAlmostEqual(float(r["lower_bound"]),
                                   float(r["feasible_upper"]), places=9)

    def test_counts_determinism_and_structure(self):
        out1 = Path(_TMP) / "r1"
        out2 = Path(_TMP) / "r2"
        m1 = wo.run(out1 / "metrics.json")
        m2 = wo.run(out2 / "metrics.json")
        self.assertEqual(m1["rows"], 148)
        self.assertEqual(m1["distinct_points"], 37)
        self.assertEqual(m1["counts"]["certified_above"], 40)
        self.assertEqual(m1["counts"]["inside_band_not_certificate"], 36)
        self.assertEqual(m1["counts"]["unresolved_separable"], 72)
        self.assertTrue(m1["monotone_ok"])
        self.assertLess(m1["max_orthogonality_error"], 1e-12)
        c1 = (out1 / "comparison.csv").read_bytes()
        c2 = (out2 / "comparison.csv").read_bytes()
        self.assertEqual(c1, c2)
        self.assertEqual((out1 / "metrics.json").read_bytes(),
                         (out2 / "metrics.json").read_bytes())
        with (out1 / "comparison.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 148)
        for row in rows:
            self.assertIn(row["condition"], (
                "certified_above", "inside_band_not_certificate",
                "unresolved_separable"))
        with (out1 / "comparison.csv").open() as f:
            self.assertEqual(len(list(csv.DictReader(f))), 148)

    def test_separable_rows_unresolved_with_trivial_bound(self):
        sep = [r for r in run_records() if r["cut"] == "separable"]
        self.assertEqual(len(sep), 72)
        for r in sep:
            self.assertEqual(r["condition"], "unresolved_separable")
            self.assertEqual(float(r["lower_bound"]), 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
