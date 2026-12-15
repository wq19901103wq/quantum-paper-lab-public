import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import atomflow_timeline as af
sys.path.pop(0)


class TestAtomFlow(unittest.TestCase):
    def setUp(self):
        self.source = json.loads((af.ARCHIVE/"inputs.json").read_text())

    def test_composite(self):
        # The fastest trap of one leg need not be the fastest in the next.
        self.assertEqual(af.distance([([5], [1, 2]), ([4], [1, 2]),
                                      ([4], [2, 5]), ([1], [2, 5])]), 28)
        with self.assertRaises(ValueError):
            af.distance([([5], [1, 2]), ([4], [1, 3])])

    def test_wait_and_overlap(self):
        moves = [(1, 4, 0), (1.1, 4, 1), (4, 4, 0)]
        self.assertEqual(af.replay(moves, 500, .008), [(1, 2), (2, 3), (4, 5)])

    def test_closed_form(self):
        # Unroll max-plus recursion independently for every finish time.
        moves = self.source["moves"]
        self.assertEqual(sum(d for t, d, r in moves), 668)
        self.assertEqual(sum(r for t, d, r in moves), 5)
        for offset, speed in af.MODELS.values():
            for i, (_, end) in enumerate(af.replay(moves, offset, speed)):
                expected = max(moves[k][0] + ((i+1-k)*offset +
                               sum(m[1] for m in moves[k:i+1])/speed)/1000 for k in range(i+1))
                self.assertAlmostEqual(end, expected, places=11)

    def test_all_edges(self):
        result, rows = af.compare(self.source)
        self.assertEqual(len(rows), 110)
        for name, n in (("fast", 21), ("slow", 0)):
            s = result["series"][name]
            self.assertEqual((s["figure_gaps"], s["gaps"]), (n, n))
        for s in result["series"].values():
            self.assertEqual(s["color_matches"], 22)
            self.assertEqual(s["passed"], s["edges"])

    def test_bad_reference_cannot_fit_itself(self):
        self.source["chart"]["fast"][0][1] += 3
        result, _ = af.compare(self.source)
        self.assertEqual(result["series"]["fast"]["passed"], 43)
        self.source["chart"]["ticks"][2] += 3
        with self.assertRaises(ValueError):
            af.compare(self.source)
