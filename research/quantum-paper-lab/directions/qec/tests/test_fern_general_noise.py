import sys
from pathlib import Path
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_general_noise as fern


class GeneralNoiseTests(unittest.TestCase):
    def test_formula_trace_and_nontrivial_channels(self):
        r = fern.calculate()
        self.assertEqual(r["grid"]["records"], 54)
        self.assertTrue(r["metrics"]["all_passed"])
        self.assertLessEqual(r["metrics"]["max_remainder_identity_error"], 1e-12)
        self.assertLessEqual(r["metrics"]["max_trace_error"], 1e-12)
        self.assertGreater(
            r["metrics"]["diagonal_half_scaling"][0]["second_order_term"], 0
        )
        self.assertAlmostEqual(r["metrics"]["halving_second_order_ratio"], 4.0)
        self.assertEqual(len(fern.KN), 8)
        self.assertEqual(len(fern.KND), 2)

    def test_outputs_reproducible_lf_and_zero_noise(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "metrics.json"
            a = fern.write_outputs(p)
            b = fern.write_outputs(p)
            self.assertEqual(a, b)
            raw = p.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r", raw)
            self.assertEqual(raw.count(b"\n"), 55)
        zero = [x for x in a["records"] if x["e"] == x["d"] == 0]
        self.assertEqual(len(zero), 6)
        self.assertTrue(all(x["first_order_max_abs"] < 1e-15 for x in zero))
        # At e=d=1 the channel is exactly N_D N N_E, and is trace preserving.
        state = fern.pure(fern.states()["+Z"])
        extreme = fern.ndchan(fern.decode(fern.nchan(fern.ne(state))))
        self.assertAlmostEqual(float(fern.trace(extreme).real), 1.0, places=14)
        self.assertLess(fern.diff(extreme, fern.direct_channel(state, 1, 1)), 1e-14)

    def test_damping_is_nonunital_and_acts_independently(self):
        excited = fern.encode(fern.pure(fern.states()["-Z"]))
        damped = fern.nchan(excited)
        for i in range(8):
            k = i.bit_count()
            self.assertAlmostEqual(damped[i][i], 0.83**k * 0.17 ** (3 - k), places=14)
        mixed = fern.zeros(8)
        for i in range(8):
            mixed[i][i] = 1 / 8
        self.assertGreater(fern.diff(mixed, fern.nchan(mixed)), 0.01)


if __name__ == "__main__":
    unittest.main()
