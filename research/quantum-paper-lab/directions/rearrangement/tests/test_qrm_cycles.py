import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location(
    "qrm_cycles", Path(__file__).resolve().parents[1] / "scripts/qrm_cycles.py"
)
q = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(q)


class ClockTests(unittest.TestCase):
    def test_axis(self):
        for y, expected in ((90.0478, 1), (218.41208, 10), (346.77636, 100)):
            self.assertAlmostEqual(q.decode(y), expected)
        self.assertEqual(q.integer_cycles([0.75, 0.85]), [188, 212])

    def test_launch_and_drain(self):
        for width in q.WIDTHS:
            for latency in (width // 2, width // 2 - 1):
                s = q.schedule(width, latency)
                d = s["round_cycles"]
                self.assertEqual(s["kernel_cycles"], 4 * (width + latency))
                for r in range(4):
                    events = s["events"][r * d : (r + 1) * d]
                    launches = [e for e in events if e["launch"]]
                    ends = [e for e in events if e["completion_boundary"] is not None]
                    self.assertEqual(len(launches), width)
                    self.assertEqual(len(ends), width)
                    self.assertEqual(
                        [e["phase"] for e in launches],
                        ["row"] * (width // 2) + ["column"] * (width // 2),
                    )
                    self.assertEqual(ends[-1]["completion_boundary"], (r + 1) * d)
                    for event in ends:
                        self.assertEqual(
                            event["completion_boundary"]
                            - event["completed_launch_cycle"],
                            latency + 1,
                        )

    def test_empty_and_minimum_conflict(self):
        c = [
            {"label": "a", "overhead_cycles": [0, 2]},
            {"label": "b", "overhead_cycles": [2, 4]},
            {"label": "c", "overhead_cycles": [3, 5]},
        ]
        self.assertEqual(q.conflicts(c), [["a", "c"]])
        self.assertEqual(q.intersect([[0, 2], [2, 4]]), [2, 2])
        self.assertIsNone(q.intersect([[0, -1]]))
        self.assertEqual(
            q.conflicts([{"label": "x", "overhead_cycles": [0, -1]}]), [["x"]]
        )

    def test_outputs(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "metrics.json"
            data = q.write(path)
            first = path.read_bytes()
            csv_first = path.with_name("comparison.csv").read_bytes()
            q.write(path)
            self.assertEqual(first, path.read_bytes())
            self.assertEqual(csv_first, path.with_name("comparison.csv").read_bytes())
            self.assertNotIn(b"\r", first + csv_first)
            self.assertEqual(json.loads(first), data)
            self.assertEqual(len(csv_first.splitlines()), 11)
            for model in data["models"]:
                self.assertIsNone(
                    model["compatibility"]["combined"][
                        "common_nonnegative_overhead_cycles"
                    ]
                )
                for row in model["rows"]:
                    self.assertAlmostEqual(
                        row["graph_speedup"], row["graph_cpu_us"] / row["graph_fpga_us"]
                    )


if __name__ == "__main__":
    unittest.main()
