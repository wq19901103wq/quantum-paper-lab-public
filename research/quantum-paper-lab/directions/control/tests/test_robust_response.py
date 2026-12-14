"""Tests for scripts/robust_response.py — local two-level composite diagnosis.

Pure Python with NumPy for the archived neural coefficients.  The end-to-end fixture writes only into a
temporary directory; the integration tests against the archived composite search
directory are skipped when that directory is not present.
"""
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import robust_response as rr  # noqa: E402

RT2 = 2.0 ** -0.5
COMPOSITE_DIR = Path(__file__).resolve().parents[1] / "results" / "robust-composite-20261102"
N3_SEED17_LOSS = 0.0015332624732322551  # saved training loss of the best 3-segment search


# --------------------------------------------------------------------------- #
# independent 2x2 complex-matrix reference (same physics, different code path) #
# --------------------------------------------------------------------------- #
def mat_mul(m, n):
    return ((m[0][0] * n[0][0] + m[0][1] * n[1][0], m[0][0] * n[0][1] + m[0][1] * n[1][1]),
            (m[1][0] * n[0][0] + m[1][1] * n[1][0], m[1][0] * n[0][1] + m[1][1] * n[1][1]))


def coeffs_to_matrix(c):
    c0, cx, cy, cz = c
    return ((c0 - 1j * cz, -cy - 1j * cx),
            (cy - 1j * cx, c0 + 1j * cz))


def segment_matrix(amp, phase, delta, dt):
    norm = math.hypot(amp, delta)
    angle = norm * dt / 2.0
    if norm == 0.0:
        return ((1.0 + 0j, 0.0j), (0.0j, 1.0 + 0j))
    exp_minus = amp * math.cos(phase) - 1j * amp * math.sin(phase)
    exp_plus = amp * math.cos(phase) + 1j * amp * math.sin(phase)
    n_dot_sigma = ((-delta / norm, exp_minus / norm),
                   (exp_plus / norm, delta / norm))
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    return ((cos_a - 1j * sin_a * n_dot_sigma[0][0], -1j * sin_a * n_dot_sigma[0][1]),
            (-1j * sin_a * n_dot_sigma[1][0], cos_a - 1j * sin_a * n_dot_sigma[1][1]))


def matrix_reference(params, delta):
    n = len(params) // 2
    dt = 2.0 * math.pi / n
    rz = coeffs_to_matrix((math.cos(delta * math.pi / 2.0), 0.0, 0.0,
                           math.sin(delta * math.pi / 2.0)))
    acc = ((1.0 + 0j, 0.0j), (0.0j, 1.0 + 0j))
    for k in range(n):
        acc = mat_mul(segment_matrix(params[k], params[n + k], delta, dt), acc)
    return mat_mul(rz, mat_mul(acc, rz))


def close_matrix(m, q, tol=1e-9):
    for i in range(2):
        for j in range(2):
            if abs(m[i][j] - q[i][j]) > tol:
                return False
    return True


