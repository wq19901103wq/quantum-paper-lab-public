import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import shor_envelope


class ShorEnvelopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = shor_envelope.calculate()

    def test_keeps_prior_decision_and_limits_tail_claim(self):
        data = self.data
        self.assertEqual(
            data["old_switches"],
            [
                {"k_left": 5, "k_right": 3, "f": 0.810004735745},
                {"k_left": 3, "k_right": 1, "f": 0.811101997025},
            ],
        )
        self.assertEqual(data["scope"]["k_evaluated"], [1, 40])
        self.assertLess(shor_envelope.tail_bound(), shor_envelope.Fraction(1, 10**6))
        self.assertGreater(data["tail_logic"]["minimum_endpoint_clearance"], 0)

    def test_switches_match_old_pair_sequence(self):
        data = self.data
        self.assertEqual(
            [(r["k_left"], r["k_right"]) for r in data["new_switches"]],
            [(5, 3), (3, 1)],
        )
        for got, (_, _, old_f) in zip(data["new_switches"], shor_envelope.OLD_SWITCHES):
            self.assertLess(abs(got["f"] - old_f), 7.53e-6)


if __name__ == "__main__":
    unittest.main()
