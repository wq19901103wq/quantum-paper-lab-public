import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import boozer_delay as sim


class Delay(unittest.TestCase):
    def test_sign_reversal(self):
        bm = sim.bm
        original = bm.operators

        def reverse(x):
            drift, ops = original(x)
            for name, shift in zip(bm.LEVELS,(-.35,.35,0,.37),strict=True):
                idx = bm.LEVELS[name]
                band = slice(9*idx.start,9*idx.stop)
                spin = np.array(bm._same_f_operators(int(name[1]))['Fy'])
                drift[band,band] += 2j*.75*shift/2.6*np.kron(spin,np.eye(9))
            return drift,ops

        for x in sim.PUMPS.values():
            direct = bm.Model(x).steady()
            with patch.object(bm,'operators',reverse):
                other = bm.Model(x).steady()
            self.assertAlmostEqual(direct['na'],other['nb'],delta=1e-10)
            self.assertAlmostEqual(direct['nb'],other['na'],delta=1e-10)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)/'metrics.json'
            sim.evaluate(path)
            report = json.loads(path.read_text())
            for name in ('comparison.csv','metrics.json'):
                self.assertEqual((path.parent/name).read_bytes(), (sim.HERE/name).read_bytes())
            with path.with_name('comparison.csv').open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows),402)
            self.assertTrue(all(float(r['delta'])<-.05 for r in rows))
            for panel in report['panels']:
                self.assertLess(panel['checks']['grid_change'],1e-6)
                self.assertLess(panel['checks']['flux_error'],1e-9)
                self.assertLess(panel['zero_check'],1e-7)
            a,b = [p['zero'] for p in report['panels']]
            self.assertAlmostEqual(a['blue_low'],(3503.515625-3310.507812)/(4002.5-3310.507812))
            self.assertAlmostEqual(a['blue_high'],(3509.492188-3310.507812)/(4002.5-3310.507812))
            self.assertAlmostEqual(b['blue_mid'],(4635.507812-4023.515625)/(4717.5-4023.515625))

    def test_gaussian(self):
        out = sim.smooth(np.ones(2081),.5)
        self.assertEqual(len(out),201)
        np.testing.assert_allclose(out,1,atol=1e-12)


if __name__ == '__main__':
    unittest.main()
