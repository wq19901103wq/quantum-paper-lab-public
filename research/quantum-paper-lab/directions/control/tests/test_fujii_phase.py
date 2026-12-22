"""Independent checks for the Fig. 4c phase portraits and their six source series."""
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
from scipy.spatial.distance import cdist

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import fujii_phase as fp


class PhaseTests(unittest.TestCase):
    def test_lag_and_no_clipping(self):
        s = np.arange(-1., 17.)
        np.testing.assert_array_equal(fp.phase(s), [[-1,14], [0,15], [1,16]])
        for bad in (s[:15], np.r_[s, np.nan], s[:, None]):
            with self.assertRaises(ValueError):
                fp.phase(bad)

    def test_phase_permutation_and_missing_branch(self):
        points = np.array([[0,0],[1,1],[2,2],[3,3]], float)
        self.assertEqual(fp.distance(points[::-1], points)['D'], 0)
        r = fp.distance(points[:2], points)
        self.assertEqual(r['extra'], 0)
        self.assertAlmostEqual(r['missed'], 1.85*np.sqrt(2))
        self.assertAlmostEqual(r['worst_missed'], 2*np.sqrt(2))
        self.assertEqual(r['D'], fp.distance(points, points[:2])['extra'])

    def test_bad_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'reference.csv'
            path.write_text('panel,x,y\n16_target,0,0\n')
            with self.assertRaises(ValueError):
                fp.reference(path)
            with self.assertRaises(ValueError):
                fp.extract(path, path.with_suffix('.out'))

    def test_panels_and_full_distance_matrix(self):
        ref = fp.reference(fp.REFERENCE)
        # Opposite ticks of the first red panel, read directly from the PDF.
        np.testing.assert_allclose(ref['16_1'][0],
            [(313.335-283.365)/(321.636-283.365), (287.097-264.448)/(302.666-264.448)],
            rtol=0, atol=5e-10)
        rows, panels = fp.compare(fp.ARCHIVE, ref)
        self.assertEqual([r['projections'] for r in rows], [41,0,0,79,29,16])
        self.assertEqual(len(rows), 6)
        for row, pair in zip(rows, panels, strict=True):
            self.assertEqual(pair[1][0].shape, (1985,2))
            for name, (target, output) in zip(('figure', 'local'), pair, strict=True):
                dist = cdist(output, target)
                a, b = [np.percentile(dist.min(axis=i), 95) for i in (1,0)]
                self.assertAlmostEqual(row[name]['D'], max(a,b), places=12)
                self.assertAlmostEqual(row[name]['extra'], a, places=12)
                self.assertAlmostEqual(row[name]['missed'], b, places=12)
            self.assertAlmostEqual(row['delta'], row['local']['D'] - row['figure']['D'])
            self.assertEqual(row['within_margin'], row['delta'] <= .005)
            self.assertEqual(row['comparable'], row['projections'] == 0)


if __name__ == '__main__':
    unittest.main()
