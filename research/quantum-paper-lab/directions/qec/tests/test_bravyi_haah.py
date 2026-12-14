"""Independent small-block counts and high-precision replay of the selected paths."""
from collections import Counter
import csv
from decimal import Decimal, localcontext
from itertools import combinations
import json
from math import comb, isclose
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from bravyi_haah import g_matrix, protocols
from bravyi_haah_compare import DATA, compare

# Meier, Eastin & Knill p. 4, in ascending powers of input error.
A = [1, -10, 58, -192, 400, -544, 480, -256, 64, 0, 0]
U = [0, 0, 9, -56, 160, -256, 240, -128, 32, 0, 0]


def replay(path):
    """Direct published polynomials and Eqs. (14), (20), (26); no count transforms."""
    p, cost = Decimal(".01"), Decimal(1)
    for k in map(int, path.split("-")):
        z = 1 - 2*p
        if k == 5:
            success = sum(a*p**i for i, a in enumerate(A))
            p = sum(u*p**i for i, u in enumerate(U)) / success
            ratio = 5
        elif k == 15:
            success = (1 + 15*z**8)/16
            p = (1 - 15*z**7 + 15*z**8 - z**15)/(32*success)
            ratio = 15
        else:
            even = 1 + z**8 + 6*z**(4+2*k)
            coset = 2*z**7 + 6*z**(3+2*k)
            success = even/8
            p = 1 - (even + coset)/(2*even)
            ratio = Decimal(3*k + 8)/k
        cost *= ratio/success
    return float(p), float(cost)


class BravyiHaahTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref = json.loads((DATA / "reference.json").read_text())
        cls.channels, cls.spectra = protocols(cls.ref["matrix49"])

    def test_two_outputs_directly(self):
        checks, logical = g_matrix(2)
        for row in logical:
            accepted, wrong = [0]*15, [0]*15
            for mask in range(1 << 14):
                if not any((mask & c).bit_count() % 2 for c in checks):
                    w = mask.bit_count()
                    accepted[w] += 1
                    wrong[w] += (mask & row).bit_count() % 2
            self.assertEqual(accepted, self.channels["2"].accepted)
            self.assertEqual(wrong, self.channels["2"].wrong)

    def test_mek_polynomials(self):
        channel = self.channels["5"]
        for counts, expected in ((channel.accepted, A), (channel.wrong, U)):
            expanded = [sum(counts[i]*(-1)**(j-i)*comb(10-i, j-i) for i in range(j+1))
                        for j in range(11)]
            self.assertEqual(expanded, expected)

    def test_49_odd_distance(self):
        columns = [int("".join(bits), 2) for bits in zip(*self.ref["matrix49"])]
        self.assertNotIn(0, columns)
        triples = Counter(a^b^c for a, b, c in combinations(columns, 3))
        self.assertEqual(triples[0], 0)
        # With no weight 1 or 3, equal-syndrome pairs and triples must be
        # disjoint. Each weight 5 logical word has C(5,2) such partitions.
        self.assertEqual(sum(triples[a^b] for a, b in combinations(columns, 2)), 1411*10)
        code = self.channels["49"]
        self.assertEqual(code.wrong, [x*(w%2) for w, x in enumerate(code.accepted)])
        self.assertEqual(code.wrong[5], 1411)
        self.assertAlmostEqual(code.threshold(), .1366, delta=.00005)

    def test_all_selected_paths(self):
        with localcontext() as ctx, (DATA / "table.csv").open() as f:
            ctx.prec = 90
            rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 28)
            for row in rows:
                self.assertEqual(row["path"], row["paper_path"])
                for path, q, cost in (("path", "q", "cost"), ("mek_path", "mek_q", "mek")):
                    error, mean = replay(row[path])
                    self.assertLessEqual(error, 10**(-int(row["delta"])))
                    self.assertTrue(isclose(error, float(row[q]), rel_tol=1e-12))
                    self.assertTrue(isclose(mean, float(row[cost]), rel_tol=1e-13))

    def test_exhaustive_search_and_figure(self):
        summary, files = compare(self.ref)
        self.assertTrue(summary["passed"])
        self.assertEqual(summary["tied"], [3, 4, 5, 9])
        for name, computed in files.items():
            with (DATA / name).open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(computed), len(rows))
            for result, saved in zip(computed, rows):
                for key, value in result.items():
                    if isinstance(value, float):
                        self.assertTrue(isclose(value, float(saved[key]), rel_tol=1e-12, abs_tol=1e-12))
                    else:
                        self.assertEqual(str(value), saved[key])


if __name__ == "__main__":
    unittest.main()