# --------------------------------------------------------------------------- #
# unit tests (self-contained)                                                  #
# --------------------------------------------------------------------------- #
class TestPropagator(unittest.TestCase):
    def test_resonant_rectangular_is_pi_over_2(self):
        c = rr.coefficients([0.25, 0.0], 0.0, 1)
        self.assertAlmostEqual(c[0], RT2, places=14)
        self.assertAlmostEqual(c[1], RT2, places=14)
        self.assertAlmostEqual(c[2], 0.0, places=14)
        self.assertAlmostEqual(c[3], 0.0, places=14)

    def test_zero_drive_is_identity(self):
        for delta in (-0.8, 0.0, 1.1):
            c = rr.coefficients([0.0] * 6, delta, 3)
            self.assertAlmostEqual(c[0], 1.0, places=14)
            self.assertAlmostEqual(c[1], 0.0, places=14)
            self.assertAlmostEqual(c[2], 0.0, places=14)
            self.assertAlmostEqual(c[3], 0.0, places=14)

    def test_population_metrics_consistency(self):
        # max_transfer = 4*t*(1-t) with t = cx^2+cy^2, so it must lie in [0,1]
        for d in (-2.5, -1.0, 0.0, 0.3, 1.7, 2.9):
            c = rr.coefficients([0.6, 1.3, 0.2, 0.5, -1.2, 0.1], d, 3)
            q = rr.quantities(*c)
            t = c[1] ** 2 + c[2] ** 2
            self.assertAlmostEqual(q["max_transfer"] / 4.0, t * (c[0] ** 2 + c[3] ** 2), places=12)
            self.assertGreaterEqual(q["max_transfer"], -1e-12)
            self.assertLessEqual(q["max_transfer"], 1.0 + 1e-12)

    def test_subdivision_invariance(self):
        d = (-0.8, 0.0, 1.1)
        whole = [rr.coefficients([0.7, 0.4], x, 1) for x in d]
        parts = [rr.coefficients([0.7] * 5 + [0.4] * 5, x, 5) for x in d]
        for a, b in zip(whole, parts):
            for i in range(4):
                self.assertAlmostEqual(a[i], b[i], places=10)

    def test_unitarity(self):
        params = [0.25, 0.7, 1.1, 0.3, -0.5, 0.9]
        for d in (-3.0, -1.0, 0.0, 1.2, 3.0):
            c = rr.coefficients(params, d, 3)
            s = sum(x * x for x in c)
            self.assertAlmostEqual(s, 1.0, places=12)

    def test_matrix_independent_reference(self):
        params = [0.25, 0.0]  # rectangle
        for d in (-2.0, -0.5, 0.0, 0.8, 2.5):
            c = rr.coefficients(params, d, 1)
            self.assertTrue(close_matrix(matrix_reference(params, d), coeffs_to_matrix(c)),
                            msg=f"rectangle mismatch at delta={d}")
        params = [0.6, 1.3, 0.2, 0.5, -1.2, 0.1]
        for d in (-2.0, -0.5, 0.0, 0.8, 2.5):
            c = rr.coefficients(params, d, 3)
            self.assertTrue(close_matrix(matrix_reference(params, d), coeffs_to_matrix(c)),
                            msg=f"3-segment mismatch at delta={d}")


class TestObjective(unittest.TestCase):
    def test_known_training_loss_n3_seed17(self):
        params = [0.09226832603646702, 0.2625111550750482, 0.9100039410577461,
                  -1.6952399446289033, 1.3489962625061431, -1.864771453321297]
        self.assertAlmostEqual(rr.objective(params, rr.training_grid()),
                               N3_SEED17_LOSS, places=12)

    def test_objective_deterministic(self):
        params = [0.2, 0.7, 1.3, 0.1, -1.3, 0.7]
        g = rr.training_grid()
        self.assertEqual(rr.objective(params, g), rr.objective(params, list(g)))


class TestThresholdRegions(unittest.TestCase):
    def test_split_continuous_and_discrete(self):
        # delta = [-0.5 .. 0.5] step 0.1; values above 0.99 form one
        # continuous run (indices 1-2) and two isolated single points.
        delta = [-0.5, -0.4, -0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3, 0.4, 0.5]
        values = [0.0, 0.995, 0.997, 0.0, 0.0, 0.0, 0.0, 0.996, 0.0, 0.0, 0.995]
        continuous, discrete = rr.threshold_regions(values, delta, 0.99, 0.06)
        self.assertEqual(len(continuous), 1)
        self.assertEqual(len(discrete), 2)
        self.assertEqual(continuous[0]["points"], 2)
        self.assertAlmostEqual(continuous[0]["mhz_start"], -0.4 / 0.06, places=9)
        self.assertAlmostEqual(continuous[0]["mhz_end"], -0.3 / 0.06, places=9)
        self.assertEqual(sorted(r["mhz"] for r in discrete),
                         sorted([0.2 / 0.06, 0.5 / 0.06]))

    def test_no_above_threshold(self):
        continuous, discrete = rr.threshold_regions([0.9, 0.8, 0.7], [0, 1, 2], 0.99, 0.06)
        self.assertEqual(continuous, [])
        self.assertEqual(discrete, [])

    def test_full_run_above_threshold_edges(self):
        continuous, discrete = rr.threshold_regions([1.0, 1.0, 1.0], [-0.1, 0.0, 0.1], 0.99, 0.06)
        self.assertEqual(len(continuous), 1)
        self.assertEqual(continuous[0]["points"], 3)
        self.assertEqual(discrete, [])


