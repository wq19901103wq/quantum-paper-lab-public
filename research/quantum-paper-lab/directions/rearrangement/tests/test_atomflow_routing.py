import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import atomflow_routing as routing


class AtomIdentityRoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(
            (ROOT / "results/atomflow-grid-20261216/reference.json").read_text()
        )
        cls.inner = json.loads(
            (ROOT / "results/atomflow-packets-20261217/inner.json").read_text()
        )
        cls.result = routing.analyze(cls.data, cls.inner)

    def test_identity_trace_covers_all_actions_and_out_of_bounds(self):
        trace = self.result["trace"]
        author = [x for x in trace if x["sequence"] == "author_88131be"]
        inner = [x for x in trace if x["sequence"] == "inner_priority_local"]
        self.assertEqual(len(trace), 19514)
        self.assertEqual(sum(x["out_of_bounds"] for x in inner), 37)
        self.assertEqual({x["action"] for x in author}, set(range(1, 39)))
        self.assertEqual(sum(x["out_of_bounds"] for x in author), 37)
        self.assertTrue(all(x["row_after"] == "" for x in author if x["out_of_bounds"]))

    def test_five_atom_surplus_and_permanent_surplus_first_actions(self):
        for name, first in (
            ("author_88131be", {6: 12, 10: 19, 13: 26}),
            ("inner_priority_local", {6: 12, 10: 19, 13: 26}),
        ):
            rows = {x["row"]: x for x in self.result["summary"][name]["rows"]}
            self.assertEqual(sum(x["surplus"] for x in rows.values()), 5)
            for r, action in first.items():
                self.assertEqual(rows[r]["first_permanent_surplus_action"], action)
        self.assertEqual(
            self.result["summary"]["author_88131be"]["rows"][19]["surplus"], 0
        )
        self.assertEqual(
            self.result["summary"]["inner_priority_local"]["rows"][19]["surplus"], 0
        )

    def test_unbounded_loss_cannot_fill_paper_only_sites(self):
        for name, lower_bound in (("author_88131be", 11), ("inner_priority_local", 1)):
            summary = self.result["summary"][name]
            self.assertEqual(summary["arbitrary_loss_gap_lower_bound"], lower_bound)
            self.assertFalse(summary["arbitrary_loss_can_exact_match"])


if __name__ == "__main__":
    unittest.main()
