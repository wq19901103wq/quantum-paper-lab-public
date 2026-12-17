import unittest
from fractions import Fraction as Q

from scripts import fern_disk as disk


def g(a, b):
    return a**3*(7-3*a**4-21*b**4)/4


class DiskTests(unittest.TestCase):
    def test_continuous_cover(self):
        data = disk.solve()
        self.assertTrue(data["passed"])
        self.assertLess(Q(data["whole_rectangle"][-1][1]), disk.ROOT_LO)
        split = Q(".37")
        for left, right, floor, ceiling in [
            (disk.PRINT, Q(1), 0, 1), (disk.HIGH, disk.PRINT, 0, split),
            (disk.HIGH, disk.PRINT, split, 1)
        ]:
            cursor = left
            for leaf in data["leaves"]:
                l, r = map(Q, leaf["band"])
                if l < left or r > right or Q(leaf["initial_u_min"]) != floor:
                    continue
                self.assertEqual(cursor, l)
                self.assertLess(l, r)
                cursor = r
                boxes = [tuple(map(Q, row)) for row in leaf["trace"]]
                u, a, b = boxes[0]
                self.assertEqual((a, b), (l, r))
                self.assertTrue(floor <= u and (u >= ceiling or u*u+l*l >= 1))
                for i, (U, L, R) in enumerate(boxes[1:]):
                    self.assertTrue(disk.ROOT_HI <= a <= b <= 1 and 0 <= u <= Q(".38"))
                    self.assertGreaterEqual(U, abs(g(u, b)))
                    self.assertLessEqual(L, min(g(a, u), g(b, u)))
                    self.assertGreaterEqual(R, g(b, 0)-Q(21, 4)*a**3*(floor if not i else 0)**4)
                    u, a, b = U, L, R
                self.assertTrue(0 <= u <= Q(".01") and disk.ROOT_HI < a <= b <= 1)
                self.assertGreater(g(a, 0)-a, Q(21, 4)*u**4)
            self.assertEqual(cursor, right)

    def test_lower_point_and_precision(self):
        trace = disk.witness()
        u, _, v, _ = map(Q, trace[0])
        self.assertLess(u*u+v*v, 1)
        self.assertEqual(v, disk.LOW)
        self.assertTrue(Q(".927334")-Q("5e-7") <= v < disk.HIGH < Q(".927334"))
        for row in trace[1:]:
            u, v = abs(g(u, v)), g(v, u)
            a, b, c, d = map(Q, row)
            self.assertTrue(a <= u <= b and c <= v <= d)
        self.assertTrue(0 < v < disk.ROOT_LO and u < Q(".1"))

    def test_near_root_needs_correlation(self):
        x = disk.HIGH
        self.assertLess(disk.trial(x, x)[-1][1], disk.ROOT_LO)
        self.assertTrue(disk.tail(disk.trial(x, x, Q(".37"))[-1]))
        with self.assertRaises(ValueError):
            disk.advance((Q(".1"), disk.ROOT_LO, Q(1)))
