import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import osborne_surfaces as osb


class OsborneSurfaces(unittest.TestCase):
    def test_ground_and_thermal(self):
        self.assertAlmostEqual(osb.corr(1, 1), .1946, delta=.00005)
        self.assertAlmostEqual(osb.corr(1, 2), .0044, delta=.00005)
        self.assertGreater(osb.corr(.8, 1), osb.corr(1, 1))
        self.assertGreater(osb.corr(1.4, 1, 1, .2), osb.corr(1.4, 1))
        self.assertGreater(osb.corr(1.4, 1, 1, .5), 0)
        self.assertEqual(osb.corr(1.4, 1, 1, .6), 0)
        self.assertLess(max(abs(d["diff"]) for d in osb.spectrum_check()), 1e-9)

    def test_decoupled_spin_and_literal_pauli(self):
        # H=-Z has energies +/-1. In Eq. (20) this requires half the physical T.
        t = .8
        weights = np.exp(np.array([1., -1.])/t)
        z = (weights[0]-weights[1])/sum(weights)
        self.assertAlmostEqual(osb.kernel(0, 1, t/2)[2], z, places=12)
        self.assertGreater(abs(osb.kernel(0, 1, t)[2]-z), .1)
        for r in (1, 2):
            self.assertLess(osb.pairs(osb.kernel(1), r, literal=True)[1], -.28)
            self.assertGreater(osb.pairs(osb.kernel(1), r)[1], 0)

    def test_isotropic_range(self):
        self.assertEqual(osb.corr(1, 1, 0), 0)
        self.assertAlmostEqual(osb.xx_kernel(2, 0), 1/3)
        self.assertEqual(osb.corr(2, 2, 0), 0)
        self.assertGreater(osb.corr(1.01, 2, 0), .07)

    def test_projection_and_bad_grid(self):
        vertices = json.loads((osb.BASE/"vertices.json").read_text())
        lines, grid = osb.line_rows(vertices), osb.surfaces(vertices)
        osb.rescale(grid)
        self.assertEqual(sum(d["passed"] for d in lines), 1242)
        self.assertEqual(sum(d["passed"] for d in grid if d["fig"] < 6), 1200)
        for fig, original in [(6, 329), (7, 390)]:
            sub = [d for d in grid if d["fig"] == fig]
            self.assertEqual(osb.compare(sub, "dy")["passed"], original)
            self.assertEqual(osb.compare(sub, "dy_grid")["passed"], 600)
            self.assertLess(osb.compare(sub, "dy_20")["passed"], 600)
        vertices["2"][2][1] += 10
        self.assertEqual(sum(d["passed"] for d in osb.line_rows(vertices)), 1241)
