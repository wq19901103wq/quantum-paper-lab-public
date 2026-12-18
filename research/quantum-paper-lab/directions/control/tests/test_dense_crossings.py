import csv
import json
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from decimal import Decimal as D
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import dense_crossings as dc


class Crossings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = dc.evaluate()
        cls.roots = cls.result["crossings"]

    def test_positive_roots(self):
        for key, expected in (("thermal", "1.883485761829345398549466364"), ("squeezed", "1")):
            root = self.roots[key]
            self.assertLess(abs(D(root["values"][0]["actual"])-D(expected)), D("1e-26"))
            left, center, right = map(D, root["gaps"])
            self.assertLess(left, 0)
            self.assertGreater(right, 0)
            self.assertLess(abs(center), D("1e-34"))

    def test_display_cannot_override_physical_failure(self):
        rows = [row for root in self.roots.values() for row in root["values"]]
        self.assertEqual([r["narrative_print"] for r in rows],
                         ["1.884", "0.7809", "6.78", "1", "0.5493", "4.77"])
        self.assertEqual(rows[0]["physical_print"], "1.883")
        self.assertEqual([r["passed"] for r in rows], [False]+[True]*5)
        self.assertEqual([D(r["tolerance"]) for r in rows],
                         list(map(D, (".0005", ".00005", ".005", "1e-9", ".00005", ".005"))))
        self.assertFalse(self.result["paper_reproduced"])

    def test_back_substitution(self):
        for root in self.roots.values():
            self.assertGreater(abs(D(root["from_display_r"]["gap"])), D("1e-9"))
        self.assertLess(D(self.roots["squeezed"]["from_display_r"]["n"]), D(".99999"))

    def test_printed_numbers_do_not_set_the_solution(self):
        for name, (eq, _, tol) in dc.TARGETS.items():
            with patch.dict(dc.TARGETS, {name: (eq, ("7.000", "0.1234", "1.23"), tol)}):
                changed = dc.crossing(name)
            reference = self.roots[name]
            for a, b in zip(reference["values"], changed["values"], strict=True):
                self.assertEqual(a["actual"], b["actual"])
                self.assertFalse(b["passed"])
            self.assertEqual(changed["from_display_r"], reference["from_display_r"])

    def test_other_constraints(self):
        self.assertEqual(self.result["grid"]["points"], 201)
        self.assertEqual(self.result["archived_optics"]["cases"], 9)
        self.assertEqual(self.result["checks"], dict(grid=True, archived_optics=True,
                         asymptotes=True, thermal=False, squeezed=True))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"new"/"metrics.json"
            subprocess.run([sys.executable, "-B", dc.__file__, "--output", out], check=True)
            self.assertEqual(json.loads(out.read_text()), self.result)
            with out.with_name("comparison.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 6)
            self.assertEqual([row["passed"] for row in rows], ["False"]+["True"]*5)
