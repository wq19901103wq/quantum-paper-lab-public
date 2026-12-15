"""Boundary, mixture and equal-amplitude counterexample checks."""
import importlib.util
import math
from pathlib import Path
import random
import unittest

spec = importlib.util.spec_from_file_location(
    "w_asymmetric", Path(__file__).resolve().parents[1]/"scripts/w_asymmetric.py")
wa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wa)


class AsymmetricTests(unittest.TestCase):
    def test_cap_boundaries_and_concavity(self):
        a = .2025
        b = math.sqrt(a*(1-a))
        self.assertAlmostEqual(wa.cap(0, a), 1-a)
        self.assertAlmostEqual(wa.cap(b, a), 1)
        self.assertEqual(wa.cap(.5, a), 1)
        for i in range(1, 1000):
            t = i/2000
            self.assertGreaterEqual(2*wa.cap(t, a)+1e-13,
                                    wa.cap(t-.0005, a)+wa.cap(t+.0005, a))
        for args in [(-.01, a), (.51, a), (.1, 0), (.1, .51)]:
            with self.assertRaises(ValueError):
                wa.cap(*args)

    def test_direct_16_components(self):
        # Independent arithmetic; does not call observe or the cap formula.
        for R in (0, .1, .2, .3, 2/3):
            m = wa.wo.output_matrix(12, 0)
            for cut in range(4):
                for target in range(4):
                    ket = wa.candidate(R, cut, target, m)
                    p = abs(ket[0])**2
                    q = sum(abs(ket[1<<j])**2 for j in range(4))
                    r = sum(abs(z)**2 for bits, z in enumerate(ket)
                            if bits.bit_count() >= 2)
                    self.assertAlmostEqual(sum(abs(z)**2 for z in ket), 1)
                    self.assertAlmostEqual(q, .1)
                    self.assertAlmostEqual(8*p*r/(3*q*q), R)
                    probabilities = [abs(sum(row[j]*ket[1<<j] for j in range(4)))**2/q
                                     for row in m]
                    delta = 1-sum(v*v for v in probabilities)
                    self.assertGreaterEqual(delta+1e-10, wa.lower(R, m)[0])

    def test_equal_amplitude_claim_is_false(self):
        m = wa.wo.output_matrix(12, 0)
        delta = min(wa.ws.observe([(1., wa.candidate(.1, c, t, m))], m)["delta"]
                    for c in range(4) for t in range(4))
        self.assertLess(delta, wa.ws.minimum(.1)-.05)

    def test_different_cuts_complex_higher_excitation_mixtures(self):
        rng = random.Random(20261215)
        for sample in range(200):
            components = []
            for cut in range(4):
                left = [complex(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(2)]
                right = [complex(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(8)]
                others = [i for i in range(4) if i != cut]
                ket = [left[(bits>>cut)&1]*right[
                    sum(((bits>>i)&1)<<j for j, i in enumerate(others))]
                       for bits in range(16)]
                norm = math.sqrt(sum(abs(z)**2 for z in ket))
                components.append((.2, [z/norm for z in ket]))
            components.append((.2, [1.]+[0.]*15))  # q_j=0
            m = wa.wo.output_matrix(12, sample%4)
            obs = wa.ws.observe(components, m)
            self.assertGreaterEqual(obs["delta"]+1e-10, wa.lower(obs["R"], m)[0])

    def test_fixed_q_mixed_cuts(self):
        # Reuse proven dilution construction, with Fig12 rather than Fig11.
        rng = random.Random(12)
        for R in (.1, .2, .3):
            _, _, r = wa.ws.populations(R)
            k = r/.1
            components = []
            for cut in range(4):
                x = rng.uniform(.15, .35)
                y = k*x/(x-k)
                z = [complex(rng.random(), rng.random()) for _ in range(3)]
                norm = math.sqrt(sum(abs(v)**2 for v in z))
                ket = wa.ws.block_ket(cut, math.sqrt(x),
                                      [v*math.sqrt(y)/norm for v in z])
                components.append((.25, ket))
            m = wa.wo.output_matrix(12, 0)
            active = wa.ws.observe(components, m)
            dilution = .1/active["q"]
            components = [(w*dilution, ket) for w, ket in components]
            components.append((1-dilution, [1.]+[0.]*15))
            obs = wa.ws.observe(components, m)
            self.assertAlmostEqual(obs["q"], .1)
            self.assertAlmostEqual(obs["R"], R)
            self.assertGreaterEqual(obs["delta"]+1e-10, wa.lower(R, m)[0])

    def test_negative_R(self):
        with self.assertRaises(ValueError):
            wa.lower(-1, wa.wo.output_matrix(12, 0))
        with self.assertRaises(ValueError):
            wa.candidate(.7, 0, 0, wa.wo.output_matrix(12, 0))


if __name__ == "__main__":
    unittest.main()
