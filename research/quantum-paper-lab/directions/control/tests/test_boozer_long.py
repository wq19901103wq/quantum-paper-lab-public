import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import boozer_long as long


class LongDelay(unittest.TestCase):
    def test_constant_and_time_symmetry(self):
        self.assertTrue(np.allclose(long.short.smooth(np.ones(20081), .5), 1))
        for fig in (13, 14):
            vals = json.loads((long.HERE/f'prediction-{fig}.json').read_text())['values']
            np.testing.assert_allclose(vals, vals[::-1], atol=1e-13, rtol=0)

    def test_calibration_and_ends(self):
        with (long.HERE/'reference.csv').open() as stream:
            refs = list(csv.DictReader(stream))
        self.assertEqual(len(refs), 4002)
        for r in refs:
            self.assertEqual(bool(r['low']),abs(int(r['tau_ns']))<=9970)
            self.assertEqual(bool(r['low']),bool(r['high']))
        zero = refs[3001]
        self.assertEqual(int(zero['tau_ns']),0)
        self.assertAlmostEqual(float(zero['low']), (4635.507812-4023.515625)/(4717.5-4023.515625))

    def test_replay_all(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/'metrics.json'
            long.evaluate(dest)
            for p,hits,outer in zip(json.loads(dest.read_text())['panels'],(638,506),(635,506)):
                self.assertEqual(p['full'],dict(p['full'], total=1995, passed=hits))
                self.assertEqual(p['outside_short']['total'],1794)
                self.assertEqual(p['outside_short']['passed'],outer)
                self.assertLess(p['overlap_change'],1e-7)
                self.assertFalse(p['zero']['passed'])
            with dest.with_name('comparison.csv').open() as stream:
                rows=list(csv.DictReader(stream))
            self.assertEqual(sum(not r['passed'] for r in rows),12)
