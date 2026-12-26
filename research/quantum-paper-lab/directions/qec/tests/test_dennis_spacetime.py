from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dennis_spacetime as d


class DennisSpacetime(unittest.TestCase):
    def test_codes(self):
        for L in range(2, 8):
            for torus in (False, True):
                row = d.parameters(L, torus)
                self.assertEqual(
                    (row["n"], row["k"], row["distance"]),
                    (2 * L * L if torus else L**2 + (L - 1) ** 2, 1 + torus, L),
                )

    def test_transfer(self):
        results = d.exhaustive()
        self.assertEqual(len(results), 7)
        for row in results:
            self.assertLess(row["mass_error"], 1e-10)
            self.assertLess(row["post_error"], 1e-10)
            self.assertLessEqual(row["random"], row["best_tie"] + 1e-12)
            self.assertLessEqual(row["best_tie"], row["maximum"] + 1e-12)
        self.assertAlmostEqual(results[3]["best_tie"], 0.7359214882676114)
        self.assertAlmostEqual(results[3]["random"], 0.7356677504371117)
        self.assertAlmostEqual(results[3]["maximum"], 0.7362770240942738)

    def test_row_twists(self):
        L = 5
        a = np.zeros((3, 2 * L * L), dtype=int)
        a[1, :L] = 1
        a[2, L * L :: L] = 1
        z = d.classes(a, L, 0.08)
        np.testing.assert_allclose(z[0], z[1, [1, 0, 3, 2]], atol=1e-15)
        np.testing.assert_allclose(z[0], z[2, [2, 3, 0, 1]], atol=1e-15)

    def test_spacetime(self):
        links = d.lattice(3, True)
        graph, h, obs = d.matching_data(links, np.arange(len(links)))
        self.assertEqual(h.shape, (27, 81))
        edges = np.eye(81, dtype=np.uint8)
        expect = obs[:, None] == np.arange(2)
        np.testing.assert_array_equal(graph.decode_batch(np.ascontiguousarray((h @ edges.T).T)), expect)
        cycles = [np.arange(3), 27 + np.arange(3) * 3, 54 + np.arange(3) * 9]
        for path, logical in zip(cycles, ([1, 0], [0, 1], [0, 0])):
            self.assertFalse(np.any((h @ edges[path].sum(axis=0)) % 2))
            np.testing.assert_array_equal(expect[path].sum(axis=0) % 2, logical)

    def test_bounds(self):
        r = d.bounds()
        self.assertFalse(r["within_cited"])
        self.assertEqual(round(r["entropy_root"], 4), 0.1100)
        for x in r["walks"]:
            self.assertLess(x["ratio"], 1)
            self.assertGreater(x["root"], x["paper"])
        self.assertAlmostEqual(r["hook"][1], 9 / 25600)
        for point in r["corners"]:
            self.assertLess(point["p"], r["single"][0])
            self.assertLess(point["q_without_readout"], r["single"][1])
            self.assertLess(point["p_hook"], r["hook"][0])
            self.assertLess(point["q_hook"], r["hook"][1])
        self.assertGreater(d.interval(0, 6000)[1], 0.0)
