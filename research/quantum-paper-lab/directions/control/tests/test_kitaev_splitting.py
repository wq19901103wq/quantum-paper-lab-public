import math
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import kitaev_splitting as wire


class WireSplitting(unittest.TestCase):
    def test_gap_from_three_representations(self):
        gap, _ = wire.splitting(10, .5)
        self.assertLess(abs(gap/wire.direct_svd(10)-1), 1e-12)
        self.assertLess(abs(gap-wire.sector_check(10)['gap']), 1e-12)
        self.assertEqual(wire.splitting(9, 0)[0], 0)
        with self.assertRaises(ValueError):
            wire.splitting(10, .51)

    def test_window_and_out_of_sample(self):
        lengths = np.arange(16, 97)
        gaps = np.array([wire.splitting(int(n), .5)[0] for n in lengths])
        result = wire.fit(lengths[:17], gaps[:17])
        self.assertAlmostEqual(result['length'], 1/math.log(3), places=9)
        self.assertGreater(abs(result['plain_length']-result['length']), .01)
        pred = result['amplitude']*result['r']**lengths*abs(np.sin(result['k']*(lengths+1)))
        np.testing.assert_allclose(pred[17:], gaps[17:], rtol=1e-9, atol=0)

    def test_different_decay_and_rank_deficiency(self):
        n = np.arange(20, 51)
        envelope = 1.2*.72**n
        gaps = envelope*abs(np.sin((n+1)*.83))
        self.assertAlmostEqual(wire.fit(n, gaps)['r'], .72, places=10)
        for data in (envelope, np.where(n == 30, 0., gaps)):
            with self.assertRaises(ValueError):
                wire.fit(n, data)

    def test_phase_and_parity(self):
        for w in (-1, 1):
            for mu, expected in ((-3, 1), (-2, None), (.5, -1), (2, None), (3, 1)):
                row = wire.bulk_check(w, mu, .1)
                self.assertTrue(row['passed'])
                self.assertEqual(row['number'], expected)
        self.assertTrue(wire.sector_check(8, 0, 1)['opposite'])
        self.assertEqual(wire.sector_check(8, 0, 1)['gap'], 0)


if __name__ == '__main__':
    unittest.main()
