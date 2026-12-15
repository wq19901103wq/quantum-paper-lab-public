"""Geometry tests independent of the archived target distances."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from cat_bezier import controls, coefficients, nearest, evaluate, anchors


class BezierTests(unittest.TestCase):
    def test_line_projection(self):
        curve = coefficients(((0,0),(1,0),(2,0),(3,0)))
        self.assertAlmostEqual(nearest((1,2),[curve])[0],2,places=10)
        self.assertAlmostEqual(nearest((4,0),[curve])[0],1,places=10)

    def test_handles(self):
        points = [(0,1000),(0,0),(10,-10),(30,-15)]
        cs = controls(points)
        for i in range(1,len(points)-1):
            incoming = tuple(x-y for x,y in zip(points[i],cs[i-1][2]))
            outgoing = tuple(x-y for x,y in zip(cs[i][1],points[i]))
            self.assertLessEqual(math.hypot(*incoming),math.dist(points[i-1],points[i])/2+1e-12)
            self.assertLessEqual(math.hypot(*outgoing),math.dist(points[i],points[i+1])/2+1e-12)
            self.assertAlmostEqual(incoming[0]*outgoing[1]-incoming[1]*outgoing[0],0,places=10)
            self.assertGreaterEqual(sum(a*b for a,b in zip(incoming,outgoing)),0)

    def test_zero_direction(self):
        for c in controls([(0,0),(1,0),(0,0)]):
            self.assertTrue(all(math.isfinite(x) for pt in c for x in pt))

    def test_all_anchor_interpolation(self):
        for p in range(1,8):
            points = anchors(p)
            for i,c in enumerate(controls(points)):
                cs = coefficients(c)
                for t,pt in ((0,points[i]),(1,points[i+1])):
                    self.assertLess(math.dist(tuple(evaluate(v,t) for v in cs),pt),1e-8)

    def test_global_distance_dense_upper_bound(self):
        # A loop has multiple possible stationary points, not a monotone graph.
        curve = coefficients(((0,0),(8,12),(-8,12),(0,0)))
        for pt in ((0,5),(3,7),(-2,3),(0,0)):
            exact,_ = nearest(pt,[curve])
            dense = min(math.dist(pt,tuple(evaluate(c,i/20000) for c in curve))
                        for i in range(20001))
            self.assertLessEqual(exact,dense+1e-9)
            self.assertLess(dense-exact,0.002)


if __name__ == "__main__":
    unittest.main()
