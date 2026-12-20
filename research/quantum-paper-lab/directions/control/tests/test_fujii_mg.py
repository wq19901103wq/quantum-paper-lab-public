"""Independent evolution and timing checks for Appendix A3."""
import csv
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts"))
try:
    import numpy as np
    from scipy.linalg import expm
    import fujii_mg as mg
except ModuleNotFoundError as exc:
    if exc.name not in {"numpy", "scipy"}:
        raise
    np = None


@unittest.skipIf(np is None, "NumPy and SciPy required")
class MackeyGlass(unittest.TestCase):
    def test_delay_and_sampling(self):
        x, z = (mg.euler(d, 200) for d in (16, 17))
        self.assertEqual(x[0], 1.2)
        np.testing.assert_array_equal(x[:162], z[:162])
        # Independent decimal Euler recurrence with x(t<=0) = 1.2.
        np.testing.assert_allclose([x[162], z[162], x[200], z[200]],
                                   [.503948501423308, .503760475985942,
                                    .620125765912162, .546598386788173], atol=1e-14, rtol=0)
        with self.assertRaises(ValueError):
            mg.euler(0, 20)
        a, scale = mg.target(17, train=50, test=0)
        b, other = mg.target(17, train=50, test=2000)
        self.assertEqual(scale, other)
        np.testing.assert_array_equal(a, b[:51])

    def test_reduced_step_against_full_density(self):
        n, nodes, tau = 3, 4, 2.5
        h, _ = mg.hamiltonian(np.random.default_rng(18), n)
        res = mg.Reservoir(h, tau, nodes)
        u = expm(-1j * h * tau/nodes)
        rho = np.diag([1., 0., 0., 0.])
        reduced = res.initial
        for s in (1., .34, 0., .99, .12):
            v = np.sqrt([1-s, s])
            full = np.kron(np.outer(v, v), rho)
            expected = []
            for _ in range(nodes):
                full = u @ full @ u.conj().T
                prob = full.diagonal().real.reshape(2, 2, 2)
                expected.extend(np.take(prob, 0, axis=i).sum() for i in range(n))
            rho = full[:4, :4]+full[4:, 4:]
            reduced, actual = res.step(reduced, s)
            np.testing.assert_allclose(reduced, rho, atol=3e-14, rtol=0)
            np.testing.assert_allclose(actual, expected, atol=3e-14, rtol=0)

    def test_feedback_and_unsaturated_scores(self):
        class Echo:
            def step(self, rho, s):
                return rho, np.array([s])
        a = mg.closed_loop(Echo(), None, np.array([.75]), np.array([2., -.1]), 3)
        np.testing.assert_allclose(a, [1.4, 1.9, 1.9, 1.9])
        self.assertEqual(mg.boundary(a)["first_step"], 10001)
        self.assertEqual(mg.boundary(a)["projections"], 3)
        self.assertAlmostEqual(mg.nmse(a[1:]-1, np.ones(3)), .81)

    def test_teacher_index_and_bias(self):
        class Lag:
            initial = None
            def step(self, rho, s):
                return rho, np.array([s])
        y = np.array([0., .2, .3, .35, .375])
        _, last, w = mg.fit(Lag(), y, 0., 1)
        np.testing.assert_allclose(w, [.5, .2])
        self.assertEqual(last[0], y[-2])
        a = mg.closed_loop(Lag(), None, last, w, 2)
        np.testing.assert_allclose(a, [.375, .3875, .39375])

    def test_full_window(self):
        root = ROOT/"results/fujii-mg-20261220"
        values = json.loads((root/"metrics.json").read_text())
        with (root/"trajectories.csv").open() as f:
            table = list(csv.DictReader(f))
        self.assertEqual([int(r["step"]) for r in table], list(range(10001, 12001)))
        self.assertEqual(len(values["cases"]), 6)
        for r, case in zip(values["cases"], mg.CASES, strict=True):
            key = f"mg{case[0]}_{case[1]}_"
            truth, out = (np.array([float(row[key+k]) for row in table]) for k in ("target", "output"))
            np.testing.assert_array_equal(truth, mg.target(case[0])[0][10001:])
            error = np.sum((truth-out)**2)/np.sum(truth**2)
            self.assertAlmostEqual(error, r["nmse"])
            inputs = np.r_[r["last_readout"], out[:-1]]
            clipped = int(np.count_nonzero((inputs < 0) | (inputs > 1)))
            self.assertEqual(clipped, r["projections"])
            self.assertEqual(r["matched"], clipped == 0 and abs(error-case[5]) <= r["limit"])
            if case[0] == 17:
                diff = out-np.array([float(row[key+"perturbed"]) for row in table])
                est = math.log(np.linalg.norm(diff[500:517])/np.linalg.norm(diff[:17]))/500
                self.assertAlmostEqual(est, r["lambda_local"])

    def test_matched_disorder(self):
        from fujii_mg_pairs import pair
        h6, h7 = pair(37)
        self.assertEqual(h6.shape, (64, 64))
        # A normalized partial trace removes both the seventh Z and its XX links.
        np.testing.assert_allclose(h6, (h7[::2, ::2]+h7[1::2, 1::2])/2)
        root = ROOT/"results/fujii-mg-20261220"
        truth = mg.target(17)[0][10001:]
        with (root/"pairs.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([int(r["pair"]) for r in rows], list(range(20)))
        with np.load(root/"paired_outputs.npz", allow_pickle=False) as paths:
            for i, r in enumerate(rows):
                for n in (6, 7):
                    values = paths[f"pair{i}_n{n}"]
                    self.assertEqual(len(values), 2001)
                    self.assertAlmostEqual(np.sum((values[1:]-truth)**2)/np.sum(truth**2),
                                           float(r[f"n{n}"]))
                    self.assertEqual(mg.boundary(values)["projections"], int(r[f"projected{n}"]))
        stats = json.loads((root/"paired_summary.json").read_text())
        wins = sum(float(r["n6"]) > float(r["n7"]) and
                   int(r["projected6"]) == int(r["projected7"]) == 0 for r in rows)
        self.assertEqual(wins, stats["clean_wins"])
        self.assertEqual(wins >= 15, stats["supported"])
