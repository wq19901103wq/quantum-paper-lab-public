import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from robust_ensemble import aggregate, interval_above


class RobustEnsembleTests(unittest.TestCase):
    def test_interval_around_zero(self):
        x = np.linspace(-30.0, 30.0, 601)
        y = np.where((x >= -14.0) & (x <= 19.0), 0.995, 0.5)
        mask = (x >= -16.5) & (x <= 22.0)
        self.assertEqual(interval_above(x, y, mask), [-14.0, 19.0])
        self.assertIsNone(interval_above(x, np.full_like(x, 0.5), mask))

    def test_archived_five_seeds(self):
        root = Path(__file__).resolve().parents[1] / 'results' / 'robust-ensemble-20261216' / 'seeds'
        rows, summary = aggregate(sorted(root.glob('seed-*')))
        self.assertEqual(len(rows), 5)
        self.assertEqual(summary['fig4_gt099_interval_mhz']['paper'], [-16.5, 22.0])
        self.assertTrue(all(r['mean_process_fidelity_xy'] > 0.9998 for r in rows))
        self.assertGreater(summary['fig4_gt099_interval_mhz']['mean'][1], -20.0)


if __name__ == '__main__':
    unittest.main()
