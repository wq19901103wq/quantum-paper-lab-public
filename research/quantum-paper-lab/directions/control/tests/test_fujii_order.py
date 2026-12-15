import importlib.util
import itertools
from pathlib import Path
import unittest

PATH = Path(__file__).resolve().parents[1] / "scripts/fujii_order.py"
SPEC = importlib.util.spec_from_file_location("fujii_order", PATH)
m = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m)


class OrderTests(unittest.TestCase):
    def test_exhaustive_small_graphs(self):
        # Independent brute-force permutations, including unmatched dummy choices.
        for bits in range(512):
            adj = [[v for v in range(3) if bits & (1 << (3*u+v))]
                   for u in range(3)]
            brute = max(sum(p[u] in adj[u] for u in range(3))
                        for p in itertools.permutations(range(3)))
            cert = m.certificate(adj)
            self.assertEqual(cert["maximum"], brute)
            self.assertEqual(len(cert["cover_paper"]) +
                             len(cert["cover_simulation"]), brute)
            self.assertEqual(cert["hall_deficit"], 3-brute)

    def test_hall_collision_without_isolated_vertices(self):
        cert = m.certificate([[0], [0], [1, 2]])
        self.assertEqual(cert["maximum"], 2)
        self.assertEqual(cert["hall_paper"], [1, 2])
        self.assertEqual(cert["hall_neighbors"], [1])

    def test_intersection_can_forbid_common_permutation(self):
        first, second = [[0], [1]], [[1], [0]]
        self.assertEqual(m.certificate(first)["maximum"], 2)
        self.assertEqual(m.certificate(second)["maximum"], 2)
        self.assertEqual(m.certificate([list(set(a) & set(b))
                                       for a, b in zip(first, second)])["maximum"], 0)

    def test_both_axes_and_candidate_uncertainty(self):
        paper = {"paper_stm": 1., "paper_pc": 1.,
                 "paper_stm_sd": 0., "paper_pc_sd": 0.}
        sim = {"stm": 1.1, "pc": 1., "stm_sd": 0., "pc_sd": 0.}
        self.assertFalse(m.compare(paper, sim, "A")["both"])
        sim["stm_sd"] = 1.
        self.assertTrue(m.compare(paper, sim, "A")["both"])
        sim["pc"] = 2.
        self.assertFalse(m.compare(paper, sim, "A")["both"])

    def test_archived_original_totals(self):
        metrics, table = m.analyze()
        self.assertEqual(len(table), 1920)
        for mode, expected in (("A", (606, 1, 0)),
                               ("B", (606, 632, 604)),
                               ("C", (556, 532, 475))):
            original = metrics["modes"][mode]["original"]
            self.assertEqual(tuple(original[k] for k in
                                   ("stm_pass", "pc_pass", "both")), expected)
            self.assertGreaterEqual(metrics["modes"][mode]["independent_maximum"],
                                    original["both"])
        self.assertFalse(metrics["reordering_changes_acceptance"])


if __name__ == "__main__":
    unittest.main()
