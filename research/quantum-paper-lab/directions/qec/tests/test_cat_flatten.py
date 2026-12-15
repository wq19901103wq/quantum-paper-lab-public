"""Geometry tests independent of the archived target distances."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from cat_flatten import (split, flatness, flatten_curve, cumulative,
                         dash_segments, dist_to_spans, length)
from cat_capacity import polyline_distance


class SplitTests(unittest.TestCase):
    def test_midpoint_shared(self):
        # De Casteljau halves must both contain the curve point at t=0.5.
        ctrl = [(0., 0.), (3., 8.), (9., 8.), (12., 0.)]
        left, right = split(ctrl)
        self.assertLess(math.dist(left[3], right[0]), 1e-12)
        # the split point equals the true cubic value at t=0.5
        x = sum(w*p[0] for w, p in zip((1/8, 3/8, 3/8, 1/8), ctrl))
        y = sum(w*p[1] for w, p in zip((1/8, 3/8, 3/8, 1/8), ctrl))
        self.assertLess(math.dist(left[3], (x, y)), 1e-9)

    def test_split_endpoints_preserved(self):
        ctrl = [(0., 0.), (3., 8.), (9., 8.), (12., 0.)]
        left, right = split(ctrl)
        self.assertEqual(left[0], ctrl[0])
        self.assertEqual(right[3], ctrl[3])


class FlatnessTests(unittest.TestCase):
    def test_straight_segment_is_flat(self):
        ctrl = [(0., 0.), (1., 0.2), (2., -0.1), (3., 0.)]
        self.assertTrue(flatness([(0., 0.), (1., .3), (2., .3), (3., 0.)], 0.5))
        self.assertFalse(flatness([(0., 0.), (1., 9.), (2., 9.), (3., 0.)], 0.5))

    def test_zero_chord(self):
        # a degenerate segment (zero-length chord) must not raise and stays flat
        self.assertTrue(flatness([(5., 5.), (5.5, 5.5), (4.5, 4.5), (5., 5.)], 1.))


class FlattenRoundedTests(unittest.TestCase):
    def test_anchors_interpolated(self):
        for p in (1, 3, 5, 7):
            poly = flatten_curve(p, 1.0, 4, integer=False)
            from cat_strokes import anchors
            pts = anchors(p)
            for a in pts:
                self.assertLessEqual(polyline_distance(float(a[0]), float(a[1]), poly), 1e-6)

    def test_rounding_gives_integers(self):
        poly = flatten_curve(2, 1.0, 4, integer=True)
        for x, y in poly:
            self.assertEqual(x, round(x))
            self.assertEqual(y, round(y))
            self.assertIsInstance(x, int)
            self.assertIsInstance(y, int)

    def test_monotone_arc_length(self):
        from cat_strokes import anchors
        pts = flatten_curve(2, 1.0, 4, integer=False)
        s = cumulative(pts)
        self.assertAlmostEqual(s[-1], sum(math.dist(a, b) for a, b in zip(pts, pts[1:])), places=9)
        self.assertTrue(all(b >= a - 1e-9 for a, b in zip(s, s[1:])))


class DashTests(unittest.TestCase):
    def test_dash_spans_respect_pitch(self):
        # points on a straight horizontal polyline
        pts = [(float(i), 0.0) for i in range(101)]
        spans = dash_segments(pts, 5.0, 12.0, phase=0.0)
        self.assertGreater(len(spans), 5)
        x0, _ = spans[0][0]
        x1 = next(a[0] for a, b in spans if a[0] > 5.0)
        self.assertAlmostEqual(x1 - x0, 12.0, places=6)

    def test_point_on_dash_is_close(self):
        pts = [(float(i), 0.0) for i in range(101)]
        spans = dash_segments(pts, 5.0, 12.0, phase=0.0)
        # (3, 0) lies inside the first dash [0,5]
        self.assertLessEqual(dist_to_spans(3.0, 0.0, spans), 1e-9)
        # (6, 0) lies in the first gap, one unit from the dash end at x=5
        self.assertAlmostEqual(dist_to_spans(6.0, 0.0, spans), 1.0, places=6)

    def test_exact_straight_cubic_arc(self):
        cs = ((7., 3., 0., 0.), (9., 4., 0., 0.))
        self.assertAlmostEqual(length(cs, .4), 2., places=12)
        self.assertAlmostEqual(length(((0., 0., 0., 1.), (2., 0., 0., 0.)), .5), .125)

    def test_dash_follows_corner_and_clips_initial_segment(self):
        spans = dash_segments([(0, 0), (1, 0), (1, 10)], 5, 10, phase=8)
        self.assertEqual(dist_to_spans(1., 0., spans), 0.)
        self.assertEqual(dist_to_spans(1., 2., spans), 0.)
        self.assertAlmostEqual(dist_to_spans(.5, .5, spans), .5)

    def test_empty_spans(self):
        self.assertEqual(dist_to_spans(0.0, 0.0, []), math.inf)


if __name__ == "__main__":
    unittest.main()
