import itertools
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import atomflow_decisions as d


class TestDecisions(unittest.TestCase):
    def setUp(self):
        self.original = json.loads(d.grid.REFERENCE.read_text())
        self.events = json.loads((d.HERE / "trace.json").read_text())
        self.inner = json.loads(
            (d.HERE.parent / "atomflow-packets-20261217/inner.json").read_text()
        )

    def evaluate(self):
        return d.analyze(self.original, self.inner, self.events)

    def test_full_trace(self):
        m = self.evaluate()
        self.assertEqual(
            (
                m["author"]["moves"],
                m["author"]["board_errors"],
                m["author"]["center_after"],
            ),
            (38, 27, 0),
        )
        self.assertEqual(len(m["active"]), 19)
        self.assertEqual(len(m["parking_actions"]), 15)
        self.assertEqual(
            {s: r["discard"] for s, r in m["active"].items() if r["discard"]},
            {4: 9, 20: 3},
        )
        self.assertEqual([m["active"][s]["parked"] for s in [8, 12, 16]], [13, 16, 9])
        self.assertEqual((m["inner_left_errors"], m["inner_right_errors"]), (7, 7))

    def test_positions_independent_exhaustive(self):
        m = self.evaluate()
        slots = [0, 1, 2, 3, 20, 21, 22, 23]
        errors = {}
        for r in m["rows"]:
            least = min(
                len(set(v) ^ set(r["paper"]))
                for v in itertools.combinations(slots, len(r["author"]))
            )
            if least:
                errors[r["row"]] = least
        self.assertEqual(errors, {6: 2, 10: 2, 13: 1})
        self.assertEqual(sum(errors.values()), m["position_lower_bound"])

    def test_ceiling(self):
        m = self.evaluate()
        self.assertEqual(m["best_cap_error"], 3)
        values = m["source_cap_with_fixed_order"]
        self.assertEqual(len(values), 20)
        self.assertEqual([r["cap"] for r in values if r["remaining"] == 247], [12])
        self.assertEqual(values[12]["row_count_gaps"], {6: 1, 10: -2, 13: 1})
        self.assertEqual(
            (values[14]["remaining"], values[14]["minimum_mismatches"]), (250, 3)
        )
        self.assertEqual(values[19]["remaining"], m["author"]["remaining"])

    def test_tampering(self):
        for tag in "DP":
            e = next(x for x in self.events if x["kind"] == tag)
            e["count"] += 1
            with self.assertRaises(ValueError):
                self.evaluate()
            e["count"] -= 1
        self.events.pop()
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_ends(self):
        self.assertEqual(d.ends([1, 2, 3, 4], 0), [])
        self.assertEqual(d.ends([1, 2, 3, 4], 3), [1, 3, 4])
        self.assertEqual(d.discard([1, 3, 22], 1), [22])
        self.assertEqual(d.discard([4, 7, 22], 1), [4])
