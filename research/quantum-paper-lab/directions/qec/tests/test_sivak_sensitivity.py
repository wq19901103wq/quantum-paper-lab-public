import csv
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

QEC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(QEC/"scripts"))
import sivak_sensitivity_analysis as a


class TestVelocity(unittest.TestCase):
    def test_edges_and_sign(self):
        t = np.arange(0., 60., 10.)
        np.testing.assert_allclose(a.derivative(t**2-7*t), -100*(2*t-7))
        self.assertEqual(a.fit(t, -t, t > 0), -1)
        self.assertIsNone(a.fit(t, -t, t > 10))

    def test_small_counts(self):
        counts = np.array([25, 25, 24, 26, 25, 27, 25])
        np.testing.assert_array_equal(a.eligible(counts, 25), [0, 0, 0, 0, 1, 1, 1])
        self.assertFalse(a.eligible(counts, 24).any())
        np.testing.assert_array_equal(a.eligible(counts[::-1], 25), [1, 1, 1, 0, 0, 0, 0])

    def test_coordinates(self):
        rates = np.array([1., 4., 9.])
        np.testing.assert_allclose(a.gap(rates, 1., 3, "eq8"), [0, .5, 2/3])
        np.testing.assert_allclose(a.gap(rates, 1., 3, "reciprocal"), [0, 1, 2])

    def test_pdf(self):
        b, c = a.read(a.DATA, "fig5b"), a.read(a.DATA, "fig5c")
        rows = a.check_paper(b, c)
        self.assertEqual(len(rows), 780)
        self.assertEqual([r["object"] for r in rows if not r["matches"]], [374, 375])
        self.assertEqual(sum(r["method"] == "linked" for r in rows), 7)
        np.testing.assert_allclose(a.inferred_ler(b, c), .00049534, rtol=1e-5)
        with self.assertRaises(ValueError):
            a.check_paper(b, c[1:])

    def test_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = a.analyze(a.RUN, Path(tmp)/"metrics.json")
            self.assertEqual(result["training_cycles"], 9_830_400_000)
            self.assertEqual(result["evaluation_shots"], 351_272_960)
            self.assertEqual(result["pilot_extra_cycles"], 9_830_400)
            self.assertEqual(result["initial_above_threshold"], 0)
            self.assertEqual(result["pilot_crossed"], 6)
            self.assertAlmostEqual(result["p1_full"], 8.01988, places=5)
            self.assertFalse(result["paper_reproduced"])
            with (Path(tmp)/"support.csv").open() as stream:
                support = list(csv.DictReader(stream))
            pooled = [float(r["local"]) for r in support if r["d"] == "pooled" and
                      r["model"] == "pilot" and r["axis"] == "reciprocal"]
            np.testing.assert_allclose(pooled, [5.62603, 2.12933, 1.33976], atol=5e-6)
            self.assertTrue(all(int(r["capped_n"]) <= int(r["n"]) for r in support))
            self.assertEqual(result["within_ten_percent"]["pilot"]["reciprocal"], 0)

    @unittest.skipUnless((QEC/".upstream/sivak-0610fa0/qec_sparse_exploration").exists(),
                         "requires pinned noise and circuit modules plus Stim and PyMatching")
    def test_training_inputs_and_first_update(self):
        from sivak_sensitivity import FixedSensitivity
        from sivak_arity_transfer import Pilot
        from sivak_static import Memory, Policy
        old = Memory(3, 1)
        for cls, root in [(FixedSensitivity, a.RUN), (Pilot, a.RUN/"pilot")]:
            env = cls(3, 1)
            if cls == FixedSensitivity:
                np.testing.assert_allclose(env.model.omega*30, old.model.omega)
                np.testing.assert_array_equal(env.model.irreducible_error, old.model.irreducible_error)
            else:
                rates = env.model.irreducible_error
                self.assertEqual(env.noisy(rates), env.labelled.noisy(rates).without_tags())
            agent = Policy(.004, .03, gates=env.n, controls=1, groups=8)
            key = 3030000
            agent.mu[:] = env.initial_controls(key)
            agent.base[:] = env.initial_baseline(agent)
            tr = a.read(root/"P1_d3", "training")
            z = env.perturbations(key, len(agent.mu))
            rewards = env.batch_rewards(agent.mu + agent.std*z, key)
            self.assertAlmostEqual(-rewards.mean(), tr.edr[0])
            agent.update(z, rewards, env.mask, 1e-6)
            self.assertAlmostEqual(np.sqrt(np.mean(agent.mu**2)), tr.rms[1])
            self.assertAlmostEqual(agent.base.mean(), tr.baseline[1])


if __name__ == "__main__":
    unittest.main()
