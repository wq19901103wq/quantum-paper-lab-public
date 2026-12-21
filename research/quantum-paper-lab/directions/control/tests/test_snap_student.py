"""Test the 1608-parameter comparison without training or depending on a checkpoint."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import snap_precision as sp
import snap_student as st


class StudentTests(unittest.TestCase):
    def test_shapes(self):
        self.assertEqual(st.count(st.STUDENT), 1608)
        self.assertEqual(5*st.count(st.TEACHER)+st.count((5,), 5), 21580)

    def test_archived_scoring(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'metrics.json'
            sp.compare(sp.ROOT, out)
            result = json.loads(out.read_text())
            self.assertEqual(result, json.loads((sp.ROOT/'metrics.json').read_text()))
            self.assertEqual([result['sizes'][k]['difference'] < 0 for k in ('514','1608','4308')],
                             [False, True, True])
            self.assertEqual(result['primary_four_bit']['test']['below'], 4)
            self.assertEqual([r['bits'] for r in result['quantization'][:8]
                              if not r['paper_satisfied']], [4])
            self.assertTrue(all(r['paper_satisfied'] for r in result['quantization'][8:16]))

    def test_plot_grid(self):
        self.assertAlmostEqual(sp.paper_mean(4), .009227, places=6)
        self.assertAlmostEqual(sp.paper_mean(6), .002373, places=6)
        self.assertAlmostEqual(sp.paper_mean(8), .001162, places=6)
        with np.load(sp.ROOT/'bits-4.npz') as f:
            self.assertGreater(f['qat'][-100:].mean(), .01)
        with np.load(sp.ROOT/'fractional-3.npz') as f:
            self.assertLess(f['qat'][1000:2000].mean(), .01)
