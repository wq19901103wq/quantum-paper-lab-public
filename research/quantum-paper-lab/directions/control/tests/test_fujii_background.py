"""Offline tests for the background-only diagnosis."""
import importlib.util
import math
from pathlib import Path
import struct
import unittest

SCRIPT = Path(__file__).resolve().parents[1]/'scripts/fujii_background.py'
spec = importlib.util.spec_from_file_location('background', SCRIPT)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class BackgroundTests(unittest.TestCase):
    def test_safe_npy(self):
        def archive(descr, payload):
            h = repr(dict(descr=descr, fortran_order=False, shape=(2,))).encode()
            return b'\x93NUMPY\x01\x00'+struct.pack('<H', len(h))+h+payload
        self.assertEqual(m.npy(archive('<f8', struct.pack('<2d', 1., 2.))), ((2,), [1., 2.]))
        with self.assertRaises(ValueError):
            m.npy(archive('|O', b'pickle'))
        with self.assertRaises(ValueError):
            m.npy(archive('<f8', b''))
        with self.assertRaises((ValueError, SyntaxError)):
            m.npy(b'\x93NUMPY\x01\x00'+struct.pack('<H', 12)+b'__import__(x)')

    def test_sample_moments(self):
        samples = [(2., .1), (3., .2), (5., .4)]
        p = m.polynomial(samples, 501, 2., .1, .02)
        for c in (0, 1, 220.3, 500, 501):
            xs = [x+(501-c)*b for x, b in samples]
            mean = sum(xs)/3
            sd = math.sqrt(sum((x-mean)**2 for x in xs)/2)
            o = m.observe(p, c)
            self.assertAlmostEqual(o[0], mean, places=11)
            self.assertAlmostEqual(o[1], sd, places=9)

    def test_intervals(self):
        # Constant variance gives an exact closed interval.
        p = (10., .1, 1., 0., 0., 0., 0., .02)
        ints = m.intervals(p)
        self.assertAlmostEqual(ints[0][0], 96.8)
        self.assertAlmostEqual(ints[0][1], 103.2)
        # Nonmonotonic variance and two disjoint feasible tails.
        p = (2., 0., 0., 0., .01, 0., 0., 0.)
        self.assertAlmostEqual(m.intervals(p)[0][0], 2/.03)
        for p in [(3., .02, 4., .01, .0002, 1., .1, .02),
                  (0., 0., 0., 0., 0., 0., 0., .005)]:
            ints = m.intervals(p)
            for j in range(1003):
                c = j/2
                self.assertEqual(m.contains(ints, c), m.observe(p, c)[-1])

    def test_closed_sweep_and_independent(self):
        self.assertEqual(m.sweep([[[0, 1]], [[1, 2]]])['passed'], 2)
        pairs = [([[0, 1]], [[3, 4]]), ([[1, 2]], [[4, 5]])]
        common, separate = m.optimize(pairs)
        self.assertEqual(common['passed'], 0)
        self.assertEqual(separate['passed'], 2)
        self.assertEqual((separate['stm_c'], separate['pc_c']), (1, 4))

    def test_rectangle_maximum(self):
        import itertools
        options = ([], [[0., 1.]], [[1., 2.]], [[0., 0.], [2., 2.]])
        grid = (0., .5, 1., 1.5, 2.)
        for choices in itertools.product(range(4), repeat=4):
            pairs = [(options[choices[0]], options[choices[1]]),
                     (options[choices[2]], options[choices[3]])]
            common, separate = m.optimize(pairs)
            score = lambda x, y: sum(m.contains(a, x) and m.contains(b, y) for a, b in pairs)
            self.assertEqual(common['passed'], max(score(x, x) for x in grid))
            self.assertEqual(separate['passed'], max(score(x, y) for x in grid for y in grid))

    def test_original_moments(self):
        values = m.load(m.ROOT/'trials.npz')
        self.assertEqual(len(values), 8*100*2*40*7)
        for i in range(0, len(values), 7):
            self.assertAlmostEqual(values[i+1]-values[i+2], values[i+3], places=11)
            self.assertTrue(0 <= values[i+4] <= 1)
            self.assertTrue(0 <= values[i+5] <= 1)


if __name__ == '__main__':
    unittest.main()
