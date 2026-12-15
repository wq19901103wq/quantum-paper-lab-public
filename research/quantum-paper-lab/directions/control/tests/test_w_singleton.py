"""Standard-library checks, with all generated files in a temporary directory."""
import csv
import importlib.util
import math
from pathlib import Path
import tempfile
import unittest

_SPEC = importlib.util.spec_from_file_location(
    "w_singleton", Path(__file__).resolve().parents[1] / "scripts/w_singleton.py")
s = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(s)


class SingletonTests(unittest.TestCase):
    def test_envelope_concave_nondecreasing(self):
        values = [s.envelope(i/2000) for i in range(1001)]
        for a, b, c in zip(values, values[1:], values[2:]):
            self.assertGreaterEqual(b-a, -1e-14)
            self.assertLessEqual(c-2*b+a, 1e-13)
        self.assertAlmostEqual(s.minimum(0), 5/12)
        self.assertAlmostEqual(s.minimum(.5), 0)
        self.assertAlmostEqual(s.minimum(10), 0)
        with self.assertRaises(ValueError):
            s.minimum(-.1)

    def test_all_attainers_and_product_structure(self):
        for R in s.RS:
            p, q, r = s.populations(R)
            for arm in range(4):
                m = s.wo.output_matrix(11, arm)
                s.check_network(m)
                for cut in range(4):
                    for target in range(4):
                        psi = s.attaining_ket(R, cut, target, m)
                        # All 2x2 minors across singleton/triple vanish.
                        masks = [i for i in range(16) if not i & (1 << cut)]
                        for a in masks:
                            for b in masks:
                                self.assertLess(abs(psi[a]*psi[b | (1 << cut)] -
                                                    psi[b]*psi[a | (1 << cut)]), 1e-14)
                        obs = s.observe([(1., psi)], m)
                        for name, value in (("p", p), ("q", q), ("r", r), ("R", R)):
                            self.assertAlmostEqual(obs[name], value, places=12)
                        u = s.wo.root(R)
                        peak = (math.sqrt(u)+math.sqrt(3*(1-u)))**2/4
                        self.assertAlmostEqual(obs["F"][target], peak, places=12)
                        for i, f in enumerate(obs["F"]):
                            if i != target:
                                self.assertAlmostEqual(f, (1-peak)/3, places=12)
                        self.assertAlmostEqual(obs["delta"], s.minimum(R), places=12)

    def test_network_scope(self):
        with self.assertRaises(ValueError):
            s.check_network(s.wo.output_matrix(12, 0))

    def test_complex_mixtures_and_zero_q(self):
        result = s.random_checks()
        self.assertEqual(result["targeted_samples"], 512)
        self.assertEqual(result["unrestricted_samples"], 128)
        self.assertLess(result["max_constraint_error"], s.GUARD)
        self.assertLessEqual(result["max_bound_violation"], s.GUARD)
        vacuum = [1.] + [0.]*15
        with self.assertRaises(ValueError):
            s.observe([(1., vacuum)], s.wo.output_matrix(11, 0))

    def test_archive_comparison_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp)/"a/metrics.json", Path(tmp)/"b/metrics.json"
            result = s.run(a)
            self.assertEqual(result, s.run(b))
            self.assertEqual(a.read_bytes(), b.read_bytes())
            self.assertEqual(a.with_name("comparison.csv").read_bytes(),
                             b.with_name("comparison.csv").read_bytes())
            with a.with_name("comparison.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 4)
            self.assertEqual(result["excluded"], 1)
            self.assertEqual([r["R"] for r in result["results"] if r["excluded"]], [.2])
            self.assertLess(result["max_construction_gap"], 1e-12)
            for row in result["results"]:
                self.assertLessEqual(row["old_pure_lower"], row["global_minimum"]+s.GUARD)
                self.assertLessEqual(row["global_minimum"], row["old_upper"]+s.GUARD)
                self.assertAlmostEqual(row["difference"],
                                       row["global_minimum"]-row["paper"])


if __name__ == "__main__":
    unittest.main()
