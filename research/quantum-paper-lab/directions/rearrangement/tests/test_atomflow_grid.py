import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import atomflow_grid as grid


class LatticeTests(unittest.TestCase):
    def test_joint_move(self):
        # Adjacent atoms shift together, an empty crossing must not add an atom.
        start = {(0, 0), (0, 1), (1, 1)}
        steps = [[[0, 1], [0, 1]], [[0, 1], [1, 2]]]
        self.assertEqual(grid.apply_move(start, 0, steps), {(0, 1), (0, 2), (1, 2)})
        self.assertEqual(start, {(0, 0), (0, 1), (1, 1)})

    def test_discard(self):
        steps = [[[2], [3, 5]], [[2], [-1, 24]]]
        self.assertEqual(grid.apply_move({(2, 3), (1, 1)}, 1, steps), {(1, 1)})
        with self.assertRaises(ValueError):
            grid.apply_move({(2, 3)}, 0, steps)

    def test_reject_collision_and_wrong_count(self):
        for col in ([1], [1, 2]):
            with self.assertRaises(ValueError):
                grid.apply_move({(0, 0), (0, 1)}, 0, [[[0], [0]], [[0], col]])

    def test_all_cells(self):
        data = json.loads(grid.REFERENCE.read_text())
        m, rows = grid.compare(data)
        self.assertEqual((m["moves"], m["initial"], m["removed"]), (38, 289, 37))
        self.assertEqual(
            (m["center_before"], m["center_after"], m["filled"]), (164, 0, 120)
        )
        self.assertEqual((m["only_run"], m["only_paper"]), (16, 11))
        self.assertEqual(sum(abs(row[-1]) for row in rows), 27)
        self.assertEqual(sum(row[-1] for row in rows), 5)
        self.assertEqual(len(rows), 576)
        data["paper"] = data["start"]
        changed, _ = grid.compare(data)
        self.assertEqual(changed["center_after"], 0)
        self.assertGreater(changed["board_errors"], 27)
