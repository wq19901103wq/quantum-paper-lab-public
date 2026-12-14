import importlib.util, struct, unittest
from pathlib import Path

p = Path(__file__).resolve().parents[1] / "scripts/ensemble_edges.py"
s = importlib.util.spec_from_file_location("edges", p)
e = importlib.util.module_from_spec(s)
s.loader.exec_module(e)


class Tests(unittest.TestCase):
    def test_masks(self):
        m = {(r, t, c): ids for r, t, c, ids in e.masks()}
        for t in range(1, 21):
            self.assertEqual(len(m["ring", t, False]), 4 * (41 - 2 * t))
            self.assertEqual(len(m["ring", t, True]), 1600 - (40 - 2 * t) ** 2)
            self.assertEqual(len(m["corner_ll", t, True]), t * t)
            self.assertEqual(len(m["corner_ll", t, False]), 2 * t - 1)
            self.assertEqual(len(m["delta_low", t, True]), 40 * t)
        self.assertEqual(m["corner_lh", 1, True], [39])

    def test_interval(self):
        x = e.compare([2], [1], [0.9], [1.1], [0], 0.2)
        self.assertAlmostEqual(x["low"], 0.7)
        self.assertAlmostEqual(x["high"], 1.3)
        self.assertAlmostEqual(x["flip_symmetric"], 1 / 3)
        self.assertEqual(x["bayes_resolved"], 1)
        self.assertEqual(e.compare([1], [1], [0.9], [1.1], [0], 0.2)["winner"], "unresolved")
        self.assertAlmostEqual(e.component(2), 2**0.5, places=7)

    def test_npy(self):
        for order, values in [(False, [1, 2, 3, 4, 5, 6]), (True, [1, 4, 2, 5, 3, 6])]:
            h = repr(dict(descr="<f8", fortran_order=order, shape=(2, 3))).encode()
            data = (
                b"\x93NUMPY"
                + bytes([1, 0])
                + struct.pack("<H", len(h))
                + h
                + struct.pack("<6d", *values)
            )
            self.assertEqual(e.npy(data), ((2, 3), [1, 2, 3, 4, 5, 6]))


if __name__ == "__main__":
    unittest.main()