class TestAnalyticRectangle(unittest.TestCase):
    def test_rectangle_delta_zero_check(self):
        delta = rr.linspace(-3.0, 3.0, 1201)
        analytic = rr.rectangular_analytic_test(delta)
        self.assertAlmostEqual(analytic[0.0][0], RT2, places=14)
        self.assertAlmostEqual(analytic[0.0][1], RT2, places=14)
        self.assertAlmostEqual(analytic[0.0][3], 0.0, places=14)
        self.assertAlmostEqual(analytic[0.0][4], 1.0, places=12)


# --------------------------------------------------------------------------- #
# end-to-end & integration tests                                               #
# --------------------------------------------------------------------------- #
class TestEndToEnd(unittest.TestCase):
    def _make_fixture(self, root, metrics_json=None):
        comp = root / "results" / "robust-composite-20261102"
        comp.mkdir(parents=True)
        row = {
            "n": 3, "seed": 17,
            "parameters": [0.09226832603646702, 0.2625111550750482, 0.9100039410577461,
                           -1.6952399446289033, 1.3489962625061431, -1.864771453321297],
            "training_loss": N3_SEED17_LOSS,
        }
        (comp / "search-n3-seed17.json").write_text(json.dumps(row), encoding="utf-8")
        if metrics_json is not None:
            (comp / "metrics.json").write_text(json.dumps(metrics_json), encoding="utf-8")
        return root

    def test_cli_end_to_end_without_archived_selection(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self._make_fixture(root)
            out = root / "out" / "metrics.json"
            code = rr.main(["--composite", str(root / "results/robust-composite-20261102"),
                            "--lengths", "3", "--seeds", "17",
                            "--output", str(out)])
            self.assertEqual(code, 0)
            self.assertTrue(out.is_file())
            self.assertTrue((root / "out" / "comparison.csv").is_file())
            metrics = json.loads(out.read_text(encoding="utf-8"))
            self.assertIs(metrics["paper_reproduced"], False)
            self.assertIs(metrics["verification"]["selection"]["consistent"], None)
            self.assertTrue(metrics["verification"]["per_search"][0]["within_tolerance"])
            self.assertAlmostEqual(metrics["verification"]["per_search"][0]["recomputed_training_loss"],
                                   N3_SEED17_LOSS, places=12)

    def test_cli_end_to_end_with_archived_selection(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self._make_fixture(root, metrics_json={"selected_by_training_loss": {
                "3": {"seed": 17, "evaluation_key": "composite_n3_seed17"}}})
            out = root / "out" / "metrics.json"
            rr.main(["--composite", str(root / "results/robust-composite-20261102"),
                     "--lengths", "3", "--seeds", "17", "--output", str(out)])
            metrics = json.loads(out.read_text(encoding="utf-8"))
            self.assertIs(metrics["verification"]["selection"]["consistent"], True)
            self.assertEqual(metrics["verification"]["selection"]["recomputed_best_seed_by_length"], {"3": 17})

    def test_outputs_byte_deterministic(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self._make_fixture(root, metrics_json={"selected_by_training_loss": {
                "3": {"seed": 17, "evaluation_key": "composite_n3_seed17"}}})
            out = root / "out" / "metrics.json"
            argv = ["--composite", str(root / "results/robust-composite-20261102"),
                    "--lengths", "3", "--seeds", "17", "--output", str(out)]
            rr.main(argv)
            files = ["metrics.json", "comparison.csv"]
            first = {f: (root / "out" / f).read_bytes() for f in files}
            # delete and rerun with identical argv
            for f in (root / "out").iterdir():
                f.unlink()
            rr.main(argv)
            second = {f: (root / "out" / f).read_bytes() for f in files}
            for f in files:
                self.assertEqual(first[f], second[f], msg=f"{f} not byte-identical")


@unittest.skipUnless(COMPOSITE_DIR.is_dir(), f"missing {COMPOSITE_DIR}")
class TestIntegrationAgainstArchivedSearch(unittest.TestCase):
    def test_loss_and_selection_match_archive(self):
        searches = rr.parse_search_files(COMPOSITE_DIR, [3, 4, 5], [17, 29, 43])
        saved = {f"n{n}_s{s}": searches[(n, s)]["training_loss"] for s in (17, 29, 43) for n in (3, 4, 5)}
        recomputed = {k: rr.objective(searches[(n, s)]["parameters"], rr.training_grid())
                      for s in (17, 29, 43) for n in (3, 4, 5) for k in [f"n{n}_s{s}"]}
        for k in saved:
            self.assertAlmostEqual(recomputed[k], saved[k], places=9)
        # per-length best seed by recomputed loss
        expected_best = {3: 17, 4: 17, 5: 29}
        for n in (3, 4, 5):
            best = min((17, 29, 43), key=lambda s: recomputed[f"n{n}_s{s}"])
            self.assertEqual(best, expected_best[n])

    def test_curve_statistics_match_archive(self):
        arch = json.loads((COMPOSITE_DIR / "metrics.json").read_text(encoding="utf-8"))["records"]
        checks = {
            "rectangular": "rectangular",
            "composite_n3_seed17": "composite_n3_seed17",
            "composite_n4_seed17": "composite_n4_seed17",
            "composite_n5_seed29": "composite_n5_seed29",
        }
        delta = rr.linspace(-3.0, 3.0, 1201)
        inside = [(d >= -0.8 - 1e-12) and (d <= 1.1 + 1e-12) for d in delta]
        schemes = {
            "rectangular": [0.25, 0.0],
            "composite_n3_seed17": json.loads((COMPOSITE_DIR / "search-n3-seed17.json").read_text())["parameters"],
            "composite_n4_seed17": json.loads((COMPOSITE_DIR / "search-n4-seed17.json").read_text())["parameters"],
            "composite_n5_seed29": json.loads((COMPOSITE_DIR / "search-n5-seed29.json").read_text())["parameters"],
        }
        for key, params in schemes.items():
            ev = rr.evaluate_scheme(params, delta)
            mt = [e[6] for e in ev]
            tr = [v for v, flag in zip(mt, inside) if flag]
            rec = {
                "train_mean": sum(tr) / len(tr),
                "train_min": min(tr),
                "grid_mean": sum(mt) / len(mt),
                "grid_min": min(mt),
                "grid_max": max(mt),
            }
            ref = arch[key]["max_transfer"]
            self.assertAlmostEqual(rec["train_mean"], ref["training_range"]["mean"], places=9)
            self.assertAlmostEqual(rec["train_min"], ref["training_range"]["min"], places=9)
            self.assertAlmostEqual(rec["grid_mean"], ref["all_grid"]["mean"], places=9)
            self.assertAlmostEqual(rec["grid_min"], ref["all_grid"]["min"], places=9)
            self.assertAlmostEqual(rec["grid_max"], ref["all_grid"]["max"], places=9)


if __name__ == "__main__":
    unittest.main(verbosity=2)