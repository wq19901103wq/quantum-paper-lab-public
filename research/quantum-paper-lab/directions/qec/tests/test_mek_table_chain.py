import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from mek_rounds import advance, load, step
from mek_table_chain import PAPER_INPUT, certificate, compare, states_at


class TableChainTest(unittest.TestCase):
    def test_formula_in_bias_coordinates(self):
        for p in (Fraction(0), PAPER_INPUT, Fraction(1, 4), Fraction(1, 2)):
            z = 1 - 2*p
            d = 1 + 2*z**6 + z**8
            self.assertEqual(step("A", p), (Fraction(1, 2) - 2*z**5/d, d/4))
            b = 1 + 15*z**8
            self.assertEqual(step("B", p), (Fraction(1, 2) - (15*z**7+z**15)/(2*b), b/16))

    def test_shared_prefix_states(self):
        states = states_at(("AAAA", "BAAA", "BBA", "BBB"), PAPER_INPUT)
        self.assertEqual(states[""], (Fraction(1, 100), Fraction(1)))
        self.assertEqual(len(states), 12)
        for seq in filter(None, states):
            self.assertEqual(states[seq], advance(seq[-1], states[seq[:-1]]))

    def test_fixed_input_and_minimum(self):
        table = load()
        self.assertEqual(table["BAA"]["factor"], (Fraction("8.95"), Fraction("9.05")))
        self.assertEqual(table["BBA"]["factor"], (Fraction("2.95"), Fraction("3.05")))
        rows = compare(table, PAPER_INPUT)
        self.assertEqual(len(rows), 30)
        self.assertEqual({(r["sequence"], r["metric"]) for r in rows if not r["passed"]},
                         {("AA", "error"), ("AAA", "error"),
                          ("AAAA", "error"), ("AAAA", "cost")})
        self.assertEqual({r["baseline"] for r in rows if r["sequence"] == "BAAA"}, {"BBB"})
        pairs = certificate(table)
        cells = {pair[key] for pair in pairs for key in ("exceeds_upper", "below_lower")}
        self.assertEqual(len(pairs), 4)
        self.assertEqual(len(cells), 8)
        self.assertTrue(all(margin > 0 for pair in pairs for margin in pair["margins"]))
