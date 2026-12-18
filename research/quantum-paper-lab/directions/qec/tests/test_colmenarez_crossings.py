import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/colmenarez_crossings.py"
SPEC = importlib.util.spec_from_file_location("colmenarez_crossings", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class CrossingTests(unittest.TestCase):
    def test_log_log_intersection_and_grid_restriction(self):
        data = {}
        for i in range(3):
            for d, rate in [(9, 0.1 * (i + 1)), (11, 0.2)]:
                data["unrotated", "UE", d, i] = dict(
                    p=0.001 * 2**i,
                    local=rate,
                    shots=1000,
                    half=0.0,
                    paper={v: rate for v in MODULE.VERSIONS},
                )
        rows, summary = MODULE.crossings(data)
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(abs(r["p_cross"] - 0.002) < 1e-14 for r in rows))
        data["unrotated", "UE", 9, 1]["local"] = 0
        self.assertEqual(MODULE.crossings(data)[0], [])
        del data["unrotated", "UE", 9, 1]
        self.assertEqual(MODULE.crossings(data)[0], [])

    def test_fixed_inputs_and_version_separation(self):
        data = MODULE.load()
        rows, summary = MODULE.crossings(data)
        self.assertEqual(len(summary), 48)
        self.assertEqual({r["version"] for r in rows}, set(MODULE.VERSIONS))
        self.assertFalse(any(r["source"] not in ("paper", "local") for r in rows))
        self.assertEqual(len(data), 362)
        self.assertEqual(len(rows), 96)
        for version in MODULE.VERSIONS:
            series = [v for k, v in summary.items() if k.startswith(version)]
            self.assertEqual(sum(r["contiguous_intervals"] for r in series), 248)
            self.assertTrue(
                all(r["local_crossings"] == r["paper_crossings"] == 1 for r in series)
            )
            case = summary[version + "/unrotated/UE/9->11"]
            self.assertAlmostEqual(case["delta_p"], 0.0002862, places=7)
            paper, local = case["unique_reverse_case"]
            self.assertEqual(paper["index_right"], local["index_left"])
            self.assertEqual(paper["right_robust_sign"], "ambiguous")
            self.assertEqual(local["left_robust_sign"], "ambiguous")

    def test_duplicate_markers_must_agree(self):
        marker = {
            "layout": "rotated",
            "scheme": "UE",
            "d": "3",
            "index": "0",
            "preprint": "0.1",
            "journal": "0.2",
        }
        self.assertEqual(len(MODULE.readings([marker, dict(marker)])), 1)
        with self.assertRaises(ValueError):
            MODULE.readings([marker, dict(marker, journal="0.3")])


if __name__ == "__main__":
    unittest.main()
