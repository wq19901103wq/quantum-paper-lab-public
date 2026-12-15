"""Standard-library checks; synthetic references do not establish reproduction."""
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import boozer_laser as laser
import boozer_recycling as recycling
import boozer_branching as branching


class BranchingRatesTests(unittest.TestCase):
    def test_fixed_total_keeps_level_width(self):
        for channel, selected in branching.CHANNELS.items():
            other = branching.OTHER[selected]
            orig = dict(((t, s), r) for t, s, r in laser.RATES)
            alone = dict(((t, s), r) for t, s, r in branching.rates(channel, 'suppress_only'))
            moved = dict(((t, s), r) for t, s, r in branching.rates(channel, 'fixed_total'))
            self.assertAlmostEqual(alone[selected], orig[selected]*.07, places=12)
            self.assertEqual(alone[other], orig[other])
            # suppression alone lowers the excited level's total width
            self.assertAlmostEqual(sum(r for (t, s), r in alone.items() if s == selected[1]),
                                   orig[selected]*.07 + orig[other], places=12)
            # fixed_total adds the removed amount to the other branch
            self.assertAlmostEqual(moved[selected], orig[selected]*.07, places=12)
            self.assertAlmostEqual(moved[other], orig[other] + orig[selected]*(1-.07), places=12)
            # and restores that level's total width to gamma
            self.assertAlmostEqual(sum(r for (t, s), r in moved.items() if s == selected[1]), 1,
                                   places=12)
        self.assertEqual(branching.OTHER[(0, 3)], (1, 3))  # e4 also goes to g4
        self.assertEqual(branching.OTHER[(1, 2)], (0, 2))  # e3 also goes to g3

    def test_recycling_baseline_is_suppress_only(self):
        for x in (0., .2, 1., 3.):
            a = branching.quantum(9*x*13/7, branch='suppress_only', channel='body_e4_g3',
                                  i4=13, kappa_mhz=4.2)
            b = recycling.quantum(9*x*13/7, channel='body_e4_g3', kappa_mhz=4.2)
            for key in a:
                self.assertAlmostEqual(a[key], b[key], places=12, msg=key)

    def test_invalid_arguments(self):
        for kwargs in ({'i3': -1}, {'i3': math.nan}, {'i3': 1, 'i4': math.inf},
                       {'i3': 1, 'kappa_mhz': 0}, {'i3': 1, 'nmax': True},
                       {'i3': 1, 'channel': 'other'}, {'i3': 1, 'branch': 'other'},
                       {'i3': 1, 'suppression': -1}, {'i3': 1, 'suppression': 1.5}):
            with self.assertRaises(ValueError):
                branching.quantum(**kwargs)


class BranchingComparisonTests(unittest.TestCase):
    def test_physical_and_convergence_grid(self):
        # sample every branch/channel/scale at both kappas and three x values
        for channel in branching.CHANNELS:
            for branch in branching.BRANCHES:
                for scale in branching.SCALES:
                    for kappa in branching.KAPPAS:
                        for x in (0., .2, 1.):
                            a, b = [branching.quantum(scale*9*xx*13/7, branch=branch,
                                                      channel=channel, i4=scale*13,
                                                      kappa_mhz=kappa, nmax=m)
                                    for m, xx in ((8, x), (10, x))]
                            self.assertTrue(branching.physical(a))
                            self.assertTrue(branching.physical(b))
                            self.assertLessEqual(abs(a['n']-b['n']), 1e-6)
                            if x == 0:
                                self.assertAlmostEqual(a['n'], 0, places=12)
                                self.assertAlmostEqual(a['g3'], 1, places=12)

    def test_cli_synthetic_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref, outdir = Path(tmp)/'reference.csv', Path(tmp)/'out'
            ref.write_text('panel,x,paper\n12a,0,0\n12b,0,0\n12a,0.2,0\n12b,0.2,0\n',
                           encoding='utf-8')
            branching.main(['--reference', str(ref), '--outdir', str(outdir)])
            data = json.loads((outdir/'metrics.json').read_text(encoding='utf-8'),
                              parse_constant=lambda s: self.fail(s))
            self.assertFalse(data['paper_reproduced'])
            self.assertEqual(len(data['comparisons']), 24*4)
            self.assertEqual(len(data['counts']), 24)
            self.assertEqual(len({(r['channel'], r['branch'], r['scale'], r['kappa_mhz'])
                                  for r in data['comparisons']}), 24)
            baseline = 'body_e4_g3|suppress_only|s1.0|k4.2'
            self.assertIn(baseline, data['counts'])
            for row in data['comparisons']:
                self.assertAlmostEqual(row['I3'], row['scale']*9*row['x']*13/7)
                self.assertAlmostEqual(row['I4'], row['scale']*13)
                self.assertEqual(row['difference'], row['local']-row['paper'])
                self.assertEqual(row['curve_pass'],
                                 abs(row['difference']) <= branching.TOLERANCE)
            for path in (outdir/'metrics.json', outdir/'comparison.csv'):
                self.assertNotIn(b'\\r', path.read_bytes())
                self.assertNotIn(b'NaN', path.read_bytes())
            for content in ('panel,x,paper\\n12a,0,0\\n',
                            'panel,x,paper\\n12a,0,NaN\\n12b,0,0\\n',
                            'panel,x,paper\\n12a,-1,0\\n12b,0,0\\n'):
                ref.write_text(content, encoding='utf-8')
                with self.assertRaises(ValueError):
                    branching.read_reference(ref)


if __name__ == '__main__':
    unittest.main()
