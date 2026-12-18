import csv, importlib.util, unittest
from pathlib import Path

p = Path(__file__).resolve().parents[1] / "scripts/shor_grid_phase.py"
sp = importlib.util.spec_from_file_location("grid", p)
g = importlib.util.module_from_spec(sp)
sp.loader.exec_module(g)


class GridTests(unittest.TestCase):
    def test_round_half_up(self):
        self.assertEqual(g.rounded(g.F("0.81005")), g.F("0.8101"))

    def test_all_rows_and_steps(self):
        self.assertEqual(
            len(list(csv.DictReader(g.ROOTS.read_text().splitlines()))), 14
        )
        self.assertEqual(len(g.STEPS), 5)

    def test_exact_grid_root_advances(self):
        self.assertEqual(g.next_point(g.F(".5"), g.F(0), g.F(".0001")), g.F(".5001"))

    def test_absolute_cell_boundary(self):
        # The first shared phase is the lower rounding boundary, unrelated to either root.
        f = g.F
        result = g.coverage(
            {1: f(".50002"), 2: f(".50001")},
            {1: f(".5001"), 2: f(".5001")},
            f(".0002"),
        )
        self.assertEqual(result["max_coverage"], 2)
        self.assertEqual(result["phase_witness"], f(".00005"))


if __name__ == "__main__":
    unittest.main()
