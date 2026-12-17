import json
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import zen_orders as z


class TestOrders(unittest.TestCase):
    def test_classes_and_linear_extensions(self):
        d = json.loads((z.GRID.parent/'zen-orders-20261217/metrics.json').read_text())
        # Interleave the length-3 and length-5 chains on 12 and 11.
        # All 3 gates on 12 precede the jth gate on 11, j=2,3,4.
        subtotal = 6*2*sum(math.comb(3+j-1, 3) for j in (2,3,4))
        self.assertEqual(d['schedules'], subtotal*math.comb(16,8)*math.comb(8,3))
        self.assertEqual((d['classes'], d['curves'], d['accepted_curves']), (144,15,1))
        self.assertEqual((d['passing_classes'], d['passing_curves'], d['passing_7_before_8']), (48,5,16))
        self.assertEqual([len({tuple(c['failed'][:k+1]) for c in d['results']}) for k in range(2,6)],
                         [5,14,14,15])
        self.assertEqual(d['passing_swaps'], [[i,15] for i in range(11,15)])
        self.assertEqual([c['hits'] for c in d['results'][:2]], [13,20])

    def test_disjoint_and_shared_gates(self):
        g = list(z.PRINT)
        g[0], g[1] = g[1], g[0]
        self.assertEqual(z.wires(g), z.wires(z.PRINT))
        g[13], g[14] = g[14], g[13]
        self.assertEqual(z.ideal(g), z.ideal(z.PRINT))
        self.assertNotEqual(z.wires(g), z.wires(z.PRINT))
        d = z.decompose(g)
        self.assertEqual(d['accepted_failed_k'][2]*225, d['total_labels']*560)
        g[14], g[15] = g[15], g[14]
        self.assertNotEqual(z.ideal(g), z.ideal(z.PRINT))
