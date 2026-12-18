import json
import unittest
from scripts import yan_figure3_mwpm as bench


class Figure3(unittest.TestCase):
    def test_grey_lines(self):
        for panel in bench.PANELS:
            _, d, lo, hi, bottom, top, y = panel
            self.assertAlmostEqual(bench.read_axis(panel, bottom), lo)
            self.assertAlmostEqual(bench.read_axis(panel, top), hi)
            self.assertAlmostEqual(
                bench.read_axis(panel, y),
                {3: 1.66, 5: 1.37, 7: 0.93, 9: 0.64}[d],
                places=5,
            )

    def test_archived_mwpm(self):
        for panel in bench.PANELS[:2]:
            d = panel[1]
            path = bench.ROOT / f"yan-mlp-large-d{d}-100k-20261217/metrics.json"
            old = next(
                x
                for x in json.loads(path.read_text())["comparisons"]
                if x["metric"] == "MWPM"
            )
            current = bench.compare(panel, bench.archived(d))
            for key in ("paper_pct", "local_pct", "delta_pp", "tolerance_pp", "within"):
                self.assertAlmostEqual(old[key], current[key])

    def test_circuit_and_selection(self):
        for panel in bench.PANELS[:4]:
            d = panel[1]
            c = bench.circuit(d)
            self.assertEqual(c.num_detectors, d * (d**2 - 1))
            self.assertEqual(c.num_observables, 1)
            self.assertTrue(
                bench.compare(panel, round(bench.read_axis(panel, panel[-1]) * 500))[
                    "within"
                ]
            )
            self.assertFalse(bench.compare(panel, 0)["within"])

    def test_replay_budget(self):
        run = json.loads(
            (bench.ROOT / "yan-figure3-mwpm-20261218/metrics.json").read_text()
        )
        self.assertEqual(run["new_shots"], 100000)
        self.assertEqual(run["archived_shots"], 100000)
        self.assertEqual(run["main_hits"], 4)
        for row in run["comparisons"]:
            self.assertEqual(
                row["errors"], {3: 835, 5: 679, 7: 524, 9: 320}[row["distance"]]
            )
            self.assertAlmostEqual(row["local_pct"], 100 * row["errors"] / bench.SHOTS)
