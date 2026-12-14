"""Regression tests for the published Fig. 16 vector extraction and comparison."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import robust_response_reference as ref


class Figure16(unittest.TestCase):
    def test_invert_bezier(self):
        line, cubic = ref.segments('M 0 0 L 1 2 C 1 3 1 4 9 5')
        self.assertAlmostEqual(ref.ordinate(line, 0.25), 0.5)
        # x(t)=1+8t^3, y(t)=2+3t. The middle of t is not the middle of x.
        self.assertAlmostEqual(ref.ordinate(cubic, 2), 3.5)
        with self.assertRaises(ValueError):
            ref.ordinate(cubic, 0)

    def test_reject_invalid_paths(self):
        for d in ('L 0 1', 'M 0 0 L 0 1', 'M 0 0 C 2 0 1 0 3 0', 'M 0 1 Z'):
            with self.subTest(d=d), self.assertRaises(ValueError):
                list(ref.segments(d))

    def test_reject_incomplete_grid(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'incomplete.csv'
            src = ROOT / 'results/robust-response-20261215/reference.csv'
            path.write_text(''.join(src.read_text().splitlines(True)[:-1]))
            with self.assertRaisesRegex(ValueError, 'incomplete'):
                ref.compare(path, {}, {}, None, path.with_name('unused.csv'))

    def test_selected_searches_and_neural_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / 'metrics.json'
            subprocess.run([sys.executable, '-B', 'scripts/robust_response.py',
                            '--output', dest], cwd=ROOT, check=True, capture_output=True)
            m = json.loads(dest.read_text())['figure16']
            with dest.with_name('figure16.csv').open() as f:
                rows = list(csv.DictReader(f))
        self.assertEqual((len(rows), m['points'], m['within']), (808, 808, 209))
        self.assertEqual([v['within'] for v in m['traces'].values()],
                         [50, 3, 33, 13, 33, 27, 29, 21])
        self.assertEqual(sum(abs(float(r['delta'])) <= ref.LIMIT for r in rows), 209)
        self.assertAlmostEqual(float(rows[50]['paper']), 0.733317632233639)
        self.assertAlmostEqual(float(rows[50]['computed']), 0.7150874983376798)
        self.assertAlmostEqual(float(rows[656]['computed']), 0.7113726138500023)
        self.assertEqual(rows[656]['scheme'], 'neural')
        self.assertLess(m['cz_sign_diagnostic']['3_cz']['mae'], 0.022)
        self.assertGreater(m['traces']['3_cz']['mae'], 0.32)


if __name__ == '__main__':
    unittest.main()
