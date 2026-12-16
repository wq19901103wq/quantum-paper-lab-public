import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CONTROL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CONTROL / "scripts"))
import w_cohorts as cohorts


class CohortTest(unittest.TestCase):
    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            outputs = []
            for folder in ("first", "second"):
                output = Path(tmp) / folder / "metrics.json"
                subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        str(CONTROL / "scripts/w_cohorts.py"),
                        "--output",
                        str(output),
                    ],
                    cwd=tmp,
                    check=True,
                    timeout=25,
                )
                outputs.append(
                    (
                        output.read_bytes(),
                        output.with_name("comparison.csv").read_bytes(),
                    )
                )
            self.assertEqual(*outputs)

        data = json.loads(outputs[0][0])
        rows = data["records"]
        csv_rows = list(csv.DictReader(outputs[0][1].decode().splitlines()))
        self.assertEqual(
            [float(row["R"]) for row in csv_rows], [n / 10 for n in range(1, 10)]
        )
        self.assertEqual(
            [row["status"] for row in csv_rows], [row["status"] for row in rows]
        )
        self.assertEqual(
            [row["status"] for row in rows],
            [
                "excluded",
                "compatible",
                "compatible",
                "compatible",
                "unknown",
                "excluded",
                "excluded",
                "excluded",
                "excluded",
            ],
        )
        self.assertEqual([w["R"] for w in data["witnesses"]], list(cohorts.TARGETS))
        for witness in data["witnesses"]:
            R = witness["R"]
            with self.subTest(R=R):
                mix = [
                    (c["weight"], cohorts.orth.wm.product(c["local"]))
                    for c in witness["components"]
                ]
                obs = cohorts.orth.wm.observe(mix, data["M"])
                self.assertAlmostEqual(obs["q"], 0.1, places=11)
                self.assertAlmostEqual(obs["R"], R, places=11)
                self.assertAlmostEqual(obs["r"], cohorts.dual.target_r(R), places=11)
                row = rows[round(10 * R) - 1]
                self.assertAlmostEqual(
                    row["upper"] - cohorts.GUARD, obs["delta"], places=11
                )
                self.assertGreater(row["gain"], 0.018)


if __name__ == "__main__":
    unittest.main()
