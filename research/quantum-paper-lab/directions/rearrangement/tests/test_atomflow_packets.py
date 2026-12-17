import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import atomflow_packets as p


class TestPackets(unittest.TestCase):
    def setUp(self):
        self.raw = json.loads((p.HERE/'raw.json').read_text())

    def test_timestamp_shift(self):
        active, pairs = p.packets(self.raw)
        self.assertEqual((len(active),sum(active.values())), (29,85))
        self.assertEqual(pairs[0], (1,2))
        self.assertEqual(pairs[-1], (28,29))
        self.assertEqual([(i,j) for i,j in pairs if j-i>1], [(7,10),(15,18),(23,26)])
        self.raw['empty'].append(24)
        with self.assertRaises(ValueError):
            p.packets(self.raw)

    def test_fixed_clock_and_original_limit(self):
        fig, rows = p.timing(self.raw,json.loads((p.timeline.ARCHIVE/'inputs.json').read_text()))
        self.assertEqual((fig['steps'],fig['displayed_steps'],fig['spans']), (109,81,27))
        self.assertAlmostEqual(fig['estimated_window_ms']-fig['shown_window_ms'],.0145)
        self.assertEqual([r['move'] for r in rows if not r['within']], [11])
        self.assertEqual(sum(r['discard'] for r in rows), 5)

    def test_actual_parking_sequence(self):
        inner = json.loads((p.HERE/'inner.json').read_text())
        result = p.parking(inner)
        self.assertEqual(result['original']['outside_errors'],27)
        self.assertEqual(result['inner']['outside_errors'],7)
        self.assertEqual(result['inner']['center_after'],0)
        self.assertEqual(sum(r[-1] for r in result['residual']),5)
        inner['executed'][3] = '0'*24
        with self.assertRaises(ValueError):
            p.parking(inner)
