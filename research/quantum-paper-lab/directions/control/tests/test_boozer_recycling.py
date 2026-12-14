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


class RecyclingTests(unittest.TestCase):
    def test_unmodified_cross_check(self):
        for pump in (0, 3, 48):
            for channel in recycling.CHANNELS:
                a = recycling.quantum(pump, i4=3, suppression=1, channel=channel)
                b = laser.quantum(pump)
                for key in a:
                    self.assertAlmostEqual(a[key], b[key], places=12, msg=key)

    def test_rates_and_boundaries(self):
        for channel, transition in recycling.CHANNELS.items():
            changed = recycling.rates(channel)
            for (t, s, original), (_, _, actual) in zip(laser.RATES, changed):
                self.assertEqual(actual, original*(.07 if (t, s) == transition else 1))
            for kappa in (4.2, 4.0):
                for x in (0, .2, 1, 3):
                    a, b = [recycling.quantum(9*x*13/7, channel=channel, kappa_mhz=kappa, nmax=m) for m in (8, 10)]
                    self.assertTrue(recycling.physical(a))
                    self.assertTrue(recycling.physical(b))
                    self.assertLessEqual(abs(a['n']-b['n']), 1e-6)
                    self.assertTrue(all(math.isfinite(v) for v in a.values()))
                    if x == 0:
                        self.assertAlmostEqual(a['n'], 0, places=12)
                        self.assertAlmostEqual(a['g3'], 1, places=12)
        for kwargs in ({'i3': -1}, {'i3': math.nan}, {'i3': 1, 'i4': math.inf},
                       {'i3': 1, 'kappa_mhz': 0}, {'i3': 1, 'nmax': True},
                       {'i3': 1, 'channel': 'other'}, {'i3': 1, 'suppression': -1}):
            with self.assertRaises(ValueError):
                recycling.quantum(**kwargs)

    def test_cli_synthetic_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref, out = Path(tmp)/'reference.csv', Path(tmp)/'metrics.json'
            ref.write_text('panel,x,paper\n12a,0,0\n12b,0,0\n12a,0.2,0\n12b,0.2,0\n', encoding='utf-8')
            recycling.main(['--reference', str(ref), '--output', str(out)])
            data = json.loads(out.read_text(encoding='utf-8'), parse_constant=lambda s: self.fail(s))
            self.assertFalse(data['paper_reproduced'])
            self.assertEqual(len(data['comparisons']), 16)
            self.assertEqual(len({(r['channel'], r['kappa_mhz']) for r in data['comparisons']}), 4)
            for row in data['comparisons']:
                self.assertAlmostEqual(row['I3'], 9*row['x']*13/7)
                self.assertEqual(row['difference'], row['local']-row['paper'])
                self.assertEqual(row['curve_pass'], abs(row['difference']) <= recycling.TOLERANCE)
            for path in (out, Path(tmp)/'comparison.csv'):
                self.assertNotIn(b'\r', path.read_bytes())
                self.assertNotIn(b'NaN', path.read_bytes())
            for content in ('panel,x,paper\n12a,0,0\n', 'panel,x,paper\n12a,0,NaN\n12b,0,0\n',
                            'panel,x,paper\n12a,-1,0\n12b,0,0\n'):
                ref.write_text(content, encoding='utf-8')
                with self.assertRaises(ValueError):
                    recycling.read_reference(ref)



class RecyclingPathTests(unittest.TestCase):
    def test_axes_and_missing_panel(self):
        from read_boozer_recycling import extract
        from io import StringIO
        paths = []
        for base, n in [(1168.515625, 46), (3257.5, 44)]:
            line = " L ".join(f"{base+i} {7152.5 if i else 6009.492188}"
                              for i in reversed(range(n)))
            paths.append(f'<path stroke="rgb(25%, 74.609375%, 99.609375%)" d="M {line}"/>')
        def parse(parts):
            return extract(StringIO('<svg xmlns="http://www.w3.org/2000/svg">'
                                    + "".join(parts) + '</svg>'))
        rows = parse(paths)
        self.assertEqual(len(rows), 90)
        self.assertEqual(rows[46], ("12b", 0., 0.))
        self.assertAlmostEqual(rows[1][2], .005)
        with self.assertRaises(ValueError):
            parse(paths[:1])


if __name__ == '__main__':
    unittest.main()
