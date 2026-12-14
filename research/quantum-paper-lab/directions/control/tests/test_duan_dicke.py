import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import duan_dicke as d  # noqa: E402


class DickeTest(unittest.TestCase):
    def test_rotation_entries(self):
        # Page 4 gives the photon images as columns; clicks select rows.
        for phase, basis in [(0, [[1, -1], [1, 1]]), (np.pi / 2, [[1, 1j], [1j, 1]])]:
            ref = np.array(basis) / np.sqrt(2)
            rotation = np.array([d.channel(np.pi / 4, phase, i) for i in (0, 1)])
            printed = np.array([d.channel(np.pi / 4, phase, i, True) for i in (0, 1)])
            np.testing.assert_allclose(rotation, ref, atol=d.TOL, rtol=0)
            np.testing.assert_allclose(
                rotation.conj().T @ rotation, np.eye(2), atol=d.TOL, rtol=0
            )
            np.testing.assert_allclose(printed, ref.conj(), atol=d.TOL, rtol=0)

    def test_rows(self):
        rows = d.state_rows()
        self.assertEqual(len(rows), 81)
        for r in rows:
            for key in ("fidelity", "printed0", "printed1", "corrected0", "corrected1"):
                self.assertLessEqual(abs(1 - r[key]), d.TOL, (r, key))
            self.assertLessEqual(r["norm_error"], d.TOL, r)

    def test_eq5(self):
        for n in range(2, 11):
            for k in range(n + 1):
                v = d.c(n, k) * d.forward(n, [(1, 0)] * k + [(0, 1)] * (n - k))
                np.testing.assert_allclose(v, np.eye(n + 1)[k], atol=d.TOL, rtol=0)

    def test_full(self):
        for n in range(2, 5):
            f = [(0.3 + 0.1j * i, 0.7 - 0.2j * i) for i in range(n)]
            np.testing.assert_allclose(
                d.forward(n, f), d.full(n, f), atol=d.TOL, rtol=0
            )

    def test_mixed_clicks(self):
        # Complex target and mixed clicks in separate pulses. Check full atomic amplitudes.
        target = d.unit(np.array([2j, 1, -1j, 3, 1 + 2j]))
        settings = [
            (*d.angles(a, b, i % 2), i % 2) for i, (a, b) in enumerate(d.design(target))
        ]
        for sign, expected in [(1, target.conj()), (-1, target)]:
            factors = [d.channel(th, sign * ph, mu) for th, ph, mu in settings]
            self.assertLess(abs(1 - d.fidelity(d.full(4, factors), expected)), d.TOL)

    def test_phases(self):
        th, ph = 0.61, 0.73
        for mu in (0, 1):
            p = d.channel(th, ph, mu, True)
            q = d.channel(th, ph, mu)
            self.assertGreater(1 - d.fidelity(np.array(p), np.array(q)), 0.1)
            np.testing.assert_allclose(p, d.channel(th, -ph, mu), atol=d.TOL, rtol=0)


if __name__ == "__main__":
    unittest.main()
