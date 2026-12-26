import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import mot_slow as slow


class SlowTests(unittest.TestCase):
    def test_undefined_even_for_reference_itself(self):
        r = slow.ratio(np.ones(5),np.array([0.,1.,-2.,np.inf,np.nan]))
        self.assertEqual(slow.summary(np.arange(5),r),
                         dict(minimum=1., at=1, end=None, undefined=4))

    def test_log_must_be_complete_and_ordered(self):
        with tempfile.TemporaryDirectory() as name:
            dest = Path(name)
            folder = slow.folder('add', 0., '20261226')
            (dest/'metrics.json').write_bytes((folder/'metrics.json').read_bytes())
            with (folder/'deployment.jsonl').open() as f:
                line = f.readline()
            for sample in [line, line+line, line.replace('"episode": 30001','"episode": 30002')]:
                (dest/'deployment.jsonl').write_text(sample)
                with self.assertRaises(ValueError):
                    slow.trace(dest, 'add', 0.)

    def test_actual_zero_window(self):
        r = slow.trace(slow.folder('add', 0., '20261226'), 'add', 0.)
        self.assertEqual(slow.longest_zero(r), [63969,65999,2031])
        self.assertEqual(list(slow.GRID[slow.smooth(r)[slow.GRID-30001] == 0]), [64000,65000])

    def test_same_mode_and_exact_date(self):
        self.assertEqual(slow.folder('replace', -.33,'20261226').name,'mot-fig5a-rep-r-0.33-20261226')
        self.assertEqual(slow.folder('replace', 0.,'20261226').name,'mot-fig5a-rep-r0-20261224')
        self.assertEqual(slow.folder('add', .33,'20261226').name,'mot-fig5a-r0.33-20261224')


    def test_all_grids_and_conclusions(self):
        metrics = json.loads((slow.OUT/'metrics.json').read_text())
        with (slow.OUT/'comparison.csv').open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 14*110)
        for mode in ('add', 'replace'):
            for rate in slow.RATES:
                subset = [r for r in rows if r['mode'] == mode and float(r['rate']) == rate]
                np.testing.assert_equal([int(r['episode']) for r in subset], slow.GRID)
                valid = [r for r in subset if r['local']]
                record = metrics[mode][str(rate)]
                self.assertEqual(len(valid), 108 if mode == 'add' else 110)
                self.assertAlmostEqual(record['local']['minimum'], min(float(r['local']) for r in valid))
                self.assertAlmostEqual(record['local']['end'], float(valid[-1]['local']))
                for r in valid:
                    self.assertAlmostEqual(float(r['diff']), float(r['local'])-float(r['paper']))
                if abs(rate)==.33:
                    self.assertIs(record['passes'], False)
                    self.assertLess(record['wide_grid']['minimum'], record['paper']['minimum'])

    def test_paired_cooling(self):
        with (slow.OUT/'cooling.csv').open() as f:
            rows = list(csv.DictReader(f))
        for c, action in [(87000, -50), (88000, 0)]:
            group = [r for r in rows if int(r['center']) == c]
            self.assertEqual([int(r['episode']) for r in group], list(range(c-16, c+16)))
            for r in group:
                self.assertEqual(float(r['last_MHz']), action)
                self.assertEqual(float(r['error']), 0.)
                self.assertAlmostEqual(float(r['fixed_T']), .1)
                if c == 87000:
                    self.assertEqual(r['fixed_reward'], r['reward'])
                else:
                    self.assertGreater(float(r['fixed_reward']), float(r['reward']))


if __name__ == '__main__':
    unittest.main()
