import csv
import importlib.util
import math
import os
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/zhou_ramsey.py"
spec = importlib.util.spec_from_file_location("ramsey", SCRIPT)
ramsey = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ramsey)


class RamseyTests(unittest.TestCase):
    def test_synthetic_recovery_and_alias(self):
        points = [
            (
                i * 0.2,
                0.43
                + 0.38
                * math.exp(-((i * 0.2) ** 2) / 98)
                * math.cos(math.tau * 0.913 * i * 0.2 + 0.17),
                0.1,
            )
            for i in range(61)
        ]
        fit = ramsey.fit(points)
        p = fit["parameters"]
        self.assertAlmostEqual(p["sigma_ms"], 7, places=5)
        self.assertAlmostEqual(p["Delta_omega_over_2pi_kHz"], 0.913, places=7)
        self.assertAlmostEqual(p["contrast"], 0.38, places=6)
        self.assertAlmostEqual(p["phi_rad"], 0.17, places=6)
        self.assertAlmostEqual(p["l0"], 0.43, places=7)
        self.assertLess(fit["objective"], 1e-12)
        self.assertLess(abs(fit["alias_objective_difference"]), 1e-12)

    def test_projection(self):
        points = [
            (
                i * 0.2,
                0.4
                + 0.3
                * math.exp(-0.02 * (i * 0.2) ** 2)
                * math.cos(math.tau * 0.8 * i * 0.2 + 0.1),
                0.05 + i * 0.001,
            )
            for i in range(30)
        ]
        for weighted in (False, True):
            loss, coef = ramsey.project(points, 0.8, 0.02, weighted)
            self.assertLess(loss, 1e-24)
            self.assertAlmostEqual(coef[0], 0.4)
            self.assertAlmostEqual(coef[1], 0.3 * math.cos(0.1))
            self.assertAlmostEqual(coef[2], -0.3 * math.sin(0.1))

    def test_forged_parameters_do_not_change_fit(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as temp:
            for panel in "abc":
                path = (
                    ramsey.ROOT / "references/zhou-readout" / ("fig4" + panel + ".csv")
                )
                with path.open(newline="") as stream:
                    reader = csv.DictReader(stream)
                    fields, rows = reader.fieldnames, list(reader)
                for row in rows:
                    if row["section"] == "fit_parameter":
                        row["value"] = "not even numeric; deliberately forged"
                fake = Path(temp) / path.name
                with fake.open("w", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=fields)
                    writer.writeheader()
                    writer.writerows(rows)
                before, after = ramsey.read_points(path), ramsey.read_points(fake)
                self.assertEqual(before, after)
                for weighted in (False, True):
                    self.assertEqual(
                        ramsey.fit(before, weighted), ramsey.fit(after, weighted)
                    )

    def test_nonuniform_grid_rejected(self):
        with self.assertRaises(ValueError):
            ramsey.fit(
                [
                    (0, 0.5, 0.1),
                    (1, 0.5, 0.1),
                    (3, 0.5, 0.1),
                    (4, 0.5, 0.1),
                    (5, 0.5, 0.1),
                    (6, 0.5, 0.1),
                ]
            )


if __name__ == "__main__":
    unittest.main()
