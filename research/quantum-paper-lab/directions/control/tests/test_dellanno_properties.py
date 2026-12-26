import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dellanno_properties as d


class ResourceTests(unittest.TestCase):
    def test_all_series_and_denominators(self):
        v = json.loads((d.BASE / "vertices.json").read_text())
        rows, stats = d.compare(v)
        self.assertEqual((len(stats), len(rows)), (63, 11330))
        summary = json.loads((d.BASE / "metrics.json").read_text())
        self.assertEqual((summary["drawn_paths"], summary["paths_within_panels"],
                          summary["paths_across_panels"]), (63, 62, 59))
        self.assertEqual((summary["records_within_panels"], summary["records_across_panels"]),
                         (11295, 11210))
        for left, right, a, b in [("1", "9", d.SUB, d.SUB), ("3I", "4I", d.REFS[1], d.REFS[0]),
                                   ("3II", "5", d.REFS[1], d.REFS[0])]:
            self.assertEqual(v[left]["series"][a], v[right]["series"][b])
            self.assertEqual(v[left]["scale"], v[right]["scale"])
        self.assertEqual(v["1"]["series"][d.ADDED], v["1"]["series"][d.SUB])
        self.assertTrue(all(row["passed"] for row in rows))
        for panel in ("8I", "8II"):
            block = [stats[f"{panel}/{k}"] for k in d.INPUTS]
            self.assertEqual(sum(s["n"] for s in block), 3005)
            self.assertLess(sum(s["caption_passed"] for s in block), 1500)

    def test_all_inputs_and_resource_inclusion(self):
        for inp in d.INPUTS:
            for r in (0., .145, .5, .9, 1., 3.):
                m = d.matrix(inp, r)
                delta, best = d.optimal(m)
                self.assertAlmostEqual(best, d.fixed(m, delta), places=12)
                for k in (*d.REFS, "squeezed_bell"):
                    a = np.pi/4 if k == "squeezed_bell" else d.angle(k, r)
                    self.assertLessEqual(d.fixed(m, a), best+1e-12)
                    self.assertLess(abs(d.old.fidelity(k, inp, r)-d.fixed(m, a)), 1e-3)

    def test_gain_and_equal_states(self):
        _, _, gains = d.scan()
        self.assertGreater(gains["fock1"]["peak"], .5)
        self.assertAlmostEqual(gains["coherent"]["equal_r"], np.log(3)/2, places=10)
        for k, item in gains.items():
            r = item["equal_r"]
            self.assertTrue(.5 <= r <= .9)
            self.assertLess(abs(item["equality_gap"]), 1e-9)
            self.assertAlmostEqual(d.compute("8II", k, r), 0, places=12)
            self.assertGreater(item["revival"], 0.)
            self.assertEqual((item["sub_best"], item["number_worst"]), (601, 601))
            self.assertGreater(item["balanced_losses"], 0)

    def test_independent_gaussian_trace(self):
        # Integrate Eq. (23) against the matched Gaussian by Wick contraction.
        x = np.linspace(0, np.pi, 101)
        l, b = 1+np.sin(x)**2, np.sin(2*x)/2
        det = l*l-b*b
        trace = (np.cos(x)**2+2*b*b/det+(l-1)*((1-l/det)**2+(b/det)**2))/det
        self.assertLess(max(abs(d.non_gaussian(x)-((1+1/(4*((l-.5)**2-b*b)))/2-trace))), 1e-12)
        self.assertAlmostEqual(d.non_gaussian(np.pi/2), 71/144)

    def test_schmidt_probabilities(self):
        for r in (0., .25, .8, 1.):
            p = d.probabilities(r, d.angle(d.SUB, r))
            q = d.probabilities(r, d.angle(d.ADDED, r))
            self.assertAlmostEqual(q[0], 0)
            np.testing.assert_allclose(p[:-1], q[1:], atol=1e-12)
        for t in (.96, .98):
            diff = d.entropy(t, np.pi/2)-d.entropy(t, d.angle(d.SUB, t))
            self.assertEqual(diff > 0, t == .96)
        for k in (*d.OPT, d.SUB):
            a = d.angle(k, 1.)
            self.assertAlmostEqual(d.entropy(1., a), d.entropy(1., a, 320), places=12)

    def test_diagnostics(self):
        m = d.diagnostics()
        for key in ("entropy_error", "normalization_error", "angle_error", "affinity_error"):
            self.assertLess(m[key], 1e-9)
        self.assertLess(m["legacy_gh64_error"], 1e-3)
        self.assertAlmostEqual(d.affinity(np.pi/2), .25)
        self.assertAlmostEqual(d.affinity(np.pi/4), 27/32)
        self.assertGreater(m["limit_opt"][1], m["limit_added_sub"][1])


if __name__ == "__main__":
    unittest.main()
