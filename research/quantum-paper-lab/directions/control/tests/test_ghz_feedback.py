"""Independent model and information-boundary checks."""
import math
from pathlib import Path
import random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ghz_feedback as g
import ghz_open_loop as ol


class FeedbackTests(unittest.TestCase):
    def test_actions_rotation_and_degeneracy(self):
        plus = g.rotate([1.]+[0.]*15, (math.pi/(4*g.DT),)*4)
        self.assertLess(max(abs(x-.25) for x in plus), 1e-14)
        for alpha in g.SCHEDULE:
            g.validate(alpha)
            c = g.eigenvalues(alpha)
            self.assertAlmostEqual(c[0], c[15], places=13)
        centers = [tuple(round(g.eigenvalues(a)[j], 10) for a in g.SCHEDULE)
                   for j in range(16)]
        self.assertEqual(len(set(centers)), 15)
        for m in range(8):
            psi = [float(j == m) for j in range(16)]
            beta = tuple(-math.pi/(4*g.DT) if m & (1 << q) else 0 for q in range(4))
            psi = g.rotate(g.rotate(psi, beta), beta)
            self.assertAlmostEqual(abs(psi[0]), 1.)
        with self.assertRaises(ValueError):
            g.rotate(plus, (6, 0, 0, 0))

    def test_born_integral_matches_nonselective_channel(self):
        # Independent Simpson integration of Gaussian mixture and conditional rho.
        psi = [math.sqrt(.3)]+[0.]*14+[math.sqrt(.7)]
        alpha = (1., 0., 0., 0.)
        c = g.eigenvalues(alpha)
        sigma = 1/math.sqrt(8*g.GAMMA*g.DT)
        lo, hi, n = -1-10*sigma, 1+10*sigma, 4000
        h = (hi-lo)/n
        mass, p0, coherence = 0., 0., 0.
        for i in range(n+1):
            r = lo+i*h
            density = sum(abs(x)**2*math.exp(-(r-v)**2/(2*sigma**2))
                          /(sigma*math.sqrt(2*math.pi)) for x, v in zip(psi, c))
            post = g.posterior(psi, c, r)
            w = h/3*(1 if i in (0, n) else 4 if i % 2 else 2)*density
            mass += w
            p0 += w*abs(post[0])**2
            coherence += w*post[0]*post[15]
        self.assertAlmostEqual(mass, 1., places=10)
        self.assertAlmostEqual(p0, .3, places=10)
        self.assertAlmostEqual(coherence, math.sqrt(.21)*math.exp(-.24), places=10)

    def test_policy_uses_records_and_correct_phase(self):
        rng = random.Random(91)
        for _ in range(30):
            records = [rng.uniform(-8, 8) for _ in range(8)]
            psi = [.25]*16
            for a, r in zip(g.SCHEDULE, records):
                psi = g.posterior(psi, g.eigenvalues(a), r)
            scores = []
            for m in range(8):
                b = tuple(-math.pi/(4*g.DT) if m & (1 << q) else 0 for q in range(4))
                scores.append(g.fidelity(g.rotate(g.rotate(psi, b), b)))
            chosen = g.history_mask(records)
            self.assertAlmostEqual(scores[chosen], max(scores), places=12)
        # Ideal zero readout retains positive cat; all other centers recover locally.
        for j in range(16):
            records = [g.eigenvalues(a)[j] for a in g.SCHEDULE]
            self.assertEqual(g.history_mask(records), min(j, 15-j))

    def test_exact_open_loop_and_replay(self):
        zero = (0.,)*4
        schedule = [((math.pi/(4*g.DT),)*4 if t == 0 else zero,
                     g.SCHEDULE[t] if t < 8 else zero) for t in range(10)]
        _, hist = ol.simulate(schedule)
        self.assertAlmostEqual(hist[-1]["fidelity"], .125, places=12)
        row = g.trajectory(random.Random(7), forced_mask=3)
        self.assertEqual(row["mask"], 3)
        self.assertEqual(len(row["records"]), 8)
        self.assertLess(row["norm_error"], 1e-12)

    def test_reproducible_output_and_statistics(self):
        a, b = g.run(10), g.run(10)
        self.assertEqual(a, b)
        self.assertTrue(all(x["mask"] == y["mask"] for x, y in zip(
            a["cases"]["donor_feedback"]["trajectories"],
            a["cases"]["independent_action_replay"]["trajectories"])))
        for row in a["cases"].values():
            self.assertEqual(sum(row["mask_counts"]), 10)
            self.assertEqual(len(row["trajectories"]), 10)
            self.assertAlmostEqual(row["se"], row["sd"]/math.sqrt(10))
            self.assertTrue(all(0 <= t["fidelity"] <= 1+1e-12 for t in row["trajectories"]))


if __name__ == "__main__":
    unittest.main()
