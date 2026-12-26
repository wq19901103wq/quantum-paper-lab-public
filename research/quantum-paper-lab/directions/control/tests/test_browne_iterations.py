import json
from math import comb
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import browne_iterations as b


class IterationTests(unittest.TestCase):
    def test_pure_and_probabilities(self):
        for lam in (.2, .5, .8, 1.):
            old = np.zeros(41)
            old[:2] = [1, lam]
            for row in b.pure(lam, 5):
                old = b.old.step_schmidt(old)
                n = 2**row["i"]
                np.testing.assert_allclose(b.amplitudes(lam, row["i"]), old[:n+1], atol=1e-12)
                self.assertAlmostEqual(row["tree"], (old@old)/(1+lam**2)**n)
                if lam < 1:
                    self.assertAlmostEqual(row["fidelity"], b.old.fidelity_with_tmsv(old, lam))
        self.assertAlmostEqual(b.pure(.5)[-1]["chain"], .5127070976981958)

    def test_original_curves_and_gain_mismatch(self):
        a = b.pure_curves(json.loads((b.BASE / "vertices.json").read_text()))
        for v, rule, count in [("v1", "product", 119), ("v5", "chain", 114)]:
            self.assertEqual(sum(x["passed"] for x in a if x["version"] == v and x["rule"] == rule), count)
            self.assertEqual(sum(x["passed"] for x in a if x["version"] == v and x["fig"] == 3), 225)
        for unit in ("bits", "nats"):
            self.assertEqual(sum(x["passed"] for x in a if x["rule"] == "product_"+unit), 30)

    def test_moving_tail_without_cutoff(self):
        a = np.zeros(257)
        a[0], a[2] = 1, 8
        for x in b.tail_check()[:8]:
            self.assertAlmostEqual(a[2], x["alpha_2"])
            self.assertAlmostEqual(-np.log10(a@a), x["log10_vacuum"], places=10)
            self.assertLess(x["log10_vacuum"], x["log10_bound"])
            self.assertAlmostEqual(1/(a[:41]@a[:41]), x["vacuum_cut40"])
            if x["i"] < 7:
                a = b.old.step_schmidt(a, len(a)-1)
        self.assertGreater(x["vacuum_cut40"], .99)
        self.assertLess(x["log10_vacuum"], -95)

    def test_splitter_and_clicks(self):
        for t in (0., .0065, .1, .707, 1.):
            for n in range(6):
                self.assertAlmostEqual(sum(b.splitter(2, n, h, t)**2 for h in range(n+3)), 1)
            rho, p = b.prepare(.01, t)
            u = .01**2
            expected = u*(u+(1-2*u)*t*t)/(1-u*t*t)
            self.assertLess(abs(p/expected-1), 1e-10)
            self.assertAlmostEqual(sum(np.trace(x) for x in rho.values()), 1)
            self.assertGreater(min(min(np.linalg.eigvalsh(x)) for x in rho.values()), -1e-12)

    def test_mixed_vacuum_projection(self):
        # Direct vacuum projection of two mixed copies, without factorial rescaling.
        rho, _ = b.prepare(.05, .1, order=3)
        state = np.zeros((9, 9))
        for d, block in rho.items():
            idx = [i for i in range(3) if 0 <= i+d < 3]
            pairs = [4*i+d for i in idx]
            state[np.ix_(pairs, pairs)] = block[np.ix_(idx, idx)]
        k = np.zeros((25, 81))
        for i, j, m, n in np.ndindex(3, 3, 3, 3):
            k[5*(i+m)+j+n, (3*i+j)*9+3*m+n] = (
                (-1)**(m+n)*np.sqrt(comb(i+m, i)*comb(j+n, j)/2**(i+j+m+n)))
        ref = k@np.kron(state, state)@k.T
        output, prob = b.projected(rho, 5)
        self.assertAlmostEqual(prob, np.trace(ref))
        for d, block in output.items():
            idx = [i for i in range(5) if 0 <= i+d < 5]
            pairs = [6*i+d for i in idx]
            np.testing.assert_allclose(prob*block[np.ix_(idx, idx)], ref[np.ix_(pairs, pairs)], atol=1e-13)

    def test_distillation_and_fixed_point(self):
        peak = b.full(.006464820443543851)
        self.assertLess(abs(peak["ratio"]-1777.39), .1)
        self.assertLess(peak["purity"], 1)
        self.assertLess(peak["fixed"], 1e-60)
        self.assertAlmostEqual(peak["ratio"], peak["other"])
        self.assertLess(b.initial()[-1]["trace_norm"], 1e-5)
        c = b.convergence()
        self.assertLess(c["error_4x4_round_32"], 1e-9)
        self.assertLess(c["fixed_point_error"], 1e-12)


if __name__ == "__main__":
    unittest.main()
