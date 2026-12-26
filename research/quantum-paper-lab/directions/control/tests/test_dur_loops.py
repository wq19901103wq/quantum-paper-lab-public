import csv
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import dur_loops as dl
import dur_quantum_repeaters as old


class Repeater(unittest.TestCase):
    def test_two_readouts(self):
        for x in [dl.initial(.96), dl.initial(.96, "C"), (.7, .09, .13, .08), dl.initial(1)]:
            rho = old.bell_diag(*x)
            joint = np.kron(rho, rho).reshape(2, 4, 2, 2, 4, 2)
            ops = [np.kron(np.eye(2), op) for op in
                   (np.eye(2), [[0, -1], [1, 0]], [[0, 1], [1, 0]], np.diag([1, -1]))]
            for p in [1., .995, .8]:
                out = np.zeros((4, 4))
                for true, bell in zip((0, 3, 2, 1), old.BELL.values()):
                    ends = np.einsum("i,aibcjd,j->abcd", bell, joint, bell).reshape(4, 4)
                    for reported, op in zip((0, 3, 2, 1), ops):
                        errors = (true ^ reported).bit_count()
                        out += p**(2-errors)*(1-p)**errors*(op @ ends @ op.T)
                actual = old.bell_weights(p*p*out + (1-p*p)*np.eye(4)/4)
                np.testing.assert_allclose(dl.connect(x, p), actual, rtol=0, atol=1e-12)
        # Switch off gate errors to isolate the failure of the old eta convention.
        self.assertAlmostEqual(old.simulate_swapping(1, 2, eta=.8), .8)
        self.assertAlmostEqual((dl.connect(dl.initial(1), .8)[0]-(1-.8**2)/4)/.8**2, .64)
        for f in [.55, .96, 1]:
            p = .995
            self.assertAlmostEqual(dl.connect(dl.initial(f), p)[0],
                                   .25+.75*p*p*(4*p*p-1)/3*((4*f-1)/3)**2)

    def test_pumping_against_density_matrix(self):
        # Unequal pairs test which pair survives. Equal copies would hide this error.
        u = np.kron(old.RX90, old.RX90.conj())
        perm = np.arange(16) ^ (np.arange(16) >> 2)
        for x, y in [((.72, .03, .14, .11), (.83, .07, .02, .08)),
                     (dl.initial(.96), dl.initial(.96))]:
            for p in (1., .96, .995):
                rho = np.kron(*(u @ old.bell_diag(*z) @ u.conj().T for z in (x, y)))
                kept, prob = old.measure_pair_even(p*p*rho[np.ix_(perm, perm)] + (1-p*p)*np.eye(16)/16, p)
                actual, predicted = dl.step(x, y, p)
                np.testing.assert_allclose(old.bell_weights(kept), actual, rtol=0, atol=1e-12)
                self.assertAlmostEqual(prob, predicted)
                if x == y:
                    f, den = old.dur_eq9(x[0], p, p)
                    self.assertAlmostEqual(f, actual[0])
                    self.assertAlmostEqual(prob, p*p*den)

    def test_restarts(self):
        rows = [dict(level=1, probabilities=[.75, .8])]
        pairs, steps = dl.expected(rows[0]["probabilities"])
        self.assertAlmostEqual(pairs, (2/.75+1)/.8)
        self.assertAlmostEqual(steps, (1/.75+1)/.8)
        join, purify = dl.costs(1)
        exact = (.00032+join)*pairs + purify*steps
        self.assertAlmostEqual(next(dl.simulate(rows, 111, 100000)), exact, delta=exact*.006)
        self.assertEqual(list(dl.simulate(list(dl.levels("C", "W")), 1, 10)), [])
        self.assertEqual(len(list(dl.levels("C", "C"))), 10)

    def test_failure_above_level_seven(self):
        real = dl.levels

        def halted(scheme, shape):
            for r in real(scheme, shape):
                if (scheme, shape, r["level"]) == ("C", "C", 8):
                    yield dict(r, steps=None, probabilities=None)
                    return
                yield r

        with patch.object(dl, "levels", halted):
            _, comparisons, draws = dl.table()
        t7, t10 = [r["seconds"] for r in comparisons if r["scheme"] == r["shape"] == "C"]
        self.assertTrue(.60 < t7 < .64)
        self.assertIsNone(t10)
        self.assertTrue(all(d["t1024"] is None for d in draws if d["shape"] == "C"))

    def test_archive(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder)
            data = dl.run(dest/"metrics.json")
            for name in ["levels", "table", "curves", "samples", "working"]:
                self.assertEqual((dl.BASE/(name+".csv")).read_bytes(), (dest/(name+".csv")).read_bytes())
            self.assertFalse(data["examples"][0]["returned"])
            self.assertEqual(data["examples"][1]["steps"], 17)
            self.assertEqual(data["curves"]["12_swap"]["pass_count"], 60)
            self.assertEqual(data["curves"]["12_A"]["pass_count"], 23)
            self.assertAlmostEqual(data["curves"]["12_swap"]["max_pt"], 4.65868, places=4)
            self.assertEqual(data["below_even_with_tolerance"], 28)
            self.assertEqual(data["shape_scan_B"][0]["count"], 20301)
            self.assertEqual(sum(r["R_ok"] + r["t_ok"] for r in data["table"]), 6)
            with (dest/"curves.csv").open() as fh:
                self.assertEqual(sum(1 for _ in csv.DictReader(fh)), 1056)
